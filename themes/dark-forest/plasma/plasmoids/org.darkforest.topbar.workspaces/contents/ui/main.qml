// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Layouts

import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager
import org.kde.plasma.workspace.dbus as DBus

import "../../../../topbar" as TopBarShared

PlasmoidItem {
    id: root

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.constraintHints: Plasmoid.CanFillArea

    readonly property int dotSize: 6
    readonly property int activeWidth: 18
    readonly property int inactiveHitWidth: 14
    readonly property int activeHitWidth: 20
    readonly property int pillPadding: 5
    readonly property bool showDesktopName: Plasmoid.configuration.showDesktopName
    readonly property int desktopCount: Math.max(1, vdInfo.desktopIds.length > 0 ? vdInfo.desktopIds.length : vdInfo.numberOfDesktops)
    readonly property int activeIndex: {
        const ids = vdInfo.desktopIds;
        const cur = vdInfo.currentDesktop;
        for (let i = 0; i < ids.length; ++i) {
            if (String(ids[i]) === String(cur)) {
                return i;
            }
        }
        const num = Number(cur);
        if (!Number.isNaN(num) && num >= 1 && num <= desktopCount) {
            return num - 1;
        }
        return 0;
    }
    readonly property real rowWidth: {
        let w = 0;
        for (let i = 0; i < desktopCount; ++i) {
            w += i === activeIndex ? activeHitWidth : inactiveHitWidth;
        }
        return w;
    }
    readonly property string activeDesktopName: activeIndex < vdInfo.desktopNames.length && vdInfo.desktopNames[activeIndex].length > 0
        ? vdInfo.desktopNames[activeIndex]
        : i18nc("@info", "Desktop %1", activeIndex + 1)
    readonly property real nameWidth: showDesktopName ? nameMetrics.advanceWidth + 5 : 0
    readonly property real pillWidth: Math.max(44, pillPadding * 2 + rowWidth + nameWidth)
    readonly property bool motionEnabled: !tokens.reduceMotion
    property real nameReveal: 1

    onActiveDesktopNameChanged: {
        if (!motionEnabled) {
            nameReveal = 1;
            return;
        }
        nameReveal = 0.45;
        nameRevealAnimation.restart();
    }

    Layout.fillHeight: true
    Layout.minimumWidth: pillWidth
    Layout.preferredWidth: pillWidth
    Layout.maximumWidth: pillWidth
    Layout.preferredHeight: tokens.barHeight
    Layout.alignment: Qt.AlignVCenter

    TopBarShared.TopBarStyle {
        id: tokens
        surfaceFactor: Math.max(0, Math.min(150, Plasmoid.configuration.surfaceIntensity)) / 100
    }

    TaskManager.VirtualDesktopInfo {
        id: vdInfo
    }

    TextMetrics {
        id: nameMetrics
        font.family: tokens.fontFamily
        font.pixelSize: tokens.smallPixelSize
        text: root.activeDesktopName
    }

    NumberAnimation {
        id: nameRevealAnimation
        target: root
        property: "nameReveal"
        to: 1
        duration: tokens.motionContent
        easing.type: tokens.motionEaseOut
    }

    function switchDesktop(index) {
        if (index < 0 || index >= desktopCount || index === activeIndex) {
            return;
        }
        DBus.SessionBus.asyncCall({
            service: "org.kde.KWin",
            path: "/KWin",
            iface: "org.kde.KWin",
            member: "setCurrentDesktop",
            arguments: [index + 1],
            signature: "(i)"
        });
    }

    PlasmaCore.ToolTipArea {
        anchors.fill: parent
        mainText: root.activeDesktopName
        subText: i18nc("@info:tooltip", "Workspace %1 of %2 — select a marker to switch", root.activeIndex + 1, root.desktopCount)
        textFormat: Text.PlainText

        Rectangle {
            id: pill
            anchors.centerIn: parent
            width: root.pillWidth
            height: tokens.moduleHeight
            radius: tokens.moduleRadius
            color: tokens.moduleColor
            border.width: 1
            border.color: tokens.moduleBorderColor
            Behavior on color {
                ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
            }

            Row {
                id: dotsRow
                anchors.left: parent.left
                anchors.leftMargin: root.pillPadding
                anchors.verticalCenter: parent.verticalCenter
                spacing: 0

                Repeater {
                    model: root.desktopCount
                    delegate: Item {
                        id: desktopHit
                        required property int index
                        readonly property bool active: index === root.activeIndex
                        width: active ? root.activeHitWidth : root.inactiveHitWidth
                        height: pill.height
                        Behavior on width {
                            enabled: root.motionEnabled
                            NumberAnimation { duration: tokens.motionSpatial; easing.type: tokens.motionEaseOut }
                        }

                        Rectangle {
                            anchors.centerIn: parent
                            width: desktopHit.active ? root.activeWidth : root.dotSize
                            height: root.dotSize
                            radius: height / 2
                            color: desktopHit.active
                                ? tokens.accent
                                : (mouse.containsMouse ? tokens.textSecondary : tokens.textMuted)
                            Behavior on width {
                                enabled: root.motionEnabled
                                NumberAnimation { duration: tokens.motionSpatial; easing.type: tokens.motionEaseOut }
                            }
                            Behavior on color {
                                ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                            }
                        }

                        MouseArea {
                            id: mouse
                            anchors.fill: parent
                            hoverEnabled: true
                            activeFocusOnTab: true
                            onClicked: root.switchDesktop(desktopHit.index)
                            Keys.onSpacePressed: root.switchDesktop(desktopHit.index)
                            Keys.onReturnPressed: root.switchDesktop(desktopHit.index)
                            Keys.onEnterPressed: root.switchDesktop(desktopHit.index)
                            Accessible.role: Accessible.Button
                            Accessible.name: desktopHit.index < vdInfo.desktopNames.length && vdInfo.desktopNames[desktopHit.index].length > 0
                                ? vdInfo.desktopNames[desktopHit.index]
                                : i18nc("@info", "Desktop %1", desktopHit.index + 1)
                            Accessible.description: i18nc("@info", "Switch to this workspace")
                            Accessible.onPressAction: root.switchDesktop(desktopHit.index)
                        }
                    }
                }
            }

            Text {
                visible: root.showDesktopName
                anchors.left: dotsRow.right
                anchors.leftMargin: 5
                anchors.right: parent.right
                anchors.rightMargin: root.pillPadding
                anchors.verticalCenter: parent.verticalCenter
                font.family: tokens.fontFamily
                font.pixelSize: tokens.smallPixelSize
                font.weight: Font.Medium
                color: tokens.textSecondary
                opacity: root.nameReveal
                elide: Text.ElideRight
                text: root.activeDesktopName
                textFormat: Text.PlainText
            }
        }
    }
}
