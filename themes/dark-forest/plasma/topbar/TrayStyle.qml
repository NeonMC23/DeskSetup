// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

/*
 * Dark Forest Phase 7.1 — tray presentation tokens.
 * Inherits the accepted top-bar tokens and derives all tray colors from
 * the live Kirigami/Plasma theme; no palette colors are hardcoded.
 */
import QtQuick
import org.kde.kirigami as Kirigami
import "." as TopBarShared

TopBarShared.TopBarStyle {
    id: tray

    readonly property real trayHeight: moduleHeight
    readonly property real tileSize: 24
    readonly property real tileRadius: 7
    readonly property real iconHostSize: 20
    readonly property real groupPadding: 4
    readonly property real tileGap: 2
    readonly property real groupGap: 5
    readonly property real dividerWidth: 1
    readonly property real dividerHeight: 14
    readonly property real overflowButtonWidth: 24
    readonly property real overflowTileWidth: 68
    readonly property real overflowTileHeight: 62
    readonly property real overflowIconHost: 28
    readonly property real overflowPopupWidth: 316
    readonly property real overflowPadding: popupPadding
    readonly property real overflowSpacing: 4

    readonly property color tileHoverColor: withAlpha(Kirigami.Theme.textColor, 0.11 * surfaceFactor)
    readonly property color tilePressedColor: withAlpha(Kirigami.Theme.textColor, 0.18 * surfaceFactor)
    readonly property color tileActiveColor: withAlpha(Kirigami.Theme.highlightColor, 0.16 * surfaceFactor)
    readonly property color tileActiveBorderColor: withAlpha(Kirigami.Theme.highlightColor, 0.52)
    readonly property color appTileColor: withAlpha(Kirigami.Theme.backgroundColor, 0.05 * surfaceFactor)
    readonly property color appTileHoverColor: blended(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.12, 0.14 * surfaceFactor)
    readonly property color appTilePressedColor: blended(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.20, 0.22 * surfaceFactor)
    readonly property color appTileBorderColor: withAlpha(Kirigami.Theme.textColor, 0.07 * surfaceFactor)
    readonly property color groupColor: moduleColor
    readonly property color groupHoverColor: moduleHoverColor
    readonly property color groupBorderColor: moduleBorderColor
    readonly property color dividerColor: withAlpha(Kirigami.Theme.textColor, 0.12 * surfaceFactor)
    readonly property color attentionColor: Kirigami.Theme.highlightColor
    readonly property color overflowTileColor: moduleColor
    readonly property color overflowTileHoverColor: moduleHoverColor
    readonly property color overflowTileBorderColor: moduleBorderColor
    readonly property color labelColor: textSecondary
    readonly property color labelMutedColor: textMuted
}
