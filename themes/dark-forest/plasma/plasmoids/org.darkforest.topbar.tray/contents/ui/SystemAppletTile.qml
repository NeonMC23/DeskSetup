// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

pragma ComponentBehavior: Bound

import QtQuick
import org.kde.plasma.core as PlasmaCore

Item {
    id: tile

    required property QtObject style
    required property var trayRoot
    required property var applet
    property bool overflowStyle: false

    readonly property var appletItem: (trayRoot && applet) ? trayRoot.itemFor(applet) : null
    readonly property bool expanded: appletItem ? Boolean(appletItem.expanded) : false
    readonly property bool attention: applet && (applet.status === PlasmaCore.Types.NeedsAttentionStatus
        || applet.status === PlasmaCore.Types.RequiresAttentionStatus)
    readonly property string title: {
        if (!applet) {
            return "";
        }
        if (appletItem && (appletItem.toolTipMainText ?? "").length > 0) {
            return appletItem.toolTipMainText;
        }
        return applet.title ?? "";
    }
    readonly property string subtitle: appletItem ? (appletItem.toolTipSubText ?? "") : ""

    implicitWidth: overflowStyle ? style.overflowTileWidth : style.tileSize
    implicitHeight: overflowStyle ? style.overflowTileHeight : style.tileSize
    width: implicitWidth
    height: implicitHeight

    HoverHandler {
        id: hover
    }

    Rectangle {
        id: surface
        objectName: "darkForestSystemAppletSurface"
        anchors.fill: parent
        radius: tile.style.tileRadius
        color: {
            if (tile.overflowStyle) {
                return (mouse.containsPress ? tile.style.tilePressedColor
                    : (hover.hovered || mouse.containsMouse ? tile.style.tileHoverColor : tile.style.overflowTileColor));
            }
            if (tile.expanded) {
                return tile.style.tileActiveColor;
            }
            if (mouse.containsPress) {
                return tile.style.tilePressedColor;
            }
            if (hover.hovered || mouse.containsMouse) {
                return tile.style.tileHoverColor;
            }
            return "transparent";
        }
        border.width: (tile.expanded || tile.attention) ? 1 : 0
        border.color: tile.attention ? tile.style.attentionColor
            : (tile.expanded ? tile.style.tileActiveBorderColor : tile.style.overflowTileBorderColor)

        Behavior on color {
            ColorAnimation { duration: tile.style.duration; easing.type: tile.style.motionEaseOut !== undefined ? tile.style.motionEaseOut : Easing.OutCubic }
        }
        Behavior on border.color {
            ColorAnimation { duration: tile.style.duration; easing.type: tile.style.motionEaseOut !== undefined ? tile.style.motionEaseOut : Easing.OutCubic }
        }
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.AllButtons
        propagateComposedEvents: true
        onClicked: mouse => {
            if (!tile.applet) {
                return;
            }
            if (mouse.button === Qt.RightButton) {
                tile.openContextMenu();
                return;
            }
            if (mouse.button !== Qt.LeftButton) {
                return;
            }
            const item = tile.appletItem;
            const rep = item ? (item.compactRepresentationItem ?? item.fullRepresentationItem) : null;
            const inner = tile.findMouseArea(rep);
            if (inner) {
                inner.clicked(mouse);
            } else {
                tile.applet.activated();
            }
        }
        onPressAndHold: mouse => {
            if (mouse.button === Qt.LeftButton) {
                tile.openContextMenu();
            }
        }
        onWheel: wheel => {
            const item = tile.appletItem;
            const rep = item ? (item.compactRepresentationItem ?? item.fullRepresentationItem) : null;
            const inner = tile.findMouseArea(rep);
            if (inner) {
                inner.wheel(wheel);
            }
        }
    }

    Item {
        id: iconHost
        objectName: "darkForestSystemAppletIconHost"
        anchors.horizontalCenter: parent.horizontalCenter
        y: tile.overflowStyle ? 7 : Math.round((tile.height - width) / 2)
        width: tile.overflowStyle ? tile.style.overflowIconHost : tile.style.iconHostSize
        height: width
        // Hosted native applets can render a wider compact representation in
        // this fixed icon cell (notably Media Controller's player-row label at
        // zero width). Keep every hosted child inside the tile's own bounds.
        clip: true
    }

    Text {
        visible: tile.overflowStyle
        anchors.top: iconHost.bottom
        anchors.topMargin: 3
        anchors.left: parent.left
        anchors.leftMargin: 4
        anchors.right: parent.right
        anchors.rightMargin: 4
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignTop
        font.family: tile.style.fontFamily
        font.pixelSize: tile.style.smallPixelSize
        font.weight: Font.Medium
        color: tile.attention ? tile.style.accent : tile.style.labelColor
        text: tile.title
        textFormat: Text.PlainText
        elide: Text.ElideRight
        maximumLineCount: 1
        wrapMode: Text.NoWrap
    }

    Rectangle {
        visible: opacity > 0.001
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 2
        width: 4
        height: 4
        radius: 2
        color: tile.style.attentionColor
        opacity: tile.attention ? 1 : 0
        Behavior on opacity {
            NumberAnimation {
                duration: tile.style.motionFast !== undefined ? tile.style.motionFast : 110
                easing.type: tile.style.motionEaseOut !== undefined ? tile.style.motionEaseOut : Easing.OutCubic
            }
        }
    }

    function openContextMenu() {
        if (tile.trayRoot && tile.appletItem) {
            tile.trayRoot.showAppletMenu(tile.appletItem);
        }
    }

    function isSuitableMouseArea(child) {
        if (!child || !child.parent) {
            return false;
        }
        const item = child.parent;
        return child instanceof MouseArea
            && child.enabled
            && (child.anchors.fill === item
                || (child.x === 0 && child.y === 0 && child.width === item.width && child.height === item.height));
    }

    function findMouseArea(item) {
        if (!item) {
            return null;
        }
        if (item instanceof MouseArea) {
            return item;
        }
        return item.children.find(child => tile.isSuitableMouseArea(child)) ?? null;
    }

    function syncHosting() {
        const item = appletItem;
        if (!item) {
            return;
        }
        if (!tile.visible) {
            releaseHosting();
            return;
        }
        if (item.parent !== iconHost) {
            item.anchors.fill = null;
            item.parent = iconHost;
            item.anchors.fill = iconHost;
        }
        item.visible = true;
    }

    function releaseHosting() {
        const item = appletItem;
        if (item && item.parent === iconHost) {
            item.anchors.fill = null;
            item.parent = null;
            item.visible = true;
        }
    }

    // Reparenting/applet status updates can briefly re-evaluate the parent's
    // visible binding while a popup opens; defer hosting changes so the
    // delegate's visible binding does not become re-entrant.
    onVisibleChanged: Qt.callLater(syncHosting)
    onAppletChanged: Qt.callLater(syncHosting)
    Component.onCompleted: Qt.callLater(syncHosting)
    Component.onDestruction: releaseHosting()
}
