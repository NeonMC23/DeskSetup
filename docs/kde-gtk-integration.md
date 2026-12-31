# KDE / GTK Appearance Integration Audit and Refinement Plan (Milestone 12)

Status: **Read-only integration audit and refinement plan. No live KDE or GTK
configuration was modified, no service or application was restarted, no package
was installed or removed, and no independent GTK domain was created.**

Recommendation: **No domain implementation required.** Existing KDE Appearance
and KDE Plasma ownership is correctly scoped and non-overlapping for the
portable KDE source settings consumed by `kde-gtk-config`. Keep GTK appearance
derived from KDE through the existing KDE synchronization daemon; retain the
current exclusions for unmanaged KDE user defaults, generated GTK state, fonts,
and private GTK data. The delivered refinement is documentation plus
repository-level ownership/privacy invariant tests. Optional future read-only
diagnostics are listed in [Recommended refinements](#recommended-refinements)
but are not needed for single-writer compliance.

This audit builds on the Milestone 11 read-only GTK audit in
[`docs/gtk-appearance-audit.md`](gtk-appearance-audit.md), which established
that GTK is not an independent ownership island while `kde-gtk-config` is
authoritative. Related domain documentation is in `docs/kde-appearance.md` and
`docs/kde-plasma.md`.

## Audit baseline and method

- Repository baseline: `main`, HEAD and `origin/main` at
  `7ce944a820598e54de4463427ad4d90c24f31037`; clean worktree; package version
  `0.10.0-milestone10`; six integrated domains (`topbar`, `kde-appearance`,
  `dolphin`, `kde-plasma`, `dock`, `ghostty`).
- Observed environment: CachyOS, KDE Plasma `6.8.4`, Wayland session with
  XWayland, GTK `3.24.52`, GTK `4.24.2`, libadwaita `1.10.0`,
  `kde-gtk-config 6.8.4`, `xsettingsd 1.0.4`, `dconf 51.0`,
  `gsettings-desktop-schemas 51.0`, `xdg-desktop-portal 1.22.2`.
- Evidence sources (all read-only):
  - existing DeskSetup KDE Appearance and KDE Plasma manifests, adapters,
    tests, and documentation;
  - observed live KDE configuration keys/groups relevant to appearance and
    `kde-gtk-config`, including expanded `kdeglobals [Colors:*]`/`[WM]`
    groups compared with the repository `Forest.colors` scheme;
  - runtime probes (`gtk-query-settings`, `gtk4-query-settings`,
    `dump_xsettings`, `dconf read`, portal D-Bus `Settings.ReadAll` and direct
    portal backend queries), including read-only Wayland and XWayland probes
    and isolated temporary-config fallback probes;
  - installed `kde-gtk-config` binary/service state and upstream `6.8.4` source
    (`kded/gtkconfig.cpp`, `kded/configvalueprovider.cpp`, and
    `kded/config_editor/*`), inspected read-only;
  - installed KDE KCM `kcm_style.so` behavior evidence and D-Bus
    `org.kde.GtkConfig.gtkTheme()` probe.
- No full live config file, GTK CSS, dconf database, bookmark file, or private
  profile path was copied into repository resources. Runtime results below are
  point-in-time observations for this audit workstation.

## Ownership model

DeskSetup uses a **single-writer KDE source ownership model**:

```text
DeskSetup KDE Appearance  ─┐
                           ├─► KDE config keys/resources (authoritative KDE state)
DeskSetup KDE Plasma      ─┘          │
                                       ▼
                            kde-gtk-config kded daemon (6.8.4)
                            consumes KDE keys + KColorScheme/KWin state
                                       │
          ┌────────────────────────────┼────────────────────────────┐
          ▼                            ▼                            ▼
  GTK settings.ini            GSettings/dconf keys          xsettingsd.conf
  (GTK 3/4 fallback)          (portal-gtk backend)          (X11/XWayland)
          │                            │                            │
          └──────────────► GTK applications consume ◄───────────────┘
                      Wayland: settings portal + KDE appearance portal
                      X11/XWayland: XSETTINGS
                      Breeze GTK theme + generated colors.css/decorations
```

The KDE synchronization daemon is an external KDE service, not a DeskSetup
domain. DeskSetup manages only reviewed KDE source keys/files; it never edits
the GTK files, dconf database, XSettings configuration, generated CSS/assets,
or GTK theme selection that `kde-gtk-config` writes.

## Ownership matrix

### A. Managed KDE source keys/resources consumed by `kde-gtk-config`

| Appearance area | Authoritative KDE source key/resource | DeskSetup owner and observed value | `kde-gtk-config` consumption/transformation | Resulting GTK 3/4 representation | Portable / safe to manage? | Coverage finding |
|---|---|---|---|---|---|---|
| Base color scheme selection | `kdeglobals [General] ColorScheme` plus installed `color-schemes/Forest.colors` | `kde-appearance`; observed `ColorScheme=Forest`; `Forest.colors` is one of 105 managed regular files plus 76 managed alias symlinks (105/105 files, 76/76 symlinks, 5/5 keys verified, `managed-ok`) | Watches `ColorScheme`/`AccentColor`; `KColorScheme` reads expanded `kdeglobals [Colors:*]` and `[WM]` groups to produce GTK Breeze `*_breeze` named colors; appends `@import 'colors.css';` to both GTK `gtk.css` files; writes both `colors.css` | GTK 3/4 generated `colors.css` (e.g. `theme_bg_color_breeze #141514`, `theme_selected_bg_color_breeze #596650`); KDE portal `org.freedesktop.appearance` accent `#596650` and `color-scheme=prefer-dark` | Selection key + scheme file: yes. Expanded `[Colors:*]`/`ColorSchemeHash`/generated CSS: no (KDE-generated/derived state) | **Owned correctly** for source selection and scheme resource. Generated expanded colors/CSS remain KDE-owned and excluded; see drift note below. |
| Accent color override | `kdeglobals [General] AccentColor` (optional explicit override; currently absent) and KDE color-scheme accent derived from `[Colors:Selection]`/`KColorScheme` | None in DeskSetup; KDE Appearance owns Forest scheme whose selection background is `89,102,80` (`#596650`) | Daemon watches `AccentColor`/`ColorScheme`; KDE portal backend exposes `org.freedesktop.appearance.accent-color` from the KDE color scheme; daemon `setColors()` updates GTK CSS | Wayland GTK 4 accepts `gtk-accent-color`/portal accent `#596650`; GTK 3/X11 have no equivalent portal accent property and use color CSS; dconf `org.gnome.desktop.interface accent-color` remains schema `'blue'` and is not used by KDE portal | No explicit override managed; scheme-derived accent is already KDE-derived | **Unowned optional override; no missing DeskSetup key** while `AccentColor` is absent. If set explicitly, it could override scheme accent and affect GTK CSS/portal; documented drift source, not managed. |
| Icon theme | `kdeglobals [Icons] Theme` | `kde-appearance`; deployed `DarkForest-Colloid`, a nine-SVG targeted overlay inheriting the external `Colloid-Green-Everforest-Dark` base (`colloid-everforest-theme`, `GPL-3.0-or-later`, not modified) | Daemon writes settings.ini `gtk-icon-theme-name` for GTK 3/4, GSettings `org.gnome.desktop.interface icon-theme`, XSettings `Net/IconThemeName` | KDE key observed `DarkForest-Colloid`; after the final 2026-12-28 deployment and `gtkconfig` reload, GTK 3/4, GSettings, and XSettings also report `DarkForest-Colloid` while folder and unrelated icons remain inherited through the unchanged external `Colloid-Green-Everforest-Dark` base | Yes: selection key + nine reviewed overlay SVGs (keeping base Colloid external) | **Owned correctly**; no duplicate owner; folder and unrelated icons remain inherited through Colloid. |
| Cursor theme | `kcminputrc [Mouse] cursorTheme` | `kde-appearance`; managed/bundled `DarkForest-Graphite` from `icons/DarkForest-Graphite/` (Dark Forest-adapted Graphite Xcursor theme from vinceliuice/Graphite-cursors, KDE Store `1651517`, `GPL-3.0-only`: `index.theme`, upstream GNU GPL v3 `LICENSE`, 47 shapes, 71 alias symlinks, plus 142 repo-only adapted source inputs) | Daemon writes settings.ini `gtk-cursor-theme-name`, GSettings `cursor-theme`, XSettings `Gtk/CursorThemeName` | Observed after the final 2026-12-28 theme-manager deployment and KDE `gtkconfig` reload: GTK 3/4 Wayland/X11 `DarkForest-Graphite`, cursor size `24`; icon theme `DarkForest-Colloid` | Yes: selection key plus bundled managed assets | **Owned correctly**; no duplicate owner. `cursorSize` is intentionally absent/default `24` and remains unowned. |
| Window decoration theme and GTK button appearance | `kwinrc [org.kde.kdecoration2] library=org.kde.kwin.aurorae.v2`, `theme=__aurorae__svg__DarkForest` | `kde-appearance`; both keys match managed DarkForest Aurorae files (105/105 files + 76/76 symlinks + 5/5 keys verified) | Daemon watches KWin decoration theme/buttons; if GTK widget theme is `Breeze`, uses KWin bridge/DecorationPainter to copy `/usr/share/themes/Breeze/window_decorations.css` and generated titlebutton SVGs into GTK config dirs, adds GTK 3 `window-decorations-gtk-module`; GTK 3/4 settings `gtk-decoration-layout`, GSettings `org.gnome.desktop.wm.preferences button-layout`, XSettings `Gtk/DecorationLayout` come from KWin buttons | Observed GTK layout `:minimize,maximize,close`; `window_decorations.css` hash equals Breeze package copy; GTK 3 assets populated, GTK 4 assets dir empty; generated `gtk.css` imports `colors.css` | Source keys: yes. Generated CSS/assets/module strings: no (daemon-generated) | **Owned correctly** for decoration theme/buttons sources. Generated GTK decorations are KDE-derived and excluded. |
| Decoration button order and border/effects | `kwinrc [org.kde.kdecoration2] ButtonsOnLeft=''`, `ButtonsOnRight='IAX'`, `BorderSize=Tiny`, `BorderSizeAuto=false`; `kwinrc [Plugins]` restrained window motion flags plus `darkforestgeometryEnabled=true`; `kwinrc [Effect-scale]` / `[Effect-darkforestgeometry]` / `[Effect-slide]` options; `plasmarc [Theme] name=DarkForest` | `kde-plasma`; 24 keys and 8 managed effect files verified (`managed-ok`); historical 9-key deployment verified `9/9`; buttons/border are non-overlapping with KDE Appearance's `library`/`theme` keys in the same `kwinrc` file | Only `ButtonsOnLeft`/`ButtonsOnRight` are consumed by `kde-gtk-config` for GTK decoration layout; effects/files, border size, and Plasma style are Plasma-domain concerns not transformed by `kde-gtk-config` | GTK decoration layout `:minimize,maximize,close`; other keys/files do not alter GTK stores | Yes for the reviewed KDE Plasma keys; KWin/Plasma values portable defaults | **Owned correctly**; no key overlap with KDE Appearance. Border/effect/Plasma-style keys and managed KWin effect files are not GTK sources, but their ownership is consistent and narrow. |

### B. Unmanaged KDE source keys consumed by `kde-gtk-config` (deliberate exclusions)

These keys are read or watched by `kde-gtk-config` but are not owned by any
DeskSetup domain. They are user/KDE preferences or deliberately excluded
runtime/global-theme state; they must not be silently added to a GTK domain or
to an existing domain without a new portability/privacy decision.

| Appearance area | KDE source key (observed live state) | DeskSetup owner | `kde-gtk-config` transform / observed GTK result | Portability assessment / reason excluded |
|---|---|---|---|---|
| UI font | `kdeglobals [General] font` = `Google Sans,10,...` (live set); related `menuFont`, `toolBarFont`, `smallestReadableFont`, `WM/activeFont` | None (KDE Plasma docs explicitly exclude fonts/font rendering; KDE Appearance excludes fonts/Google Sans unresolved) | Writes settings.ini `gtk-font-name=Google Sans,  10` both GTK 3/4, GSettings `font-name`/`document-font-name`=`Google Sans  10`, portal-gtk values, XSettings `Gtk/FontName`; observed GTK probes match | Personal font preference; `Google Sans` files have no package owner and unresolved licensing (M11, `docs/topbar-licensing.md`); external font fallback may differ on clean machines. Exclude; no bundling. |
| Fixed/monospace font | `kdeglobals [General] fixed` absent; daemon default `Hack, 10` | None | GSettings `monospace-font-name='Hack  10'`; observed | `ttf-hack 3.003-7` is package-owned with `custom:ttf-hack` metadata; personal font preference, not required by appearance scope. Exclude. |
| Sound theme / event sounds | `kdeglobals [Sounds] Theme` and `Enable` absent; daemon defaults `ocean`/true | None (non-visual) | Writes settings.ini `gtk-sound-theme-name=ocean`, GSettings `org.gnome.desktop.sound theme-name='ocean'`, XSettings `Net/SoundThemeName`, event sounds keys | External `ocean-sound-theme` (`LGPL-2.0-or-later`); non-visual desktop sound preference. Exclude from appearance domains. |
| Button/menu/toolbar behavior | `kdeglobals [KDE] ShowIconsOnPushButtons`, `ShowIconsInMenuItems`, `[Toolbar style] ToolButtonStyle` absent; defaults true/true/`TextBesideIcon` | None (KDE Plasma domain does not include these; KDE Appearance scope is narrow appearance subset) | GTK 3 settings `gtk-button-images=true`, `gtk-menu-images=true`, `gtk-toolbar-style=3`; GSettings `toolbar-style='text'` (schema/portal value); XSettings `Gtk/ButtonImages`, `Gtk/MenuImages`, `Gtk/ToolbarStyle=3`; GTK 4 ignores removed keys | KDE user/behavior preferences; absent live keys mean KDE defaults already produce observed GTK values. Keep unmanaged; changing them in KDE System Settings will propagate through the daemon. |
| Animation/double-click/scrollbar/cursor-blink behavior | `kdeglobals [KDE] AnimationDurationFactor`, `DoubleClickInterval`, `CursorBlinkRate`, `ScrollbarLeftClickNavigatesByPage` absent; daemon defaults 1.0/400/1000/false | None | GSettings/XSettings values: animations true, cursor blink true/1000, primary-button-warps-slider true; double-click mapped to GSettings/peripherals and XSettings `Net/DoubleClickTime` | KDE user behavior preferences; not part of reviewed appearance source set. Exclude; document. |
| Cursor size | `kcminputrc [Mouse] cursorSize` absent; daemon default `24` | None (KDE Appearance docs exclude cursor sizes) | GSettings `cursor-size=24`; settings `gtk-cursor-theme-size=24`; XSettings `Gtk/CursorThemeSize=24` (scaled by XWayland scale) | Machine/personal input preference; default matches accepted 24. Exclude; do not add. |
| Global look-and-feel package | `kdeglobals [KDE] LookAndFeelPackage=org.kde.breezedark.desktop` | None (KDE Plasma docs explicitly exclude look-and-feel aggregation) | Daemon watches `LookAndFeelPackage` as trigger and calls `applyAllSettings()`; global theme changes can rewrite multiple KDE/GTK values | Deliberately excluded to avoid conflicting appearance frameworks; drift/override source to document. Do not manage. |
| Contrast/frame contrast | `kdeglobals [KDE] frameContrast=0.2`, `contrast=7` (live present) | None (KDE Plasma docs explicitly classify as undocumented/display- and style-dependent tuning) | `kde-gtk-config` uses `frameContrast` in color mixing (`KColorScheme`/border colors) and KColorScheme reads `kdeglobals` contrast; can change generated GTK `colors.css` | Excluded pending stable specification; potential drift source if changed. Do not add without new specification. |
| Display scaling / DPI | `kwinrc [Xwayland] Scale=1`; optional `kdeglobals [KScreen] ScaleFactor` absent; `kdeglobals [General] XftAntialias/XftHintStyle/XftSubPixel` live set | None (KDE Plasma docs exclude display/output/scaling; fonts/rendering excluded) | Daemon writes XSettings `Gdk/WindowScalingFactor 1`, `Gdk/UnscaledDPI 98304`, settings `gtk-xft-dpi=98304`, GSettings scaling/text-scaling values, cursor size scaling | Machine/display/GPU-specific; never public defaults. Exclude; GTK font hinting/RGBA/rendering sources are not uniformly synchronized by `kde-gtk-config` and remain environment/application state. |

### C. GTK-side preferences, generated state, and external prerequisites

| Resource/state | Owner/authority | `kde-gtk-config` behavior | Observed result / limitation | DeskSetup treatment |
|---|---|---|---|---|
| GTK widget theme selection (`gtk-theme-name`/GSettings `gtk-theme`/XSettings `Net/ThemeName`) | No KDE source key; KDE System Settings Application Style KCM calls `org.kde.GtkConfig.setGtkTheme` via D-Bus; daemon persists into GTK stores | `gtkTheme()` reads `gtk-3.0/settings.ini`; `setGtkTheme()` writes GTK 3/4 settings, GSettings `gtk-theme`, XSettings `Net/ThemeName`, GTK 2; dark preference derives from `[Colors:Window] BackgroundNormal` and updates dark variant (`Breeze-Dark` on XSettings, `prefer-dark` on GSettings) | Current `gtkTheme()` returns `Breeze`; GTK 3/4 Wayland query theme `"Breeze"` (dark via `prefer-dark`/portal and Breeze `gtk-dark.css` wrapper); X11/XWayland query theme `"Breeze-Dark"`; Breeze/Breeze-Dark from external `breeze-gtk` package; no KDE config key stores this preference | **Not managed by DeskSetup**; GTK-derived preference under daemon/GTK authority. External Breeze theme prerequisite; do not take ownership of files written by daemon, do not bundle/replace Breeze. |
| GTK 3/4 `settings.ini` | Written by `kde-gtk-config` via KSettings/KSharedConfig (observed mode `600`) | Keyed properties across GTK 3/4; GTK 3-only keys (`gtk-button-images`, `gtk-menu-images`, `gtk-toolbar-style`, `gtk-modules`) written only for GTK 3; GTK 4 removes deprecated keys; `gtk-theme-name` currently absent from live GTK 4 file | `gtk-4.0/settings.ini` contains current appearance keys except `gtk-theme-name`; isolated GTK 4 fallback with live GTK 4 settings copy and no portal returned `Adwaita` theme (icon/font from settings), showing fallback gap; GTK 3 Wayland isolated without portal fell back to GSettings defaults | Never managed; generated/derived fallback store. Do not declare in DeskSetup manifests. |
| GSettings/dconf keys (`org.gnome.desktop.interface`, `org.gnome.desktop.wm.preferences`, `org.gnome.desktop.sound`) | Written by `kde-gtk-config` via `g_settings_set_*` into binary `dconf/user` | Mirrors KDE font, icon, cursor, sound, button/menu/toolbar (where applicable), color-scheme, button-layout, animations, scaling, cursor blink, double-click; Portal-gtk reads these | Observed `gtk-theme='Breeze'`, `icon-theme`, `cursor-theme`, `font-name`, `color-scheme='prefer-dark'`, `button-layout`, sound theme; also contains private file-chooser/color-chooser state outside appearance | Never managed; selected keys generated by KDE daemon. Never copy/dump dconf database. |
| XSettings (`xsettingsd/xsettingsd.conf` and running `xsettingsd`) | Written/reloaded by `kde-gtk-config`; `xsettingsd` process started/reloaded via `QProcess::startDetached`/`SIGHUP` | Publishes X11/XWayland properties: `Net/ThemeName`, `Net/IconThemeName`, `Gtk/CursorTheme*`, `Gtk/FontName`, `Gtk/EnableAnimations`, `Gtk/PrimaryButtonWarpsSlider`, `Gtk/DecorationLayout`, `Gtk/ButtonImages`, `Gtk/MenuImages`, `Gtk/ToolbarStyle`, `Net/CursorBlink*`, `Net/SoundThemeName`, `Gdk/UnscaledDPI`, `Gdk/WindowScalingFactor` | Observed running `xsettingsd` and exact 16 properties; X11 probes use `"Breeze-Dark"`, `"Google Sans,  10"`, etc.; pure X11 session not present on this host (XWayland equivalent probed) | Never managed; generated XSettings state. No independent domain. |
| Generated GTK CSS/assets (`colors.css` both GTK dirs, `window_decorations.css`, `gtk-3.0/assets` SVGs, `gtk.css` `@import 'colors.css';`) | Generated/copied by `kde-gtk-config` (`CustomCssEditor`) from KDE color scheme, Breeze package and KWin decoration bridge | Replaces `colors.css` with `*_breeze` definitions; copies Breeze `window_decorations.css` and generates titlebutton SVGs when GTK theme is Breeze; ensures `gtk.css` imports `colors.css` | Observed `colors.css` values match Forest expanded colors; `window_decorations.css` hash matches Breeze package; GTK 3 assets present; GTK 4 assets directory empty; GTK 4 user `gtk.css` also contains unowned Ghostty compact-tab CSS; legacy `serpantinum.css` unowned | Never managed; generated/user assets excluded. No bundling of CSS/assets. |
| Legacy/user CSS and private GTK state (`serpantinum.css`, `gtk-3.0/bookmarks`, full `dconf/user`, `environment.d` drop-in setting `GTK_USE_PORTAL=1`, user icon overlay) | User/local external state | Daemon preserves existing `gtk.css` content when appending import; does not own legacy/user CSS or private state | `serpantinum.css` still imported by GTK 3 `gtk.css` with saturated green named colors; GTK 4 does not import it; bookmarks private; user-local Colloid overlay unowned; `GTK_USE_PORTAL=1` enables Wayland portal path | Hard exclusions; never copy, manage, bundle, or fixture in public repository; no private paths/state in manifests. |
| External runtime/theme packages | External system packages | None; daemon relies on installed `breeze-gtk`, GTK modules, `xsettingsd`, portals, fonts, and the Colloid icon package; DarkForest-Graphite cursor assets are managed separately by KDE Appearance | Observed `breeze-gtk 6.8.4-1` (`LGPL-2.0-or-later`), GTK 3/4, libadwaita, portals, `xsettingsd` (`BSD-3-Clause`), Colloid icon package (`GPL-3.0-or-later`); bundled DarkForest-Graphite cursors (`GPL-3.0-only`, adapted from Graphite-cursors) | External prerequisites are never bundled/relicensed by this audit; DarkForest-Graphite cursor assets retain upstream GNU GPL v3 LICENSE and complete adapted source; no installs. |

## KDE-to-GTK synchronization model

### Daemon and triggers

- Package: `kde-gtk-config 6.8.4-1.1`; kded plugin `gtkconfig.so` is autoloaded
  and observed in `org.kde.kded6.loadedModules` (`gtkconfig`).
- On construction `GtkConfig` calls `applyAllSettings()` and registers
  `KConfigWatcher`s for `kdeglobals`, `kwinrc`, `kcminputrc`, and `breezerc`.
- Relevant watch triggers (source-verified in upstream `6.8.4`):
  - `kdeglobals [General]`: `ColorScheme`, `AccentColor`, `font`, `fixed`;
  - `kdeglobals [Icons] Theme`;
  - `kdeglobals [Sounds] Theme`, `Enable`;
  - `kdeglobals [KDE]`: `LookAndFeelPackage` (re-run `applyAllSettings`),
    `AnimationDurationFactor`, `ShowIconsInMenuItems`,
    `ShowIconsOnPushButtons`, `ScrollbarLeftClickNavigatesByPage`,
    `DoubleClickInterval`, `CursorBlinkRate`, `frameContrast`;
  - `kdeglobals [Toolbar style] ToolButtonStyle`;
  - `kwinrc [org.kde.kdecoration2]`: `ButtonsOnLeft`, `ButtonsOnRight`, `theme`;
  - `kwinrc [Xwayland] Scale`;
  - `kcminputrc [Mouse]`: `cursorTheme`, `cursorSize`;
  - `breezerc [Common] OutlineCloseButton` (Breeze window decoration appearance).
- The daemon batches some writes with short GLib timers and calls
  `xsettingsd` launch/SIGHUP after XSettings changes. Therefore DeskSetup
  `install`/`update`/`restore` of a KDE key changes the KDE source immediately
  (subject to lifecycle rollback), while GTK files/dconf/XSettings are updated
  asynchronously by `kde-gtk-config`; no automatic service reload or restart is
  performed by DeskSetup.

### Store transformation summary

| Store | Daemon write mechanism | Observed live representation | Primary consumer |
|---|---|---|---|
| `gtk-3.0/settings.ini`, `gtk-4.0/settings.ini` | `KSharedConfig` key writes under `[Settings]` | GTK 3 includes all shared keys plus GTK 3-only keys/modules; GTK 4 omits removed keys and currently omits `gtk-theme-name`; both include `Google Sans,  10`, `DarkForest-Colloid` icon name, `DarkForest-Graphite` cursor name/size 24, blink, animations, decoration layout, DPI | GTK 3/4 fallback when XSettings/portal unavailable; theme settings.ini defaults; some keys read directly |
| GSettings/dconf | `g_settings_set_*` (`org.gnome.desktop.interface`, `org.gnome.desktop.wm.preferences`, `org.gnome.desktop.sound`, `org.gnome.desktop.peripherals.mouse`) | `gtk-theme=Breeze`, icon/cursor/font/color-scheme/animations/button-layout/sound values; mixed with private file-chooser/color-chooser state | `xdg-desktop-portal-gtk` Settings backend; direct GSettings clients |
| `xsettingsd/xsettingsd.conf` | `XSettingsEditor::setValue` line replacement + `xsettingsd` reload/start | 16 observed properties; ThemeName dark-variant `Breeze-Dark`; font `Google Sans,  10`; `DarkForest-Colloid` icon name and `DarkForest-Graphite` cursor name/size 24; decoration layout; scaling DPI/scale values | `xsettingsd` publishes XSETTINGS to GTK 3/4 on X11/XWayland |
| `colors.css` (GTK 3/4) | `CustomCssEditor::modifyColorsCssFile` from `ConfigValueProvider::colors()`/KColorScheme | 60+ `@define-color *_breeze` entries derived from expanded `kdeglobals [Colors:*]`/`[WM]` and `frameContrast`; observed `theme_bg_color_breeze #141514`, `theme_selected_bg_color_breeze #596650` | Breeze GTK 3/4 theme CSS references `*_breeze` named colors |
| `window_decorations.css`, assets | `CustomCssEditor::setCustomClientSideDecorations` when GTK theme is `Breeze` | `window_decorations.css` matches Breeze package copy; GTK 3 assets generated; GTK 4 assets empty; `gtk-3.0/gtk.css` imports `colors.css` | GTK 3 `window-decorations-gtk-module`/Breeze decorations; GTK 4 Breeze CSS |

### Color-scheme expansion and portal dependencies

- `Forest.colors` is the repository-owned KDE color scheme file managed by
  `kde-appearance`; live `kdeglobals` currently contains expanded
  `[Colors:Window]`, `[Colors:View]`, `[Colors:Button]`, `[Colors:Selection]`,
  `[Colors:Tooltip]`, `[Colors:Complementary]`, and `[WM]` groups. A read-only
  comparison verified **all values in those 7 sections match
  `Forest.colors` exactly** (`mismatches=[]`).
- `kde-gtk-config`'s `KColorScheme`/`ConfigValueProvider` read the expanded
  `kdeglobals` color groups and `[WM]`/`[KDE] frameContrast` values, not just
  the `ColorScheme=Forest` selection key. `ColorSchemeHash` is KDE-generated
  state and is not managed by DeskSetup.
- Consequence for fresh machines/restores: installing `Forest.colors` and
  setting `ColorScheme=Forest` is the DeskSetup-owned single-writer selection,
  but KDE itself must materialize/update `[Colors:*]` (e.g. when applying the
  color scheme in KDE) before `kde-gtk-config` can regenerate GTK `colors.css`
  from Forest values. If expanded groups are absent or stale, GTK CSS and
  portal accent can differ from `Forest.colors` even though the managed KDE
  selection verifies; this is a KDE-derived drift/limitation, not a reason to
  copy expanded groups into DeskSetup.
- Portal-provided appearance (observed): `xdg-desktop-portal-kde` backend
  returns `org.freedesktop.appearance` (`color-scheme` `uint32 1` prefer-dark,
  accent `#596650`, contrast `0`, reduced-motion `0`) derived from the KDE
  color scheme; `xdg-desktop-portal-gtk` backend returns
  `org.gnome.desktop.*` from GSettings/dconf. `org.freedesktop.portal.Settings`
  `ReadAll` aggregates both. Thus Wayland GTK 4 dark/accent comes from KDE
  portal appearance, while GTK theme/icon/cursor/font values come from
  GSettings/dconf (portal-gtk). X11/XWayland GTK uses `xsettingsd` instead.

## Wayland and X11 runtime behavior

Read-only runtime probes were run against the live session; no configuration
was modified. Runtime behavior below is based on actual probes and portal/
XSettings queries, not inferred from configuration files alone.

| Runtime path | Effective observed values | Source/precedence | Notes |
|---|---|---|---|
| GTK 3 on Wayland (`gtk-query-settings`, default backend) | theme `"Breeze"`, icon `"DarkForest-Colloid"`, cursor `"DarkForest-Graphite"`/`24`, font `"Google Sans  10"`, prefer-dark `TRUE`, layout `":minimize,maximize,close"`, animations `TRUE`, toolbar style `GTK_TOOLBAR_BOTH_HORIZ`, button/menu images `TRUE`, primary-warps `TRUE`, `gtk-xft-rgba "none"` | Settings portal `org.gnome.desktop.*` via portal-gtk (GSettings/dconf) for theme/icon/cursor/font; KDE portal `org.freedesktop.appearance` for dark/accent; GTK settings fallback; application overrides | GTK 3 Wayland reads portal/GSettings before settings.ini; Breeze `Breeze` + prefer-dark selects dark CSS via theme wrapper. `gtk-modules` probe showed `NULL` despite settings key; module loading not judged. |
| GTK 4 on Wayland (`gtk4-query-settings`, default backend) | theme `"Breeze"`, icon `"DarkForest-Colloid"`, cursor `"DarkForest-Graphite"`/`24`, font `"Google Sans  10"`, prefer-dark `TRUE`, layout `":minimize,maximize,close"`, animations `TRUE`, primary-warps `TRUE`, `GTK_INTERFACE_COLOR_SCHEME_DARK`, font rendering `AUTOMATIC`, `gtk-interface-color-scheme` dark | Same portal split: GTK portal-gtk/GSettings for theme/icon/cursor/font; KDE portal appearance for color scheme/accent; settings.ini fallback absent portal | GTK 4 uses `gtk-interface-color-scheme`/accent portal values; `gtk-application-prefer-dark-theme` is deprecated since 4.20 but still active on 4.24. |
| GTK 3 under XWayland/X11 (`GDK_BACKEND=x11 gtk-query-settings`) | theme `"Breeze-Dark"`, icon/cursor/font/layout same semantics; font string `"Google Sans,  10"`, prefer-dark `TRUE`, toolbar/button/menu/animations/primary-warps as above | `xsettingsd` XSETTINGS (`xsettingsd.conf`) from `kde-gtk-config`; settings.ini/theme for non-XSettings keys; app overrides | Literal theme/font strings differ from Wayland (`Breeze-Dark` vs `Breeze`, comma vs two spaces); Breeze dark variants make visible theme equivalent; XSETTINGS not available to native Wayland clients. |
| GTK 4 under XWayland/X11 (`GDK_BACKEND=x11 gtk4-query-settings`) | theme `"Breeze-Dark"`, icon/cursor/font/layout same semantics; `GTK_INTERFACE_COLOR_SCHEME_UNSUPPORTED`, font rendering `AUTOMATIC` | XSETTINGS for appearance keys; settings.ini/theme fallback | X11 lacks portal `gtk-interface-color-scheme`/accent property; dark appearance relies on Breeze-Dark theme/XSettings rather than portal `org.freedesktop.appearance`. |
| GTK 4 isolated fallback (temporary `XDG_CONFIG_HOME` with copied live `gtk-4.0/settings.ini`, D-Bus disabled) | theme `"Adwaita"`, icon `"Colloid-Green-Everforest-Dark"`, font `"Google Sans,  10"`, prefer-dark `TRUE`, interface color scheme `UNSUPPORTED` | `settings.ini` fallback | Because live `gtk-4.0/settings.ini` lacks `gtk-theme-name`, fallback theme is Adwaita, not Breeze; proves Wayland portal/XSettings are required for accepted Breeze appearance in fallback scenarios. |
| GTK 3 isolated Wayland fallback (same temporary copy, D-Bus disabled) | theme `"Adwaita"`, icon `"Adwaita"`, font `"Adwaita Sans 11"`, prefer-dark `TRUE`; warning “Settings portal not found” | GSettings fallback defaults, not settings.ini theme/font/icon | GTK 3 Wayland `GdkWaylandScreen` falls back to GSettings when portal unavailable; settings.ini does not guarantee appearance without portal/no map. |
| Pure X11 Plasma session | Not present on this host; XWayland equivalent exercised via `GDK_BACKEND=x11` | `kde-gtk-config` on X11 uses xsettingsd plus settings.ini (README/source); XSETTINGS manager supplies appearance; no portal | Runtime conclusion for pure X11 is source/architecture-based plus XWayland observation, not a direct pure-X11 session test. |

Application-specific limitations:

- Libadwaita/GTK 4 modern apps use libadwaita's own Adwaita stylesheet and
  system dark/accent/high-contrast appearance, not arbitrary Breeze GTK CSS;
  they follow portal color-scheme/accent and GSettings fonts/icons/cursors, so
  GTK widget theme selection cannot guarantee identical rendering across
  libadwaita vs plain GTK apps.
- GTK 3-only settings (`gtk-button-images`, `gtk-menu-images`,
  `gtk-toolbar-style`, `gtk-modules`) have no GTK 4 equivalents; GTK 4
  deprecated `gtk-application-prefer-dark-theme` in 4.20 and exposes
  portal-oriented color-scheme/accent properties instead. The observed GTK 4
  XWayland probe reports interface color scheme unsupported, while Wayland
  reports dark.
- Breeze GTK 3 and GTK 4 packages are installed and complete, but Breeze is a
  neutral dark theme whose Forest colors come from generated `colors.css`
  (`*_breeze` named colors); `adw-gtk3` is installed but inactive and is not
  selected. The legacy `serpantinum.css` file imported by GTK 3 `gtk.css` with
  saturated green named colors is not GTK 4-imported and is unowned; it may
  affect some apps' rendering and is not part of managed resources.
- Ghostty compact-tab CSS in `gtk-4.0/gtk.css` is Ghostty-specific visual
  customization currently unowned by either Ghostty or GTK domains; it must be
  preserved as user state and not claimed by a GTK domain.
- Flatpak/portal apps see host portals/GSettings and host font/theme/icon
  availability subject to sandbox exports; no sandbox or portal configuration
  is managed by DeskSetup.
- `Google Sans` files are unowned/unverified; if absent, fontconfig fallback
  means exact typography is not guaranteed. `Hack` is package-owned with
  `custom:ttf-hack` license metadata; neither font is bundled.

## Existing domain coverage

### KDE Appearance (`kde-appearance`)

- Manifest: `themes/dark-forest/kde-appearance/manifest.json`; 105 managed
  regular files (Forest color scheme + DarkForest Aurorae theme files +
  original DarkForest Plasma Style `plasma/desktoptheme/DarkForest` package
  with 36 files + DarkForest-Graphite `index.theme`, upstream GNU GPL v3
  `LICENSE`, and 47 Xcursor shapes + DarkForest-Colloid `index.theme` and nine
  derived app SVG overrides), 76 managed alias symlinks (71
  DarkForest-Graphite cursors + 5 overlay aliases), 5 managed KDE keys, and 142
  repo-only cursor source inputs (93 adapted SVG sources, 47 cursor configs,
  upstream `cursorList`, original MIT build helper); owned directories
  `aurorae/themes/DarkForest`, `icons/DarkForest-Colloid`,
  `icons/DarkForest-Graphite`, and `plasma/desktoptheme/DarkForest`.
- Observed status after the final 2026-12-28 theme-manager deployment:
  `installed` / `managed-ok`; verification `105/105` files, `76/76` symlinks,
  and `5/5` keys, no missing/modified.
- Keys: `kdeglobals [General] ColorScheme=Forest`,
  `kdeglobals [Icons] Theme=DarkForest-Colloid` (inherits
  `Colloid-Green-Everforest-Dark`), `kcminputrc [Mouse]
  cursorTheme=DarkForest-Graphite`,
  `kwinrc [org.kde.kdecoration2] library=org.kde.kwin.aurorae.v2`,
  `kwinrc [org.kde.kdecoration2] theme=__aurorae__svg__DarkForest`.
- Source ownership assessment: covers all reviewed KDE-owned appearance source
  selections consumed by `kde-gtk-config` (color scheme, icon theme, cursor
  theme, window decoration theme/library). No overbroad keys; no GTK-derived
  resources declared; the external Colloid base icon theme is not modified,
  the reviewed DarkForest-Graphite cursor assets are bundled with their
  GPL-3.0-only upstream GNU GPL v3 `LICENSE` and complete adapted source, and
  nine derived DarkForest-Colloid overlay SVGs are bundled with
  GPL-3.0-or-later provenance. Colloid cursor defaults/assets were removed, but
  Colloid is not yet fully removable until the base icon dependency is
  addressed later.

### KDE Plasma (`kde-plasma`)

- Manifest: `configurations/kde-plasma/resources/manifest.json`; 8 managed
  effect files (3 original under `kwin/effects/darkforestgeometry/`, 5
  close-only modified-upstream Scale override files under `kwin/effects/scale/`
  including GPL license text), 24 managed keys; `ownedDirectories=[]`.
- Current status: `installed` / `managed-ok`; verification `8/8` files and
  `24/24` keys, no missing/modified.
- Keys: 11 `kwinrc [Plugins]` effect flags (restrained Scale/Slide plus
  `darkforestgeometryEnabled=true`, Magic Lamp/Squash/Glide/Wobbly disabled);
  `kwinrc [Effect-scale]` (`Duration=200`, `CloseDuration=180`,
  `InScale=0.94`, `OutScale=0.975`), `[Effect-darkforestgeometry]`,
  `[Effect-slide]` options; `kwinrc [org.kde.kdecoration2] BorderSize=Tiny`,
  `BorderSizeAuto=false`, `ButtonsOnLeft=''`, `ButtonsOnRight=IAX`; `plasmarc
  [Theme] name=DarkForest`. Historical 9-key deployment verified `9/9`.
- GTK-relevant keys: `ButtonsOnLeft`/`ButtonsOnRight` feed GTK decoration
  layout/button-layout via `kde-gtk-config`. Border/effect/Plasma-style keys
  are KDE Plasma behavior/style settings not transformed by `kde-gtk-config`,
  but remain narrowly and correctly owned. No overlap with KDE Appearance
  (`library`/`theme` vs button/border keys in `kwinrc` are disjoint exact
  keys). No GTK-derived files/keys declared.

### Other domains and registry

- `topbar`, `dolphin`, `dock`, and `ghostty` have no KDE/GTK appearance
  ownership overlap. `dolphin` owns its own hicolor launcher icon
  (`icons/hicolor/scalable/apps/dark-forest-dolphin.svg`), not the user-local
  Colloid overlay or any GTK theme asset. `ghostty` owns only
  `ghostty/config`; `gtk-4.0/gtk.css` tab CSS is outside its domain.
- Registry remains six domains: `topbar`, `kde-appearance`, `dolphin`,
  `kde-plasma`, `dock`, `ghostty`; there is no independent GTK domain.

### Coverage classification

| Source category | Owner | Finding |
|---|---|---|
| Portable KDE source keys consumed by `kde-gtk-config` within reviewed appearance scope (ColorScheme selection, Icons Theme, cursorTheme, KWin decoration library/theme, KWin button order) | `kde-appearance` / `kde-plasma` | **Covered correctly, disjoint, no duplicate ownership** |
| KDE user/default behavior settings (fonts, sound, button/menu/toolbar behavior, animation/cursor-blink/double-click/scrollbar, cursor size) | None (external KDE preferences; documented exclusions) | **Intentionally unmanaged**; KDE daemon still propagates them to GTK; not missing DeskSetup ownership for the reviewed portable scope |
| Global look-and-feel / contrast / frameContrast / explicit accent override / XWayland scale / display scaling | None (documented exclusions for conflicting, undocumented, or machine-specific state) | **Unmanaged drift sources**, not to add without new specification; documented in this audit |
| GTK widget theme selection, settings.ini, dconf keys, XSettings, generated CSS/assets, GTK modules | KDE `kde-gtk-config` / external GTK theme | **Derived/generated state**; DeskSetup must not declare or write these |
| Private GTK state (bookmarks, file-chooser geometry/colors, environment drop-ins, full dconf DB) | User/local external state | **Hard privacy exclusions**; never public manifests/backups |
| External themes/fonts/icons/cursors/portals/GTK runtimes | System packages | **External prerequisites**; no bundling/installing |

## Drift and conflict findings

1. **No duplicate ownership between existing DeskSetup domains.** KDE
   Appearance and KDE Plasma have disjoint exact `(configFile, group, key)`
   sets; no other domain declares KDE appearance keys or GTK-derived resources.
2. **No GTK-derived resource is currently declared as an independent managed
   resource.** Manifests contain no `gtk-3.0/`, `gtk-4.0/`, `xsettingsd`,
   `dconf`, `gtk.css`, `colors.css`, `window_decorations.css`,
   `serpantinum.css`, `settings.ini`, or bookmark targets; the new integration
   tests enforce this invariant.
3. **KDE auto-rewrite expectation.** `kde-gtk-config` writes GTK stores on
   startup and KDE key changes. DeskSetup KDE-domain verify only checks its
   managed KDE keys/files, not generated GTK output; a correct KDE key value
   does not instantaneously or universally imply specific GTK rendering until
   the daemon processes the change and applications reload/restart.
4. **Expanded color-scheme drift on fresh/restored machines.** `Forest.colors`
   and `ColorScheme=Forest` are owned; expanded `kdeglobals [Colors:*]`/`[WM]`
   are KDE materialized and currently match `Forest.colors`. If they are absent
   or stale, `kde-gtk-config`'s `KColorScheme`-derived `colors.css` and portal
   accent can differ from the managed Forest scheme even though KDE Appearance
   verifies. Keep expansion KDE-owned; document and optionally diagnose rather
   than duplicate expanded color groups in DeskSetup.
5. **Unmanaged global-theme/contrast/accent overrides can alter derived GTK
   output.** `LookAndFeelPackage` (live `org.kde.breezedark.desktop`),
   `frameContrast=0.2`, `contrast=7`, optional `AccentColor`, `kwinrc
   [Xwayland] Scale`, display scaling, and user font choices are consumed by or
   interact with `kde-gtk-config`; they are deliberately outside DeskSetup
   ownership. Changing them in KDE can change GTK CSS/dconf/XSettings without a
   DeskSetup change. This is documented drift risk, not a reason to add
   conflicting ownership.
6. **GTK widget theme has no KDE configuration key or DeskSetup owner.** The
   active `Breeze` theme lives in GTK stores and is set through the external
   KDE Application Style KCM via D-Bus `org.kde.GtkConfig.setGtkTheme`; the
   daemon reads `gtkTheme()` from `gtk-3.0/settings.ini`. DeskSetup must not
   take ownership of files written by `kde-gtk-config`; Breeze/Breeze-Dark
   remains an external prerequisite. A read-only diagnostic could report the
   current `gtkTheme()` and cross-store agreement, but is optional.
7. **Literal cross-store divergence is expected and not itself drift.**
   Wayland probe reports theme `Breeze` and font `Google Sans  10`; X11 reports
   `Breeze-Dark` and `Google Sans,  10`; XSettings `Net/ThemeName` is
   `Breeze-Dark` because `kde-gtk-config` chooses the dark variant folder for
   X11. Breeze `gtk-dark.css` wrappers and prefer-dark make the dark variant
   consistent. Any future diagnostic must normalize these equivalent forms
   rather than flagging them as mismatches.
8. **GTK 4 fallback gap.** Live GTK 4 `settings.ini` lacks `gtk-theme-name`;
   isolated fallback yielded `Adwaita` while Wayland portal/XSettings yielded
   `Breeze`/`Breeze-Dark`. Accepted Breeze appearance depends on portal or
   XSettings, not on universal settings.ini authority. GTK 3 Wayland likewise
   falls back to GSettings defaults without portal, not settings.ini.
9. **Rendering cannot be guaranteed identical across GTK versions/apps.**
   Libadwaita apps use their own stylesheet/system appearance; GTK 3-only
   settings are ignored by GTK 4; GTK 4 portal accent/dark differs from
   GTK 3/X11; X11 lacks portal interface color-scheme/accent; Flatpak/portal
   sandbox visibility; unresolved Google Sans font; unowned `serpantinum.css`
   and Ghostty tab CSS; Breeze version/theme details. These are documented
   limitations, not DeskSetup ownership gaps.
10. **Operational lifecycle preservation.** Existing KDE domains use exact-key
    edits, backups of key states/file modes only, dry-run previews, rollback,
    and recovery; no full config/dconf/CSS backups. This preserves KDE's
    single-writer role and all existing rollback guarantees. No code change is
    required.

## Explicit exclusions and privacy boundaries

Never declare, manage, copy, back up whole, or fixture in public repository
resources or domain backups:

- **GTK-derived files written by `kde-gtk-config`**:
  `gtk-3.0/settings.ini`, `gtk-4.0/settings.ini`, `gtk-3.0/gtk.css`,
  `gtk-4.0/gtk.css`, `gtk-3.0/colors.css`, `gtk-4.0/colors.css`,
  `gtk-3.0/window_decorations.css`, `gtk-4.0/window_decorations.css`,
  `gtk-3.0/assets/`, `gtk-4.0/assets/`, `xsettingsd/xsettingsd.conf`.
- **GTK/dconf private state**: `gtk-3.0/bookmarks`, `gtk-4.0/bookmarks`, full
  binary `dconf/user`, `org.gtk.settings.file-chooser` window geometry/size/
  columns/hidden-file state, `org.gtk.settings.color-chooser` custom/selected
  colors, `environment.d` drop-ins (including `GTK_USE_PORTAL=1`), session/
  portal runtime state.
- **KDE-generated derived state**: expanded `kdeglobals [Colors:*]` and
  `[WM]` color groups, `ColorSchemeHash`, KDE-generated GTK CSS/assets,
  `window_decorations.css`, GTK 3 generated titlebutton SVGs, generated
  XSettings/dconf output.
- **Unowned user/legacy content**: `serpantinum.css`, Ghostty compact-tab CSS
  in `gtk-4.0/gtk.css`, user-local Colloid icon overlay
  (`icons/Colloid-Green-Everforest-Dark/...`), other user icon/cursor/theme
  directories, `~/.themes`, `~/.local/share/themes`, wallpapers, private
  paths, UUIDs, panel/applet identifiers, bookmarks/recent/history.
- **KDE themes/global-theme aggregates and unportable keys**: full live
  `kdeglobals`/`kwinrc`/`kcminputrc`/`plasmarc` copies, `LookAndFeelPackage`,
  `frameContrast`/`contrast` tuning, explicit `AccentColor` override,
  `kwinrc [Xwayland] Scale`, display/GPU/output config, fonts/font rendering,
  sound assets, cursor size, behavior defaults not in reviewed manifest.
- **External packages/assets**: Breeze GTK themes, Colloid icon assets (cursor
  assets are instead the bundled GPL-3.0-only DarkForest-Graphite theme managed
  by `kde-appearance`), Google Sans/Hack/other font files,
  GTK/portal/xsettingsd/dconf modules, `adw-gtk3`, sound themes, Qt/Kvantum
  styling. Never install, remove, bundle, or relicense external packages.

Runtime update (2026-12-28): the Dark Forest theme manager deployed the
GPL-3.0-only `DarkForest-Graphite` cursor theme (transitions
`20261228T035209Z-81d65d73` and `20261228T035734Z-c2e28a21`, with transactional
restore to the exact previous cursor state verified twice; final re-application
`20261228T040529Z-10ffda01` after source metadata sanitization refreshed the
manifest/package digest) and updated `kcminputrc [Mouse] cursorTheme`. The
targeted `DarkForest-Colloid` icon overlay also remains active for the KDE icon
theme key. Because the loaded `gtkconfig` kded module did not observe the atomic
config replacement immediately, the existing module was reloaded via
`org.kde.kded6`; GTK 3/4 `settings.ini`, GSettings, XSettings, and runtime GTK
probes then reported `DarkForest-Graphite` cursor name/size `24` and
`DarkForest-Colloid` icon theme. No GTK/dconf/XSettings files were edited
manually.

Additional boundaries: do not create an independent GTK domain; do not modify
Top Bar, Dock, Dolphin, Ghostty, wallpaper, panels, or unrelated domains; do
not restart services/applications; do not change live KDE/GTK configuration as
part of this audit; do not claim visual parity without separate manual
acceptance.

## Recommended refinements

Primary recommendation: **No domain implementation required.** Preserve the
KDE Appearance 46-file/80-symlink/5-key scope and KDE Plasma 9-key scope
exactly.
They already provide one clear owner for every portable KDE source selection
consumed by `kde-gtk-config`, with no duplicated ownership or GTK-derived files.

Delivered refinement in this milestone:

1. This integration document records the ownership matrix, synchronization
   model, runtime evidence, exclusions, drift risks, and unresolved limitations.
2. Repository-level integration tests enforce:
   - ownership uniqueness across all public manifests (no duplicate config keys
     or file targets);
   - existing KDE Appearance/KDE Plasma ownership remains exact and disjoint;
   - no GTK-derived or private GTK resource/state is declared in any public
     manifest;
   - GTK remains KDE-derived with no independent GTK domain registered;
   - integration documentation invariants and privacy boundaries.
3. Link this document from the repository documentation index and existing KDE
   domain/GTK audit references without changing domain ownership.

Optional future improvements (not implemented here; only if drift visibility
becomes necessary, always read-only and single-writer-preserving):

- Extend KDE Appearance `status` details with read-only derived diagnostics:
  compare expanded `kdeglobals [Colors:*]`/`[WM]` values against
  `Forest.colors`; report `ColorSchemeHash`, `LookAndFeelPackage`,
  `frameContrast`/`contrast`, or explicit `AccentColor` overrides; report
  whether `org.kde.kded6` has `gtkconfig` loaded and whether xsettingsd/portals
  are present.
- Add a read-only integration diagnosis for current GTK theme (`gtkTheme()`
  D-Bus, `gtk-theme` in GSettings/settings.ini, `Net/ThemeName` in XSettings)
  and compare normalized equivalents (`Breeze` + prefer-dark vs
  `Breeze-Dark`; font comma/spacing normalization), without ever writing GTK
  files, dconf, or XSettings.
- Document any future diagnostic results in this file rather than adding GTK
  resources to manifests or a separate GTK domain.

Decision rule for future changes: only add a KDE key to an existing domain if
it is portable, evidence-backed, single-owner, non-private, and still consumed
by KDE as a source setting. Never add GTK files, generated CSS/assets, dconf
databases, fonts, bookmarks, or private state; never create an independent GTK
domain while `kde-gtk-config` is authoritative.

## Unresolved limitations

- Pure X11 Plasma session behavior was not directly exercised on this Wayland
  host; XWayland probes and source inspection establish the XSETTINGS path.
- `kde-gtk-config` writes GTK stores asynchronously; no automated check in this
  milestone verifies post-change GTK output on a live desktop, and visual
  rendering is not validated.
- Expanded KDE color groups can drift from `Forest.colors` until KDE applies
  the scheme; KDE Appearance deliberately does not manage generated color
  groups.
- Global look-and-feel, contrast/frameContrast, explicit accent override,
  fonts, sound, behavior defaults, cursor size, and XWayland/display scaling
  remain unmanaged KDE/user state that can affect derived GTK output.
- GTK widget theme selection has no DeskSetup owner; it remains an external
  GTK/KDE Application Style preference managed by `kde-gtk-config`.
- GTK 4 settings.ini fallback without `gtk-theme-name` yields Adwaita; GTK 3
  Wayland fallback without portal yields GSettings defaults; accepted
  appearance depends on portal/XSettings and KDE daemon operation.
- Libadwaita, GTK 3/4 differences, Flatpak/portal sandboxing, Breeze theme
  details, unresolved Google Sans font licensing, legacy `serpantinum.css`, and
  Ghostty tab CSS prevent a universal identical-rendering guarantee.
- Evidence is point-in-time for the observed CachyOS/Plasma 6.8.4/GTK 3.24.52/
  GTK 4.24.2 environment; revalidate package versions on target machines.

## Reproducible read-only evidence appendix

Representative read-only commands used during this audit (run from the
repository; no live writes performed):

```sh
# Repository baseline and domain status
git rev-parse HEAD
git status --short --branch
./desksetup status --domain kde-appearance --json
./desksetup status --domain kde-plasma --json

# Manifest ownership inspection
find themes configurations -maxdepth 4 -name manifest.json -print
python3 - <<'PY'
import json
from pathlib import Path
for p in sorted(list(Path('themes').rglob('manifest.json')) + list(Path('configurations').rglob('manifest.json'))):
    m = json.loads(p.read_text())
    print(p, m.get('domain'), len(m.get('files', [])), len(m.get('settings', [])))
PY

# KDE source state relevant to kde-gtk-config
qdbus6 org.kde.kded6 /kded org.kde.kded6.loadedModules
qdbus6 org.kde.GtkConfig /GtkConfig
gdbus call --session --dest org.kde.GtkConfig --object-path /GtkConfig --method org.kde.GtkConfig.gtkTheme
grep -n -E '^(ColorScheme|font|fixed|Theme|cursorTheme|LookAndFeelPackage|frameContrast|contrast|AccentColor)=' \
  "$HOME/.config/kdeglobals" "$HOME/.config/kcminputrc" 2>/dev/null || true

# Runtime GTK behavior (Wayland, XWayland, XSettings, dconf, portal)
gtk-query-settings
gtk4-query-settings
GDK_BACKEND=x11 gtk-query-settings
GDK_BACKEND=x11 gtk4-query-settings
dump_xsettings
for p in /org/gnome/desktop/interface/gtk-theme \
  /org/gnome/desktop/interface/icon-theme \
  /org/gnome/desktop/interface/cursor-theme \
  /org/gnome/desktop/interface/font-name \
  /org/gnome/desktop/interface/color-scheme \
  /org/gnome/desktop/wm/preferences/button-layout; do
  printf '%s=' "$p"; dconf read "$p"
done
gdbus call --session --dest org.freedesktop.portal.Desktop \
  --object-path /org/freedesktop/portal/desktop \
  --method org.freedesktop.portal.Settings.ReadAll \
  "['org.gnome.desktop.interface','org.gnome.desktop.wm.preferences','org.gnome.desktop.sound','org.freedesktop.appearance']"

# Services and process evidence
systemctl --user list-units --type=service --all --no-pager | grep -E 'portal|kded'
pgrep -a xsettingsd
ps -o pid,args -C xdg-desktop-portal,xdg-desktop-portal-gtk,xdg-desktop-portal-kde 2>/dev/null

# Color-scheme expansion vs repository Forest.colors (read-only comparison)
python3 - <<'PY'
import configparser, os
from pathlib import Path
home = Path(os.environ['HOME'])
def load(path):
    cp = configparser.RawConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    if path.exists():
        cp.read(path, encoding='utf-8')
    return cp
forest = load(Path('themes/dark-forest/kde-appearance/color-schemes/Forest.colors'))
live = load(home / '.config/kdeglobals')
mismatches = []
for sec in [s for s in forest.sections() if s.startswith('Colors:') or s == 'WM']:
    for key, value in forest.items(sec):
        if live.get(sec, key, fallback=None) != value:
            mismatches.append((sec, key, value, live.get(sec, key, fallback=None)))
print('checked_sections=', len([s for s in forest.sections() if s.startswith('Colors:') or s == 'WM']))
print('mismatches=', mismatches)
PY
```

Point-in-time observed runtime values: GTK 3/4 Wayland theme `Breeze`, icon
`DarkForest-Colloid`, cursor `DarkForest-Graphite`/`24`, font
`Google Sans  10`, layout `":minimize,maximize,close"`, dark preference true;
GTK 3/4 XWayland theme `Breeze-Dark`, font `"Google Sans,  10"`; portal KDE
appearance accent `#596650`, color-scheme dark; expanded KDE color groups match
`Forest.colors` with zero mismatches; existing domain verification remains
`46/46` files + `80/80` symlinks + `5/5` keys (`kde-appearance`) and `9/9` keys (`kde-plasma`).
