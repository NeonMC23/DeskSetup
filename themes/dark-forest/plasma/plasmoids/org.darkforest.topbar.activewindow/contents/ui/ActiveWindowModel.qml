// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import org.kde.taskmanager as TaskManager

Item {
    id: model

    visible: false
    width: 0
    height: 0

    required property var tasksModel

    property var activeIndex: null
    property bool hasActiveWindow: false
    property string appName: ""
    property string genericName: ""
    property string appId: ""
    property string windowTitle: ""
    property var decoration: null
    property bool isMinimized: false

    function readRole(index, role) {
        if (!model.tasksModel || !index) {
            return undefined;
        }
        try {
            return model.tasksModel.data(index, role);
        } catch (e) {
            return undefined;
        }
    }

    function textRole(index, role) {
        var value = readRole(index, role);
        if (value === null || value === undefined) {
            return "";
        }
        return String(value).replace(/\s+/g, " ").trim();
    }

    function clearWindow() {
        model.activeIndex = null;
        model.hasActiveWindow = false;
        model.appName = "";
        model.genericName = "";
        model.appId = "";
        model.windowTitle = "";
        model.decoration = null;
        model.isMinimized = false;
    }

    function refresh() {
        var index = model.tasksModel ? model.tasksModel.activeTask : null;
        var valid = index !== null && index !== undefined && index.valid !== false;
        if (!valid) {
            model.clearWindow();
            return;
        }
        var isWindow = model.readRole(index, TaskManager.AbstractTasksModel.IsWindow);
        var isLauncher = model.readRole(index, TaskManager.AbstractTasksModel.IsLauncher);
        var isStartup = model.readRole(index, TaskManager.AbstractTasksModel.IsStartup);
        if (isWindow === false || isLauncher === true || isStartup === true) {
            model.clearWindow();
            return;
        }
        var nextAppName = model.textRole(index, TaskManager.AbstractTasksModel.AppName);
        var nextGenericName = model.textRole(index, TaskManager.AbstractTasksModel.GenericName);
        var nextAppId = model.textRole(index, TaskManager.AbstractTasksModel.AppId);
        var nextTitle = model.textRole(index, Qt.DisplayRole);
        var nextDecoration = model.readRole(index, Qt.DecorationRole);
        var nextMinimized = model.readRole(index, TaskManager.AbstractTasksModel.IsMinimized) === true;

        model.activeIndex = index;
        model.hasActiveWindow = true;
        model.appName = nextAppName;
        model.genericName = nextGenericName;
        model.appId = nextAppId;
        model.windowTitle = nextTitle;
        model.decoration = nextDecoration;
        model.isMinimized = nextMinimized;
    }

    onTasksModelChanged: refresh()

    Connections {
        target: model.tasksModel
        function onActiveTaskChanged() { model.refresh(); }
        function onDataChanged() { model.refresh(); }
        function onRowsInserted() { model.refresh(); }
        function onRowsRemoved() { model.refresh(); }
        function onModelReset() { model.refresh(); }
        function onLayoutChanged() { model.refresh(); }
    }

    Component.onCompleted: refresh()
}
