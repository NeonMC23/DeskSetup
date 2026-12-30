// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager
import "../../../../topbar" as TopBarShared

PlasmoidItem {
    id: root

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.constraintHints: Plasmoid.CanFillArea

    readonly property int maxWindowWidth: {
        var value = Number(Plasmoid.configuration.maxWidth);
        return Number.isFinite(value) ? Math.max(120, Math.min(480, Math.round(value))) : 480;
    }

    Layout.fillHeight: true
    Layout.minimumWidth: activeWindowModel.hasActiveWindow ? indicator.minimumWidth : 0
    Layout.preferredWidth: activeWindowModel.hasActiveWindow ? indicator.animatedPreferredWidth : 0
    Layout.maximumWidth: activeWindowModel.hasActiveWindow ? indicator.maximumWidth : 0
    Layout.preferredHeight: tokens.barHeight
    Layout.alignment: Qt.AlignVCenter

    TopBarShared.TopBarStyle {
        id: tokens
        surfaceFactor: Math.max(0, Math.min(150, Plasmoid.configuration.surfaceIntensity)) / 100
    }

    TaskManager.TasksModel {
        id: activeWindowTasks
        filterByCurrentVirtualDesktop: false
        filterByVirtualDesktop: false
        filterByScreen: false
        filterByActivity: false
        filterHidden: false
        filterNotMinimized: false
        groupMode: TaskManager.TasksModel.GroupDisabled
        separateLaunchers: false
        hideActivatedLaunchers: true
        sortMode: TaskManager.TasksModel.SortDisabled
    }

    ActiveWindowModel {
        id: activeWindowModel
        tasksModel: activeWindowTasks
    }

    ActiveWindowIndicator {
        id: indicator
        anchors.fill: parent
        style: tokens
        hasActiveWindow: activeWindowModel.hasActiveWindow
        appName: activeWindowModel.appName
        genericName: activeWindowModel.genericName
        appId: activeWindowModel.appId
        windowTitle: activeWindowModel.windowTitle
        decoration: activeWindowModel.decoration
        isMinimized: activeWindowModel.isMinimized
        maxWidth: root.maxWindowWidth
        onActivateRequested: {
            if (activeWindowModel.activeIndex
                    && activeWindowModel.activeIndex.valid !== false) {
                activeWindowTasks.requestActivate(activeWindowModel.activeIndex);
            }
        }
    }
}
