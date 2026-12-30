// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

QQC2.AbstractButton {
    id: control

    required property QtObject style
    property string iconName: ""
    property string tip: ""
    property int glyphSize: 12

    readonly property bool motionEnabled: !(style && style.reduceMotion === true)
    readonly property int fastMotionDuration: style && style.motionFast !== undefined ? style.motionFast : 110
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic
    property real iconReveal: 1

    implicitWidth: control.style ? control.style.controlSize : 20
    implicitHeight: control.style ? control.style.controlSize : 20
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus

    onIconNameChanged: {
        if (!motionEnabled) {
            iconReveal = 1;
            return;
        }
        iconReveal = 0.45;
        iconRevealAnimation.restart();
    }

    NumberAnimation {
        id: iconRevealAnimation
        target: control
        property: "iconReveal"
        to: 1
        duration: control.fastMotionDuration
        easing.type: control.motionEaseOut
    }

    background: Rectangle {
        radius: 5
        color: control.down
            ? control.style.pressedColor
            : ((control.hovered || toolTip.containsMouse) ? control.style.hoverColor : "transparent")
        Behavior on color {
            ColorAnimation { duration: control.style.duration; easing.type: control.motionEaseOut }
        }
    }

    contentItem: Item {
        implicitWidth: control.style ? control.style.controlSize : 20
        implicitHeight: control.style ? control.style.controlSize : 20

        Kirigami.Icon {
            anchors.centerIn: parent
            width: control.glyphSize
            height: control.glyphSize
            source: control.iconName
            color: control.enabled ? control.style.textPrimary : control.style.textMuted
            opacity: control.enabled ? control.iconReveal : 0.5 * control.iconReveal
            Behavior on color {
                ColorAnimation { duration: control.style.duration; easing.type: control.motionEaseOut }
            }
        }
    }

    // Use Plasma's native tooltip manager instead of an attached Qt Quick
    // Controls popup. The popup creates a separate Wayland surface that can
    // swallow the first click used to dismiss it, making the controls feel
    // unclickable while hovered. ToolTipArea is non-interactive and leaves
    // mouse presses to the AbstractButton underneath.
    PlasmaCore.ToolTipArea {
        id: toolTip
        anchors.fill: parent
        active: control.enabled && control.tip.length > 0
        interactive: false
        hideOnClick: true
        mainText: control.tip
        textFormat: Text.PlainText
    }

    Accessible.name: control.tip
}
