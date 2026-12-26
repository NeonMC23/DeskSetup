// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace DfAudio {

enum class SampleFormat {
    Unknown,
    Float32LE,
    Int16LE,
};

// Small fixed-size stereo playback analyzer for the top-bar visualizer.
// Left and right channels are filtered and enveloped independently across eight
// real band-pass bands each. Mono input is duplicated identically to both
// channels. No samples are retained or exposed.
class PlaybackAnalyzer {
public:
    static constexpr int kBandCount = 8;
    static constexpr int kChannelCount = 2;
    static constexpr int kLevelCount = kBandCount * kChannelCount;
    static constexpr int kMaxChannels = 2;

    bool configure(int sampleRate, int channels, SampleFormat format)
    {
        if (sampleRate < 8000 || channels < 1 || channels > kMaxChannels
            || format == SampleFormat::Unknown) {
            m_configured = false;
            return false;
        }
        if (m_configured && sampleRate == m_sampleRate && channels == m_channels && format == m_format) {
            return true;
        }

        m_sampleRate = sampleRate;
        m_channels = channels;
        m_format = format;
        for (int ch = 0; ch < kChannelCount; ++ch) {
            m_env[ch].fill(0.0);
        }

        for (int band = 0; band < kBandCount; ++band) {
            const double freq = std::min(kCenterFreqs[band], 0.45 * sampleRate);
            const double w0 = 2.0 * kPi * freq / double(sampleRate);
            const double alpha = std::sin(w0) / (2.0 * kQ);
            const double a0 = 1.0 + alpha;

            Biquad filter;
            filter.b0 = alpha / a0;
            filter.b1 = 0.0;
            filter.b2 = -alpha / a0;
            filter.a1 = -2.0 * std::cos(w0) / a0;
            filter.a2 = (1.0 - alpha) / a0;
            for (int ch = 0; ch < kChannelCount; ++ch) {
                m_filters[ch][band] = filter;
            }
        }

        m_configured = true;
        return true;
    }

    void reset()
    {
        for (int ch = 0; ch < kChannelCount; ++ch) {
            m_env[ch].fill(0.0);
            for (int band = 0; band < kBandCount; ++band) {
                m_filters[ch][band].s1 = 0.0;
                m_filters[ch][band].s2 = 0.0;
            }
        }
    }

    // Consumes one interleaved PCM block. Returns the number of complete frames
    // processed. Partial trailing bytes are ignored safely.
    uint32_t process(const uint8_t *data, uint32_t byteCount)
    {
        if (!m_configured || !data || byteCount == 0) {
            return 0;
        }
        const uint32_t sampleBytes = (m_format == SampleFormat::Float32LE) ? 4u : 2u;
        const uint32_t frameBytes = sampleBytes * uint32_t(m_channels);
        const uint32_t frames = byteCount / frameBytes;
        if (frames == 0) {
            return 0;
        }

        double power[kChannelCount][kBandCount] = {};

        for (uint32_t i = 0; i < frames; ++i) {
            const uint8_t *frame = data + size_t(i) * frameBytes;
            double xLeft = readSample(frame, 0, m_format);
            double xRight = (m_channels == 2) ? readSample(frame, 1, m_format) : xLeft;

            for (int band = 0; band < kBandCount; ++band) {
                const double yLeft = m_filters[0][band].process(xLeft);
                const double yRight = m_filters[1][band].process(xRight);
                power[0][band] += yLeft * yLeft;
                power[1][band] += yRight * yRight;
            }
        }

        const double sampleCount = double(frames);
        const double dt = double(frames) / double(m_sampleRate);
        const double attackCoef = 1.0 - std::exp(-dt / kAttackSeconds);
        const double releaseCoef = 1.0 - std::exp(-dt / kReleaseSeconds);

        for (int ch = 0; ch < kChannelCount; ++ch) {
            for (int band = 0; band < kBandCount; ++band) {
                const double rms = std::sqrt(power[ch][band] / sampleCount);
                const double db = 20.0 * std::log10(std::max(rms, 1e-9));
                double target = (db - kFloorDb) / (kCeilingDb - kFloorDb);
                target = std::clamp(target, 0.0, 1.0);

                double env = m_env[ch][band];
                env += (target - env) * (target > env ? attackCoef : releaseCoef);
                env = std::clamp(env, 0.0, 1.0);
                if (target <= 0.0 && env < kSilenceThreshold) {
                    env = 0.0;
                }
                m_env[ch][band] = env;
            }
        }

        return frames;
    }

    double level(int channel, int band) const
    {
        if (channel < 0 || channel >= kChannelCount || band < 0 || band >= kBandCount) {
            return 0.0;
        }
        return m_env[channel][band];
    }

    double leftLevel(int band) const { return level(0, band); }
    double rightLevel(int band) const { return level(1, band); }
    double stereoLevel(int channel, int band) const { return level(channel, band); }

    bool isConfigured() const { return m_configured; }
    int sampleRate() const { return m_sampleRate; }
    int channels() const { return m_channels; }

private:
    struct Biquad {
        double b0 = 1.0;
        double b1 = 0.0;
        double b2 = 0.0;
        double a1 = 0.0;
        double a2 = 0.0;
        double s1 = 0.0;
        double s2 = 0.0;

        inline double process(double x)
        {
            const double y = b0 * x + s1;
            s1 = b1 * x - a1 * y + s2;
            s2 = b2 * x - a2 * y;
            return y;
        }
    };

    static double readSample(const uint8_t *frame, int channel, SampleFormat format)
    {
        double value = 0.0;
        if (format == SampleFormat::Float32LE) {
            float sample = 0.0f;
            std::memcpy(&sample, frame + size_t(channel) * 4u, sizeof(sample));
            value = double(sample);
        } else {
            int16_t sample = 0;
            std::memcpy(&sample, frame + size_t(channel) * 2u, sizeof(sample));
            value = double(sample) / 32768.0;
        }
        return std::isfinite(value) ? value : 0.0;
    }

    static constexpr double kPi = 3.14159265358979323846;
    inline static constexpr std::array<double, kBandCount> kCenterFreqs = {
        63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0};
    static constexpr double kQ = 3.0;
    static constexpr double kFloorDb = -45.0;
    static constexpr double kCeilingDb = -10.0;
    static constexpr double kAttackSeconds = 0.030;
    static constexpr double kReleaseSeconds = 0.220;
    static constexpr double kSilenceThreshold = 0.0008;

    std::array<std::array<Biquad, kBandCount>, kChannelCount> m_filters{};
    std::array<std::array<double, kBandCount>, kChannelCount> m_env{};
    bool m_configured = false;
    int m_sampleRate = 0;
    int m_channels = 0;
    SampleFormat m_format = SampleFormat::Unknown;
};

} // namespace DfAudio
