// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import "ActiveWindowFormat.js" as ActiveWindowFormat

Item {
    id: root

    required property QtObject style

    property bool hasActiveWindow: false
    property string appName: ""
    property string genericName: ""
    property string appId: ""
    property string windowTitle: ""
    property var decoration: null
    property bool isMinimized: false
    property real maxWidth: 260

    signal activateRequested()

    readonly property string fallbackName: i18nc("@info", "Active window")
    readonly property string fallbackIconName: "application-x-executable-symbolic"
    readonly property var resolved: ActiveWindowFormat.resolveDisplay(
        appName, genericName, appId, windowTitle, fallbackName
    )
    readonly property string primaryText: resolved.primary
    readonly property string secondaryText: resolved.secondary
    readonly property string accessibleText: resolved.accessibleText
    readonly property bool hasUsableIcon: {
        if (decoration === null || decoration === undefined) {
            return false;
        }
        if (typeof decoration === "string") {
            return decoration.trim().length > 0;
        }
        if (typeof decoration === "object") {
            if ("isNull" in decoration && typeof decoration.isNull === "function") {
                try {
                    return !decoration.isNull();
                } catch (e) {
                    return false;
                }
            }
            return true;
        }
        return false;
    }
    readonly property var iconSource: hasUsableIcon ? decoration : fallbackIconName

    readonly property real horizontalPadding: style ? Math.max(4, style.spacing) : 6
    readonly property real iconSize: style ? style.iconSize : 15
    readonly property real iconTextGap: style ? style.innerSpacing : 4
    readonly property real separatorWidth: 1
    readonly property real separatorHeight: style ? Math.max(8, style.smallPixelSize) : 10
    readonly property real minimumTextWidth: 48
    readonly property real minimumSecondaryWidth: 40
    readonly property real configuredMaxWidth: {
        var value = Number(maxWidth);
        return Number.isFinite(value) ? Math.max(120, Math.min(480, Math.round(value))) : 260;
    }
    readonly property bool hovered: mouse.containsMouse
    readonly property bool focused: mouse.activeFocus
    readonly property bool pressed: mouse.pressed
    readonly property color surfaceColor: pressed
        ? style.pressedColor
        : ((hovered || focused) ? style.moduleHoverColor : style.moduleColor)
    readonly property color surfaceBorderColor: focused
        ? style.accent
        : (hovered ? style.withAlpha(style.accent, 0.36) : style.moduleBorderColor)
    readonly property color primaryColor: style.textPrimary
    readonly property color secondaryColor: style.textSecondary
    readonly property color iconColor: (hovered || focused)
        ? style.accent
        : (isMinimized ? style.textSecondary : style.textPrimary)

    TextMetrics {
        id: primaryMetrics
        font.family: root.style ? root.style.fontFamily : ""
        font.pixelSize: root.style ? root.style.bodyPixelSize : 12
        font.weight: Font.Medium
        text: root.primaryText
    }

    TextMetrics {
        id: secondaryMetrics
        font.family: root.style ? root.style.fontFamily : ""
        font.pixelSize: root.style ? root.style.bodyPixelSize : 12
        font.weight: Font.Normal
        text: root.secondaryText
    }

    readonly property real naturalWidth: {
        if (!hasActiveWindow) {
            return 0;
        }
        var secondaryWidth = root.secondaryText.length > 0
            ? root.iconTextGap * 2 + root.separatorWidth + secondaryMetrics.advanceWidth
            : 0;
        return root.horizontalPadding * 2 + root.iconSize + root.iconTextGap
            + primaryMetrics.advanceWidth + secondaryWidth;
    }
    readonly property real baseMinimumWidth: horizontalPadding * 2 + iconSize + iconTextGap + minimumTextWidth
    readonly property real minimumWidth: hasActiveWindow
        ? Math.min(configuredMaxWidth, baseMinimumWidth)
        : 0
    readonly property real preferredWidth: hasActiveWindow
        ? Math.max(minimumWidth, Math.min(configuredMaxWidth, naturalWidth))
        : 0
    readonly property real maximumWidth: hasActiveWindow
        ? Math.max(minimumWidth, configuredMaxWidth)
        : 0
    readonly property real innerWidth: Math.max(0, width - horizontalPadding * 2)
    readonly property real primaryOnlyAvailable: Math.max(0, innerWidth - iconSize - iconTextGap)
    readonly property real bothAvailable: Math.max(0, innerWidth - iconSize - iconTextGap * 3 - separatorWidth)
    readonly property bool showSecondary: secondaryText.length > 0
        && bothAvailable >= (minimumTextWidth + minimumSecondaryWidth)
    readonly property real primaryTextWidth: {
        if (!showSecondary) {
            return Math.min(primaryMetrics.advanceWidth, primaryOnlyAvailable);
        }
        return Math.min(primaryMetrics.advanceWidth,
            Math.max(minimumTextWidth, bothAvailable - minimumSecondaryWidth));
    }
    readonly property real secondaryTextWidth: showSecondary
        ? Math.max(0, bothAvailable - primaryTextWidth)
        : 0

    visible: hasActiveWindow
    implicitWidth: preferredWidth
    implicitHeight: style ? style.barHeight : 32
    clip: true

    PlasmaCore.ToolTipArea {
        id: toolTipArea
        anchors.fill: parent
        active: root.hasActiveWindow
        mainText: root.accessibleText
        subText: root.isMinimized
            ? i18nc("@info", "Minimized window")
            : i18nc("@info", "Active window")
        textFormat: Text.PlainText

        Rectangle {
            id: surface
            objectName: "activeWindowSurface"
            anchors.centerIn: parent
            width: root.width
            height: root.style.moduleHeight
            radius: root.style.moduleRadius
            color: root.surfaceColor
            border.width: 1
            border.color: root.surfaceBorderColor
            clip: true

            Behavior on color {
                ColorAnimation { duration: root.style.duration; easing.type: Easing.OutCubic }
            }
            Behavior on border.color {
                ColorAnimation { duration: root.style.duration; easing.type: Easing.OutCubic }
            }
        }

        RowLayout {
            id: contentRow
            anchors.centerIn: parent
            width: Math.max(0, root.width - root.horizontalPadding * 2)
            height: root.style.moduleHeight
            spacing: root.iconTextGap

            Kirigami.Icon {
                objectName: "activeWindowIcon"
                Layout.preferredWidth: root.iconSize
                Layout.minimumWidth: root.iconSize
                Layout.maximumWidth: root.iconSize
                Layout.preferredHeight: root.iconSize
                Layout.alignment: Qt.AlignVCenter
                source: root.iconSource
                fallback: root.fallbackIconName
                color: root.iconColor
                opacity: root.isMinimized ? 0.72 : 0.92
                Behavior on opacity {
                    NumberAnimation { duration: root.style.duration; easing.type: Easing.OutCubic }
                }
                Behavior on color {
                    ColorAnimation { duration: root.style.duration; easing.type: Easing.OutCubic }
                }
            }

            Text {
                id: primaryLabel
                objectName: "activeWindowPrimaryText"
                Layout.preferredWidth: root.primaryTextWidth
                Layout.maximumWidth: root.primaryTextWidth
                Layout.alignment: Qt.AlignVCenter
                text: root.primaryText
                textFormat: Text.PlainText
                font.family: root.style.fontFamily
                font.pixelSize: root.style.bodyPixelSize
                font.weight: Font.Medium
                color: root.primaryColor
                elide: Text.ElideRight
                maximumLineCount: 1
                wrapMode: Text.NoWrap
            }

            Rectangle {
                objectName: "activeWindowSeparator"
                visible: root.showSecondary
                Layout.preferredWidth: root.separatorWidth
                Layout.maximumWidth: root.separatorWidth
                Layout.preferredHeight: root.separatorHeight
                Layout.alignment: Qt.AlignVCenter
                color: root.style.trackColor
            }

            Text {
                id: secondaryLabel
                objectName: "activeWindowSecondaryText"
                visible: root.showSecondary
                Layout.preferredWidth: Math.min(root.secondaryTextWidth, secondaryMetrics.advanceWidth)
                Layout.maximumWidth: root.secondaryTextWidth
                Layout.alignment: Qt.AlignVCenter
                text: root.secondaryText
                textFormat: Text.PlainText
                font.family: root.style.fontFamily
                font.pixelSize: root.style.bodyPixelSize
                font.weight: Font.Normal
                color: root.secondaryColor
                elide: Text.ElideRight
                maximumLineCount: 1
                wrapMode: Text.NoWrap
            }
        }

        MouseArea {
            id: mouse
            objectName: "activeWindowMouseArea"
            anchors.fill: parent
            hoverEnabled: true
            activeFocusOnTab: root.hasActiveWindow
            cursorShape: Qt.PointingHandCursor
            onClicked: root.activateRequested()
            Keys.onSpacePressed: root.activateRequested()
            Keys.onReturnPressed: root.activateRequested()
            Keys.onEnterPressed: root.activateRequested()
            Accessible.role: Accessible.Button
            Accessible.name: root.accessibleText
            Accessible.description: root.isMinimized
                ? i18nc("@info", "Minimized window; activate current window")
                : i18nc("@info", "Activate current window")
            Accessible.onPressAction: root.activateRequested()
        }
    }
}
