// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

pragma ComponentBehavior: Bound

import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras

PlasmaCore.ToolTipArea {
    id: tile

    required property QtObject style
    required property var trayRoot
    required property var proxyModel
    required property var model
    required property int index
    property bool overflowStyle: false

    readonly property bool isBackgroundApp: (model?.itemType ?? "") === "BackgroundApp"
    readonly property string itemName: isBackgroundApp
        ? (model?.name ?? "")
        : (model?.Title || model?.ToolTipTitle || model?.Id || "")
    readonly property string tooltipTitle: isBackgroundApp
        ? (model?.name ?? "")
        : (model?.ToolTipTitle || model?.Title || model?.Id || "")
    readonly property string tooltipSub: isBackgroundApp
        ? (model?.message ?? "")
        : (model?.ToolTipSubTitle ?? "")
    readonly property bool attention: !isBackgroundApp
        && (model?.status === PlasmaCore.Types.NeedsAttentionStatus
            || model?.status === PlasmaCore.Types.RequiresAttentionStatus)
    readonly property var iconSource: {
        if (!model) {
            return "";
        }
        if (isBackgroundApp) {
            return model.icon ?? model.Icon ?? "";
        }
        if (attention) {
            const attentionIcon = model.AttentionIcon || model.AttentionIconName;
            if (attentionIcon) {
                return attentionIcon;
            }
        }
        return model.Icon || model.IconName || "";
    }
    readonly property string stateText: {
        if (!model) {
            return "";
        }
        if (isBackgroundApp) {
            return tooltipSub;
        }
        return model.ToolTipSubTitle ?? tooltipSub;
    }
    readonly property int fastMotionDuration: style && style.motionFast !== undefined ? style.motionFast : 110
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic
    property real iconReveal: 1

    onIconSourceChanged: {
        if (tile.style && tile.style.reduceMotion === true) {
            iconReveal = 1;
            return;
        }
        iconReveal = 0.45;
        iconRevealAnimation.restart();
    }

    NumberAnimation {
        id: iconRevealAnimation
        target: tile
        property: "iconReveal"
        to: 1
        duration: tile.fastMotionDuration
        easing.type: tile.motionEaseOut
    }

    active: tooltipTitle.length > 0 || tooltipSub.length > 0
    mainText: tooltipTitle
    subText: tooltipSub
    textFormat: Text.AutoText
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: tooltipTitle.length > 0 ? tooltipTitle : itemName
    Accessible.description: stateText.length > 0 ? stateText : tooltipSub
    Accessible.onPressAction: tile.activatePrimary()

    Keys.onPressed: event => {
        switch (event.key) {
        case Qt.Key_Space:
        case Qt.Key_Return:
        case Qt.Key_Enter:
        case Qt.Key_Select:
            tile.activatePrimary();
            event.accepted = true;
            break;
        }
    }

    implicitWidth: overflowStyle ? style.overflowTileWidth : style.tileSize
    implicitHeight: overflowStyle ? style.overflowTileHeight : style.tileSize
    width: implicitWidth
    height: implicitHeight

    HoverHandler {
        id: hover
    }

    Rectangle {
        id: surface
        objectName: "darkForestSniTileSurface"
        anchors.fill: parent
        radius: tile.style.tileRadius
        color: {
            if (tile.overflowStyle) {
                if (mouse.containsPress) {
                    return tile.style.appTilePressedColor;
                }
                return (hover.hovered || mouse.containsMouse) ? tile.style.appTileHoverColor : tile.style.appTileColor;
            }
            if (tile.attention) {
                return tile.style.tileActiveColor;
            }
            if (mouse.containsPress) {
                return tile.style.appTilePressedColor;
            }
            if (hover.hovered || mouse.containsMouse) {
                return tile.style.appTileHoverColor;
            }
            return tile.style.appTileColor;
        }
        border.width: 1
        border.color: tile.activeFocus
            ? tile.style.accent
            : (tile.attention ? tile.style.attentionColor : tile.style.appTileBorderColor)

        Behavior on color {
            ColorAnimation { duration: tile.style.duration; easing.type: tile.motionEaseOut }
        }
        Behavior on border.color {
            ColorAnimation { duration: tile.style.duration; easing.type: tile.motionEaseOut }
        }
    }

    Item {
        id: iconHost
        objectName: "darkForestSniIconHost"
        anchors.horizontalCenter: parent.horizontalCenter
        y: tile.overflowStyle ? 8 : Math.round((tile.height - width) / 2)
        width: tile.overflowStyle ? tile.style.overflowIconHost : tile.style.iconHostSize
        height: width

        Kirigami.Icon {
            anchors.fill: parent
            source: tile.iconSource
            active: hover.hovered || tile.attention || tile.activeFocus
            opacity: (tile.attention || tile.activeFocus ? 1.0 : 0.94) * tile.iconReveal
            Behavior on color {
                ColorAnimation { duration: tile.style.duration; easing.type: tile.motionEaseOut }
            }
        }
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
        text: tile.itemName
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
            NumberAnimation { duration: tile.fastMotionDuration; easing.type: tile.motionEaseOut }
        }
    }

    PlasmaExtras.Menu {
        id: backgroundMenu
        visualParent: tile
        placement: PlasmaExtras.Menu.BottomPosedLeftAlignedPopup
        PlasmaExtras.MenuItem {
            text: i18nc("@action:inmenu", "Quit %1", tile.itemName)
            icon: "application-exit"
            onClicked: {
                const index = tile.baseModelIndex();
                if (index && index.valid && index.model) {
                    index.model.stopBackgroundApp(index);
                }
                if (tile.trayRoot) {
                    tile.trayRoot.closeOverflow();
                }
            }
        }
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        onClicked: mouse => {
            const pos = tile.popupPosition(mouse.x, mouse.y);
            if (tile.isBackgroundApp) {
                if (mouse.button === Qt.RightButton) {
                    backgroundMenu.openRelative();
                } else if (mouse.button === Qt.LeftButton) {
                    tile.openBackgroundApp();
                }
                return;
            }
            switch (mouse.button) {
            case Qt.LeftButton:
                tile.activatePrimary(pos);
                break;
            case Qt.RightButton:
                tile.openMenu(pos);
                break;
            case Qt.MiddleButton:
                tile.secondaryActivate(pos);
                break;
            }
        }
        onWheel: wheel => {
            if (tile.isBackgroundApp) {
                return;
            }
            const service = tile.model?.DataEngineSource ?? "";
            if (service.length === 0 || !tile.trayRoot) {
                return;
            }
            if (wheel.angleDelta.y !== 0) {
                tile.trayRoot.scrollSni(service, wheel.angleDelta.y, "vertical");
            }
            if (wheel.angleDelta.x !== 0) {
                tile.trayRoot.scrollSni(service, wheel.angleDelta.x, "horizontal");
            }
            wheel.accepted = true;
        }
    }

    function openBackgroundApp() {
        if (!tile.isBackgroundApp || !tile.trayRoot) {
            return;
        }
        const index = tile.baseModelIndex();
        if (index && index.valid && index.model) {
            index.model.openBackgroundApp(index);
        }
        tile.trayRoot.closeOverflow();
    }

    function activatePrimary(pos) {
        if (!tile.trayRoot) {
            return;
        }
        if (tile.isBackgroundApp) {
            tile.openBackgroundApp();
            return;
        }
        const service = tile.model?.DataEngineSource ?? "";
        if (service.length === 0) {
            return;
        }
        const position = pos ?? tile.popupPosition(tile.width / 2, tile.height / 2);
        if (tile.model?.ItemIsMenu) {
            tile.trayRoot.openSniMenu(service, position, tile);
        } else {
            tile.trayRoot.activateSni(service, position, tile);
            tile.trayRoot.closeOverflow();
        }
    }

    function openMenu(pos) {
        if (!tile.trayRoot) {
            return;
        }
        if (tile.isBackgroundApp) {
            backgroundMenu.openRelative();
            return;
        }
        const service = tile.model?.DataEngineSource ?? "";
        if (service.length === 0) {
            return;
        }
        const position = pos ?? tile.popupPosition(tile.width / 2, tile.height / 2);
        tile.trayRoot.openSniMenu(service, position, tile);
    }

    function secondaryActivate(pos) {
        if (!tile.trayRoot || tile.isBackgroundApp) {
            return;
        }
        const service = tile.model?.DataEngineSource ?? "";
        if (service.length === 0) {
            return;
        }
        const position = pos ?? tile.popupPosition(tile.width / 2, tile.height / 2);
        tile.trayRoot.secondaryActivateSni(service, position);
    }

    function popupPosition(x, y) {
        if (tile.trayRoot) {
            return tile.trayRoot.trayPosition(tile, Math.round(x), Math.round(y));
        }
        return Qt.point(0, 0);
    }

    function baseModelIndex() {
        if (!proxyModel) {
            return null;
        }
        let modelIndex = proxyModel.index(index, 0);
        while (modelIndex && modelIndex.valid && modelIndex.model && typeof modelIndex.model.mapToSource === "function") {
            modelIndex = modelIndex.model.mapToSource(modelIndex);
        }
        return modelIndex;
    }
}
