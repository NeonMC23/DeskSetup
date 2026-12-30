// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Layouts

import org.kde.plasma.core as PlasmaCore

Rectangle {
    id: module

    required property QtObject style
    property bool showDate: true
    property bool showUtc: false
    property bool popupOpen: false
    property date now: new Date()

    // calendarToggleRequested() is the keyboard/accessibility path.
    // Pointer signals are separate so the popup state owner can distinguish
    // closing the open calendar from reopening it after native dismissal.
    signal calendarToggleRequested()
    signal calendarPressed()
    signal calendarClicked()
    signal calendarCanceled()

    readonly property string timeText: Qt.formatTime(now, Qt.locale().timeFormat(Locale.ShortFormat))
    readonly property string dateText: {
        const d = module.now;
        const dayName = String(Qt.locale().dayName(d.getDay(), Locale.ShortFormat)).replace(/\./g, "");
        const monthName = String(Qt.locale().monthName(d.getMonth(), Locale.ShortFormat)).replace(/\./g, "");
        return dayName + " " + d.getDate() + " " + monthName;
    }
    readonly property string utcText: {
        const d = module.now;
        const h = ("0" + d.getUTCHours()).slice(-2);
        const m = ("0" + d.getUTCMinutes()).slice(-2);
        return h + ":" + m + " UTC";
    }
    readonly property bool motionEnabled: !(style && style.reduceMotion === true)
    readonly property int dateMotionDuration: style && style.motionContent !== undefined ? style.motionContent : 190
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic
    property real dateReveal: 1

    // Time/seconds update immediately and stay visually stable; only a date
    // rollover gets a restrained reveal so the clock never pulses each second.
    onDateTextChanged: {
        if (!motionEnabled) {
            dateReveal = 1;
            return;
        }
        dateReveal = 0.5;
        dateRevealAnimation.restart();
    }

    NumberAnimation {
        id: dateRevealAnimation
        target: module
        property: "dateReveal"
        to: 1
        duration: module.dateMotionDuration
        easing.type: module.motionEaseOut
    }

    HoverHandler { id: hover }

    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: i18nc("@action:button", "Calendar")
    Accessible.onPressAction: module.calendarToggleRequested()
    Keys.onPressed: event => {
        switch (event.key) {
        case Qt.Key_Space:
        case Qt.Key_Return:
        case Qt.Key_Enter:
        case Qt.Key_Select:
            module.calendarToggleRequested();
            event.accepted = true;
            break;
        }
    }

    color: (hover.hovered || popupOpen) ? style.moduleHoverColor : style.moduleColor
    radius: style.moduleRadius
    border.width: 1
    border.color: style.moduleBorderColor
    implicitHeight: style.moduleHeight
    implicitWidth: row.implicitWidth + 20

    Behavior on color {
        ColorAnimation { duration: style.duration; easing.type: module.motionEaseOut }
    }

    RowLayout {
        id: row
        anchors.left: parent.left
        anchors.leftMargin: 10
        anchors.right: parent.right
        anchors.rightMargin: 10
        anchors.verticalCenter: parent.verticalCenter
        spacing: 6

        Text {
            Layout.alignment: Qt.AlignVCenter
            font.family: module.style.fontFamily
            font.pixelSize: module.style.clockPixelSize
            font.weight: Font.DemiBold
            color: module.style.textPrimary
            text: module.timeText
            textFormat: Text.PlainText
        }

        Rectangle {
            visible: module.showDate || module.showUtc
            Layout.preferredWidth: 1
            Layout.preferredHeight: 12
            Layout.alignment: Qt.AlignVCenter
            color: module.style.moduleBorderColor
        }

        ColumnLayout {
            visible: module.showDate || module.showUtc
            Layout.alignment: Qt.AlignVCenter
            spacing: -2

            Text {
                visible: module.showDate
                Layout.alignment: Qt.AlignLeft
                font.family: module.style.fontFamily
                font.pixelSize: module.style.smallPixelSize
                color: module.style.textSecondary
                opacity: module.dateReveal
                text: module.dateText
                textFormat: Text.PlainText
                elide: Text.ElideRight
                maximumLineCount: 1
            }

            Text {
                visible: module.showUtc
                Layout.alignment: Qt.AlignLeft
                font.family: module.style.fontFamily
                font.pixelSize: Math.max(8, module.style.smallPixelSize - 1)
                color: module.style.textMuted
                text: module.utcText
                textFormat: Text.PlainText
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        onPressed: mouse => {
            if (mouse.button === Qt.LeftButton) {
                module.calendarPressed();
            }
        }
        onClicked: mouse => {
            if (mouse.button === Qt.LeftButton) {
                module.calendarClicked();
            }
        }
        onCanceled: module.calendarCanceled()
    }

    PlasmaCore.ToolTipArea {
        anchors.fill: parent
        active: !module.popupOpen
        hideOnClick: true
        mainText: module.timeText
        subText: module.now.toLocaleString(Qt.locale(), Locale.LongFormat)
        textFormat: Text.PlainText
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: module.now = new Date()
    }
}
