# Dark Forest Plasma Style

Original Dark Forest Plasma Style for KDE Plasma 6 (`X-Plasma-API` 5.0).
Installed as `plasma/desktoptheme/DarkForest` and selected through
`plasmarc [Theme] name=DarkForest` by the `kde-plasma` domain.

## Visual specification

- **Surfaces**: neutral dark palette-aware fills with 12 px rounded corners
  matching the Dark Forest Top Bar `popupRadius` and Aurorae frame radius, plus
  a thin 1 px `ColorScheme-Text` outline at restrained opacity.
- **Translucency**:
  - native popups/dialogs: 84% fill when KWin blur is active
    (`translucent/` selector), 92% when it is not, 100% for solid requests;
  - panels: 82% fill with blur, 88% without, 100% solid;
  - tooltips: 86% fill with blur, 92% without, 100% solid, using the palette
    Tooltip background role;
  - PlasmaComponents `widgets/background` popups: 86% translucent, 92%
    standard, 100% solid, with 14 px content margins matching Top Bar
    `popupPadding`.
- **Controls**: 6 px rounded buttons, line edits, list/view highlights and
  frames; 2 px accent-active tabs; slim 6 px scrollbars and progress bars;
  radius-3 slider grooves; radius-8 switches. Focus and selection use the
  active palette highlight/focus roles with restrained alpha.
- **Panels**: panel hint margins match Breeze defaults (4 px standard, 8 px
  thick metrics) and the `thick` prefix only supplies metric hints, preserving
  Top Bar/Dock panel thickness and applet margins.
- **Headings**: transparent `widgets/plasmoidheading` frames with a single
  low-opacity separator line, so dialog headers/footers share the surface
  fill instead of stacking a second opaque band.

## Palette awareness

No `colors` file is bundled and no palette RGB values are hardcoded in the
SVG assets. Every SVG declares an empty `current-color-scheme` style element and
uses `ColorScheme-*` classes with `fill="currentColor"`/`stroke="currentColor"`.
KSvg injects the active KDE color scheme (the managed Forest scheme) into the
style element at load time, so components recolor with the active palette.
Only mask geometry uses opaque black, which is required by KSvg's mask region
extraction.

## Native blur and masks

`plasmarc` enables `[BlurBehindEffect] enabled=true` and
`[AdaptiveTransparency] enabled=true`. No fake blur bitmap, contrast tint,
global stylesheet, QSS, compositor hack or third-party styling tool is used.

- `dialogs/background`, `widgets/tooltip`, `widgets/panel-background` and their
  `translucent/`, `solid/` and `opaque/` variants contain black nine-slice
  `mask-topleft/top/topright/left/center/right/bottomleft/bottom/bottomright`
  elements matching the rounded silhouette. PlasmaCore `Dialog`/`AppletPopup`
  and `PanelView` pass that mask to KWin's built-in Blur effect through
  `KWindowEffects::enableBlurBehind`, so Kickoff, system tray, calendar/clock
  popups, notifications/history, widget configuration dialogs, panel and dock
  use real compositor blur when KWin's Blur effect is active.
- KSvg selects the `translucent/` asset family only when Plasma's Wayland
  background-effect capability reports blur; otherwise the base 92%/88%
  assets are used. `solid/` assets are fully opaque for adaptive/opaque panel
  mode and solid popup requests.
- `widgets/background` (PlasmaComponents in-window popups/drawers and widget
  configuration overlays) uses rounded translucent assets without a
  `mask-*` frame: QtQuick Popup windows do not pass a blur region to KWin, so
  no blur is claimed for them. They remain translucent over the desktop and
  rely on the same surface color/outline.
- `widgets/plasmoidheading`, `widgets/button`, `widgets/lineedit`,
  `widgets/viewitem`, `widgets/listitem`, `widgets/scrollbar`,
  `widgets/tabbar`, `widgets/frame`, `widgets/bar_meter_horizontal`,
  `widgets/slider`, `widgets/switch`, `widgets/actionbutton`,
  `widgets/arrows`, `widgets/checkmarks`, `widgets/radiobutton` and
  `widgets/line` are bundled and palette-aware. Tooltip/menu/button `shadow`
  prefixes are intentionally transparent placeholders so QML shadow requests
  do not redraw the surface twice; compositor window shadows remain native.
- Unbundled Plasma Style assets (for example calendar/event glyphs, analog
  clock, pager/task indicators, containment controls, action overlays, media
  delegates, configuration icons and the long-tail icon set) resolve through
  Plasma's native `default` fallback style. Because the Dark Forest style has
  no `colors` file, fallback SVGs also receive the active Forest color scheme
  via KSvg. They are not required for the surfaces above and are documented
  as fallback rather than claimed as Dark Forest-recolored artwork.

## Licensing

Original Dark Forest Plasma Style SVG artwork, metadata, plasmarc and this
document are released under the repository MIT license. The assets are
generated from original geometry and contain no copied Breeze distribution files or
third-party theme files.
