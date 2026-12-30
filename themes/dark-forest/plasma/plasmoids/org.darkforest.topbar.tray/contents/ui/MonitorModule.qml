// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

pragma ComponentBehavior: Bound

import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

import "MonitorFormat.js" as MonitorFormat

Item {
    id: module

    required property QtObject style
    required property QtObject source

    readonly property real metricWidth: 50
    readonly property real metricSpacing: 5
    readonly property real horizontalPadding: 4
    readonly property int transitionDuration: style && style.motionSpatial !== undefined ? style.motionSpatial : 220
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic

    readonly property bool cpuAvailable: source ? Boolean(source.cpuAvailable) : false
    readonly property bool memoryAvailable: source ? Boolean(source.memoryAvailable) : false
    readonly property bool gpuAvailable: source ? Boolean(source.gpuAvailable) : false

    readonly property real cpuPercent: cpuAvailable ? Number(source.cpuPercent) : 0
    readonly property real memoryPercent: memoryAvailable ? Number(source.memoryPercent) : 0
    readonly property real gpuPercent: gpuAvailable ? Number(source.gpuUsagePercent) : 0

    readonly property string cpuText: cpuAvailable ? MonitorFormat.formatPercent(cpuPercent) : "—"
    readonly property string memoryText: memoryAvailable ? MonitorFormat.formatPercent(memoryPercent) : "—"
    readonly property string gpuText: gpuAvailable ? MonitorFormat.formatPercent(gpuPercent) : "—"

    readonly property color cpuBarColor: loadColor(cpuAvailable, cpuPercent)
    readonly property color memoryBarColor: loadColor(memoryAvailable, memoryPercent)
    readonly property color gpuBarColor: loadColor(gpuAvailable, gpuPercent)

    readonly property string cpuTooltipTitle: i18nc("@info:tooltip", "CPU")
    readonly property string cpuTooltipText: cpuAvailable
        ? i18nc("@info:tooltip", "Utilization: %1", cpuText)
        : i18nc("@info:tooltip", "Utilization unavailable")

    readonly property string memoryTooltipTitle: i18nc("@info:tooltip", "Memory")
    readonly property string memoryTooltipText: memoryAvailable
        ? i18nc("@info:tooltip", "Used: %1 / %2 (%3)",
            MonitorFormat.formatBytes(source.memoryUsedBytes),
            MonitorFormat.formatBytes(source.memoryTotalBytes),
            memoryText)
        : i18nc("@info:tooltip", "Memory usage unavailable")

    readonly property string gpuTooltipTitle: i18nc("@info:tooltip", "GPU")
    readonly property string gpuTooltipText: gpuAvailable
        ? i18nc("@info:tooltip", "Usage: %1 · Memory: %2 / %3 (%4)",
            gpuText,
            MonitorFormat.formatBytes(source.gpuMemoryUsedBytes),
            MonitorFormat.formatBytes(source.gpuMemoryTotalBytes),
            MonitorFormat.formatPercent(source.gpuMemoryPercent))
        : i18nc("@info:tooltip", "GPU telemetry unavailable")

    implicitWidth: metricsRow.implicitWidth + horizontalPadding * 2
    implicitHeight: style.moduleHeight

    function loadColor(available, percent) {
        if (!available) {
            return style.textMuted;
        }
        if (percent >= 90) {
            return Kirigami.Theme.negativeTextColor;
        }
        if (percent >= 75) {
            return Kirigami.Theme.neutralTextColor;
        }
        return style.progressColor;
    }

    component MetricCell: Item {
        id: cell

        required property QtObject style
        property string label: ""
        property real targetPercent: 0
        property bool available: true
        property color targetBarColor: style.progressColor
        property int transitionDuration: module.transitionDuration
        property string tooltipTitle: ""
        property string tooltipText: ""

        readonly property real safeTargetPercent: available
            ? (Number.isFinite(Number(targetPercent))
                ? Math.max(0, Math.min(100, Number(targetPercent)))
                : 0)
            : 0

        // Single animated value drives both the displayed number and bar width.
        property real animatedPercent: safeTargetPercent
        property real availabilityWeight: available ? 1 : 0
        property color animatedBarColor: targetBarColor

        Behavior on animatedPercent {
            enabled: cell.transitionDuration > 0
            NumberAnimation {
                duration: cell.transitionDuration
                easing.type: module.motionEaseOut
            }
        }

        Behavior on availabilityWeight {
            enabled: cell.transitionDuration > 0
            NumberAnimation {
                duration: cell.transitionDuration
                easing.type: module.motionEaseOut
            }
        }

        Behavior on animatedBarColor {
            enabled: cell.transitionDuration > 0
            ColorAnimation {
                duration: cell.transitionDuration
                easing.type: module.motionEaseOut
            }
        }

        width: module.metricWidth
        height: style.moduleHeight
        Accessible.role: Accessible.StaticText
        Accessible.name: cell.tooltipTitle + ", " + cell.tooltipText

        Rectangle {
            anchors.fill: parent
            radius: cell.style.buttonRadius
            color: cellTip.containsMouse ? cell.style.hoverColor : "transparent"
            Behavior on color {
                ColorAnimation { duration: cell.style.duration; easing.type: module.motionEaseOut }
            }
        }

        Item {
            x: 2
            y: 3
            width: parent.width - 4
            height: 12

            Text {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                text: cell.label
                textFormat: Text.PlainText
                font.family: cell.style.fontFamily
                font.pixelSize: Math.max(8, cell.style.smallPixelSize - 2)
                font.weight: Font.Medium
                color: cell.style.textMuted
            }

            Text {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                text: MonitorFormat.formatPercent(cell.animatedPercent)
                textFormat: Text.PlainText
                font.family: cell.style.fontFamily
                font.pixelSize: Math.max(9, cell.style.bodyPixelSize - 2)
                font.weight: Font.DemiBold
                color: cell.style.textPrimary
                opacity: cell.availabilityWeight
            }

            Text {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                text: "—"
                textFormat: Text.PlainText
                font.family: cell.style.fontFamily
                font.pixelSize: Math.max(9, cell.style.bodyPixelSize - 2)
                font.weight: Font.DemiBold
                color: cell.style.textMuted
                opacity: 1 - cell.availabilityWeight
            }
        }

        Rectangle {
            x: 2
            y: 18
            width: parent.width - 4
            height: 2
            radius: 1
            color: cell.style.trackColor

            Rectangle {
                width: parent.width * Math.max(0, Math.min(1, cell.animatedPercent / 100))
                height: parent.height
                radius: parent.radius
                color: cell.animatedBarColor
                opacity: 0.45 + 0.55 * cell.availabilityWeight
            }
        }

        PlasmaCore.ToolTipArea {
            id: cellTip
            anchors.fill: parent
            active: true
            interactive: false
            mainText: cell.tooltipTitle
            subText: cell.tooltipText
            textFormat: Text.PlainText
        }
    }

    Row {
        id: metricsRow
        anchors.centerIn: parent
        spacing: module.metricSpacing

        MetricCell {
            objectName: "monitorCpuCell"
            style: module.style
            label: i18nc("@label system monitor", "CPU")
            targetPercent: module.cpuPercent
            available: module.cpuAvailable
            targetBarColor: module.cpuBarColor
            transitionDuration: module.transitionDuration
            tooltipTitle: module.cpuTooltipTitle
            tooltipText: module.cpuTooltipText
        }

        MetricCell {
            objectName: "monitorMemoryCell"
            style: module.style
            label: i18nc("@label system monitor", "RAM")
            targetPercent: module.memoryPercent
            available: module.memoryAvailable
            targetBarColor: module.memoryBarColor
            transitionDuration: module.transitionDuration
            tooltipTitle: module.memoryTooltipTitle
            tooltipText: module.memoryTooltipText
        }

        MetricCell {
            objectName: "monitorGpuCell"
            style: module.style
            label: i18nc("@label system monitor", "GPU")
            targetPercent: module.gpuPercent
            available: module.gpuAvailable
            targetBarColor: module.gpuBarColor
            transitionDuration: module.transitionDuration
            tooltipTitle: module.gpuTooltipTitle
            tooltipText: module.gpuTooltipText
        }
    }
}
