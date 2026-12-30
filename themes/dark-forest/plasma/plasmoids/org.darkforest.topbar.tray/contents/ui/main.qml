// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.kitemmodels as KItemModels
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

import "../../../../topbar" as TopBarShared

ContainmentItem {
    id: trayApplet

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.constraintHints: Plasmoid.CanFillArea

    property bool overflowOpen: false
    property real overflowReveal: 1
    // Shell CompactApplet sets RequiresAttentionStatus on an applet while its
    // popup is open and restores the previous value on close. Remember the
    // stable status so a passive overflow icon does not jump into the main
    // rail (or an active icon into overflow) just because its popup opened.
    property var stableAppletStatuses: ({})

    readonly property var backendTray: {
        const apps = Plasmoid.applets ?? [];
        for (let i = 0; i < apps.length; ++i) {
            const applet = apps[i];
            if (applet && applet !== trayApplet && String(applet.pluginName ?? "") === "org.kde.plasma.systemtray") {
                return applet;
            }
        }
        return null;
    }
    readonly property var systemApplets: {
        const apps = Plasmoid.applets ?? [];
        const result = [];
        for (let i = 0; i < apps.length; ++i) {
            const applet = apps[i];
            if (!applet) {
                continue;
            }
            if (String(applet.pluginName ?? "") === "org.kde.plasma.systemtray") {
                continue;
            }
            result.push(applet);
        }
        return result;
    }
    readonly property var backendModel: backendTray ? backendTray.systemTrayModel : null
    readonly property int systemActiveCount: {
        let count = 0;
        const apps = systemApplets;
        for (let i = 0; i < apps.length; ++i) {
            if (effectiveStatus(apps[i]) === PlasmaCore.Types.ActiveStatus) {
                ++count;
            }
        }
        return count;
    }
    readonly property int systemPassiveCount: {
        let count = 0;
        const apps = systemApplets;
        for (let i = 0; i < apps.length; ++i) {
            if (effectiveStatus(apps[i]) === PlasmaCore.Types.PassiveStatus) {
                ++count;
            }
        }
        return count;
    }
    readonly property int backendActiveCount: activeProxy.count
    readonly property int backendPassiveCount: passiveProxy.count
    readonly property bool hasInlineSystemControls: systemActiveCount > 0
    readonly property bool hasMonitor: true
    readonly property bool hasInlineSystem: hasInlineSystemControls || hasMonitor
    readonly property bool hasInlineApps: backendActiveCount > 0
    readonly property bool hasOverflow: (systemPassiveCount + backendPassiveCount) > 0
    readonly property bool hasExpandedOverflowApplet: {
        if (!overflowOpen) {
            return false;
        }
        const apps = systemApplets;
        for (let i = 0; i < apps.length; ++i) {
            const applet = apps[i];
            if (!applet || effectiveStatus(applet) !== PlasmaCore.Types.PassiveStatus) {
                continue;
            }
            const item = trayApplet.itemFor(applet);
            if (item && item.expanded) {
                return true;
            }
        }
        return false;
    }

    Layout.fillHeight: true
    Layout.preferredHeight: tokens.barHeight
    Layout.minimumHeight: 0
    Layout.minimumWidth: trayRow.implicitWidth + 8
    Layout.preferredWidth: trayRow.implicitWidth + 8
    Layout.maximumWidth: Layout.preferredWidth
    Layout.alignment: Qt.AlignVCenter

    TopBarShared.TrayStyle {
        id: tokens
        surfaceFactor: Math.max(0, Math.min(150, Plasmoid.configuration.surfaceIntensity)) / 100
    }

    MonitorSource {
        id: systemMonitorSource
    }

    KItemModels.KSortFilterProxyModel {
        id: activeProxy
        filterRoleName: "effectiveStatus"
        dynamicSortFilter: true
        filterRowCallback: (sourceRow, sourceParent) => {
            const value = sourceModel.data(sourceModel.index(sourceRow, 0, sourceParent), filterRole);
            return value === PlasmaCore.Types.ActiveStatus;
        }
        Component.onCompleted: sourceModel = trayApplet.backendModel
    }

    KItemModels.KSortFilterProxyModel {
        id: passiveProxy
        filterRoleName: "effectiveStatus"
        dynamicSortFilter: true
        filterRowCallback: (sourceRow, sourceParent) => {
            const value = sourceModel.data(sourceModel.index(sourceRow, 0, sourceParent), filterRole);
            return value === PlasmaCore.Types.PassiveStatus;
        }
        Component.onCompleted: sourceModel = trayApplet.backendModel
    }

    NumberAnimation {
        id: overflowRevealAnimation
        target: trayApplet
        property: "overflowReveal"
        to: 1
        duration: tokens.motionContent
        easing.type: tokens.motionEaseOut
    }

    Connections {
        target: trayApplet
        function onBackendModelChanged(): void {
            activeProxy.sourceModel = trayApplet.backendModel;
            passiveProxy.sourceModel = trayApplet.backendModel;
        }
        function onHasOverflowChanged(): void {
            if (!trayApplet.hasOverflow) {
                trayApplet.overflowOpen = false;
            }
        }
    }

    function listContains(list, id) {
        return list !== undefined && list !== null && list.indexOf(id) !== -1;
    }

    function effectiveStatus(applet) {
        if (!applet) {
            return PlasmaCore.Types.HiddenStatus;
        }
        const id = String(applet.pluginName ?? "");
        let status = applet.status;
        const cache = trayApplet.stableAppletStatuses;
        if (status === PlasmaCore.Types.RequiresAttentionStatus) {
            const previous = cache[id];
            status = previous === undefined ? PlasmaCore.Types.UnknownStatus : previous;
        } else if (status !== PlasmaCore.Types.UnknownStatus) {
            cache[id] = status;
        }
        const showAll = Boolean(Plasmoid.configuration.showAllItems);
        const forcedShown = showAll || listContains(Plasmoid.configuration.shownItems, id);
        const forcedHidden = listContains(Plasmoid.configuration.hiddenItems, id);
        if (!forcedShown && status === PlasmaCore.Types.HiddenStatus) {
            return PlasmaCore.Types.HiddenStatus;
        }
        if (forcedShown || (!forcedHidden && status !== PlasmaCore.Types.PassiveStatus && status !== PlasmaCore.Types.HiddenStatus)) {
            return PlasmaCore.Types.ActiveStatus;
        }
        return PlasmaCore.Types.PassiveStatus;
    }

    function trayPosition(item, x, y) {
        if (!item) {
            return Qt.point(0, 0);
        }
        if (trayApplet.backendTray) {
            const pos = trayApplet.backendTray.popupPosition(item, x, y);
            if (pos) {
                return pos;
            }
        }
        return item.mapToGlobal(x, y);
    }

    function activateSni(service, pos, item) {
        if (trayApplet.backendTray) {
            trayApplet.backendTray.activate(service, pos, item);
        }
    }

    function secondaryActivateSni(service, pos) {
        if (trayApplet.backendTray) {
            trayApplet.backendTray.secondaryActivate(service, pos);
        }
    }

    function openSniMenu(service, pos, item) {
        if (trayApplet.backendTray) {
            trayApplet.backendTray.openContextMenu(service, pos, item);
        }
    }

    function scrollSni(service, delta, direction) {
        if (trayApplet.backendTray) {
            trayApplet.backendTray.scroll(service, delta, direction);
        }
    }

    function showAppletMenu(item) {
        if (trayApplet.backendTray && item) {
            trayApplet.backendTray.showPlasmoidMenu(item, 0, 0);
        }
    }

    function toggleOverflow() {
        if (!trayApplet.hasOverflow) {
            trayApplet.overflowOpen = false;
            return;
        }
        trayApplet.overflowOpen = !trayApplet.overflowOpen;
    }

    function closeOverflow() {
        trayApplet.overflowOpen = false;
    }

    Item {
        anchors.fill: parent

        Row {
            id: trayRow
            anchors.centerIn: parent
            spacing: tokens.groupGap

            // System controls and live monitor: one cohesive rounded module rail.
            Rectangle {
                id: systemGroup
                visible: trayApplet.hasInlineSystem
                implicitWidth: systemRow.implicitWidth + tokens.groupPadding * 2
                implicitHeight: tokens.trayHeight
                width: implicitWidth
                height: tokens.trayHeight
                radius: tokens.moduleRadius
                color: systemHover.hovered ? tokens.groupHoverColor : tokens.groupColor
                border.width: 1
                border.color: tokens.groupBorderColor

                HoverHandler { id: systemHover }

                Behavior on color {
                    ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                }

                Row {
                    id: systemRow
                    anchors.centerIn: parent
                    spacing: tokens.tileGap

                    MonitorModule {
                        id: systemMonitor
                        style: tokens
                        source: systemMonitorSource
                    }

                    Rectangle {
                        visible: trayApplet.hasInlineSystemControls
                        width: tokens.dividerWidth
                        height: tokens.dividerHeight
                        anchors.verticalCenter: parent.verticalCenter
                        color: tokens.dividerColor
                    }

                    Repeater {
                        model: trayApplet.systemApplets
                        delegate: SystemAppletTile {
                            required property var modelData
                            style: tokens
                            trayRoot: trayApplet
                            applet: modelData
                            visible: trayApplet.effectiveStatus(modelData) === PlasmaCore.Types.ActiveStatus
                        }
                    }
                }
            }

            Rectangle {
                visible: trayApplet.hasInlineSystem && trayApplet.hasInlineApps
                width: tokens.dividerWidth
                height: tokens.dividerHeight
                anchors.verticalCenter: parent.verticalCenter
                color: tokens.dividerColor
            }

            // Background applications: separate individual rounded app chips.
            Row {
                id: appsGroup
                visible: trayApplet.hasInlineApps
                anchors.verticalCenter: parent.verticalCenter
                spacing: tokens.tileGap
                Repeater {
                    model: activeProxy
                    delegate: SniTile {
                        style: tokens
                        trayRoot: trayApplet
                        proxyModel: activeProxy
                    }
                }
            }

            Rectangle {
                visible: trayApplet.hasOverflow && (trayApplet.hasInlineSystem || trayApplet.hasInlineApps)
                width: tokens.dividerWidth
                height: tokens.dividerHeight
                anchors.verticalCenter: parent.verticalCenter
                color: tokens.dividerColor
            }

            PlasmaCore.ToolTipArea {
                id: overflowButton
                visible: trayApplet.hasOverflow
                width: tokens.overflowButtonWidth
                height: tokens.trayHeight
                mainText: i18nc("@action", "Hidden tray items")
                subText: i18nc("@info", "%1 items", trayApplet.systemPassiveCount + trayApplet.backendPassiveCount)
                textFormat: Text.PlainText

                Rectangle {
                    anchors.fill: parent
                    radius: tokens.tileRadius
                    color: trayApplet.overflowOpen
                        ? tokens.tileActiveColor
                        : (overflowMouse.containsMouse ? tokens.overflowTileHoverColor : tokens.overflowTileColor)
                    border.width: 1
                    border.color: trayApplet.overflowOpen ? tokens.tileActiveBorderColor : tokens.overflowTileBorderColor

                    Behavior on color {
                        ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                    }
                    Behavior on border.color {
                        ColorAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                    }
                }

                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: tokens.iconSize - 2
                    height: width
                    source: "arrow-down-symbolic"
                    active: overflowMouse.containsMouse || trayApplet.overflowOpen
                    opacity: trayApplet.overflowOpen ? 1.0 : 0.88
                    rotation: trayApplet.overflowOpen ? 180 : 0
                    Behavior on rotation {
                        enabled: !tokens.reduceMotion
                        RotationAnimation { duration: tokens.motionSpatial; easing.type: tokens.motionEaseOut }
                    }
                    Behavior on opacity {
                        NumberAnimation { duration: tokens.duration; easing.type: tokens.motionEaseOut }
                    }
                }

                MouseArea {
                    id: overflowMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    activeFocusOnTab: true
                    onClicked: trayApplet.toggleOverflow()
                    Keys.onSpacePressed: trayApplet.toggleOverflow()
                    Keys.onReturnPressed: trayApplet.toggleOverflow()
                    Keys.onEnterPressed: trayApplet.toggleOverflow()
                    Accessible.role: Accessible.Button
                    Accessible.name: i18nc("@action", "Show hidden tray items")
                    Accessible.description: i18nc("@info", "%1 hidden items", trayApplet.systemPassiveCount + trayApplet.backendPassiveCount)
                    Accessible.onPressAction: trayApplet.toggleOverflow()
                }
            }
        }
    }

    PlasmaCore.AppletPopup {
        id: overflowPopup
        objectName: "darkForestTopBarTrayOverflow"
        visualParent: trayApplet
        appletInterface: trayApplet
        visible: trayApplet.overflowOpen
        popupDirection: Qt.BottomEdge
        animated: tokens.reduceMotion !== true
        hideOnWindowDeactivate: !trayApplet.hasExpandedOverflowApplet
        backgroundHints: (Plasmoid.containmentDisplayHints & PlasmaCore.Types.ContainmentPrefersOpaqueBackground)
            ? PlasmaCore.AppletPopup.SolidBackground
            : PlasmaCore.AppletPopup.StandardBackground
        onVisibleChanged: {
            if (visible) {
                if (tokens.reduceMotion === true) {
                    trayApplet.overflowReveal = 1;
                } else {
                    trayApplet.overflowReveal = 0.65;
                    overflowRevealAnimation.restart();
                }
                overflowPopup.requestActivate();
            } else {
                overflowRevealAnimation.stop();
                trayApplet.overflowReveal = 1;
                trayApplet.overflowOpen = false;
            }
        }

        mainItem: Item {
            id: popupRoot
            Layout.minimumWidth: tokens.overflowPopupWidth
            Layout.preferredWidth: tokens.overflowPopupWidth
            Layout.minimumHeight: Math.max(64, popupColumn.implicitHeight + tokens.overflowPadding * 2)
            Layout.preferredHeight: Layout.minimumHeight

            // Native PlasmaCore.AppletPopup background/adaptive behavior is
            // intentionally left untouched for this system popup.

            Keys.onEscapePressed: trayApplet.closeOverflow()

            ColumnLayout {
                id: popupColumn
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: tokens.overflowPadding
                spacing: 8
                opacity: trayApplet.overflowReveal

                Flow {
                    id: systemOverflowFlow
                    Layout.fillWidth: true
                    visible: trayApplet.systemPassiveCount > 0
                    spacing: tokens.overflowSpacing
                    Repeater {
                        model: trayApplet.systemApplets
                        delegate: SystemAppletTile {
                            required property var modelData
                            style: tokens
                            trayRoot: trayApplet
                            applet: modelData
                            overflowStyle: true
                            visible: trayApplet.effectiveStatus(modelData) === PlasmaCore.Types.PassiveStatus
                        }
                    }
                }

                Rectangle {
                    visible: trayApplet.systemPassiveCount > 0 && trayApplet.backendPassiveCount > 0
                    Layout.fillWidth: true
                    Layout.preferredHeight: 1
                    color: tokens.dividerColor
                }

                Flow {
                    id: appsOverflowFlow
                    Layout.fillWidth: true
                    visible: trayApplet.backendPassiveCount > 0
                    spacing: tokens.overflowSpacing
                    Repeater {
                        model: passiveProxy
                        delegate: SniTile {
                            style: tokens
                            trayRoot: trayApplet
                            proxyModel: passiveProxy
                            overflowStyle: true
                        }
                    }
                }
            }
        }
    }

}
