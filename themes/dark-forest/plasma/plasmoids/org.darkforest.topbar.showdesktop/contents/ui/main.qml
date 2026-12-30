// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Layouts

import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami
import org.kde.kwindowsystem

import "../../../../topbar" as TopBarShared

PlasmoidItem {
    id: root

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.constraintHints: Plasmoid.CanFillArea

    readonly property bool showingDesktop: KWindowSystem.showingDesktop
    readonly property string iconSource: (Plasmoid.configuration.icon ?? "").length > 0
        ? Plasmoid.configuration.icon
        : "user-desktop-symbolic"

    Layout.fillHeight: true
    Layout.minimumWidth: 30
    Layout.preferredWidth: 30
    Layout.maximumWidth: 30
    Layout.preferredHeight: tokens.barHeight
    Layout.alignment: Qt.AlignVCenter

    TopBarShared.TopBarStyle {
        id: tokens
        surfaceFactor: Math.max(0, Math.min(150, Plasmoid.configuration.surfaceIntensity)) / 100
    }

    function toggleDesktop() {
        KWindowSystem.showingDesktop = !KWindowSystem.showingDesktop;
    }

    Item {
        anchors.fill: parent

        PlasmaCore.ToolTipArea {
            id: button
            anchors.centerIn: parent
            width: tokens.buttonSize
            height: tokens.buttonSize
            mainText: root.showingDesktop
                ? i18nc("@action", "Restore windows")
                : i18nc("@action", "Show desktop")
            subText: root.showingDesktop
                ? i18nc("@info", "Bring windows back")
                : i18nc("@info", "Peek at the desktop")
            textFormat: Text.PlainText

            Rectangle {
                anchors.fill: parent
                radius: tokens.moduleRadius
                color: root.showingDesktop
                    ? tokens.accentSoft
                    : (mouse.containsMouse ? tokens.moduleHoverColor : tokens.moduleColor)
                border.width: 1
                border.color: root.showingDesktop ? tokens.accent : tokens.moduleBorderColor

                Behavior on color {
                    ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                }
                Behavior on border.color {
                    ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                }
            }

            Kirigami.Icon {
                anchors.centerIn: parent
                width: Math.min(tokens.buttonSize - 4, 18)
                height: width
                source: root.iconSource
                fallback: "user-desktop"
                color: (root.showingDesktop || mouse.containsMouse)
                    ? tokens.accent
                    : tokens.textPrimary
                opacity: mouse.containsMouse || root.showingDesktop ? 1.0 : 0.92
                Behavior on color {
                    ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                }
                Behavior on opacity {
                    NumberAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                }
            }

            MouseArea {
                id: mouse
                anchors.fill: parent
                hoverEnabled: true
                activeFocusOnTab: true
                onClicked: root.toggleDesktop()
                Keys.onSpacePressed: root.toggleDesktop()
                Keys.onReturnPressed: root.toggleDesktop()
                Keys.onEnterPressed: root.toggleDesktop()
                Accessible.role: Accessible.Button
                Accessible.name: root.showingDesktop
                    ? i18nc("@action", "Restore windows")
                    : i18nc("@action", "Show desktop")
                Accessible.description: root.showingDesktop
                    ? i18nc("@info", "Bring windows back from the desktop view")
                    : i18nc("@info", "Temporarily show the desktop")
                Accessible.onPressAction: root.toggleDesktop()
            }
        }
    }
}
