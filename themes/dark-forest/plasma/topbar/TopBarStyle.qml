// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

/*
 * Dark Forest top bar — shared theme-aware style tokens.
 * No palette colors are hardcoded: all colors derive from Kirigami.Theme at runtime.
 */
import QtQuick
import org.kde.kirigami as Kirigami

QtObject {
    id: style

    // 0 disables translucent module surfaces/lighting; 1 = default; >1 intensifies.
    property real surfaceFactor: 1.0

    readonly property real barHeight: 32
    readonly property real moduleHeight: 24
    readonly property real buttonSize: 24
    readonly property real moduleRadius: 8
    readonly property real buttonRadius: 6
    readonly property int iconSize: 15
    readonly property int smallIconSize: 12
    readonly property int controlSize: 20
    readonly property int spacing: 6
    readonly property int innerSpacing: 4

    // Shared motion language. System/accessibility reduced-motion preference
    // collapses every token to zero so updates stay functional and immediate.
    property bool reduceMotion: Qt.styleHints && Qt.styleHints.accessibility
        ? Qt.styleHints.accessibility.motionPreference === Qt.ReducedMotion
        : false
    readonly property int duration: reduceMotion ? 0 : 150          // hover/press/focus
    readonly property int motionFast: reduceMotion ? 0 : 110        // micro state/icon changes
    readonly property int motionContent: reduceMotion ? 0 : 190     // text/content replacement
    readonly property int motionSpatial: reduceMotion ? 0 : 220     // width/spatial changes
    readonly property int motionProgress: reduceMotion ? 0 : 240    // media progress catch-up
    readonly property int motionWaveHeight: reduceMotion ? 0 : 70   // live waveform height
    readonly property int motionWaveOpacity: reduceMotion ? 0 : 120 // live waveform opacity
    readonly property int motionEaseOut: Easing.OutCubic
    readonly property int motionEaseInOut: Easing.InOutCubic
    readonly property int popupStateDuration: reduceMotion ? 0 : 180

    readonly property color textPrimary: Kirigami.Theme.textColor
    readonly property color textSecondary: withAlpha(Kirigami.Theme.textColor, 0.64)
    readonly property color textMuted: withAlpha(Kirigami.Theme.textColor, 0.40)
    readonly property color accent: Kirigami.Theme.highlightColor
    readonly property color accentSoft: withAlpha(Kirigami.Theme.highlightColor, 0.16 * surfaceFactor)
    readonly property color moduleColor: withAlpha(Kirigami.Theme.backgroundColor, 0.05 * surfaceFactor)
    readonly property color moduleHoverColor: blended(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.10, 0.14 * surfaceFactor)
    readonly property color moduleBorderColor: withAlpha(Kirigami.Theme.textColor, 0.08 * surfaceFactor)
    readonly property color hoverColor: withAlpha(Kirigami.Theme.textColor, 0.10 * surfaceFactor)
    readonly property color pressedColor: withAlpha(Kirigami.Theme.textColor, 0.16 * surfaceFactor)
    readonly property color trackColor: withAlpha(Kirigami.Theme.textColor, 0.16 * surfaceFactor)
    readonly property color fillColor: withAlpha(Kirigami.Theme.textColor, 0.82)
    readonly property color progressColor: withAlpha(Kirigami.Theme.highlightColor, 0.86)
    readonly property string fontFamily: Kirigami.Theme.defaultFont.family
    readonly property int bodyPixelSize: 12
    readonly property int smallPixelSize: 10
    readonly property int clockPixelSize: 13
    readonly property color shadowColor: Qt.rgba(0, 0, 0, 0.28)

    // Shared popup/content metrics and accent tokens. Popup backgrounds and
    // blur are owned by native PlasmaCore.AppletPopup DialogBackground/theme
    // rendering; no custom stacked popup surface is painted here.
    readonly property real popupPadding: 14
    readonly property real popupRadius: 12
    readonly property color popupInnerBorderColor: withAlpha(Kirigami.Theme.highlightColor, 0.20)

    function withAlpha(c, a) {
        return Qt.rgba(c.r, c.g, c.b, Math.max(0, Math.min(1, a)));
    }

    function blended(a, b, t, alpha) {
        return Qt.rgba(
            a.r + (b.r - a.r) * t,
            a.g + (b.g - a.g) * t,
            a.b + (b.b - a.b) * t,
            Math.max(0, Math.min(1, alpha))
        );
    }
}
