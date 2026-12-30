# KDE Appearance Domain

Status: **KDE Appearance domain implemented, deployed through the global CLI
and theme manager, and manually visually accepted for prior states.** The
strong Dark Glass transparency introduced on 2026-12-29 was visually approved
by the user on 2026-12-30. A follow-up deployment on 2026-12-30 fixed the
missing functional indicator/control SVGs (`widgets/bar_meter_horizontal.svg`
and `widgets/slider.svg`) without changing the approved opacity tier or Top
Bar tokens (transition `20261230T215150Z-c1a6b08e`). The 2026-12-29 deployment
strengthened the DarkForest Plasma Style to the strong Dark Glass tier and
eliminated the nine-slice seam/grid artifact (transition
`20261229T021742Z-4ab7d8d7`); Top Bar module/tray fill tokens were reduced in
the same transition so modules integrate into the transparent panel. Earlier
2026-12-28 deployments refined the **DarkForest** Aurorae
window decoration (explicit 12 px rounded corners, icon-free hover-only
semantic controls, squared maximized frames, restrained translucent surfaces
and a real KWin blur mask), replaced the previous dark cursor selection with
the bundled **DarkForest-Graphite** Xcursor theme (adapted from
`vinceliuice/Graphite-cursors` under `GPL-3.0-only` for Dark Forest surfaces;
while keeping cursor size at 24 px), activated the targeted **DarkForest-Colloid**
application icon overlay inheriting from the unchanged external
`Colloid-Green-Everforest-Dark` base icon theme, and added the original
**DarkForest Plasma Style** package (`plasma/desktoptheme/DarkForest`, 36
original palette-aware SVG/metadata files with nine-slice `mask-*` regions for
native KWin blur), selected by `kde-plasma` through `plasmarc [Theme]
name=DarkForest`. Manual visual acceptance of the refined window decoration,
the cursor theme, the strong Dark Glass Plasma Style, the Top Bar transparency
integration, and the seam fix remains pending; the 2026-12-30 indicator
restoration is runtime-verified below.

The domain intentionally manages a narrow, reviewed subset of Dark Forest KDE
appearance resources. It does not manage the whole Plasma desktop, panels,
widgets, activities, fonts, wallpaper, or private user configuration.

## DarkForest Plasma Style (2026-12-28)

### Ownership and composition

- Assets are owned by `kde-appearance` under the new owned directory
  `plasma/desktoptheme/DarkForest` (target relative to the user data root,
  default `~/.local/share/plasma/desktoptheme/DarkForest`): 36 regular files,
  all original Dark Forest project assets under repository MIT (no bundled
  Breeze/Ant-Dark/third-party theme files, no `colors` file, no copied live
  config).
- Selection is owned by `kde-plasma`: `plasmarc [Theme] name=DarkForest` is
  the only Plasma Style key; the theme manager applies `kde-appearance` before
  `kde-plasma` in the existing Dark Forest composition (`themes/dark-forest/theme.json`).
- No QML overrides, global stylesheet/QSS hacks, Kvantum/Qt6ct/Panel Colorizer/
  Better Blur DX, compositor hacks, or Top Bar/panel/widget/applet source
  changes were introduced. Meta shortcut and `org.kde.plasma.kickoff` remain
  untouched.

### Package architecture and visual specification

- `metadata.json`: `KPlugin.Id=DarkForest`, `Name=Dark Forest`, `License=MIT`,
  `Version=1.0.0`, `EnabledByDefault=true`, and `X-Plasma-API=5.0`; verified
  with `kpackagetool6 --type Plasma/Theme --show DarkForest` in isolation and
  live `plasma-apply-desktoptheme --list-themes` (DarkForest is current).
- `plasmarc`: `[BlurBehindEffect] enabled=true` and
  `[AdaptiveTransparency] enabled=true` only; no `[ContrastEffect]` tint and
  no `[Wallpaper]` override, so personal wallpaper configuration is preserved.
- **Palette awareness**: no `colors` file is bundled and no palette RGB values
  are hardcoded in any SVG. Every SVG contains an empty
  `current-color-scheme` style element and uses `ColorScheme-*` classes with
  `fill="currentColor"`/`stroke="currentColor"`; KSvg injects the active
  (managed Forest) KDE color scheme at load time. Only opaque `#000000` is used
  for mask geometry and invisible geometry placeholders.
- **Surfaces**: 157×64 nine-slice frames with 12 px corners (matching Top Bar
  `popupRadius=12` and refined Aurorae), palette-aware fill, 1 px
  `ColorScheme-Text` outline, and the strong Dark Glass opacity tier
  (effective see-through at or above the Ghostty `background-opacity=0.64`
  baseline on every blurred surface):
  - `dialogs/background`: 92% normal / 60% `translucent/` (40% see-through
    when blur is active) / 100% `solid/` and `opaque/`, content hint margins
    8 px;
  - `widgets/panel-background`: 88% / 56% translucent (44% see-through) / 100%
    solid/opaque, hint margins preserved at Breeze-compatible 4 px standard and
    8 px `thick` metrics so Top Bar/Dock panel thickness and applet margins do
    not shift;
  - `widgets/tooltip`: 92% / 64% translucent (36% see-through) / 100%
    solid/opaque using the palette Tooltip background role, content hint
    margins 8 px;
  - `widgets/background` (PlasmaComponents popups/dialogs/drawers without a
    native blur path): 92% standard and 92% `translucent/` (deliberate no-blur
    fallback) / 100% solid/opaque, content hint margins 14 px matching Top Bar
    `popupPadding`;
  - `widgets/translucentbackground`: legacy 84% rounded surface fallback,
    intentionally not lowered because it has no native blur mask.
- **No-seam geometry**: every nine-slice frame uses filled fills and filled
  1 px outline bands only (no SVG strokes on nine-slice elements), exact
  integer slice bounds, corrected rounded corner arcs on all four corners, and
  the top-level `hint-stretch-borders` hint so KSvg stretches uniform border
  slices instead of tiling them. Headings use filled 1 px separator bands and
  mask frames use exact filled integer geometry.
- **Headings**: `widgets/plasmoidheading` is a transparent `header`/`footer`
  frame with only a 1 px `ColorScheme-Text` separator at 12% opacity, so
  Kickoff/notifications/system tray/calendar headers share the dialog surface
  instead of stacking a second opaque band.
- **Controls**: `widgets/button` (6 px rounded normal fill 32%, pressed 34%,
  hover 8%, focus; `toolbutton-hover`, `toolbutton-pressed`,
  `toolbutton-focus`, `focus-background`, transparent `shadow` placeholder),
  `widgets/lineedit` (6 px base fill 40%, hover 5%, focus, focusframe and
  `hint-focus-over-base`),
  `widgets/viewitem` (normal, hover, selected, selected+hover with restrained
  Highlight tint), `widgets/listitem` (normal, hover, pressed, section,
  separator), `widgets/scrollbar` (6 px `hint-scrollbar-size`, slim slider,
  hover slider, vertical/horizontal tracks), `widgets/tabbar` (north/south/
  east/west active-tab rounded chips), `widgets/frame` (plain/raised/sunken),
  `widgets/bar_meter_horizontal` (6 px active/inactive progress frames),
  `widgets/slider` (6 px groove/highlight, 18 px handles with hover/focus/
  disabled shadow placeholder), `widgets/switch` (38×16 pill frames plus
  handle states), `widgets/actionbutton` (circular normal/hover/pressed/focus
  with shadow placeholder), `widgets/arrows` (up/down/left/right chevrons),
  `widgets/checkmarks` (checkbox checkmark plus compatibility radio dot),
  `widgets/radiobutton` (16 px normal/shadow/checked/hover/focus/symbol),
  and `widgets/line` (3×1 horizontal, 1×3 vertical separator).

### Real native blur, masks, and fallbacks

- No fake blur image, pre-blurred bitmap, global style injection, or compositor
  setting change is present. Every `dialogs/background`,
  `widgets/panel-background`, and `widgets/tooltip` variant (base,
  `translucent/`, `solid/`, `opaque/`) contains nine opaque black
  `mask-topleft/top/topright/left/center/right/bottomleft/bottom/bottomright`
  slices matching the rounded outer silhouette.
- PlasmaCore `Dialog`/`AppletPopup` (`DialogPrivate::updateTheme`) and
  `PanelView::updateMask` pass that `FrameSvg::mask()` region to KWin's native
  Blur effect through `KWindowEffects::enableBlurBehind`, with
  `DialogBackground` and the `widgets/background` popup layer using the
  selected surface. When Plasma's Wayland background-effect capability reports
  blur, KSvg selects `translucent/`; otherwise it uses the base 92%/88%
  assets. `solid/` and `opaque/` are fully opaque for opaque panel mode and
  solid popup requests.
- Covered live surfaces: Meta launcher (`org.kde.plasma.kickoff` AppletPopup
  and Kickoff controls/tabs/search/list/grid/scrollbar), panel and floating
  Dock backgrounds, system tray overflow and applet popups, Calendar/Weather
  Top Bar popups, native calendar/clock popup, notifications/history and
  popup notifications, widget configuration dialogs (native Dialog and
  containment overlays), PlasmaExtras/PlasmaComponents menus and context
  menus, and tooltips.
- Explicit limitation/fallback: `widgets/background` is used by
  PlasmaComponents in-window `Popup`/`Dialog`/`Drawer` and containment config
  overlays; QtQuick Popup windows do not pass a blur region to KWin, so no blur
  is claimed for that path (it remains a rounded translucent surface). Native
  `Dialog`/`AppletPopup`/panel windows receive real KWin blur.
- Unbundled long-tail Plasma Style assets (calendar event glyphs, analog clock,
  pager/tasks indicators, containment controls, action overlays, media
  delegates, configuration icons, icon set, etc.) resolve through Plasma's
  native `default` fallback style. Because DarkForest has no `colors` file,
  fallback SVGs also receive the active Forest color scheme via KSvg; they are
  documented as fallback, not claimed as Dark Forest artwork.

### Validation, deployment, and recovery evidence

- Automated validation: manifest and asset inventory (105 files, 76 symlinks,
  142 repo-only cursor sources, 5 keys), SVG XML validity, empty
  `current-color-scheme`/`ColorScheme-*` palette contract, no hardcoded palette
  colors or personal paths/UUIDs, required surface/control elements and
  prefixes, exact opacity contracts, Breeze-compatible panel/list/button/
  lineedit/viewitem margins, `mask-*` slices and corner arcs, transparent
  `shadow-*` placeholders, heading separator-only geometry, package metadata
  and `plasmarc` flags, and fallback/blur documentation terms
  (`test_15_darkforest_plasma_style_package_surfaces_palette_and_blur`).
  Qt/KSvg rendering of every surface/state validated margins, rounded masks,
  `hasMask` regions, and palette-derived colors (17-rect rounded QRegion for
  320×200 frames; corner radii 12 px; 6 px controls).
- Deployment through the Dark Forest theme manager:
  `./desksetup --theme dark-forest --json` exited `0` with `ok: true`,
  `status: applied`, transition `20261228T143201Z-28b1076a` at
  `<state-root>/theme-manager/transitions/20261228T143201Z-28b1076a`
  (applied `2026-12-28T14:32:02Z`; transition content digest
  `aaf8201f5c5f8f394536ec95643be88d0f0dbc2f8ffdbfba4f43955832f8ce9f`).
  `kde-appearance` created exactly 36 Plasma Style files (0 replacements,
  0 removals, 150 unchanged, 0 conflicts) and verified `105/105` files,
  `76/76` symlinks and `5/5` keys; package digest
  `8eead98d762a51e23f0ca00d8fe5a44011c1a606122ffe8a4b9797a421928285`,
  source manifest SHA-256
  `e6b7265054cdc5032ee658bbfb2d39ab886fa415a461a4d8f971639b74f80c5f`.
- Pre-change recovery point: `kde-appearance` backup
  `20261228T143201Z-theme-pre-change-20261228T143201Z-28b1076a` contains 186
  entries (105 files + 76 symlink states + 5 key states), content digest
  `00d891356b53d3059120de99c9f2dbb0488d059faa169e30253bc2d8cc47af00`,
  previous package digest
  `f6874d3daf30b4f90048c8d37578f647677891b2ac54053f09f923aefe431a69`.
  `verify --backup` passed; restore dry-run planned exactly 36 removals, 0
  replacements, 0 creates, 150 unchanged and state removal, with no target
  side effects. `kde-plasma` backup
  `20261228T143201Z-theme-pre-change-20261228T143201Z-28b1076a` passed
  verification (9/9 key states, content digest
  `b57bcb9f995ae60e674655f5c14f213873a95bf803ffcc50e04f51327849a536`,
  previous package digest
  `4cdcfb7b703619bc9388037166b523d6ab6dda081123a794489cef9a9f8e960c`);
  restore dry-run planned exactly 1 replacement (`plasmarc [Theme] name`)
  and 8 unchanged keys.
- Live verification after deployment: `kde-appearance` `installed` /
  `managed-ok` with `105/105` files, `76/76` symlinks, `5/5` keys and
  `updateAvailable: false` after rebuilding the canonical repository stage;
  `kde-plasma` `installed` / `managed-ok` with `9/9` keys and
  `updateAvailable: false`; all 36 installed Plasma Style files are
  byte-identical to the repository. `plasmarc` is
  `[Theme] name=DarkForest` with personal wallpaper keys preserved;
  `plasma-apply-desktoptheme --list-themes` reports `DarkForest` as the current
  theme. KWin's built-in `blur` effect remains loaded/active on OpenGL ES.
- Runtime activation required no compositor restart, service restart, logout,
  or shortcut change: Plasma's existing `plasmarc` config watcher picked up the
  selected style live. `org.kde.plasma.kickoff` was opened for verification via
  `org.kde.PlasmaShell.activateLauncherMenu` and closed again; its rendered
  popup showed the DarkForest surface, 12 px rounded corners, search field,
  active tab chip and list highlights. A temporary full-screen high-frequency
  striped probe window behind the open Kickoff popup showed uniform dark
  surface pixels inside the popup (`srgb(43–45,46–49,40–43)`) while the same
  pixels outside the popup remained extreme sharp stripes
  (`srgb(21,77,21)` vs `srgb(199,255,199)`), confirming real KWin blur through
  the native popup path; the probe window and launcher were closed afterward.
  This is technical verification only; aesthetic acceptance by the user is
  pending and is not claimed here.
- Neighboring domains: `topbar` (45/45) and `ghostty` (1/1) were unchanged and
  verified; `dock` remained applied with only its known non-bit-reproducible
  generated plugin `.so` transactionally rebuilt. Pre-existing live drift in
  `dolphin` (missing default-false `dolphinrc [General] LockPanels`) was
  detected before the transition and repaired by the theme manager
  (1 create, 0 replaces, 27 unchanged, 24/24 settings verified; effective
  Dolphin behavior unchanged). `kwinrc`, `kdeglobals`,
  `kcminputrc`, Aurorae files, Forest colors, Top Bar applets/sources, panel
  layout/applets, wallpaper configuration, shortcut mapping
  (`activate application launcher=Meta`), display/GPU, fonts, and Qt/GTK
  styling domains were not edited by this work (KDE session services may
  rewrite their own runtime files such as `kglobalshortcutsrc` during normal
  operation; the Meta mapping remained intact).

## DarkForest Plasma Style strong glass and seam elimination (2026-12-29)

### Root cause and source fix

The earlier Plasma Style nine-slice generator drew 1 px outlines as SVG
strokes and mis-generated the bottom-left corner arc. Qt/KSvg
`QSvgRenderer::boundsOnElement` reported fractional/enlarged bounds for
stroked elements (12×41 side slices, 12.5–13 px corners), and KSvg
`paintBorder()` tiled side elements by source element size, leaving periodic
transparent seams every 41 px vertically and about 134 px horizontally; the
bottom-left corner was notched instead of rounded. The generator was rewritten
so every nine-slice fill and outline is a filled shape or 1 px band inside
exact integer slice boxes with no strokes, all four corners use the correct
rounded arcs, headings use filled 1 px separator bands, mask frames use exact
filled integer geometry, and every SVG declares `hint-stretch-borders` so KSvg
stretches uniform border slices instead of tiling them. All 33 SVGs were
regenerated and the manifest was refreshed; no opaque masking or compositor
setting change was used to hide the artifact. Qt/KSvg rendering of 320×220
dialogs, panels, tooltips, buttons and tabs confirmed exact 12 px/6 px slice
bounds, uniform stretched interiors, symmetric rounded corners, and zero seam
outliers; the live Kickoff popup over a bright probe background showed clean
edges with no periodic stripe rows.

### Effective transparency and integration

- Native blurred surfaces (only when Plasma reports Wayland
  background-effect support): dialog 60% fill / 40% see-through, panel 56%
  fill / 44% see-through, tooltip 64% fill / 36% see-through (the Ghostty
  `background-opacity=0.64` baseline), keeping neutral charcoal fill, a thin
  1 px outline, and active KWin blur. Without blur the base assets remain
  92%/88%, `solid/` and `opaque/` stay 100%, and the no-blur QtQuick
  `widgets/background` assets stay at 92% (legacy `widgets/translucentbackground`
  remains 84%).
- Inner controls were reduced so they do not form opaque islands over glass:
  button normal fill 32% (pressed 34%, hover 8%), line-edit base 40% (hover
  5%), view/list highlights 4–38%, active tab chip 20%, heading separator 12%.
- Top Bar shared `TopBarStyle.qml`/`TrayStyle.qml` tokens were reduced to
  integrate modules and tray tiles into the translucent panel: base
  `moduleColor` and `appTileColor` 5%, hover 14%, pressed 22% (previous base
  56%/42%); module order, geometry, spacing, permanent weather outline/states,
  icons, animations, focus/hover/selection, popup lifecycle and applet
  behavior were unchanged. Dock QML, geometry, indicators and interaction were
  unchanged; no ambient/halo token change was required.
- No Ghostty, KWin blur/compositor/GPU/backend, Breeze QMenu, Dolphin QSS,
  GTK/Qt global style, wallpaper, font, panel geometry/applet placement,
  shortcut, driver, kernel, package or service configuration was changed.

### Validation, deployment, and recovery evidence

- Automated validation: the full 17-module / 147-test suite passes, including
  the extended `test_15_darkforest_plasma_style_package_surfaces_palette_and_blur`
  opacity, no-stroke, `hint-stretch-borders`, rounded-corner, mask and README
  contract checks, refreshed `kde-appearance` package digest, and Top Bar
  source inventory/integrity coverage. Qt/KSvg rendering verified the 60%,
  56% and 64% translucent fills, 12 px corner symmetry, exact slice bounds and
  seam-free stretched geometry. Over the live bright probe, Kickoff measured
  effective fill about 0.59–0.61 (nominal 60%) and the live Top Bar measured
  about 0.57–0.59 effective fill (56% panel plus the 5% module token),
  exceeding the 36% see-through baseline.
- Deployment through the Dark Forest theme manager:
  `./desksetup --theme dark-forest --json` exited `0` with `ok: true`,
  `status: applied`, transition `20261229T021742Z-4ab7d8d7` at
  `<state-root>/theme-manager/transitions/20261229T021742Z-4ab7d8d7`
  (applied `2026-12-29T02:17:42Z`; transition content digest
  `0324eaf6cf469c05944a5574b17238f8cc5aa100dfeb96352924e0da2fcfcf42`).
  `kde-appearance` replaced exactly 34 files (the README plus all 33 SVGs),
  0 creates, 0 removals, 152 unchanged, 0 conflicts, and verified `105/105`
  files, `76/76` symlinks and `5/5` keys; package digest
  `dee6b2ebe8c744fffb92e08df86b8d4a42ade7445b0427e4b8d7612b881853dd`,
  source manifest SHA-256
  `968d91f246f3a7a6d72cff4f6a222eca8cffe3a3731d8434040a0bdaca041682`.
  The canonical `build/kde-appearance-stage` was rebuilt so status reports
  `installed` / `managed-ok` with `updateAvailable: false`.
- Pre-change recovery point: `kde-appearance` backup
  `20261229T021742Z-theme-pre-change-20261229T021742Z-4ab7d8d7` contains 186
  entries (105 files + 76 symlink states + 5 key states), content digest
  `876c0ace868cde06cfd21bd5eb76ef4b65b037381fadf748f46ab119cfe30611`,
  previous package digest
  `8eead98d762a51e23f0ca00d8fe5a44011c1a606122ffe8a4b9797a421928285`.
  `verify --backup` passed and restore dry-run planned exactly 34
  replacements, 0 creates, 0 removals, 152 unchanged and a state write, with
  no target side effects.
- Neighboring domains in the same transition: `topbar` applied exactly the 2
  shared token files (`TopBarStyle.qml`, `TrayStyle.qml`), 0 creates, 0
  removals, 43 unchanged applet/config/generated files, 0 conflicts, and
  verified `45/45` files (package digest
  `001eca3c86f7e71fb77cb9e4bcb77d04cb597c007c0caeadd85a11774e45791f`,
  source inventory SHA-256
  `70118017a7a4002e0a1729393b9d7fb2f6946d78a532d2fa41a02a42374813d8`,
  backup content digest
  `880d9b1c83d81dc8b2145542fb7e03ac88cf3f3903bb676572069fb0534ddbc7`,
  previous package digest
  `0cd0e3b9b896381be7fa195d62bea67a9c85befb3128ccf68e5b63e4659638fd`);
  its backup verify passed and restore dry-run planned 2 replacements and 43
  unchanged with no side effects. `kde-plasma` was unchanged and verified
  `9/9` keys (package digest
  `b86986afa20f64d35060a2da36ac8927e90b7b63842bb4c6eca4ac992e6f8dbe`,
  backup content digest
  `239c68e039e100ee68e3953a71612a49657deb06cbeb68cd87079b0aab0eb145`);
  restore dry-run planned 9 unchanged keys. `dock` remained applied with only
  its known non-bit-reproducible generated plugin `.so` transactionally
  rebuilt (1 replacement, 1 unchanged drop-in, backup content digest
  `61a086f4149ea1f302657423976be7619fe81284324a64aed954c8bccb32c365`);
  its QML sources and manifest were unchanged and its `updateAvailable: true`
  remains the documented generated-artifact caveat. `dolphin` was unchanged
  and verified (4/4 files + 24/24 settings; backup content digest
  `fcdf3d2a36020286bb7df503518a54cc72bf9233aaf9843d561f414e8dfd013c`) and
  `ghostty` was unchanged and verified (1/1 file; backup content digest
  `553f99c36db307071465643255b913f1bb7d2f1cd949aabb3fff276376cc348e`),
  with restore dry-runs showing only unchanged entries.
- Live verification: KWin's built-in `blur` effect remains loaded/active on
  OpenGL ES (Intel), `kwinrc` has no `[Effect-blur]` override and was not
  edited; `plasmarc [Theme] name=DarkForest` remains selected; panel geometry
  remains top bar height 32 (not floating) and bottom Dock height 36 (floating
  = true); the Meta launcher shortcut mapping is intact; `dolphinrc`
  `LockPanels=false`, Ghostty `background-opacity = 0.64` /
  `background-blur = true` / `background = #282828`, and `breezerc [Style]
  MenuOpacity=70` remain unchanged. Plasma's runtime rewrote only its own
  `plasma-org.kde.plasma.desktop-appletsrc` state during normal operation
  (no DeskSetup write; panel/applet geometry preserved); the temporary probe
  windows and launcher popup were closed afterward. This is technical
  validation only; aesthetic acceptance by the user is pending and is not
  claimed here.

## DarkForest indicator SVG regression fix (2026-12-30)

### Root cause

Commit `764daa7` regenerated the nine-slice assets with filled geometry, but
its generator wrote zero-height `<rect height="0">` elements for the
`left`, `center` and `right` slices of the two 6 px-high frames
`widgets/bar_meter_horizontal.svg` and `widgets/slider.svg` (200%/top+bottom
corners consume the full height, leaving a zero-height middle). Qt's
`QSvgRenderer::boundsOnElement()` returns an invalid (empty) rectangle for a
zero-height rect, so KSvg's `Svg::elementRect()` is invalid and
`Svg::hasElementPrefix("bar-inactive")`, `hasElementPrefix("bar-active")`,
`hasElementPrefix("groove")` and `hasElementPrefix("groove-highlight")`
return false. `FrameSvgPrivate::paint()` treats a prefix without a valid
`center` element as unavailable and paints nothing at all, which made every
FrameSvgItem using those prefixes invisible. This was not an opacity or color
regression: the elements were valid XML but had invalid zero-size bounds.

Affected runtime components and evidence:

- **Volume OSD / brightness OSD / microphone OSD gauges**: Plasma 6.8's
  `OsdItem.qml` renders `PlasmaComponents3.ProgressBar`, whose background and
  content use `KSvg.FrameSvgItem { imagePath: "widgets/bar_meter_horizontal";
  prefix: "bar-inactive" / "bar-active" }`. Before the fix the OSD surface,
  icon and percentage text were present, but the progress gauge was completely
  absent at every percentage.
- **Audio volume applet (opened from the Top Bar tray)**: device and
  application rows use `VolumeSlider` (`PC3.Slider` with explicit
  `KSvg.FrameSvgItem { imagePath: "widgets/slider"; prefix: "groove" /
  "groove-highlight" }` for the track and the live volume/indicator overlay).
  The device/application names, radio buttons and handles (loaded separately
  as `SvgItem` circle elements) remained visible, while the slider tracks and
  volume level indicator gauges were completely invisible. The same slider
  asset affects every `PlasmaComponents3.Slider` (brightness popup, power
  profile popup, microphone sensitivity, Media Controller seek bar, etc.).
- **Brightness applet popup**: the brightness slider groove/handle indicator
  was missing; restored after the fix, and dragging the visible track changed
  the actual backlight value.
- **Battery/power applet popup**: the Power Profile slider and the battery /
  Bluetooth-headset level progress bars use `widgets/slider` and
  `widgets/bar_meter_horizontal`; all were invisible before the fix and are
  rendered with their indicators after it.
- **Microphone test view and OSD**: the Volume level `ProgressBar` and
  Sensitivity `VolumeSlider` were invisible/blank; both render after the fix,
  and the sensitivity control updates the PipeWire source volume.
- **Media playback progress**: the Top Bar center MediaModule progress line is
  a custom QML `Rectangle` and remained rendered/updated; the Media Controller
  popup seek bar is a PlasmaComponents slider whose track/handle were
  invisible and are restored. Other `ProgressBar`/`Slider` controls across
  Plasma popups share the same two restored SVG frames.

### Fix

In both affected SVG files, the six zero-height colored rects (three in each
prefix family) were replaced with the original transparent placeholder form
`height="0.01" fill="none" stroke="none"`, which still has valid positive
bounds while painting no visible pixels. All corrected nine-slice geometry,
rounded bottom corners, filled outlines, `hint-stretch-borders`, and approved
opacity values (dialogs 60%, panels 56%, tooltips 64%, controls unchanged
except the inherited fixes) are preserved. No QML, TopBar token, palette,
blur, compositor, Dock, Ghostty, Dolphin or GTK changes were needed. The
manifest was refreshed for the two changed SVGs.

### Runtime verification

- Deployed with `./desksetup --theme dark-forest --json`; the existing
  `plasma-plasmashell.service` was restarted once to clear its in-process KSvg
  cache (no unit/config edits), after which the live style bytes matched the
  repository.
- Changed the live system sink volume through the visible Volume applet
  slider from 0.35 to 0.77 and restored it to 0.35; the slider groove,
  highlight and indicator handle rendered and the PipeWire volume followed.
- Exercised `org.kde.osdService` progress OSDs across ranges: volume 0/55/100/
  120 (with 150% maximum) showed the gauge fill matching each value; brightness
  10/60/100 showed the gauge; microphone 0/65/100 showed the gauge (0 shows
  "Audio Muted" / "Microphone Muted" text without a bar as designed); power
  profile `power-saver` / `balanced` / `performance` showed the icon and mode
  text. The OSD bar was visually absent at all values before the fix.
- Volume applet Devices tab: output and input device names were present and
  the active output was switched Built-in Audio Analog Stereo ↔ Bluetooth
  headset and back with `pactl get-default-sink` confirming the switch; all
  four device sliders and their volume indicator fills rendered.
- Brightness popup: slider track/handle rendered; dragging to 60% changed the
  backlight from 19200 to 11520 and was restored to 19200 (100%).
- Battery/power popup: Power Profile slider, battery level bar (100%) and
  headset battery bar (80%) rendered; setting the profile to `power-saver`
  and restoring `performance` updated the real PowerDevil profile.
- Microphone test view: Volume level progress bar and Sensitivity slider
  rendered; moving sensitivity to 46% changed the built-in source volume and
  was restored to 100%.
- Media: with a temporary MPRIS test player, the Top Bar center progress bar
  advanced across screenshots (t0 → t3) during playback and was removed
  afterward; the Media Controller popup seek slider renders its groove and
  handle. Other popups (Kickoff, calendar, notifications) were checked for
  unchanged transparency and rendering.

### Deployment and recovery evidence

- Transition `20261230T215150Z-c1a6b08e` at
  `<state-root>/theme-manager/transitions/20261230T215150Z-c1a6b08e`
  (applied `2026-12-30T21:51:50Z`; transition content digest
  `32eb84ed5e05f7bfbd376e1c6cb4e8f2429a13c72ca3540b0d8c229a01584c6d`).
  `kde-appearance` replaced exactly 2 files (`widgets/bar_meter_horizontal.svg`,
  `widgets/slider.svg`), 0 creates, 0 removals, 184 unchanged, 0 conflicts,
  verified `105/105` files, `76/76` symlinks and `5/5` keys; package digest
  `8b4647868c813017c88d5d7b9a1dd89e3c03110f023c0f13366a57dcb097fc17`,
  source manifest SHA-256
  `7a7862aebaca527c9e736dd98aa63979927157de6bf919657d27e865c0006ba3`.
  The canonical `build/kde-appearance-stage` was rebuilt and reports
  `updateAvailable: false`; all 36 live style files are byte-identical to the
  repository.
- Pre-change `kde-appearance` backup
  `20261230T215150Z-theme-pre-change-20261230T215150Z-c1a6b08e` contains 186
  entries (105 files + 76 symlink states + 5 key states), content digest
  `7a8b0c9d7ef50ea0974a55ecc039a90c6a8eafaa7194f354965d42c17cd97182`,
  previous package digest
  `dee6b2ebe8c744fffb92e08df86b8d4a42ade7445b0427e4b8d7612b881853dd`;
  `verify --backup` passed and restore dry-run planned exactly 2 replacements,
  0 creates/removals, 184 unchanged, 0 conflicts and a state write with no
  target side effects.
- Neighboring domains: `kde-plasma` unchanged (`9/9` keys, backup digest
  `4b10a6239457aa46e0c88790c0511f0b72e5a712ae4230d4186cbcb4f9d44912`),
  `topbar` unchanged (`45/45` files, backup digest
  `b7df0c34acb20fa314bcf362b20fc24dfe305a139cd2a5510ffdb302575aabf2`),
  `dolphin` unchanged (`4/4` files + `24/24` settings, backup digest
  `d78edaa8384a9028ed91aa348287ef840319d6b355d02c54d9f6f951de31275b`),
  `ghostty` unchanged (`1/1` file, backup digest
  `c15bb4ba85ec5b2f406105c40f85a84c323b3c99f41d04a7cbd252d1494b29cc`); all
  backup verifies and restore dry-runs passed with only unchanged entries.
  `dock` remained applied with only its known non-bit-reproducible generated
  plugin `.so` rebuilt (1 replacement, 1 unchanged drop-in, backup digest
  `e1a5c8b96d28e39dfc345030e8a11996d0ac1ae0fef475c5c2d569471caa4644`,
  installed digest `d0edd0065e3865a236e63c31483670e228a13b9756a0aca4f71a1e32a8b7977e`;
  QML and manifest unchanged, `updateAvailable: true` remains the documented
  generated-artifact caveat).
- Preservation checks: approved Dark Glass opacity values and blur behavior
  unchanged; panel geometry remains top bar height 32 non-floating and bottom
  Dock height 36 floating; Meta launcher shortcut, Ghostty, Dolphin, Breeze
  QMenu, KWin blur effect and unrelated domains were not edited. This is
  runtime technical verification; user visual acceptance of the indicator
  restoration is not claimed.

## DarkForest Aurorae window decoration refinement (2026-12-28)

The repository-managed `DarkForest` Aurorae theme was refined in place without
changing its identifier, button order, title typography, ownership, or
transactional lifecycle.

### Visual changes and exact geometry

- **Corners and outline**: true 12 px corner radius on all four corners of both
  active and inactive normal windows (matching the Dark Forest Top Bar
  `popupRadius` language), with 1 px outline made from filled 1 px bands so it
  stays crisp on every DPI. The previous file relied on transparent hint
  elements that KSvg ignored, so the old effective corner radius was only about
  1 px; the new file uses explicit 12 px slice geometry with no hint dependency.
  Active and inactive frames share identical geometry.
- **Frame surfaces**: active Forest `[WM]` charcoal `#232723` at 86% opacity
  with outline `#394438`; inactive `#141514` at 84% opacity with outline
  `#2b2f2b`; 32 px titlebar; no shadow padding; flat fills with no gradients.
- **Maximized windows**: dedicated `decoration-maximized-center` and
  `decoration-maximized-inactive-center` surfaces with squared screen-edge
  corners and no side/top borders; `DarkForestrc` maximized title edges remain
  unchanged. Normal and maximized title alignment/typography (`TitleAlignment=
  Left`, `TitleVerticalAlignment=Center`, active `#c5c6ba`, inactive `#969b91`,
  no text shadow) are preserved.
- **Controls**: right-side placement and order unchanged (`RightButtons=IAX`:
  Minimize → Maximize/Restore → Close), `ButtonGroupHover=false`, 28×24 hit
  areas preserved (`ButtonWidth=28`, `ButtonHeight=24`, `ButtonSpacing=2`,
  `ExplicitButtonSpacer=8`). Each control is now a compact 16×16 rounded-square
  chip (`rx=5`, centered at `(14,12)` in the hit area) with **no glyphs,
  symbols, icons, labels, outlines or strokes anywhere** in any state:
  - active rest: neutral `#2b302b` at 55% opacity; inactive rest: `#1c201c` at
    42% opacity (unobtrusive neutral, no semantic color);
  - hover and hover-inactive: only the semantic Forest color — Minimize
    `#b6a989`, Maximize/Restore `#89957e`, Close `#ae7069`;
  - pressed and pressed-inactive: restrained darker semantic shades `#9c9175`,
    `#75806c`, `#95605a`;
  - deactivated and deactivated-inactive: faint neutral `#2b302b` at 18% /
    `#1c201c` at 14% opacity, no semantic color.
  All four button SVGs contain all eight state prefixes (`active`, `inactive`,
  `hover`, `hover-inactive`, `pressed`, `pressed-inactive`, `deactivated`,
  `deactivated-inactive`); `maximize.svg` and `restore.svg` are geometrically
  identical icon-free chips.
- **Hover transition setting**: `Animation=150` is recorded in
  `DarkForestrc` for engines that honor it. The active KWin 6.8.4
  `org.kde.kwin.aurorae.v2` C++ SVG backend selects state frames directly and
  does not interpolate `Animation`; switching to the legacy QML engine was
  deliberately avoided to preserve the existing managed decoration selection.
  Rest/hover contrast was kept restrained so the state change remains calm.

### Translucency and real blur support

- Real blur is supported by the live KWin 6.8.4 `org.kde.kwin.aurorae.v2`
  plugin (`FrameSvg::mask()` / `KDecoration3::Decoration::setBlurRegion`) when
  `decoration.svg` contains a `mask-*` frame. The theme now includes a black
  nine-slice `mask-topleft/top/topright/left/center/right/bottomleft/bottom/
  bottomright` region matching the rounded outer silhouette, and both metadata
  files declare `X-KDE-PluginInfo-blur=true`.
- Verified before deployment that live KWin uses
  `Plugin: org.kde.kwin.aurorae.v2`, `Theme: __aurorae__svg__DarkForest`, the
  compositor is OpenGL ES on Intel, and the `blur` effect is loaded and active.
  Rendered the mask frame through Qt/KSvg: for a 400×200 decoration the v2
  mask input (398×198) produces a non-null rounded region with clipped 12 px
  corners and opaque center. No fake blur image, excessive opacity reduction,
  compositor change, or blur setting change was introduced; if the Blur effect
  is disabled, the decoration remains a restrained translucent surface.
- No `decoration-opaque` fallback was added because the active v2 Aurorae
  backend does not consume it; the translucent surface is the intended
  decoration rendering.

### Validation, deployment, and recovery evidence

- Automated validation: SVG XML and privacy checks, exact active/inactive
  corner/cut geometry, 1 px filled outlines, absence of hint dependencies,
  mask slice geometry matching the frame, metadata blur declarations, layout/rc
  invariants, and all eight icon-free button states with exact geometry, hitbox
  size, semantic hover colors, neutral rest/deactivated colors and absence of
  glyph/icon elements. Qt/KSvg rendered the active, inactive, maximized and
  mask frames; `rsvg-convert`/ImageMagick rendered every button state and
  verified chip pixels and transparent outside-hitbox regions.
- Live normal-window check: a temporary test window opened after deployment
  rendered the new decoration with 12 px rounded corners (transparent corner
  pixels), 1 px outline, 86% translucent active body, three unobtrusive neutral
  chips at matching right-side positions with no glyph pixels, and exact hitbox
  geometry; the window was closed afterward. Hover/maximized/disabled state
  rendering was validated from the actual SVG assets (Qt/KSvg/rsvg), not by
  claiming visual acceptance.
- Deployment through the Dark Forest theme manager:
  `./desksetup --theme dark-forest --json` exited `0` with `ok: true`,
  `status: applied`, transition
  `20261228T131552Z-b67cc1a0` at
  `<state-root>/theme-manager/transitions/20261228T131552Z-b67cc1a0`
  (applied `2026-12-28T13:15:52Z`; transition content digest
  `b16bb08f16962039e0c5747f3bc40878185cc1124aa5c2082d5132533ced5eaa`).
  `kde-appearance` replaced exactly the 9 Aurorae files (0 creates, 0 removals,
  141 unchanged, 0 conflicts) and verified `69/69` files, `76/76` symlinks and
  `5/5` keys; package digest
  `f6874d3daf30b4f90048c8d37578f647677891b2ac54053f09f923aefe431a69`,
  source manifest SHA-256
  `799da7dc6760a72832983e0c35ad4d2b10b3198cd307f1c91c9f4a2f0055c0f3`.
- Pre-change recovery point: `kde-appearance` backup
  `20261228T131552Z-theme-pre-change-20261228T131552Z-b67cc1a0` contains 150
  entries (69 files + 76 symlink states + 5 key states), content digest
  `35df43dc1b9888caddd2edd7332d5a93a56c8e5baafe665fead2ff4a40cbba12`,
  previous package digest
  `c8571a95d1b17bedc8f1a45e4cfd6a80e21f789c024afa7e9ce33e5703c82c1c`;
  `verify` passed and the transition is the current restorable state.
  `kde-plasma`, `topbar`, `dolphin`, and `ghostty` were `unchanged
  verified=true`; `dock` remained `applied verified=true` with only its
  unchanged-source generated plugin `.so` transactionally rebuilt by the theme
  manager (same non-bit-reproducible generated artifact noted previously).
- KWin reload/selection: only `qdbus6 org.kde.KWin /KWin
  org.kde.KWin.reconfigure` was called; no compositor restart, kwinrc edit,
  compositor backend change, or unrelated setting change was made. KWin
  support information confirms `Plugin: org.kde.kwin.aurorae.v2`, `Theme:
  __aurorae__svg__DarkForest`, right buttons `3, 4, 5`, `alphaChannelSupported:
  true`, and active `blur` effect. All 9 installed Aurorae files match the
  repository bytes, `kwinrc [org.kde.kdecoration2]` remains `library=
  org.kde.kwin.aurorae.v2`, `theme=__aurorae__svg__DarkForest`,
  `ButtonsOnRight=IAX`, and `kde-appearance` status is `installed` /
  `managed-ok` with `updateAvailable: false`. KWin caches existing decoration
  FrameSvg instances until windows are recreated or reopened; newly created
  windows use the updated files, and no theme toggle or restart was performed.

## DarkForest-Graphite cursor replacement and deployment (2026-12-28)

Deployment was performed through the existing Dark Forest theme manager, not
by manually copying assets or editing configuration:

```sh
./desksetup --theme dark-forest --json
```

### Upstream provenance, source review, and license

- KDE Store content: `https://store.kde.org/p/1651517/` ("Graphite cursors
  theme", content id `1651517`, author `vinceliuice`). The store HTML is behind
  an anti-bot challenge; metadata was verified through the KDE Store OCS API
  (`https://api.kde-look.org/ocs/v1/content/data/1651517`), which links the
  upstream repository `https://github.com/vinceliuice/Graphite-cursors` and
  tags `cursor,gplv3,linux,unix,original-product`.
- Upstream repository and commit: `https://github.com/vinceliuice/Graphite-cursors`
  (GitHub metadata reports `GPL-3.0`). Upstream release tag `2021-11-26` is
  initial commit `4d712ade52817b3970ae929f28beaf9301e922ee` (2021-11-26) and
  has no GitHub release assets. Upstream `main` HEAD reviewed for the adapted
  build is `0249b10b36d30746f08fcb925d456fedb3c54b9d` (2024-12-13, merge of
  PR #7 pointer hotspot fix).
- Official KDE Store download verified: `Graphite-normal.tar.xz` (283740 bytes;
  MD5 `61812cdfeef32484f6c17f7a4f6c0067`; SHA-256
  `4b05fc839066a22c2d1c154e4aa9ace11c0167d51dfc97b79a46ea34d5ad0e3a`) matches
  the OCS `downloadmd5sum`, extracts to `Graphite-dark-cursors/`, and matches
  upstream tag `2021-11-26` `dist-dark` byte-for-byte. The adapted build uses
  the newer upstream `0249b10b...` `src/svg-dark` sources, so it also includes
  the reviewed pointer-hotspot fix and the additional HEAD aliases.
- License: upstream `LICENSE` is GNU GPL v3 (Version 3, 29 June 2007), SHA-256
  `605e9047a563c5c8396ffb18232aa4304ec56586aee537c45064c6fb425e44ad`. No
  "or any later version" grant is stated in upstream source, so the adaptation
  is recorded as `GPL-3.0-only`. The license text is preserved verbatim as
  `themes/dark-forest/kde-appearance/cursors/DarkForest-Graphite/LICENSE` and
  installed as `icons/DarkForest-Graphite/LICENSE`; repository MIT licensing
  does not relicense the GPL derivative.
- Complete cursor source set inspected before modification: 93 dark SVGs
  (`src/svg-dark`), 47 hotspot/animation configs (`src/config/*.cursor`),
  `src/cursorList` alias map, and the upstream build script. The complete
  adapted source is bundled as repo-only manifest `sources` (142 source inputs:
  93 adapted SVGs, 47 configs, upstream `cursorList`, and an original MIT build
  helper `source/build_cursors.py`) and is not installed to the user data root.

### Restrained dark Forest adaptation

The adaptation changes only two neutral palette tokens across the 93 `svg-dark`
sources; it does not redesign silhouettes or copy any other theme's cursor
style:

- Graphite body `#333333` -> `#3a3f3a` (neutral graphite lifted above Forest
  `surfaceStrong` `#2b2f2b`, keeping body/outline separation);
- outline/detail `#e0e0e0` -> `#d5d8cd` (muted sage-silver between Forest
  `text` `#c5c6ba` and `textStrong` `#e5e7da`).

Everything else is preserved: `#000000` soft shadow, original colored accents
(for example `#FFAA07` help, `#FF5555` not-allowed/no-drop, `#4CAF50` copy,
`#F67400` wayland-cursor), all SVG paths/shapes/transforms/opacities, all
hotspots and delays from upstream configs, both 23-frame animations, all roles,
and all aliases. `source/config/*.cursor` and `source/cursorList` are unmodified
upstream copies; `index.theme` is adapted to display
`Name=DarkForest Graphite` / `Comment=Dark Forest adapted Graphite dark cursors`
and intentionally adds no `Inherits=` fallback.

### Imported resources and metadata validation

- Installed theme at `<target-root>/icons/DarkForest-Graphite`: `index.theme`,
  upstream GNU GPL v3 `LICENSE`, 47 regular Xcursor shape files, and 71 relative
  alias symlinks (49 installed regular files + 71 aliases for this theme; 120
  cursor targets total). The manifest's repo-only `sources` hold the 142
  adapted source inputs.
- Shapes (47): `alias`, `all-scroll`, `bottom_left_corner`,
  `bottom_right_corner`, `bottom_side`, `cell`, `center_ptr`, `col-resize`,
  `color-picker`, `context-menu`, `copy`, `crosshair`, `default`, `dnd-move`,
  `dnd-no-drop`, `down-arrow`, `draft`, `fleur`, `help`, `left-arrow`,
  `left_side`, `no-drop`, `not-allowed`, `openhand`, `pencil`, `pirate`,
  `pointer`, `progress`, `right-arrow`, `right_ptr`, `right_side`,
  `row-resize`, `size_bdiag`, `size_fdiag`, `size_hor`, `size_ver`, `text`,
  `top_left_corner`, `top_right_corner`, `top_side`, `up-arrow`,
  `vertical-text`, `wait`, `wayland-cursor`, `x-cursor`, `zoom-in`,
  `zoom-out`.
- Aliases (71): the complete upstream Linux alias map including `left_ptr ->
  default`, `xterm -> text`, `watch -> wait`, `hand1`/`hand2` -> `pointer`,
  `ew-resize -> size_hor`, `ns-resize -> size_ver`, `forbidden -> no-drop`,
  `size-bdiag`/`size-fdiag`/`size-hor`/`size-ver` -> `default`, and
  `top_left_arrow -> default`; the preserved chain `03b6e0fc... -> circle ->
  not-allowed` resolves to a regular managed shape.
- Every imported Xcursor file was structurally verified: `Xcur` header, version
  `0x10000`, valid image chunks, four nominal sizes with dimensions
  `24 -> 32 px`, `30 -> 40 px`, `36 -> 48 px`, `48 -> 64 px`, exact file sizes,
  hotspot bounds, and fixed hotspots per nominal size. Static shapes contain 4
  chunks (one per nominal size) with delay `50` ms. `wait` and `progress` each
  contain 23 frames times 4 nominal sizes = 92 chunks with delay `30` ms per
  frame and 690 ms loop per size.
- Hotspots match upstream HEAD configs exactly, including the PR #7 pointer fix
  `24: (15, 4)`, `30: (19, 5)`, `36: (23, 6)`, `48: (31, 9)`; other 24-px
  checks include `default (4,4)`, `text (16,16)`, `help (4,4)`,
  `pencil (4,29)`, `not-allowed (16,16)`, `wait (16,16)`,
  `progress (4,4)`, `color-picker (12,12)`, and `zoom-in (16,16)`.
- Rendered-pixel checks of the imported Xcursor binaries confirm `#3A3F3A`
  body and `#D5D8CD` outline in `default`/`text`, original accents `#FFAA07`,
  `#FF5555`, `#4CAF50`, and `#F67400`, and absence of the old `#333333` /
  `#E0E0E0` neutral pixels. WCAG contrast of the outline is at least 7:1
  against all four Forest palette surfaces (`#141514`, `#181a18`, `#1f221f`,
  `#2b2f2b`) and against the body; body contrast is at least 1.4:1 against
  background/surface/surfaceRaised.

### Deployment and recovery evidence

- Theme result: exit `0`, `ok: true`, `status: applied`, `activeTheme:
  dark-forest`, `previousActiveTheme: dark-forest`.
- First deployment transition: `20261228T035209Z-81d65d73` at
  `<state-root>/theme-manager/transitions/20261228T035209Z-81d65d73` (applied
  2026-12-28T03:52:10Z, later restored; current transition record content
  digest `39e6238d78dab2b64a6d38dba5344551117e8634a8104e59662460c83d0ee320`).
  `kde-appearance`: `applied verified=true`; 120 creates (49 Graphite regular
  files + 71 aliases), 1 managed replacement (`kcminputrc [Mouse]
  cursorTheme`), 116 removals (the old cursor theme's 36 regular files + 80
  aliases), 29 unchanged, 0 conflicts. Pre-change backup: 266 entries
  (105 file states + 156 symlink states + 5 key states), content digest
  `b7c0226f056af5f6f6dc2e925e89fa85cb12f49ce4c781be24775ea53dc69ff4`,
  package digest `b905c1e7eb47f16906b1db51d93fbcae32025ef71a4a7a696d6a03f835d75c4b`
  (previous cursor package digest). Live verification: `69/69` files,
  `76/76` symlinks, `5/5` keys; package digest
  `16ea8fb12b33174a0a87bf265875166ba49992c6e749b4fe98ca31b197bc0aff`.
- Other domains on the first deployment: `kde-plasma`, `topbar`, and `ghostty`
  `unchanged verified=true`; `dock` `applied verified=true` (unchanged-source
  generated plugin `.so` rebuilt transactionally); `dolphin` applied one
  managed-file repair to its canonical portable desktop entry (its pre-change
  live entry was a drifted 482-byte variant captured by the recovery snapshot).
- KDE selection after deployment: `kcminputrc [Mouse]
  cursorTheme=DarkForest-Graphite`; `cursorSize` remains unmanaged and
  absent (KDE default 24 px). `kdeglobals [Icons] Theme=DarkForest-Colloid`,
  `kdeglobals [General] ColorScheme=Forest`, and the `kwinrc` decoration keys
  remained unchanged. The previous cursor directory was removed from
  `<target-root>/icons`; the new `DarkForest-Graphite` theme is installed.
  Unmanaged/user cursor and icon directories under the data root and
  `~/.icons` were preserved.
- Propagation through the existing KDE daemon: the loaded `gtkconfig` kded
  module did not react to the atomic `kcminputrc` replacement immediately, so
  only that existing module was reloaded via `org.kde.kded6`
  (`unloadModule`/`loadModule`). No GTK, GSettings, or XSettings file was
  edited manually and no service/application was restarted. Verified:
  - GTK 3 and GTK 4 `settings.ini`: `gtk-cursor-theme-name=DarkForest-Graphite`,
    `gtk-cursor-theme-size=24`, `gtk-icon-theme-name=DarkForest-Colloid`.
  - GSettings/dconf `org.gnome.desktop.interface`: `cursor-theme=
    'DarkForest-Graphite'`, `cursor-size=24`, `icon-theme='DarkForest-Colloid'`.
  - `xsettingsd.conf` and live `dump_xsettings`: `Gtk/CursorThemeName
    "DarkForest-Graphite"`, `Gtk/CursorThemeSize 24`, `Net/IconThemeName
    "DarkForest-Colloid"`.
  - Runtime GTK 3 and GTK 4 probes on Wayland and `GDK_BACKEND=x11` all report
    cursor `"DarkForest-Graphite"` size `24`, icon `"DarkForest-Colloid"`,
    theme `"Breeze"`/`"Breeze-Dark"`, matching the KDE key; GTK 4 Wayland
    reports `GTK_INTERFACE_COLOR_SCHEME_DARK` and X11 reports
    `GTK_INTERFACE_COLOR_SCHEME_UNSUPPORTED`.
- Transactional restore to the exact pre-change cursor state was exercised live
  with `./desksetup --restore --json`. The first restore attempt exposed a
  generic restore-verification edge case in the unrelated `dolphin` domain:
  its pre-change snapshot intentionally captured a drifted managed desktop
  entry while installation metadata retained the canonical checksum, so the
  restore completed file restore but failed canonical `verify_installation_report`.
  `managed_resources.restore_backup`/`selfVerification` was fixed to accept
  only canonical-metadata mismatches explained by restored backup entries
  (covered by `test_restore_accepts_drifted_managed_file_captured_in_backup`),
  while unexpected drift still fails. The retry completed with exit `0`,
  `status: restored`, `restoreVerified: true`, `restoredAt:
  2026-12-28T03:57:02Z`; all six domains restored and matched their pre-change
  statuses (`dolphin` before/after `incomplete`/`managed-degraded`).
- Exact restore comparison against the pre-change snapshot: the previous cursor
  theme tree was restored with 36 regular files + 80 alias symlinks and all
  hashes/link targets identical; `kcminputrc`, `kdeglobals`, and `kwinrc` were
  byte-identical to pre-change; the new `DarkForest-Graphite` directory was
  absent; `Forest.colors`, DarkForest Aurorae files, `DarkForest-Colloid`, the
  user-local `Colloid-Green-Everforest-Dark` directory, and all unmanaged
  icon/cursor directories (`~/.icons` and data-root icon entries) were
  unchanged. GTK/GSettings/XSettings are daemon-derived stores and were not
  manually rewritten during restore; the subsequent re-apply plus `gtkconfig`
  reload restored the new selection everywhere.
- First re-application after restore: transition
  `20261228T035734Z-c2e28a21` at
  `<state-root>/theme-manager/transitions/20261228T035734Z-c2e28a21` (applied
  2026-12-28T03:57:35Z, later restored), transition content digest at apply
  time `e25ed5c69222012fce5e742ad24662c7a03018fecf0495a178f20210e7e13565`.
  `kde-appearance` again applied verified with the same 120 creates / 1
  replacement / 116 removals / 29 unchanged / 0 conflicts and live verification
  `69/69` files, `76/76` symlinks, `5/5` keys (then-current package digest
  `16ea8fb12b33174a0a87bf265875166ba49992c6e749b4fe98ca31b197bc0aff`). Its
  pre-change backup had 266 entries (105 file states + 156 symlink states + 5
  key states), content digest
  `fa89534c6b3cc3de19da2ee7f4ba28294a29db51a7e6937d96a2b6ef9ee62301` and
  package digest `b905c1e7eb47f16906b1db51d93fbcae32025ef71a4a7a696d6a03f835d75c4b`.
  After the required `gtkconfig` module reload, GTK 3/4, GSettings, XSettings,
  and Wayland/XWayland runtime probes reported `DarkForest-Graphite` at size
  `24` and `DarkForest-Colloid` icons.
- Source metadata privacy sanitization and final transition: one upstream
  Inkscape `export-filename` metadata path in the bundled `color-picker.svg`
  source was reduced to the relative filename `color-picker.png` to satisfy
  repository privacy boundaries; no SVG geometry, visual tokens, or compiled
  Xcursor bytes changed. The manifest source checksum was refreshed (manifest
  SHA-256 `d8995f094e78124b930a785820168bf110e9205b5885734c1d7e5990790dd53f`,
  package digest `c8571a95d1b17bedc8f1a45e4cfd6a80e21f789c024afa7e9ce33e5703c82c1c`).
  To keep the final recovery point pointing at the previous cursor state,
  transition `20261228T035734Z-c2e28a21` was restored again at
  `2026-12-28T04:05:07Z` (`ok: true`, `status: restored`,
  `restoreVerified: true`; `kde-appearance` changes were 116 creates + 1 key
  replacement + 120 removals + 29 unchanged + 0 conflicts, reinstating the
  exact previous cursor state), and the theme was re-applied.
- Final transition: `20261228T040529Z-10ffda01` at
  `<state-root>/theme-manager/transitions/20261228T040529Z-10ffda01` (applied
  `2026-12-28T04:05:30Z`, current `restorableTransitionId`), transition content
  digest `956b024217a77b6743f88f4b4f305af53a697d0f62de2392c0497ed0005e5e75`.
  `kde-appearance` applied verified with 120 creates / 1 replacement / 116
  removals / 29 unchanged / 0 conflicts; live verification is `69/69` files,
  `76/76` symlinks, `5/5` keys with package digest
  `c8571a95d1b17bedc8f1a45e4cfd6a80e21f789c024afa7e9ce33e5703c82c1c` and source
  manifest SHA-256
  `d8995f094e78124b930a785820168bf110e9205b5885734c1d7e5990790dd53f`, and
  `status` reports `installed` / `managed-ok`, `updateAvailable: false`.
  The one-way previous-state restore remains available from this recovery point.
  Its pre-change backup has 266 entries (105 file states + 156 symlink states +
  5 key states), content digest
  `50c0b778706deede83243ecfeeeb969d39ac408d37640df27beceac95114279a`,
  package digest `b905c1e7eb47f16906b1db51d93fbcae32025ef71a4a7a696d6a03f835d75c4b`
  and verifies cleanly. Final live checks show `kcminputrc [Mouse]
  cursorTheme=DarkForest-Graphite`; GTK 3/4 `settings.ini`,
  GSettings/dconf, `xsettingsd.conf`/`dump_xsettings`, and Wayland/XWayland
  GTK 3/4 probes already agree on `DarkForest-Graphite` at size `24` and
  `DarkForest-Colloid` icons (no manual file edits or additional module reload
  were required after this final re-application). The old cursor directory is
  absent from `<target-root>/icons`, `DarkForest-Colloid` and the user-local
  `Colloid-Green-Everforest-Dark` tree are unchanged, and unmanaged cursor
  directories remain preserved.
- No manual backup copy was created. The theme-manager transition and domain
  pre-change backup provide the verified one-way restore point to the previous
  cursor state; the final restorable transition is
  `20261228T040529Z-10ffda01`.
- Contact sheet rendered from the actual imported Xcursor binaries (all 47
  shapes plus selected `wait`/`progress` frames):
  [`docs/dark-forest-graphite-cursor-contact-sheet.png`](dark-forest-graphite-cursor-contact-sheet.png).
  This is visual evidence only, not automated visual acceptance or user
  acceptance; user visual acceptance of the new cursor theme is pending.

Colloid dependency status after this update:

- **Removed from DeskSetup-managed cursor assets/defaults:** no Colloid cursor
  identifiers, package references, or assets remain in the domain defaults,
  manifests, tests, or public theme resources.
- **Still required externally (icon theme only):**
  `Colloid-Green-Everforest-Dark` from `colloid-everforest-theme`
  (`GPL-3.0-or-later`) remains the external base inherited by
  `DarkForest-Colloid`; it is intentionally unchanged. Colloid is therefore
  **not yet fully removable**; the icon-theme dependency will be handled in a
  later milestone.
- The system cursor package previously associated with Colloid was not
  uninstalled or modified (outside this deployment scope).

## DarkForest-Colloid targeted application icon overlay (2026-12-28)

A narrow user-local icon-theme overlay named `DarkForest-Colloid` was added
and deployed through the Dark Forest theme manager:

```sh
./desksetup --theme dark-forest --json
```

The overlay inherits the existing external `Colloid-Green-Everforest-Dark`
theme and contains only reviewed application icon overrides (no duplicate
folder or unrelated icon assets).

### Resolved desktop entries and original assets

| Target | Desktop entry | Entry `Icon=` name | Original resolved Colloid asset | Overlay override |
|---|---|---|---|---|
| System Settings | `/usr/share/applications/systemsettings.desktop` | `preferences-system` | `Colloid-Green-Everforest-Dark/apps/scalable/preferences-system.svg` (Light artwork via package symlink) | `preferences-system.svg` + `systemsettings.svg` alias |
| Firefox | `/usr/share/applications/firefox.desktop` | `firefox` | `.../apps/scalable/firefox.svg` | `firefox.svg` |
| BTRFS Assistant | `/usr/share/applications/btrfs-assistant.desktop` | `btrfs-assistant` | `.../apps/scalable/btrfs-assistant.svg` | `btrfs-assistant.svg` |
| Emoji Selector | `/usr/share/applications/org.kde.plasma.emojier.desktop` | `preferences-desktop-emoticons` | `.../apps/scalable/preferences-desktop-emoticons.svg` | `preferences-desktop-emoticons.svg` |
| ProtonVPN | `/usr/share/applications/proton.vpn.app.gtk.desktop` | `proton-vpn-logo` | `.../apps/scalable/proton-vpn-logo.svg` -> `protonvpn-gui.svg` | `protonvpn-gui.svg` + `proton-vpn-logo.svg` alias |
| RustDesk | `/usr/share/applications/rustdesk.desktop` (`rustdesk-link.desktop` is `NoDisplay=true` with same icon) | `rustdesk` | `.../apps/scalable/rustdesk.svg` | `rustdesk.svg` |
| Spectacle | `/usr/share/applications/org.kde.spectacle.desktop` | `spectacle` | `.../apps/scalable/spectacle.svg` -> `accessories-screenshot.svg` | `accessories-screenshot.svg` + `spectacle.svg` and `org.kde.spectacle.svg` aliases |
| Volume Control | `/usr/share/applications/org.pulseaudio.pavucontrol.desktop` | `org.pulseaudio.pavucontrol` | `.../apps/scalable/org.pulseaudio.pavucontrol.svg` -> `multimedia-volume-control.svg` | `multimedia-volume-control.svg` + `org.pulseaudio.pavucontrol.svg` alias |
| VSCodium | `/usr/share/applications/vscodium.desktop` | `vscodium` | `.../apps/scalable/vscodium.svg` | `vscodium.svg` |
| VSCodium Wayland | `/usr/share/applications/vscodium-wayland.desktop` | `vscodium` (shared icon name, independently verified) | `.../apps/scalable/vscodium.svg` | `vscodium.svg` (same shared icon asset) |

`vscodium-uri-handler.desktop` is `NoDisplay=true` and shares the same
`vscodium` icon name; it is not a separate target entry.

### Official-variant audit and design changes

- Inspected official KDE `breeze` / `breeze-dark` variants for System Settings,
  Spectacle, Volume Control, and Emoji Selector, plus `hicolor` application
  assets for Firefox, BTRFS Assistant, ProtonVPN, RustDesk, Spectacle,
  pavucontrol, and VSCodium.
- Breeze/Breeze-Dark use different artwork for System Settings (sliders),
  Spectacle (monitor/camera scene), and Volume Control (speaker dial), so they
  cannot be reused without replacing the Colloid logos. `hicolor` app assets
  are transparent or light-background variants and do not preserve the Colloid
  tile presentation. No suitable official dark-background asset preserving the
  same artwork was available; the Colloid artwork was adapted minimally.
- All nine override SVGs preserve original logo paths, geometry, proportions,
  embedded shadow, and transparency. The shared changes are:
  - tile background `#f2f2f2` -> Forest palette neutral `surfaceStrong`
    `#2b2f2b`;
  - top tile rim highlight opacity `.5` -> `.18` on the seven files that used
    `.5` (Firefox, BTRFS Assistant, Emoji Selector, ProtonVPN, RustDesk,
    Spectacle, VSCodium); System Settings and Volume Control already used
    `.15`.
- Two dark-detail contrast adjustments were necessary on the new dark tile:
  - Spectacle camera/frame glyph fill `#363636` -> `#c5c6ba` (original opacity
    `.8` and path shape preserved);
  - Volume Control gear circle `#4d4d4d` -> `#7a817a` and gear detail `#ccc` ->
    `#e5e7da` (original path shape preserved).
- Playful logo colours (Firefox, BTRFS Assistant, Emoji Selector, ProtonVPN,
  RustDesk, VSCodium, System Settings gear, Volume Control music note) were
  retained unchanged. No new gradients, glows, green backgrounds, or 3D
  effects were introduced.
- Original assets reused unchanged: the shared embedded shadow image and all
  original logo geometry/colors inside the SVGs (apart from the two contrast
  color adjustments above) are byte-for-byte preserved; no full icon asset was
  reused unchanged as a replacement.

### Overlay structure and licensing

- `index.theme` (MIT, original Dark Forest overlay metadata):
  `Name=DarkForest-Colloid`, `Inherits=Colloid-Green-Everforest-Dark`,
  `Directories=apps/scalable`.
- Nine regular override SVGs + five alias symlinks (see table above). Files
  are mode `0644`, directories `0755`; symlinks are relative.
- The nine derived SVG files carry `GPL-3.0-or-later` provenance from the
  installed `colloid-everforest-theme 2026.08.10-1` package (upstream
  `https://github.com/vinceliuice/Colloid-icon-theme`). The installed Colloid
  package and all its upstream files remain unmodified (`pacman -Qkk`: 367869
  files, 0 altered). Repository MIT licensing does not relicense the derived
  GPL files.
- Overlay source lives under `themes/dark-forest/kde-appearance/icons/DarkForest-Colloid/`
  and installs to `<target-root>/icons/DarkForest-Colloid/`.

### Deployment, recovery, and validation evidence

- Theme result: `ok: true`, `status: applied`, `activeTheme: dark-forest`;
  transition/recovery point `20261228T031543Z-a2210889`,
  content digest `2faa6a77052cfc1be5699ec41e21f335d0a8b057906ee6db6701416fc9e02989`
  (see repository transition record; one-way restore remains available).
- `kde-appearance`: `applied verified=true`; 15 creates (10 regular files + 5
  alias symlinks), 1 managed key replacement (`kdeglobals [Icons] Theme`),
  130 unchanged, 0 conflicts. Pre-change backup: 146 entries (56 files + 85
  symlink states + 5 keys), content digest
  `84174cd3b548d881a4d7a02fd18b19ca381a07d3e6ce848c12d73d8fa41c5741`.
  Live verification: `56/56` files, `85/85` symlinks, `5/5` keys.
- `kde-plasma`, `topbar`, `dolphin`, and `ghostty`: `unchanged verified=true`.
  `dock`: `applied verified=true`; same unchanged-source generated plugin
  transactional rebuild noted for the earlier cursor deployment.
- Live KDE config at that milestone: `kdeglobals [Icons] Theme=DarkForest-Colloid`;
  `kcminputrc [Mouse] cursorTheme` held the earlier cursor selection (later
  replaced by `DarkForest-Graphite`); `kdeglobals [Icons]` only changed line was
  `Theme=` (old value `Colloid-Green-Everforest-Dark`).
- All ten target desktop entries resolved independently via `kiconfinder6` to
  their `DarkForest-Colloid` override (VSCodium and VSCodium Wayland each
  checked independently and both resolved to the shared `vscodium.svg`).
- Non-target probes (`org.kde.dolphin`, `org.kde.konsole`, `org.kde.kwrite`,
  `system-file-manager`, `utilities-terminal`) resolved through inherited
  `Colloid-Green-Everforest-Dark`; folder probes (`folder`, `folder-open`,
  `user-home`, `user-desktop`, `trash-empty`) resolved through Colloid
  `places/scalable` unchanged.
- All nine override SVGs parsed as valid XML, rendered at 64×64 with
  transparent corners (`srgba(0,0,0,0)`), non-opaque RGBA, and expected color
  counts; file modes verified. Baseline audit of 27 live config/asset/desktop
  paths changed only `kdeglobals`; GTK 3/4 settings, XSettings, desktop
  entries, user Dolphin overlay, Colloid assets, and other configs were
  unchanged.
- Before/after contact sheet:
  [`docs/dark-forest-icon-refinement-contact-sheet.png`](dark-forest-icon-refinement-contact-sheet.png).

### Revert to original Colloid icon theme

- Preferred one-way transaction revert:
  `./desksetup --restore` restores the complete previous state captured before
  transition `20261228T031543Z-a2210889`, including
  `kdeglobals [Icons] Theme=Colloid-Green-Everforest-Dark` and removal of the
  `DarkForest-Colloid` overlay files while keeping the cursor deployment then
  in effect (later replaced by `DarkForest-Graphite`).
- Icon-only manual revert: select `Colloid-Green-Everforest-Dark` in KDE System
  Settings (or set `kdeglobals [Icons] Theme=Colloid-Green-Everforest-Dark`);
  the overlay can remain installed harmlessly or be removed with
  `rm -rf ~/.local/share/icons/DarkForest-Colloid`. No Colloid package or
  upstream file needs restoration.

## Previous deployment and manual acceptance (2026-12-26)

This historical record is preserved as evidence for the earlier 10-file /
5-key deployment. The cursor selection from that acceptance was replaced by
the later `DarkForest-Graphite` selection on 2026-12-28; historical references
remain deliberately scoped to that earlier state only.

Deployment was performed through the global CLI, not by manually copying files
or editing KDE configuration:

```sh
./desksetup install --domain kde-appearance --adopt-existing --use-existing-stage --json
```

Preparation and preview evidence:

- Both external Colloid prerequisites were already installed at that time
  (`colloid-everforest-theme` and the previous external cursor package,
  observed version `2026.08.10-1`); no package installation or removal was
  performed.
- The preview without adoption reported exactly 15 conflicts: the 10 reviewed
  target files and 5 managed keys already existed as unmanaged resources.
- The preview with `--adopt-existing --dry-run` reported exactly 15
  replacement actions, 0 creates, 0 removals, 0 conflicts, and a required
  pre-install backup. Its scope matched the declared 10 files and 5 keys.
- The dry-run made no changes to the 99 audited baseline files and created no
  live `kde-appearance` state or backup directory.

Execution result:

- Command exit: `0`; lifecycle result state `managed-ok`; package digest
  `2803c0e6816b8c48224aeb8f226cd3a981230d66264a6e27904ce9b0834d533c`.
- Applied actions: 10 file replacements and 5 key replacements; 0 creates,
  0 removals, 0 conflicts.
- Pre-install backup created under
  `<state-root>/kde-appearance/backups/<backup-id>-pre-install/` with 15
  entries (10 files plus 5 key states), all recorded as
  `adopted-existing`, and content digest
  `7ca5e1089c67a3cc236d923a0d027587236f7466a8317d0937b6ea730eb164da`.
- Transaction journal cleared after verification; no pending or interrupted
  operation remained.

Post-deployment automated verification:

- Global CLI status: `installed` / lifecycle state `managed-ok`; 10 managed
  files, 5 managed settings, 1 backup, no pending recovery, no unmanaged
  resources, no update available.
- Global CLI verify: `10/10` files and `5/5` configuration keys verified;
  no missing or modified resources.
- Backup verify: 15/15 entries verified; backup file hashes and original key
  values matched pre-deployment baseline records.
- All 99 audited baseline files retained identical content; the three managed
  KDE config files retained identical content (unrelated sections/keys were
  untouched), and only the 10 managed asset files showed expected atomic-write
  timestamp changes.
- No unexpected target files or removals appeared; the unrelated
  `Ant-Dark.colors` and `LayanLight.colors` files were preserved.
- Top Bar remained unchanged: 45/45 managed files verified, its preserved
  pre-install backup verified, and all 86 audited Top Bar files/state/backup
  entries were unchanged.

Manual visual acceptance (user-confirmed):

- Date: 2026-12-26.
- The user visually confirmed that the **Forest color scheme**, **DarkForest
  window decoration**, **Colloid-Green-Everforest-Dark icon theme**, and the
  then-selected dark cursor theme were all visually correct.
- The user noted that the appearance may be changed in future; this acceptance
  applies to the earlier deployed state only.
- This is **manual acceptance evidence only**, not an automated test or CI
  artifact. Automated suites verify files, checksums, config keys, backups,
  restore/recovery, and preservation, not subjective visual appearance.
- Because the deployed assets matched the existing live assets and effective
  key values, no logout/login or panel refresh was required for that earlier
  acceptance; a normal Plasma logout/login remains the safest fallback after
  future appearance changes.
- No cursor size, fonts, wallpaper, panels, widgets, activities, Dolphin,
  terminal, shell, package, driver, kernel, NVIDIA, or storage configuration
  was modified.

## GTK synchronization boundary

GTK 3/GTK 4 appearance is derived from KDE through the external
`kde-gtk-config` daemon; this domain owns only the reviewed KDE source keys and
DarkForest/Forest/DarkForest-Graphite resources, never GTK-generated files. See
[`docs/kde-gtk-integration.md`](kde-gtk-integration.md) for the Milestone 12
ownership matrix, runtime behavior, drift risks, and exclusions.

## Managed resource inventory

The canonical ownership manifest is:

`themes/dark-forest/kde-appearance/manifest.json`

It records every managed source path, target path, SHA-256 checksum, byte size,
symlink target, origin, license/provenance note, reviewed config key, external
prerequisite, and repo-only cursor `sources` inputs (hashes/sizes, not staged or
installed).

### Managed files (105)

Targets are relative to the user data root (default `~/.local/share`, or
`--target-root`). The original 10 Dark Forest files are:

| Repository source | Target path | Role |
|---|---|---|
| `color-schemes/Forest.colors` | `color-schemes/Forest.colors` | Forest KDE color scheme |
| `aurorae/DarkForest/DarkForestrc` | `aurorae/themes/DarkForest/DarkForestrc` | Aurorae layout/color configuration |
| `aurorae/DarkForest/README.md` | `aurorae/themes/DarkForest/README.md` | Aurorae provenance/specification |
| `aurorae/DarkForest/close.svg` | `aurorae/themes/DarkForest/close.svg` | Close button artwork |
| `aurorae/DarkForest/decoration.svg` | `aurorae/themes/DarkForest/decoration.svg` | Nine-slice frame artwork |
| `aurorae/DarkForest/maximize.svg` | `aurorae/themes/DarkForest/maximize.svg` | Maximize button artwork |
| `aurorae/DarkForest/metadata.desktop` | `aurorae/themes/DarkForest/metadata.desktop` | Aurorae metadata |
| `aurorae/DarkForest/metadata.json` | `aurorae/themes/DarkForest/metadata.json` | Aurorae KPlugin metadata |
| `aurorae/DarkForest/minimize.svg` | `aurorae/themes/DarkForest/minimize.svg` | Minimize button artwork |
| `aurorae/DarkForest/restore.svg` | `aurorae/themes/DarkForest/restore.svg` | Restore button artwork |


The 36 DarkForest Plasma Style regular files map
`plasma/desktoptheme/DarkForest/<path>` to the same target path:
`metadata.json`, `plasmarc`, `README.md`, and 33 original SVGs:
`dialogs/background.svg`, `translucent/dialogs/background.svg`,
`solid/dialogs/background.svg`, `opaque/dialogs/background.svg`,
`widgets/panel-background.svg`, `translucent/widgets/panel-background.svg`,
`solid/widgets/panel-background.svg`, `opaque/widgets/panel-background.svg`,
`widgets/tooltip.svg`, `translucent/widgets/tooltip.svg`,
`solid/widgets/tooltip.svg`, `opaque/widgets/tooltip.svg`,
`widgets/background.svg`, `translucent/widgets/background.svg`,
`solid/widgets/background.svg`, `opaque/widgets/background.svg`,
`widgets/translucentbackground.svg`, `widgets/plasmoidheading.svg`,
`widgets/button.svg`, `widgets/lineedit.svg`, `widgets/viewitem.svg`,
`widgets/listitem.svg`, `widgets/scrollbar.svg`, `widgets/tabbar.svg`,
`widgets/frame.svg`, `widgets/bar_meter_horizontal.svg`,
`widgets/slider.svg`, `widgets/switch.svg`, `widgets/actionbutton.svg`,
`widgets/arrows.svg`, `widgets/checkmarks.svg`, `widgets/radiobutton.svg`,
and `widgets/line.svg`.

The 49 imported DarkForest Graphite regular files map
`cursors/DarkForest-Graphite/<path>` to `icons/DarkForest-Graphite/<path>`:

- `index.theme` — DarkForest Graphite theme metadata;
- `LICENSE` — upstream Graphite-cursors GNU GPL v3 license text and attribution
  notice (verbatim);
- 47 Xcursor shape files — `alias`, `all-scroll`, `bottom_left_corner`,
  `bottom_right_corner`, `bottom_side`, `cell`, `center_ptr`, `col-resize`,
  `color-picker`, `context-menu`, `copy`, `crosshair`, `default`, `dnd-move`,
  `dnd-no-drop`, `down-arrow`, `draft`, `fleur`, `help`, `left-arrow`,
  `left_side`, `no-drop`, `not-allowed`, `openhand`, `pencil`, `pirate`,
  `pointer`, `progress`, `right-arrow`, `right_ptr`, `right_side`,
  `row-resize`, `size_bdiag`, `size_fdiag`, `size_hor`, `size_ver`, `text`,
  `top_left_corner`, `top_right_corner`, `top_side`, `up-arrow`,
  `vertical-text`, `wait`, `wayland-cursor`, `x-cursor`, `zoom-in`,
  `zoom-out`.

The 142 repo-only cursor source inputs map under
`cursors/DarkForest-Graphite/source/` and are not installed: 93 adapted SVGs
(`source/svg/*.svg`), 47 upstream hotspot/animation configs
(`source/config/*.cursor`), upstream alias name map (`source/cursorList`), and
the original MIT build helper (`source/build_cursors.py`).

The 10 DarkForest-Colloid overlay regular files map
`icons/DarkForest-Colloid/<path>` to `icons/DarkForest-Colloid/<path>`:
`index.theme`, `apps/scalable/preferences-system.svg`, `firefox.svg`,
`btrfs-assistant.svg`, `preferences-desktop-emoticons.svg`,
`protonvpn-gui.svg`, `rustdesk.svg`, `accessories-screenshot.svg`,
`multimedia-volume-control.svg`, and `vscodium.svg`.

### Managed alias symlinks (76)

Each cursor alias maps `cursors/DarkForest-Graphite/cursors/<alias>` to
`icons/DarkForest-Graphite/cursors/<alias>` and is installed as a relative
symlink to its upstream target shape (71 aliases). The complete reviewed alias
map is recorded in the manifest and enforced by `validate_manifest`;
representative entries include `left_ptr -> default`, `xterm -> text`,
`watch -> wait`, `hand1`/`hand2 -> pointer`, `ew-resize -> size_hor`,
`ns-resize -> size_ver`, `forbidden -> no-drop`, `size_all -> fleur`,
`split_h -> col-resize`, and the hash-named Qt/GTK aliases from the upstream
Linux name map (`03b6e0fc... -> circle -> not-allowed`).

The five DarkForest-Colloid alias symlinks are:
`systemsettings.svg -> preferences-system.svg`,
`proton-vpn-logo.svg -> protonvpn-gui.svg`,
`spectacle.svg -> accessories-screenshot.svg`,
`org.kde.spectacle.svg -> accessories-screenshot.svg`, and
`org.pulseaudio.pavucontrol.svg -> multimedia-volume-control.svg`.

Source paths above are relative to
`themes/dark-forest/kde-appearance/`; the manifest itself is not installed to
the user target.

Explicitly owned directories for unmanaged-file reporting are
`aurorae/themes/DarkForest`, `icons/DarkForest-Colloid`,
`icons/DarkForest-Graphite`, and `plasma/desktoptheme/DarkForest`. Other color
schemes, icon themes, cursor themes, and unmanaged Plasma styles are unrelated
user resources and are not considered part of this domain.

### Managed KDE selection keys (5)

Targets are relative to the user config root (default `~/.config`, or
`--config-root`). Only these exact single-line keys are edited; all unrelated
sections, keys, comments, and line content in the config files are preserved.

| Config file | Group | Key | Value | Purpose |
|---|---|---|---|---|
| `kdeglobals` | `General` | `ColorScheme` | `Forest` | Select managed Forest color scheme |
| `kdeglobals` | `Icons` | `Theme` | `DarkForest-Colloid` | Select managed overlay inheriting `Colloid-Green-Everforest-Dark` |
| `kcminputrc` | `Mouse` | `cursorTheme` | `DarkForest-Graphite` | Select bundled DarkForest Graphite cursor theme |
| `kwinrc` | `org.kde.kdecoration2` | `library` | `org.kde.kwin.aurorae.v2` | Select Aurorae v2 decoration engine |
| `kwinrc` | `org.kde.kdecoration2` | `theme` | `__aurorae__svg__DarkForest` | Select managed DarkForest Aurorae theme |

`kcminputrc [Mouse] cursorSize` remains intentionally unmanaged; the accepted
effective cursor size remains 24 px through KDE's default and existing
GTK/GSettings/XSettings propagation.

Applying config keys does not restart Plasma/KWin or force runtime activation.
Activation and visual verification remain explicit manual steps after any
user-authorized installation; the KDE `gtkconfig` daemon may need its normal
reload to observe atomic config replacement immediately.

### External prerequisites (not bundled)

| Prerequisite id | Identifier | Package | Observed version | Upstream | License | Bundled / assets managed |
|---|---|---|---|---|---|---|
| `colloid-green-everforest-dark-icons` | `Colloid-Green-Everforest-Dark` | `colloid-everforest-theme` | `2026.08.10-1` | `https://github.com/vinceliuice/Colloid-icon-theme` | `GPL-3.0-or-later` | No / No |

The Colloid base icon theme remains an external system prerequisite. Its
installed files are never modified in place; only the nine reviewed overlay
derivative SVGs are bundled (under their own GPL-3.0-or-later provenance). No
Colloid cursor prerequisite or asset is managed by this domain.

## Licensing and provenance findings

- **Forest color scheme** — owner-supplied local Dark Forest project asset with
  no embedded third-party attribution or package ownership. It is treated as
  original project source covered by the repository MIT policy. It carries no
  embedded license header, so the repository manifest/docs are the explicit
  provenance record.
- **DarkForest Aurorae theme** — original Dark Forest SVG artwork and
  configuration. `metadata.json` and `metadata.desktop` declare `MIT`; local
  metadata author label is `Neon`; the theme README states the artwork and
  configuration are original with no third-party theme files. Imported files
  are byte-for-byte copies of the owner-supplied local assets.
- **DarkForest Plasma Style** — original Dark Forest SVG artwork, metadata,
  `plasmarc`, and README generated from original geometry with no copied
  Breeze or third-party theme files; package metadata declares `MIT` and the
  manifest records each file under `original-dark-forest-project-asset` /
  `MIT`. No `colors` file is bundled; colors derive from the managed Forest KDE
  color scheme through KSvg `ColorScheme-*` classes.
- **DarkForest Graphite cursors** — adapted from
  `vinceliuice/Graphite-cursors` (KDE Store content `1651517`; upstream source
  commit `0249b10b36d30746f08fcb925d456fedb3c54b9d`, release tag `2021-11-26`
  commit `4d712ade52817b3970ae929f28beaf9301e922ee`) under `GPL-3.0-only`.
  The upstream GNU GPL v3 `LICENSE` is preserved verbatim in the theme tree and
  installed with the theme; the complete adapted SVG/config source and original
  MIT build helper are bundled. Only the dark variant, reviewed Xcursor files,
  `index.theme`, and alias symlinks were imported; other variants/previews and
  unrelated upstream assets were excluded.
- **DarkForest-Colloid derived app icons** — nine SVG overrides adapted from
  installed `colloid-everforest-theme 2026.08.10-1` (GPL-3.0-or-later). The
  original logos/paths/proportions are preserved; backgrounds/highlights and
  two dark-detail contrast colors are adapted. The base Colloid package remains
  externally installed and unmodified.
- **Colloid icon theme base** — external third-party package with observed
  package metadata license `GPL-3.0-or-later`. Its installed files are not
  modified or relicensed; only the base theme remains inherited by the overlay.

### Excluded candidates and resources

The following were deliberately excluded from this domain:

- Bulk Colloid icon asset trees beyond the nine reviewed overlay derivatives
  (external GPL package; local symlink/partial icon directory is machine state).
- Other Graphite cursor variants (light, nord, light-nord), previews, and
  unrelated upstream assets not required for the DarkForest-Graphite Xcursor
  theme; the complete adapted dark SVG/config source and build helper are
  bundled as repo-only source inputs.
- Other installed icon, cursor, color-scheme, Aurorae, look-and-feel, desktop
  theme, and splash assets (Ant-Dark, Layan, WhiteSur, etc.) — provenance and/or
  portability outside the reviewed scope.
- Wallpaper files and personal wallpaper paths.
- System fonts, icon themes, Plasma look-and-feel themes, and third-party visual
  assets.
- Plasma panel/applet config, panel IDs, activity UUIDs, screen mappings,
  window placement, and runtime session state.
- Full copies of live `kdeglobals`, `kwinrc`, `kcminputrc`, `plasmarc`,
  `plasmashellrc`, `plasma-org.kde.plasma.desktop-appletsrc`, or display/output
  configuration files.
- Dolphin, Ghostty, Bash, ble.sh, Starship, Fastfetch, and other application or
  shell configuration.

## Architecture

The domain is implemented as `KdeAppearanceDomain` in
`tools/desksetup/domains/kde_appearance.py` against the existing domain adapter
contract. It is registered in `tools/desksetup/builtin_domains.py` beside
`topbar`.

It uses the reusable managed-resource lifecycle in
`tools/desksetup/managed_resources.py` for static files, static relative
symlinks, and reviewed single-line KDE-style config keys. Static symlink
entries are validated, staged, installed atomically, verified by link target,
backed up and restored with their link state, included in pre-change
snapshots, and covered by rollback/recovery without weakening the
Top Bar-specific lifecycle. The DarkForest-Colloid overlay uses this same
mechanism for its app SVGs and alias symlinks.

State layout:

```text
<state-root>/kde-appearance/
├── installation.json
├── backups/<timestamp>-<label>/
│   ├── BACKUP_MANIFEST.json
│   └── payload/                 # only backed-up managed regular asset files
└── transactions/<id>.json
```

Backups include regular file payloads, explicit symlink target states, and
explicit original values/absence markers for managed config keys. They do not
copy full config files, so unrelated private settings in `kdeglobals`,
`kwinrc`, or `kcminputrc` are not stored in domain backups.

### Capabilities implemented

`kde-appearance` genuinely supports all global lifecycle capabilities:

- `status` — distinguishes `supported`, `installed`, `unmanaged`, `incomplete`,
  and `unavailable`, reporting managed regular file/symlink/setting counts,
  verification, unmanaged resources, prerequisites, staging, and pending
  recovery.
- `build` — validates the ownership manifest/source checksums/symlink targets
  and creates a deterministic staging directory (`build/kde-appearance-stage/`
  by default) with `STAGE_MANIFEST.json`, payload copies, and symlinks.
- `validate` — validates an existing staging manifest/payload, including
  symlink targets, against the canonical source ownership manifest without
  writing.
- `install` — plans/applies files, symlinks, and config keys; dry-run previews
  exact changes and conflicts; unmanaged files/symlinks/keys conflict unless
  explicitly adopted.
- `update` — requires a managed installation; repairs drift/updates managed
  resources with pre-update backup, journal, verification, and rollback;
  identical packages are a no-op.
- `backup` — verifies the managed installation then creates an integrity-checked
  backup of managed files, symlinks, and config-key states.
- `verify` — verifies installed files/checksums, symlink existence/targets, and
  managed key values, or verifies a backup manifest/payload.
- `restore` — previews/applies exact file, symlink, and key
  create/replace/remove actions, preserving unmanaged resources; supports
  rollback on failure.
- `recover` — previews/applies recovery from an interrupted deployment journal
  and its backup.

## Global CLI examples

```sh
./desksetup status --domain kde-appearance
./desksetup status --domain kde-appearance --json

./desksetup build --domain kde-appearance
./desksetup validate --domain kde-appearance

./desksetup install --domain kde-appearance --dry-run
./desksetup install --domain kde-appearance --dry-run --use-existing-stage
./desksetup install --domain kde-appearance

./desksetup update --domain kde-appearance --dry-run
./desksetup update --domain kde-appearance

./desksetup backup --domain kde-appearance --label pre-change
./desksetup verify --domain kde-appearance
./desksetup verify --domain kde-appearance --backup <backup-dir>

./desksetup restore --domain kde-appearance --backup <backup-dir> --dry-run
./desksetup restore --domain kde-appearance --backup <backup-dir>

./desksetup recover --domain kde-appearance --dry-run
./desksetup recover --domain kde-appearance
```

Isolated testing/override options:

```sh
./desksetup install --domain kde-appearance --dry-run --use-existing-stage \
  --target-root /tmp/target --config-root /tmp/config \
  --state-root /tmp/state --stage-dir /tmp/stage
```

`--config-root` defaults to `~/.config`. The Top Bar-only `--source-dir` and
`--inventory` overrides are rejected by this domain; it always uses its
canonical ownership manifest. When multiple domains are selected, an explicit
`--stage-dir` requires `--domain` because each domain owns its own stage.

## Safety behavior

- No live KDE changes occur during build, validation, status, tests, or
  dry-runs.
- `install`, `update`, `restore`, and `recover` change target/config/state only
  on explicit execution without `--dry-run`.
- Dry-run plans make no target, config, backup, state, or journal writes.
  Staging builds write only the selected stage directory.
- Existing unmanaged asset files/symlinks and unmanaged managed-key values
  produce conflicts by default. `--adopt-existing` is required to back up and
  adopt those exact resources.
- Config edits are key-level, preserve unrelated file content, and use atomic
  file replacement. File installs write to a same-directory temporary file,
  verify checksum/size, and atomically replace the target. Symlinks are
  atomically replaced with their verified relative target.
- Pre-install/pre-update backups capture managed files, symlink states, and
  explicit key states/absence markers. No recursive or ambiguous deletion is
  performed.
- Failed deployment attempts rollback from the pre-operation backup. Interrupted
  deployments leave a journal that `status` reports and `recover` can restore.
- Manifest validation enforces the exact 105-file/76-symlink/5-key scope,
  the 142 repo-only cursor source inputs, the original Plasma Style package
  and required blur-mask surfaces, the external Colloid base icon
  prerequisite, the DarkForest-Graphite provenance/source/license metadata,
  and the DarkForest-Colloid overlay provenance/license metadata.

## Tests

```sh
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/desksetup/test_managed_resources.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

The KDE suite uses isolated temporary target/config/state/stage roots and covers
manifest/licensing boundaries, DarkForest-Graphite provenance/source/Xcursor/
alias/hotspot/animation/palette/contrast verification, Plasma Style
palette/mask/control/fallback validation, source/stage tamper
detection, symlink and file lifecycle,
status distinction, dry-run/conflict/adoption behavior, settings preservation,
backup/verify/restore, update/no-op, automatic rollback, interrupted recovery,
and multi-domain registration/status with Top Bar. It never touches the live
desktop.

## Scope limitations and future work

This milestone does not manage panels, widgets, activities, fonts, wallpaper,
cursor size, full KDE config files, look-and-feel themes, application
preferences, or system packages. It does not force runtime activation or
restart Plasma/KWin. GTK/GSettings/XSettings remain KDE-daemon-generated
derived state; DeskSetup does not take ownership of those files.

The Colloid icon theme remains an external GPL base prerequisite (inherited by
DarkForest-Colloid) and is intentionally left installed and unmodified.
Colloid is not yet fully removable until that dependency is handled in a later
milestone. The overlay is intentionally limited to the nine reviewed
application icon overrides; folder icons and all unrelated application icons
remain inherited unchanged from Colloid.
