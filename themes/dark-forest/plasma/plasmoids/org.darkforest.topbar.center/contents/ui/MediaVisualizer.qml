// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick

Item {
    id: visualizer

    required property QtObject style
    required property QtObject source
    property bool active: false
    property bool leftChannel: true

    // DFAudio exposes eight real frequency bands per channel. Render ten bars
    // per side by sampling the same low-to-high band span with two additional
    // symmetrically spaced positions, then mirror the right channel.
    readonly property int bandsPerChannel: 8
    readonly property real barWidth: 3
    readonly property real barGap: 1
    readonly property int barCount: bandsPerChannel + 2
    readonly property real contentWidth: barCount * barWidth + (barCount - 1) * barGap
    readonly property real idleHeight: 2
    // +18.75% active peak amplitude (16 -> 19 px) while keeping the 2 px
    // idle bar and 22 px overall implicit height unchanged and centered.
    readonly property real maxHeight: 19
    readonly property int waveHeightDuration: style && style.motionWaveHeight !== undefined ? style.motionWaveHeight : 70
    readonly property int waveOpacityDuration: style && style.motionWaveOpacity !== undefined ? style.motionWaveOpacity : 120
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic

    implicitWidth: contentWidth
    implicitHeight: 22
    objectName: leftChannel ? "leftAudioVisualizer" : "rightAudioVisualizer"
    Accessible.name: leftChannel ? i18nc("@info:accessibility", "Left audio channel")
                                 : i18nc("@info:accessibility", "Right audio channel")

    function bandForBar(index) {
        if (barCount <= 1) {
            return 0;
        }
        var position = index * (bandsPerChannel - 1) / (barCount - 1);
        return leftChannel ? position : (bandsPerChannel - 1) - position;
    }

    function channelLevel(band) {
        if (!source) {
            return 0;
        }
        if (leftChannel) {
            switch (band) {
            case 0:
                return source.left0;
            case 1:
                return source.left1;
            case 2:
                return source.left2;
            case 3:
                return source.left3;
            case 4:
                return source.left4;
            case 5:
                return source.left5;
            case 6:
                return source.left6;
            case 7:
                return source.left7;
            default:
                return 0;
            }
        }
        switch (band) {
        case 0:
            return source.right0;
        case 1:
            return source.right1;
        case 2:
            return source.right2;
        case 3:
            return source.right3;
        case 4:
            return source.right4;
        case 5:
            return source.right5;
        case 6:
            return source.right6;
        case 7:
            return source.right7;
        default:
            return 0;
        }
    }

    function bandLevel(index) {
        var band = bandForBar(index);
        var lower = Math.max(0, Math.min(bandsPerChannel - 1, Math.floor(band)));
        var upper = Math.max(0, Math.min(bandsPerChannel - 1, Math.ceil(band)));
        var lowerLevel = channelLevel(lower);
        if (lower === upper) {
            return lowerLevel;
        }
        var fraction = band - lower;
        return lowerLevel + (channelLevel(upper) - lowerLevel) * fraction;
    }

    Item {
        id: bars

        anchors.centerIn: parent
        width: visualizer.contentWidth
        // Center bars inside the full 22 px visualizer height so the 2 px idle
        // bar keeps its exact pixel placement and the taller 19 px peak has
        // equal 1.5 px margins without clipping.
        height: visualizer.implicitHeight

        Repeater {
            model: visualizer.barCount

            Rectangle {
                id: bar

                required property int index

                readonly property real level: visualizer.active
                    ? Math.max(0, Math.min(1, visualizer.bandLevel(index)))
                    : 0

                x: index * (visualizer.barWidth + visualizer.barGap)
                y: (parent.height - height) / 2
                width: visualizer.barWidth
                height: visualizer.idleHeight + level * (visualizer.maxHeight - visualizer.idleHeight)
                radius: width / 2
                color: visualizer.style.progressColor
                opacity: 0.45 + 0.55 * level

                Behavior on height {
                    enabled: visualizer.waveHeightDuration > 0
                    NumberAnimation { duration: visualizer.waveHeightDuration; easing.type: visualizer.motionEaseOut }
                }
                Behavior on opacity {
                    enabled: visualizer.waveOpacityDuration > 0
                    NumberAnimation { duration: visualizer.waveOpacityDuration; easing.type: visualizer.motionEaseOut }
                }
            }
        }
    }
}
