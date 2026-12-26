// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import org.kde.ksysguard.sensors as Sensors

QtObject {
    id: root

    // Native KSysGuard sensors update at 500 ms by default; cap QML delivery
    // at 2 s while keeping the existing DBus-activated KDE stats service.
    readonly property int refreshIntervalMs: 2000
    readonly property int staleAfterMs: 12000

    property double nowMs: Date.now()
    property double cpuUpdatedAt: 0
    property double memoryUpdatedAt: 0
    property double gpuUpdatedAt: 0

    readonly property bool cpuFresh: cpuUpdatedAt > 0 && (nowMs - cpuUpdatedAt) <= staleAfterMs
    readonly property bool memoryFresh: memoryUpdatedAt > 0 && (nowMs - memoryUpdatedAt) <= staleAfterMs
    readonly property bool gpuFresh: gpuUpdatedAt > 0 && (nowMs - gpuUpdatedAt) <= staleAfterMs

    readonly property bool cpuAvailable: cpuFresh
        && cpuSensor.status === Sensors.Sensor.Ready
        && Number.isFinite(Number(cpuSensor.value))
    readonly property real cpuPercent: cpuAvailable
        ? Math.max(0, Math.min(100, Number(cpuSensor.value)))
        : 0

    readonly property bool memoryAvailable: memoryFresh
        && memoryUsedSensor.status === Sensors.Sensor.Ready
        && memoryTotalSensor.status === Sensors.Sensor.Ready
        && Number.isFinite(Number(memoryUsedSensor.value))
        && Number.isFinite(Number(memoryTotalSensor.value))
        && Number(memoryTotalSensor.value) > 0
    readonly property real memoryUsedBytes: memoryAvailable
        ? Math.max(0, Math.min(Number(memoryUsedSensor.value), Number(memoryTotalSensor.value)))
        : 0
    readonly property real memoryTotalBytes: memoryAvailable
        ? Number(memoryTotalSensor.value)
        : 0
    readonly property real memoryPercent: memoryAvailable && memoryTotalBytes > 0
        ? Math.max(0, Math.min(100, 100 * memoryUsedBytes / memoryTotalBytes))
        : 0

    readonly property bool gpuIdentityValid: {
        if (gpuNameSensor.status !== Sensors.Sensor.Ready) {
            return false;
        }
        const name = String(gpuNameSensor.value ?? "").toLowerCase();
        return name.indexOf("nvidia") !== -1 || name.indexOf("geforce") !== -1;
    }
    readonly property bool gpuAvailable: gpuFresh
        && gpuIdentityValid
        && gpuUsageSensor.status === Sensors.Sensor.Ready
        && gpuUsedSensor.status === Sensors.Sensor.Ready
        && gpuTotalSensor.status === Sensors.Sensor.Ready
        && Number.isFinite(Number(gpuUsageSensor.value))
        && Number.isFinite(Number(gpuUsedSensor.value))
        && Number.isFinite(Number(gpuTotalSensor.value))
        && Number(gpuTotalSensor.value) > 0
    readonly property real gpuUsagePercent: gpuAvailable
        ? Math.max(0, Math.min(100, Number(gpuUsageSensor.value)))
        : 0
    readonly property real gpuMemoryTotalBytes: gpuAvailable
        ? Number(gpuTotalSensor.value)
        : 0
    readonly property real gpuMemoryUsedBytes: gpuAvailable
        ? Math.max(0, Math.min(Number(gpuUsedSensor.value), Number(gpuTotalSensor.value)))
        : 0
    readonly property real gpuMemoryPercent: gpuAvailable && gpuMemoryTotalBytes > 0
        ? Math.max(0, Math.min(100, 100 * gpuMemoryUsedBytes / gpuMemoryTotalBytes))
        : 0

    property Timer freshnessTimer: Timer {
        interval: root.refreshIntervalMs
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: root.nowMs = Date.now()
    }

    property Sensors.Sensor cpuSensor: Sensors.Sensor {
        sensorId: "cpu/all/usage"
        updateRateLimit: root.refreshIntervalMs
        onValueChanged: root.cpuUpdatedAt = Date.now()
    }

    property Sensors.Sensor memoryUsedSensor: Sensors.Sensor {
        sensorId: "memory/physical/used"
        updateRateLimit: root.refreshIntervalMs
        onValueChanged: root.memoryUpdatedAt = Date.now()
    }

    property Sensors.Sensor memoryTotalSensor: Sensors.Sensor {
        sensorId: "memory/physical/total"
        updateRateLimit: root.refreshIntervalMs
        onValueChanged: root.memoryUpdatedAt = Date.now()
    }

    property Sensors.Sensor gpuUsageSensor: Sensors.Sensor {
        sensorId: "gpu/gpu0/usage"
        updateRateLimit: root.refreshIntervalMs
        onValueChanged: root.gpuUpdatedAt = Date.now()
    }

    property Sensors.Sensor gpuUsedSensor: Sensors.Sensor {
        sensorId: "gpu/gpu0/usedVram"
        updateRateLimit: root.refreshIntervalMs
        onValueChanged: root.gpuUpdatedAt = Date.now()
    }

    property Sensors.Sensor gpuTotalSensor: Sensors.Sensor {
        sensorId: "gpu/gpu0/totalVram"
        updateRateLimit: root.refreshIntervalMs
        onValueChanged: root.gpuUpdatedAt = Date.now()
    }

    property Sensors.Sensor gpuNameSensor: Sensors.Sensor {
        sensorId: "gpu/gpu0/name"
        updateRateLimit: root.refreshIntervalMs
    }
}
