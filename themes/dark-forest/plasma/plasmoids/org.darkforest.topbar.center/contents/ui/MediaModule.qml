// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.mpris as Mpris

Rectangle {
    id: module

    required property QtObject style
    property bool showProgress: true
    property int maxTextWidth: 190

    property bool mediaInitialized: false
    property real contentReveal: 1
    property real contentShift: 0
    readonly property bool motionEnabled: !(style && style.reduceMotion === true)
    readonly property int contentMotionDuration: style && style.motionContent !== undefined ? style.motionContent : 190
    readonly property int spatialMotionDuration: style && style.motionSpatial !== undefined ? style.motionSpatial : 220
    readonly property int fastMotionDuration: style && style.motionFast !== undefined ? style.motionFast : 110
    readonly property int progressMotionDuration: style && style.motionProgress !== undefined ? style.motionProgress : 240
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic
    readonly property string trackKey: module.player
        ? [String(module.player.identity ?? ""), String(module.player.track ?? ""), String(module.player.artist ?? "")].join("|")
        : ""
    property real animatedWidth: hasSession ? implicitWidth : 0

    readonly property real controlSize: style ? style.controlSize : 20
    readonly property real textLimit: Number.isFinite(maxTextWidth) ? Math.max(0, maxTextWidth) : 190
    readonly property real chromeWidth: 16 + 15 + 5 + 3 * controlSize + 9
    readonly property real minimumTitleWidth: 48
    readonly property real minimumWidth: chromeWidth + minimumTitleWidth

    Layout.fillWidth: true
    Layout.minimumWidth: Math.min(implicitWidth, minimumWidth)
    Layout.preferredWidth: implicitWidth
    Layout.maximumWidth: implicitWidth

    readonly property var player: mpris.currentPlayer
    readonly property bool hasSession: player !== null && player !== undefined
        && (((player.track ?? "").length > 0) || ((player.artist ?? "").length > 0) || (player.canControl ?? false))
    readonly property bool isPlaying: player ? player.playbackStatus === Mpris.PlaybackStatus.Playing : false
    readonly property real lengthSeconds: {
        const l = player ? Number(player.length) : 0;
        return Number.isFinite(l) && l > 0 ? l / 1000000 : 0;
    }

    property double basePositionSeconds: 0
    property double baseTimestamp: 0
    property real elapsedSeconds: 0

    readonly property string displayText: {
        if (!module.player) {
            return "";
        }
        const t = (module.player.track ?? "").trim();
        const a = (module.player.artist ?? "").trim();
        if (a.length > 0 && t.length > 0) {
            return a + " — " + t;
        }
        if (t.length > 0) {
            return t;
        }
        if (a.length > 0) {
            return a;
        }
        return module.player.identity ?? i18nc("@info", "Media");
    }

    readonly property string statusText: {
        if (!module.player) {
            return "";
        }
        const state = module.isPlaying ? i18nc("@info playback state", "Playing") : i18nc("@info playback state", "Paused");
        return module.lengthSeconds > 0
            ? state + " · " + formatTime(module.elapsedSeconds) + " / " + formatTime(module.lengthSeconds)
            : state;
    }

    readonly property string sourceIcon: module.player && (module.player.iconName ?? "").length > 0
        ? module.player.iconName
        : "audio-x-generic-symbolic"

    function formatTime(seconds) {
        const s = Math.max(0, Math.floor(seconds));
        const m = Math.floor(s / 60);
        const r = s % 60;
        return m + ":" + (r < 10 ? "0" : "") + r;
    }

    function updateElapsed() {
        if (!module.player) {
            module.elapsedSeconds = 0;
            return;
        }
        const raw = module.basePositionSeconds + (module.isPlaying ? Math.max(0, (Date.now() - module.baseTimestamp) / 1000) : 0);
        module.elapsedSeconds = module.lengthSeconds > 0 ? Math.min(raw, module.lengthSeconds) : raw;
    }

    function syncPosition() {
        if (module.player) {
            const p = Number(module.player.position);
            module.basePositionSeconds = Number.isFinite(p) && p > 0 ? p / 1000000 : 0;
            module.baseTimestamp = Date.now();
        } else {
            module.basePositionSeconds = 0;
            module.baseTimestamp = 0;
        }
        updateElapsed();
    }

    onPlayerChanged: syncPosition()
    onIsPlayingChanged: updateElapsed()

    Mpris.Mpris2Model {
        id: mpris
    }

    Connections {
        target: module.player
        enabled: module.player !== null && module.player !== undefined
        function onPositionChanged() { module.syncPosition(); }
        function onTrackChanged() { module.syncPosition(); }
        function onPlaybackStatusChanged() { module.syncPosition(); }
    }

    Timer {
        interval: 1000
        repeat: true
        running: module.visible && module.isPlaying
        onTriggered: module.updateElapsed()
    }

    HoverHandler { id: hover }

    color: hover.hovered ? style.moduleHoverColor : style.moduleColor
    radius: style.moduleRadius
    border.width: 1
    border.color: style.moduleBorderColor
    implicitHeight: style.moduleHeight
    implicitWidth: content.implicitWidth + 16
    opacity: hasSession ? 1 : 0
    clip: true

    Behavior on color {
        ColorAnimation { duration: style.duration; easing.type: module.motionEaseOut }
    }
    Behavior on opacity {
        enabled: module.motionEnabled
        NumberAnimation { duration: module.contentMotionDuration; easing.type: module.motionEaseOut }
    }
    Behavior on animatedWidth {
        enabled: module.motionEnabled
        NumberAnimation { duration: module.spatialMotionDuration; easing.type: module.motionEaseOut }
    }

    function pulseTrackChange() {
        if (!module.motionEnabled) {
            module.contentReveal = 1;
            module.contentShift = 0;
            return;
        }
        module.contentReveal = 0.35;
        module.contentShift = 4;
        trackRevealAnimation.restart();
        trackShiftAnimation.restart();
    }

    onTrackKeyChanged: {
        if (module.mediaInitialized) {
            module.pulseTrackChange();
        }
    }

    onHasSessionChanged: {
        if (hasSession && module.mediaInitialized) {
            module.pulseTrackChange();
        } else if (!hasSession) {
            trackRevealAnimation.stop();
            trackShiftAnimation.stop();
            module.contentReveal = 1;
            module.contentShift = 0;
        }
    }

    Component.onCompleted: {
        module.mediaInitialized = true;
    }

    NumberAnimation {
        id: trackRevealAnimation
        target: module
        property: "contentReveal"
        to: 1
        duration: module.contentMotionDuration
        easing.type: module.motionEaseOut
    }

    NumberAnimation {
        id: trackShiftAnimation
        target: module
        property: "contentShift"
        to: 0
        duration: module.contentMotionDuration
        easing.type: module.motionEaseOut
    }

    RowLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        anchors.leftMargin: 8
        anchors.rightMargin: 8
        spacing: 3

        Item {
            id: infoArea
            Layout.fillWidth: true
            Layout.minimumWidth: Math.min(infoRow.implicitWidth, 20 + module.minimumTitleWidth)
            Layout.preferredWidth: infoRow.implicitWidth
            Layout.maximumWidth: infoRow.implicitWidth
            Layout.preferredHeight: module.controlSize
            clip: true

            RowLayout {
                id: infoRow
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 5
                opacity: module.contentReveal
                transform: Translate { x: module.contentShift }

                Kirigami.Icon {
                    Layout.minimumWidth: 15
                    Layout.maximumWidth: 15
                    Layout.preferredWidth: 15
                    Layout.preferredHeight: 15
                    Layout.alignment: Qt.AlignVCenter
                    source: module.sourceIcon
                    color: hover.hovered ? module.style.accent : module.style.textPrimary
                    opacity: 0.92
                }

                Text {
                    id: titleText
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    Layout.maximumWidth: module.textLimit
                    Layout.preferredWidth: Math.min(implicitWidth, module.textLimit)
                    Layout.alignment: Qt.AlignVCenter
                    font.family: module.style.fontFamily
                    font.pixelSize: module.style.bodyPixelSize
                    font.weight: Font.Medium
                    color: module.style.textPrimary
                    text: module.displayText
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    maximumLineCount: 1
                    wrapMode: Text.NoWrap
                }
            }

            PlasmaCore.ToolTipArea {
                anchors.fill: parent
                active: true
                interactive: false
                mainText: module.displayText
                subText: module.statusText
                textFormat: Text.PlainText
            }
        }

        MediaButton {
            style: module.style
            iconName: "media-skip-backward"
            glyphSize: 11
            tip: i18nc("@action:button", "Previous track")
            enabled: module.player ? (module.player.canGoPrevious ?? false) : false
            onClicked: if (module.player) module.player.Previous()
        }

        MediaButton {
            style: module.style
            iconName: module.isPlaying ? "media-playback-pause" : "media-playback-start"
            glyphSize: 12
            tip: module.isPlaying ? i18nc("@action:button", "Pause") : i18nc("@action:button", "Play")
            enabled: module.player ? (module.isPlaying ? (module.player.canPause ?? false) : (module.player.canPlay ?? false)) : false
            onClicked: {
                if (!module.player) {
                    return;
                }
                if (module.isPlaying) {
                    module.player.Pause();
                } else {
                    module.player.Play();
                }
            }
        }

        MediaButton {
            style: module.style
            iconName: "media-skip-forward"
            glyphSize: 11
            tip: i18nc("@action:button", "Next track")
            enabled: module.player ? (module.player.canGoNext ?? false) : false
            onClicked: if (module.player) module.player.Next()
        }
    }

    Rectangle {
        id: progressTrack
        visible: module.showProgress && module.hasSession && module.lengthSeconds > 0
        anchors.left: parent.left
        anchors.leftMargin: 8
        anchors.right: parent.right
        anchors.rightMargin: 8
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 1
        height: 2
        radius: 1
        color: module.style.trackColor

        Rectangle {
            width: parent.width * Math.max(0, Math.min(1, module.elapsedSeconds / module.lengthSeconds))
            height: parent.height
            radius: parent.radius
            color: module.style.progressColor
            Behavior on width {
                enabled: module.progressMotionDuration > 0
                NumberAnimation { duration: module.progressMotionDuration; easing.type: module.motionEaseOut }
            }
        }
    }
}
