// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

#include <QMetaObject>
#include <QObject>
#include <QTimer>
#include <QtGlobal>

#include <QQmlEngine>
#include <QQmlExtensionPlugin>

#include <pipewire/pipewire.h>
#include <spa/param/audio/format-utils.h>
#include <spa/param/audio/raw.h>
#include <spa/pod/builder.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <mutex>

#include "dfaudio_dsp.h"

class DFAudioMonitor : public QObject {
    Q_OBJECT
    Q_PROPERTY(bool active READ isActive WRITE setActive NOTIFY activeChanged)
    Q_PROPERTY(bool available READ isAvailable NOTIFY availableChanged)
    Q_PROPERTY(double left0 READ left0 NOTIFY levelsChanged)
    Q_PROPERTY(double left1 READ left1 NOTIFY levelsChanged)
    Q_PROPERTY(double left2 READ left2 NOTIFY levelsChanged)
    Q_PROPERTY(double left3 READ left3 NOTIFY levelsChanged)
    Q_PROPERTY(double left4 READ left4 NOTIFY levelsChanged)
    Q_PROPERTY(double left5 READ left5 NOTIFY levelsChanged)
    Q_PROPERTY(double left6 READ left6 NOTIFY levelsChanged)
    Q_PROPERTY(double left7 READ left7 NOTIFY levelsChanged)
    Q_PROPERTY(double right0 READ right0 NOTIFY levelsChanged)
    Q_PROPERTY(double right1 READ right1 NOTIFY levelsChanged)
    Q_PROPERTY(double right2 READ right2 NOTIFY levelsChanged)
    Q_PROPERTY(double right3 READ right3 NOTIFY levelsChanged)
    Q_PROPERTY(double right4 READ right4 NOTIFY levelsChanged)
    Q_PROPERTY(double right5 READ right5 NOTIFY levelsChanged)
    Q_PROPERTY(double right6 READ right6 NOTIFY levelsChanged)
    Q_PROPERTY(double right7 READ right7 NOTIFY levelsChanged)

public:
    static constexpr int kBandCount = DfAudio::PlaybackAnalyzer::kBandCount;
    static constexpr int kLevelCount = DfAudio::PlaybackAnalyzer::kLevelCount;

    explicit DFAudioMonitor(QObject *parent = nullptr)
        : QObject(parent)
    {
        static std::once_flag initOnce;
        std::call_once(initOnce, [] { pw_init(nullptr, nullptr); });

        m_watchdog.setInterval(100);
        m_watchdog.setSingleShot(false);
        connect(&m_watchdog, &QTimer::timeout, this, &DFAudioMonitor::checkWatchdog);

        m_restartTimer.setSingleShot(true);
        m_restartTimer.setInterval(800);
        connect(&m_restartTimer, &QTimer::timeout, this, &DFAudioMonitor::restartStream);
    }

    ~DFAudioMonitor() override
    {
        m_watchdog.stop();
        m_restartTimer.stop();
        m_activeAtomic.store(false, std::memory_order_relaxed);
        m_generation.fetch_add(1, std::memory_order_relaxed);
        stopStream();
    }

    bool isActive() const { return m_active; }
    bool isAvailable() const { return m_available; }
    double left0() const { return m_levels[0]; }
    double left1() const { return m_levels[1]; }
    double left2() const { return m_levels[2]; }
    double left3() const { return m_levels[3]; }
    double left4() const { return m_levels[4]; }
    double left5() const { return m_levels[5]; }
    double left6() const { return m_levels[6]; }
    double left7() const { return m_levels[7]; }
    double right0() const { return m_levels[8]; }
    double right1() const { return m_levels[9]; }
    double right2() const { return m_levels[10]; }
    double right3() const { return m_levels[11]; }
    double right4() const { return m_levels[12]; }
    double right5() const { return m_levels[13]; }
    double right6() const { return m_levels[14]; }
    double right7() const { return m_levels[15]; }

    void setActive(bool active)
    {
        if (m_active == active) {
            return;
        }
        m_active = active;
        m_activeAtomic.store(active, std::memory_order_relaxed);
        m_generation.fetch_add(1, std::memory_order_relaxed);

        if (active) {
            m_streamStartNs = nowNs();
            m_lastBufferNs.store(0, std::memory_order_relaxed);
            startStream();
            m_watchdog.start();
        } else {
            m_watchdog.stop();
            m_restartTimer.stop();
            stopStream();
            setAvailable(false);
            clearLevels();
        }
        emit activeChanged();
    }

signals:
    void activeChanged();
    void availableChanged();
    void levelsChanged();

private:
    static constexpr qint64 kNoBufferTimeoutNs = 300LL * 1000LL * 1000LL;
    static constexpr auto kEmitInterval = std::chrono::milliseconds(33);

    static qint64 nowNs()
    {
        return std::chrono::duration_cast<std::chrono::nanoseconds>(
                   std::chrono::steady_clock::now().time_since_epoch())
            .count();
    }

    static const pw_stream_events &streamEvents()
    {
        static const pw_stream_events events = [] {
            pw_stream_events e{};
            e.version = PW_VERSION_STREAM_EVENTS;
            e.state_changed = &DFAudioMonitor::onStateChanged;
            e.param_changed = &DFAudioMonitor::onParamChanged;
            e.process = &DFAudioMonitor::onProcess;
            return e;
        }();
        return events;
    }

    static void onStateChanged(void *data, pw_stream_state oldState, pw_stream_state state, const char *error)
    {
        Q_UNUSED(oldState)
        auto *self = static_cast<DFAudioMonitor *>(data);
        if (state == PW_STREAM_STATE_ERROR) {
            const quint64 generation = self->m_generation.load(std::memory_order_relaxed);
            if (error) {
                qWarning("DFAudioMonitor: PipeWire stream error: %s", error);
            }
            QMetaObject::invokeMethod(
                self,
                [self, generation] { self->handleStreamError(generation); },
                Qt::QueuedConnection);
        }
    }

    static void onParamChanged(void *data, uint32_t id, const spa_pod *param)
    {
        if (id != SPA_PARAM_Format || !param) {
            return;
        }
        auto *self = static_cast<DFAudioMonitor *>(data);
        spa_audio_info_raw info{};
        if (spa_format_audio_raw_parse(param, &info) < 0) {
            return;
        }
        DfAudio::SampleFormat format = DfAudio::SampleFormat::Unknown;
        if (info.format == SPA_AUDIO_FORMAT_F32_LE) {
            format = DfAudio::SampleFormat::Float32LE;
        } else if (info.format == SPA_AUDIO_FORMAT_S16_LE) {
            format = DfAudio::SampleFormat::Int16LE;
        }
        if (!self->m_analyzer.configure(int(info.rate), int(info.channels), format)) {
            qWarning("DFAudioMonitor: unsupported PipeWire format/rate/channels");
        }
    }

    static void onProcess(void *data)
    {
        auto *self = static_cast<DFAudioMonitor *>(data);
        if (!self->m_stream) {
            return;
        }

        while (pw_buffer *buffer = pw_stream_dequeue_buffer(self->m_stream)) {
            if (self->m_activeAtomic.load(std::memory_order_relaxed)) {
                spa_buffer *spaBuffer = buffer->buffer;
                if (spaBuffer && spaBuffer->datas[0].data && spaBuffer->datas[0].chunk
                    && spaBuffer->datas[0].chunk->size > 0) {
                    const uint8_t *bytes =
                        static_cast<const uint8_t *>(spaBuffer->datas[0].data) + spaBuffer->datas[0].chunk->offset;
                    const uint32_t size = spaBuffer->datas[0].chunk->size;
                    if (self->m_analyzer.process(bytes, size) > 0) {
                        const auto now = std::chrono::steady_clock::now();
                        self->m_lastBufferNs.store(
                            std::chrono::duration_cast<std::chrono::nanoseconds>(now.time_since_epoch()).count(),
                            std::memory_order_relaxed);
                        if (!self->m_emittedOnce || now - self->m_lastEmit >= kEmitInterval) {
                            self->m_lastEmit = now;
                            self->m_emittedOnce = true;
                            const quint64 generation = self->m_generation.load(std::memory_order_relaxed);
                            std::array<double, kLevelCount> levels = {};
                            for (int ch = 0; ch < DfAudio::PlaybackAnalyzer::kChannelCount; ++ch) {
                                for (int band = 0; band < kBandCount; ++band) {
                                    levels[size_t(ch * kBandCount + band)] = self->m_analyzer.level(ch, band);
                                }
                            }
                            QMetaObject::invokeMethod(
                                self,
                                [self, generation, levels] {
                                    self->applyLevels(generation, levels);
                                },
                                Qt::QueuedConnection);
                        }
                    }
                }
            }
            pw_stream_queue_buffer(self->m_stream, buffer);
        }
    }

    void applyLevels(quint64 generation, const std::array<double, kLevelCount> &levels)
    {
        if (!m_active || generation != m_generation.load(std::memory_order_relaxed)) {
            return;
        }
        bool changed = false;
        for (size_t i = 0; i < levels.size(); ++i) {
            const double value = sanitize(levels[i]);
            if (std::abs(value - m_levels[i]) > 0.0005) {
                m_levels[i] = value;
                changed = true;
            }
        }
        if (changed) {
            emit levelsChanged();
        }
        setAvailable(true);
    }

    void handleStreamError(quint64 generation)
    {
        if (!m_active || generation != m_generation.load(std::memory_order_relaxed)) {
            return;
        }
        setAvailable(false);
        clearLevels();
        if (!m_restartTimer.isActive()) {
            m_restartTimer.start();
        }
    }

    void restartStream()
    {
        if (!m_active) {
            return;
        }
        m_generation.fetch_add(1, std::memory_order_relaxed);
        stopStream();
        m_analyzer.reset();
        m_lastBufferNs.store(0, std::memory_order_relaxed);
        m_streamStartNs = nowNs();
        startStream();
    }

    void checkWatchdog()
    {
        if (!m_active) {
            return;
        }
        const qint64 now = nowNs();
        const qint64 lastBuffer = m_lastBufferNs.load(std::memory_order_relaxed);
        const qint64 reference = lastBuffer > 0 ? lastBuffer : m_streamStartNs;
        if (reference > 0 && now - reference > kNoBufferTimeoutNs) {
            setAvailable(false);
            clearLevels();
        }
    }

    void setAvailable(bool available)
    {
        if (m_available == available) {
            return;
        }
        m_available = available;
        emit availableChanged();
    }

    void clearLevels()
    {
        bool changed = false;
        for (double &level : m_levels) {
            if (level != 0.0) {
                level = 0.0;
                changed = true;
            }
        }
        if (changed) {
            emit levelsChanged();
        }
    }

    static double sanitize(double value)
    {
        if (!std::isfinite(value)) {
            return 0.0;
        }
        return std::clamp(value, 0.0, 1.0);
    }

    void destroyObjectsLocked()
    {
        if (m_stream) {
            pw_stream_destroy(m_stream);
            m_stream = nullptr;
        }
        if (m_context) {
            pw_context_destroy(m_context);
            m_context = nullptr;
            m_core = nullptr;
        }
    }

    void startStream()
    {
        if (m_loop) {
            return;
        }
        m_analyzer.reset();
        m_emittedOnce = false;
        m_lastEmit = {};

        m_loop = pw_thread_loop_new("df-topbar-audio-monitor", nullptr);
        if (!m_loop) {
            setAvailable(false);
            return;
        }

        pw_thread_loop_lock(m_loop);
        m_context = pw_context_new(pw_thread_loop_get_loop(m_loop), nullptr, 0);
        if (!m_context) {
            pw_thread_loop_unlock(m_loop);
            pw_thread_loop_destroy(m_loop);
            m_loop = nullptr;
            setAvailable(false);
            return;
        }
        m_core = pw_context_connect(m_context, nullptr, 0);
        if (!m_core) {
            destroyObjectsLocked();
            pw_thread_loop_unlock(m_loop);
            pw_thread_loop_destroy(m_loop);
            m_loop = nullptr;
            setAvailable(false);
            return;
        }

        pw_properties *props = pw_properties_new(
            PW_KEY_MEDIA_TYPE, "Audio",
            PW_KEY_MEDIA_CATEGORY, "Capture",
            PW_KEY_MEDIA_ROLE, "Music",
            PW_KEY_STREAM_CAPTURE_SINK, "true",
            PW_KEY_STREAM_MONITOR, "true",
            PW_KEY_NODE_NAME, "darkforest-topbar-audio-monitor",
            PW_KEY_NODE_DESCRIPTION, "Dark Forest top-bar playback monitor",
            PW_KEY_APP_NAME, "Dark Forest Top Bar",
            nullptr);
        m_stream = pw_stream_new(m_core, "Dark Forest playback levels", props);
        if (!m_stream) {
            destroyObjectsLocked();
            pw_thread_loop_unlock(m_loop);
            pw_thread_loop_destroy(m_loop);
            m_loop = nullptr;
            setAvailable(false);
            return;
        }
        pw_stream_add_listener(m_stream, &m_streamListener, &streamEvents(), this);

        uint8_t podBuffer[1024];
        spa_pod_builder builder = SPA_POD_BUILDER_INIT(podBuffer, sizeof(podBuffer));
        spa_audio_info_raw info{};
        info.format = SPA_AUDIO_FORMAT_F32_LE;
        info.rate = 48000;
        info.channels = 2;
        info.position[0] = SPA_AUDIO_CHANNEL_FL;
        info.position[1] = SPA_AUDIO_CHANNEL_FR;
        const spa_pod *params[1] = {spa_format_audio_raw_build(&builder, SPA_PARAM_EnumFormat, &info)};
        const int res = pw_stream_connect(
            m_stream,
            PW_DIRECTION_INPUT,
            PW_ID_ANY,
            static_cast<pw_stream_flags>(PW_STREAM_FLAG_AUTOCONNECT | PW_STREAM_FLAG_MAP_BUFFERS),
            params,
            1);
        pw_thread_loop_unlock(m_loop);

        if (res < 0) {
            pw_thread_loop_lock(m_loop);
            destroyObjectsLocked();
            pw_thread_loop_unlock(m_loop);
            pw_thread_loop_destroy(m_loop);
            m_loop = nullptr;
            setAvailable(false);
            return;
        }

        if (pw_thread_loop_start(m_loop) < 0) {
            pw_thread_loop_lock(m_loop);
            destroyObjectsLocked();
            pw_thread_loop_unlock(m_loop);
            pw_thread_loop_destroy(m_loop);
            m_loop = nullptr;
            setAvailable(false);
        }
    }

    void stopStream()
    {
        if (!m_loop) {
            return;
        }
        pw_thread_loop_stop(m_loop);
        pw_thread_loop_lock(m_loop);
        destroyObjectsLocked();
        pw_thread_loop_unlock(m_loop);
        pw_thread_loop_destroy(m_loop);
        m_loop = nullptr;
    }

    bool m_active = false;
    bool m_available = false;
    std::array<double, kLevelCount> m_levels = {};
    std::atomic<bool> m_activeAtomic{false};
    std::atomic<quint64> m_generation{0};
    std::atomic<qint64> m_lastBufferNs{0};
    qint64 m_streamStartNs = 0;
    std::chrono::steady_clock::time_point m_lastEmit{};
    bool m_emittedOnce = false;

    DfAudio::PlaybackAnalyzer m_analyzer;
    QTimer m_watchdog;
    QTimer m_restartTimer;

    pw_thread_loop *m_loop = nullptr;
    pw_context *m_context = nullptr;
    pw_core *m_core = nullptr;
    pw_stream *m_stream = nullptr;
    spa_hook m_streamListener{};
};

class DFAudioPlugin : public QQmlExtensionPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)

public:
    void registerTypes(const char *uri) override
    {
        qmlRegisterType<DFAudioMonitor>(uri, 1, 0, "AudioMonitor");
    }
};

#include "dfaudio_plugin.moc"
