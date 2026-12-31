# GTK 3 / GTK 4 Appearance Audit and Proposed Domain Design (Milestone 11)

Status: **Read-only audit and implementation proposal only. No GTK management
domain has been implemented, staged, or deployed. No live GTK, KDE, XSettings,
dconf, portal, package, or service state was modified. Manual visual validation
was not performed.**

Follow-up: Milestone 12 established the single-writer KDE/GTK ownership model
in [`docs/kde-gtk-integration.md`](kde-gtk-integration.md); no independent GTK
domain is created. The M11 proposal remains deferred unless that model changes.

Recommendation: **Defer pending missing evidence** — see
[Recommendation and decision gates](#recommendation-and-decision-gates). The
main blocker is not missing package data: it is that the active KDE
`kde-gtk-config` daemon currently owns and rewrites the same GTK state from KDE
configuration. A clean independent GTK domain requires an explicit ownership
decision before implementation. A conditional concrete design is provided in
[Proposed GTK appearance domain design](#proposed-gtk-appearance-domain-design).

## Audit baseline and method

- Repository: branch `main`; HEAD and `origin/main` at
  `c01d82b52da7c595ad0aed59f8614bfd70bbd0f8`; clean worktree before this audit;
  package version `0.10.0-milestone10`; six integrated domains (`topbar`,
  `kde-appearance`, `dolphin`, `kde-plasma`, `dock`, `ghostty`).
- Observed environment: CachyOS, KDE Plasma `6.8.4`, Wayland session
  (`XDG_SESSION_TYPE=wayland`) with XWayland `DISPLAY=:1`; GTK 3 `3.24.52`,
  GTK 4 `4.24.2`, libadwaita `1.10.0`; KDE GTK config `6.8.4`; xsettingsd
  `1.0.4`; dconf `51.0`; gsettings-desktop-schemas `51.0`; xdg-desktop-portal
  `1.22.2`.
- Read-only evidence sources:
  - installed configuration files under the observed user config root, their
    modes, sizes, and SHA-256 checksums;
  - read-only GTK probes (`gtk-query-settings`, `gtk4-query-settings`,
    including `GDK_BACKEND=x11` and isolated `XDG_CONFIG_HOME` probes);
  - read-only `gsettings`, `dconf read`, `dump_xsettings`, portal D-Bus
    `Settings.ReadAll`, and direct portal backend probes;
  - package metadata (`pacman -Qi`), package file lists (`pacman -Ql`), theme
    files under `/usr/share/themes`, and file ownership queries;
  - installed KDE `kde-gtk-config` `6.8.4` binaries and its upstream `6.8.4`
    source tarball (`kde-gtk-config-6.8.4.tar.xz`, inspected read-only) to
    verify which GTK files and keys it writes;
  - upstream GTK 3 `3.24.52` source and official GTK 3/GTK 4/libadwaita
    documentation for configuration precedence.
- No full live GTK config file, dconf database, or private user file was copied
  into the repository. Only reviewed values, checksums, key names, and
  schematic snippets appear below.

## Current-state inventory with evidence

### GTK-related files under the observed config root

Paths are relative to the observed config root (normally `~/.config`, or an
absolute `XDG_CONFIG_HOME`). Mode is the observed permission bits.

| Path | Mode | Size | SHA-256 | Observed role / classification | Proposed disposition |
|---|---:|---:|---|---|---|
| `gtk-3.0/settings.ini` | `600` | 555 | `28e342b0a501f5e3fc86968cde6662587c385be9084c531cb06d5982d6db35cd` | KDE-daemon-written GTK 3 key file; every current key is written by `kde-gtk-config` | Candidate key-level management source (GTK 3) |
| `gtk-4.0/settings.ini` | `600` | 404 | `5e84bf61078d6dc2c74403bb9b6f9ef3782b24368710a352a4dc2ca9588953b9` | KDE-daemon-written GTK 4 key file; GTK 3-only keys removed; no `gtk-theme-name` entry currently | Candidate key-level management source (GTK 4) |
| `gtk-3.0/gtk.css` | `644` | 117 | `cc352aa49b6d12d5a2df5cae81f60e4d8400aa710a294dae519414621dac9af9` | User CSS overlay: imports legacy `serpantinum.css` and KDE-generated `colors.css` | Defer / exclude; mixed provenance and competing writer |
| `gtk-4.0/gtk.css` | `644` | 562 | `929b930fbb6a4b558a231bfe6b8f19fd4b7ff8592d1b500368ea6ba3085ce514` | User CSS overlay: Ghostty compact-tab rules in Forest colors plus `@import 'colors.css';` | Defer / exclude; contains Ghostty-specific styling outside both existing domains |
| `gtk-3.0/colors.css` | `644` | 4998 | `bf6a024c0eeeace68facac969ac71cb184a53b1a80c77795255410e47d41bb18` | KDE `kde-gtk-config` generated Breeze color definitions (`*_breeze` names) from the active KDE color scheme | Exclude as generated derived state; never commit live copy |
| `gtk-4.0/colors.css` | `644` | 4998 | `bf6a024c0eeeace68facac969ac71cb184a53b1a80c77795255410e47d41bb18` | Same generated content as GTK 3 copy | Exclude as generated derived state |
| `gtk-3.0/serpantinum.css` | `644` | 2766 | `cc90c56d275f70793160d529c0a7c180031008130f9e8a4504b7440d774c166f` | Legacy named-color CSS with saturated green surfaces; no package owner; not in repository; origin/license unresolved | Exclude; do not copy into public defaults |
| `gtk-4.0/serpantinum.css` | `644` | 1999 | `fcf87724d212cc8bcd385502757baf8c0b375ece6cfca2874e85b35be07aac62` | Shorter variant of the same legacy file; not imported by current GTK 4 `gtk.css` | Exclude; unresolved provenance |
| `gtk-3.0/window_decorations.css` | `644` | 3895 | `2bff7af9575f5bca8336018640fd2d049b8c04c0386ffe51c8edd92424c1025c` | Byte-identical to `/usr/share/themes/Breeze/window_decorations.css`; copied by `kde-gtk-config` when GTK theme is `Breeze` | Exclude as generated/copied derived state |
| `gtk-4.0/window_decorations.css` | `644` | 3895 | `2bff7af9575f5bca8336018640fd2d049b8c04c0386ffe51c8edd92424c1025c` | Same copy for GTK 4 | Exclude as generated derived state |
| `gtk-3.0/assets/` | `755` dir | 20 SVG files | e.g. `close-normal.svg` `8155e908…` | KWin-decoration-derived titlebutton SVGs copied by `kde-gtk-config` | Exclude as generated derived state |
| `gtk-4.0/assets/` | `755` dir | empty | — | Daemon creates the directory; current copy loop leaves it empty | Exclude as generated derived state |
| `xsettingsd/xsettingsd.conf` | `644` | 452 | `c2a88585f408027350097da03fece43a292df0105c4bc88301c6517e8c5618ef` | Flat XSETTINGS property file generated by `kde-gtk-config`; consumed by running `xsettingsd` | Candidate key-level management source (XSettings), conditional on daemon ownership resolution |
| `dconf/user` | `644` | 2352 | not hashed | Binary dconf database containing appearance keys plus private file-chooser/window state | Never commit or copy whole database; manage only selected dconf keys |
| `gtk-3.0/bookmarks` | `600` | 35 | not read/hashed | Private GTK file-chooser bookmarks | Hard exclusion; never read into repository resource, backup, or test fixture |

Observed consistent writing times support the derivation chain:

- `gtk-3.0/settings.ini`, `gtk-4.0/settings.ini`, and `dconf/user` share the same
  2026-12-25 modification time;
- `xsettingsd/xsettingsd.conf`, `gtk.css`, both `colors.css`, both
  `window_decorations.css`, and the `gtk-3.0/assets` directory were rewritten
  together at 2026-12-27 01:54, matching the `xsettingsd` process start time;
- `gtk-3.0/serpantinum.css` and `gtk-4.0/serpantinum.css` are older, from
  2026-12-01, predating the current generated Breeze/Forest synchronization.

Also observed (machine-specific, excluded):

- `environment.d` contains a user drop-in that sets `GTK_USE_PORTAL=1`;
  session and `kded6` process environments contain `GTK_USE_PORTAL=1`.
- `$HOME/.icons` contains user-installed cursor themes (`Future-dark-cursors`,
  `Layan-border-cursors`, `WhiteSur-cursors`); none is the active cursor theme.
- `$HOME/.local/share/icons/Colloid-Green-Everforest-Dark` is a user-local
  overlay: `index.theme` is a symlink to the package-provided copy and
  `apps/scalable/org.kde.dolphin.svg` is an unowned machine-local Dolphin icon
  overlay. It is not the package asset tree and is not repo-managed.
- `$HOME/.local/share/icons` contains other icon themes and `$HOME/.icons`
  cursor assets, none of which are active in GTK settings; they are machine
  state and excluded.
- No user widget themes exist in `$HOME/.themes` or
  `$HOME/.local/share/themes` (both directories are absent).

### Exact GTK `settings.ini` keys and values

Both files use `[Settings]` key-file syntax. Values below are exact observed
values; `gtk-font-name` contains two spaces before `10` in the live files.

| Key | GTK 3 observed | GTK 4 observed | Notes |
|---|---|---|---|
| `gtk-application-prefer-dark-theme` | `true` | `true` | Deprecated in GTK 4.20, still observed active on 4.24; drives dark theme variant selection |
| `gtk-button-images` | `true` | absent | GTK 3-only/deprecated; removed for GTK 4 |
| `gtk-cursor-blink` | `true` | `true` | Shared cursor behavior |
| `gtk-cursor-blink-time` | `1000` | `1000` | Shared cursor blink timing |
| `gtk-cursor-theme-name` | `DarkForest-Graphite` | `DarkForest-Graphite` | Bundled DarkForest-Graphite Xcursor theme (GPL-3.0-only, adapted from Graphite-cursors) managed by `kde-appearance` |
| `gtk-cursor-theme-size` | `24` | `24` | Shared cursor size |
| `gtk-decoration-layout` | `:minimize,maximize,close` | `:minimize,maximize,close` | Derived from KWin button order; semantic overlap with `kde-plasma` KWin keys |
| `gtk-enable-animations` | `true` | `true` | Shared behavior |
| `gtk-font-name` | `Google Sans,  10` | `Google Sans,  10` | Font file has no package owner; provenance/license unresolved |
| `gtk-icon-theme-name` | `Colloid-Green-Everforest-Dark` | `Colloid-Green-Everforest-Dark` | External `colloid-everforest-theme` package |
| `gtk-menu-images` | `true` | absent | GTK 3-only/deprecated; removed for GTK 4 |
| `gtk-modules` | `colorreload-gtk-module:window-decorations-gtk-module` | absent | GTK 3-only; modules supplied by `kde-gtk-config` package |
| `gtk-primary-button-warps-slider` | `true` | `true` | Shared behavior |
| `gtk-sound-theme-name` | `ocean` | `ocean` | External `ocean-sound-theme` package; non-visual sound preference |
| `gtk-theme-name` | `Breeze` | absent | GTK 4 effective theme currently comes from portal/GSettings on Wayland and XSettings on X11; absence matters for GTK 4 `settings.ini` fallback |
| `gtk-toolbar-style` | `3` | absent | GTK 3-only/deprecated; removed for GTK 4 |
| `gtk-xft-dpi` | `98304` | `98304` | 96 DPI × 1024; display/scale-derived machine state |

Not present in `settings.ini`: `gtk-sound-theme-name` is present as noted;
`gtk-error-bell` is not set by the user files (Breeze theme `settings.ini`
supplies `gtk-error-bell=0`); no `gtk-theme-name` in GTK 4.

### XSettings state (`xsettingsd.conf` and `dump_xsettings`)

`xsettingsd/xsettingsd.conf` contains these properties (exactly 452 bytes; string
values quoted, booleans encoded as `0`/`1`):

```text
Gdk/UnscaledDPI 98304
Gdk/WindowScalingFactor 1
Gtk/EnableAnimations 1
Gtk/DecorationLayout ":minimize,maximize,close"
Net/ThemeName "Breeze-Dark"
Gtk/PrimaryButtonWarpsSlider 1
Gtk/ToolbarStyle 3
Gtk/MenuImages 1
Gtk/ButtonImages 1
Net/CursorBlinkTime 1000
Net/CursorBlink 1
Gtk/CursorThemeSize 24
Gtk/CursorThemeName "DarkForest-Graphite"
Net/SoundThemeName "ocean"
Net/IconThemeName "Colloid-Green-Everforest-Dark"
Gtk/FontName "Google Sans,  10"
```

`dump_xsettings` against the running manager reports the same values. Note the
divergences between stores:

- XSettings reports `Net/ThemeName "Breeze-Dark"` while `settings.ini` and
  dconf/Gsettings report `Breeze`; with the dark preference, Breeze's
  `gtk-dark.css` imports the `Breeze-Dark` stylesheet, so both paths resolve to
  the dark Breeze variant, but the literal strings differ.
- XSettings reports `"Google Sans,  10"` (comma + two spaces); GSettings reports
  `'Google Sans  10'` (two spaces, no comma).
- XSettings includes machine scaling values (`Gdk/UnscaledDPI 98304`,
  `Gdk/WindowScalingFactor 1`); these are not portable appearance defaults.

### dconf / GSettings observed state

No `/etc/dconf/profile/user` exists and `/etc/dconf/db` has no configured
override entries; the user database is the binary `dconf/user`. The complete
read-only `dconf dump /` shows both appearance keys and unrelated private state.
Appearance-relevant keys observed (`gsettings list-recursively` and
`dconf read` agree):

| Schema / dconf path | Observed value | Classification |
|---|---|---|
| `org.gnome.desktop.interface` `/gtk-theme` | `'Breeze'` | GTK theme selection |
| `org.gnome.desktop.interface` `/icon-theme` | `'Colloid-Green-Everforest-Dark'` | Icon theme selection (external package) |
| `org.gnome.desktop.interface` `/cursor-theme` | `'DarkForest-Graphite'` | Cursor theme selection (bundled DarkForest Graphite, managed by `kde-appearance`) |
| `org.gnome.desktop.interface` `/cursor-size` | `24` | Cursor size |
| `org.gnome.desktop.interface` `/cursor-blink` | `true` | Cursor behavior |
| `org.gnome.desktop.interface` `/cursor-blink-time` | `1000` | Cursor timing |
| `org.gnome.desktop.interface` `/font-name` | `'Google Sans  10'` | UI font |
| `org.gnome.desktop.interface` `/document-font-name` | `'Google Sans  10'` | Document font (GNOME-facing key) |
| `org.gnome.desktop.interface` `/monospace-font-name` | `'Hack  10'` | Monospace font (external `ttf-hack`) |
| `org.gnome.desktop.interface` `/color-scheme` | `'prefer-dark'` | Dark preference |
| `org.gnome.desktop.interface` `/enable-animations` | `true` | Animation behavior |
| `org.gnome.desktop.interface` `/scaling-factor` | `uint32 1` | Machine/display state; exclude |
| `org.gnome.desktop.interface` `/text-scaling-factor` | `1.0` | Machine/display state; exclude |
| `org.gnome.desktop.interface` `/font-antialiasing` | `'grayscale'` | Font rendering; exclude |
| `org.gnome.desktop.interface` `/font-hinting` | `'slight'` | Font rendering; exclude |
| `org.gnome.desktop.interface` `/font-rendering` | `'automatic'` | Font rendering; exclude |
| `org.gnome.desktop.interface` `/font-rgba-order` | `'rgb'` | Font rendering; exclude |
| `org.gnome.desktop.interface` `/toolbar-style` | `'text'` | Schema/portal value; not user-set in dump |
| `org.gnome.desktop.wm.preferences` `/button-layout` | `':minimize,maximize,close'` | Derived from KWin button order |
| `org.gnome.desktop.sound` `/theme-name` | `'ocean'` | Non-visual sound theme |
| `org.gnome.desktop.interface` `/accent-color` | `'blue'` (schema value; KDE portal supplies Forest accent) | Not managed in dconf; KDE portal has precedence for appearance accent |
| `org.gnome.desktop.wm.preferences` `/theme` | `'Adwaita'` | GNOME window theme; not used by KWin/GTK |
| `org.gtk.settings.file-chooser` window state/size/columns, `org.gtk.settings.color-chooser` custom/selected colors | machine/private values | Hard exclusion |

Observed values in `org.gnome.desktop.interface` include additional
schema/default keys (`clock-*`, `toolkit-accessibility`, etc.) that are outside
GTK appearance scope.

### Effective GTK settings observed

Read-only GTK probes (no modifications) produced:

| Probe | Theme | Icon theme | Cursor theme | UI font | Dark preference / color scheme | Decoration layout |
|---|---|---|---|---|---|---|
| `gtk-query-settings` (Wayland/default backend) | `"Breeze"` | `"DarkForest-Colloid"` | `"DarkForest-Graphite"` | `"Google Sans  10"` | prefer-dark `TRUE` | `":minimize,maximize,close"` |
| `gtk4-query-settings` (Wayland/default backend) | `"Breeze"` | `"DarkForest-Colloid"` | `"DarkForest-Graphite"` | `"Google Sans  10"` | `GTK_INTERFACE_COLOR_SCHEME_DARK`, prefer-dark `TRUE` | `":minimize,maximize,close"` |
| `GDK_BACKEND=x11 gtk-query-settings` | `"Breeze-Dark"` | `"DarkForest-Colloid"` | `"DarkForest-Graphite"` | `"Google Sans,  10"` | prefer-dark `TRUE` | `":minimize,maximize,close"` |
| `GDK_BACKEND=x11 gtk4-query-settings` | `"Breeze-Dark"` | `"DarkForest-Colloid"` | `"DarkForest-Graphite"` | `"Google Sans,  10"` | `GTK_INTERFACE_COLOR_SCHEME_UNSUPPORTED`, prefer-dark `TRUE` | `":minimize,maximize,close"` |

Additional effective details:

- Both GTK 3 and GTK 4 Wayland probes report cursor blink `TRUE`, blink time
  `1000`, cursor size `24`, animations `TRUE`, primary-button-warps-slider
  `TRUE`, sound theme `"ocean"`, Xft DPI `98304`.
- GTK 3 Wayland additionally reports `gtk-modules: NULL` in the probe despite
  settings.ini `gtk-modules`; GTK 3 X11 reports `gtk-toolbar-style:
  GTK_TOOLBAR_BOTH_HORIZ`, `gtk-button-images: TRUE`, `gtk-menu-images: TRUE`,
  `gtk-modules: NULL` (probe output; module loading warnings were not judged).
- GTK 4 Wayland reports `gtk-interface-color-scheme:
  GTK_INTERFACE_COLOR_SCHEME_DARK`; GTK 4 X11 reports `UNSUPPORTED` for that
  4.24 portal-oriented property.
- GTK 4 `gtk4-query-settings --help` emitted no help text; the query binary was
  used read-only for effective values.

### Processes, portal, and service evidence

- `kded6` is running (`plasma-kded6.service`); read-only
  `org.kde.kded6.loadedModules` includes **`gtkconfig`**. The installed
  `kde-gtk-config` package contains the autoloaded/kded plugin
  `/usr/lib/qt6/plugins/kf6/kded/gtkconfig.so`; upstream `kded/gtkconfig.json`
  declares `"X-KDE-Kded-autoload": true`.
- `xsettingsd` (package `xsettingsd 1.0.4-2.1`, `BSD-3-Clause`) was observed
  running, parented/reparented to the systemd user manager and in the
  `plasma-kded6.service` cgroup; its config file and process start time match
  the 2026-12-27 01:54 synchronization. The distribution
  `/usr/lib/systemd/user/xsettingsd.service` is `static` and was reported
  inactive because `kde-gtk-config` starts/reloads `xsettingsd` directly via
  `QProcess::startDetached` / `SIGHUP`.
- Portal services active: `xdg-desktop-portal`, `xdg-desktop-portal-gtk`
  (`1.15.3-2.1`, `LGPL-2.0-or-later`), and `xdg-desktop-portal-kde`
  (`6.8.4-1.1`, `LGPL-2.0-or-later`). `/usr/share/xdg-desktop-portal/kde-portals.conf`
  selects `default=kde` and `org.freedesktop.impl.portal.Settings=kde;gtk;`.
- `org.freedesktop.portal.Settings` version is `2`. Read-only `ReadAll`
  returned:
  - `org.gnome.desktop.interface`, `org.gnome.desktop.wm.preferences`, and
    `org.gnome.desktop.sound` values matching dconf/GSettings;
  - `org.freedesktop.appearance`: `color-scheme` `uint32 1` (prefer-dark),
    `contrast` `uint32 0`, `reduced-motion` `uint32 0`, `accent-color`
    `(0.3490196, 0.4000000, 0.3137255)` ≈ `#596650` (Forest selection accent).
- Direct backend probes:
  - `org.freedesktop.impl.portal.desktop.kde` `Settings.ReadAll` returns
    `org.freedesktop.appearance` (color-scheme/accent/contrast/reduced-motion)
    derived from the KDE Forest color scheme;
  - `org.freedesktop.impl.portal.desktop.gtk` `Settings.ReadAll` returns
    `org.gnome.desktop.interface` (and a fallback `org.freedesktop.appearance`),
    backed by GSettings/dconf.
- A user `environment.d` drop-in supplies `GTK_USE_PORTAL=1` to the session and
  `kded6`.

### Installed GTK themes and metadata

| Theme / directory | Package | Version | License metadata | Files present | Active? | Assessment |
|---|---|---|---|---:|---|---|
| `/usr/share/themes/Breeze` | `breeze-gtk` | `6.8.4-1` | `LGPL-2.0-or-later` | 284 files, 1.6M | **Yes** (`Breeze`; dark variant via prefer-dark) | Complete GTK 3 + GTK 4 CSS (`gtk.css` ~212 KB GTK 3 / ~186 KB GTK 4), plus `gtk-dark.css` wrappers to `Breeze-Dark`; Breeze is the accepted widget theme and must not be assumed replaceable |
| `/usr/share/themes/Breeze-Dark` | `breeze-gtk` | `6.8.4-1` | `LGPL-2.0-or-later` | 281 files, 1.6M | Dark variant target | Complete GTK 3 + GTK 4 dark CSS; package description says GTK 2 and 3 but installed package includes GTK 4 CSS |
| `/usr/share/themes/adw-gtk3` | `adw-gtk-theme` | `6.5-1` | `LGPL-2.1-only` | 62 files, 1.3M | No | Unofficial GTK 3 port of libadwaita; GTK 4 dir has `gtk.css`/`gtk-dark.css` importing `libadwaita.css` and `libadwaita-tweaks.css`; installed but not selected |
| `/usr/share/themes/adw-gtk3-dark` | `adw-gtk-theme` | `6.5-1` | `LGPL-2.1-only` | 62 files, 1.3M | No | Dark variant of the above; installed but not selected |
| `/usr/share/themes/Default` | `gtk3` | `1:3.24.52-2.1` | `LGPL-2.1-or-later` | 1 file | No | GTK key theme only (`gtk-keys.css`), not a widget theme |
| `/usr/share/themes/Emacs` | `gtk3` | `1:3.24.52-2.1` | `LGPL-2.1-or-later` | 1 file | No | GTK key theme only (`gtk-keys.css`), not a widget theme |

No user-installed widget theme directories exist under `$HOME/.themes` or
`$HOME/.local/share/themes`. Therefore:

- Breeze is provided by an installed distribution package, is complete for
  both GTK 3 and GTK 4, and is already active; replacing it is unnecessary and
  is not proposed.
- `adw-gtk3`/`adw-gtk3-dark` are present only as an installed optional third
  party theme; they are not active and must not become a silent replacement.
- Breeze CSS uses suffixed named colors such as `@theme_bg_color_breeze` and
  `@theme_selected_bg_color_breeze` (69 distinct `*_breeze` named-color
  references per dark CSS), which is how the KDE Forest color scheme is
  injected through generated `colors.css`.
- Breeze package `/usr/share/themes/Breeze/settings.ini` and `Breeze-Dark`
  `settings.ini` set `gtk-cursor-theme-name=breeze_cursors`,
  `gtk-modules=colorreload-gtk-module`, `gtk-error-bell=0`; active user/system
  settings override the cursor/module values in practice.

### Icons, cursors, fonts, and sound themes

| Item | Observed source/package | Version | License metadata | Bundled/managed? | Notes |
|---|---|---|---|---|---|
| Colloid icon theme `Colloid-Green-Everforest-Dark` | `colloid-everforest-theme` (`/usr/share/icons/...`, package owner verified) | `2026.08.10-1` | `GPL-3.0-or-later` | No / No | External package; active icon-theme identifier; user-local overlay under `$HOME/.local/share/icons/Colloid-Green-Everforest-Dark` contains a symlinked `index.theme` and unowned `apps/scalable/org.kde.dolphin.svg` (machine-local, excluded) |
| DarkForest Graphite cursors `DarkForest-Graphite` | Adapted from vinceliuice/Graphite-cursors `0249b10b36d30746f08fcb925d456fedb3c54b9d` (KDE Store `1651517`), bundled in `themes/dark-forest/kde-appearance/cursors/DarkForest-Graphite/` | `2021-11-26` / source commit `0249b10` | `GPL-3.0-only` (upstream GNU GPL v3 `LICENSE`) | Yes / Yes (managed by `kde-appearance`) | Repository-managed cursor theme (47 Xcursor shapes + 71 alias symlinks + `index.theme` + upstream `LICENSE` + 142 repo-only adapted source inputs); other user cursors in `$HOME/.icons` excluded |
| `Google Sans` font | `/usr/share/fonts/TTF/GoogleSans-VariableFont_GRAD,opsz,wght.ttf` and `GoogleSansFlex.ttf`; no package owner reported | no package version | **Unresolved** (not package-owned; existing topbar licensing inventory records terms unverified) | No / No | Active GTK UI font `Google Sans`; must not be bundled or relicensed; fontconfig may substitute if absent |
| `Hack` font | `ttf-hack` (`/usr/share/fonts/TTF/Hack-*.ttf`) | `3.003-7` | `custom:ttf-hack` | No / No | Active GSettings monospace font `Hack`; package with its own custom license |
| `ocean` sound theme | `ocean-sound-theme` (`/usr/share/sounds/ocean`) | `6.8.4-1` | `LGPL-2.0-or-later` | No / No | External Plasma sound theme; non-visual; current GTK setting points to it |
| Other installed themes/icons/cursors (`Ant-Dark`, `Papirus-Dark`, `Tela`, `McMojave-circle`, `kora`, `buuf-icons-for-plasma`, `breeze`, `breeze-dark`, `Adwaita`, etc.) | various packages/user directories | observed | package-specific | No / No | Not active in active GTK keys except possibly fallback/inheritance; excluded from initial GTK scope |

`fc-match` resolves `Google Sans` to `GoogleSans-VariableFont_GRAD,opsz,wght.ttf`
and `Hack` to `Hack-Regular.ttf`; `pacman -Qo` reports no package owner for the
Google Sans files and `ttf-hack` for Hack.

### Other observed GTK CSS/overlay content and boundaries

- `gtk-3.0/gtk.css` (117 bytes): imports `serpantinum.css` and `colors.css`.
  `serpantinum.css` defines plain libadwaita-style named colors with saturated
  green surfaces (`window_bg_color #1c2821`, `headerbar_bg_color #202d25`,
  etc.), plus `theme_*` mappings; GTK 4's copy does not import it. No
  repository ownership, checksum provenance, or package ownership for
  `serpantinum.css` was found.
- `gtk-4.0/gtk.css` (562 bytes): starts with a Ghostty compact-tabs CSS block
  (`tabbar`/`tabbox`/`tab` selectors using `#282828`, `#D3C6AA`, `#A7C080`,
  `#3A423B`, `#4B565C`) followed by `@import 'colors.css';`. The Ghostty domain
  manages only `ghostty/config` and explicitly excludes GTK CSS overrides; this
  Ghostty styling currently has no DeskSetup owner.
- `colors.css` in both GTK dirs is byte-identical and generated by
  `kde-gtk-config` (`CustomCssEditor::modifyColorsCssFile`) from the KDE color
  scheme (`KColorScheme` in active/inactive/disabled groups); it uses
  `*_breeze` names and values corresponding to the active Forest KDE colors.
- `window_decorations.css` and `gtk-3.0/assets/*.svg` are generated/copied by
  `kde-gtk-config` (`CustomCssEditor::setCustomClientSideDecorations`) when the
  GTK theme is `Breeze`; the `window_decorations.css` hash equals the packaged
  `/usr/share/themes/Breeze/window_decorations.css`.
- `gtk-4.0/assets/` is present but empty (current daemon copy loop empties the
  temporary generation directory for the first GTK version before copying the
  second); it is not a portable asset.

## GTK 3 / GTK 4 configuration and precedence model

### GTK 3 model (installed GTK `3.24.52`)

- `GtkSettings` loads key files named `settings.ini` with section `[Settings]`
  in this order: GTK data prefix (`/usr/share/gtk-3.0/settings.ini`), system
  config (`/etc/gtk-3.0/settings.ini`), each `$XDG_CONFIG_DIRS/gtk-3.0/settings.ini`,
  then `$XDG_CONFIG_HOME/gtk-3.0/settings.ini` (user), followed by the active
  theme's `settings.ini` with theme source. Source precedence in
  `gtksettings.c` is `DEFAULT < THEME < XSETTING < APPLICATION`: an
  application `g_object_set()` value wins; XSettings overrides file/theme
  defaults; theme `settings.ini` is higher priority than user `settings.ini`
  for properties it provides.
- On X11/XWayland, `GdkScreen` obtains settings through the XSETTINGS manager
  (the running `xsettingsd`); properties exposed by XSettings override
  settings.ini/theme values. In the absence of an XSettings manager, GTK reads
  settings.ini defaults. `gtk-query-settings` under `GDK_BACKEND=x11` returned
  `Breeze-Dark` while settings.ini says `Breeze`.
- On Wayland, GTK 3's `GdkWaylandScreen` requests
  `org.freedesktop.portal.Settings.ReadAll` for `org.gnome.*` when
  `gdk_should_use_portal()` is true (session has `GTK_USE_PORTAL=1`); on portal
  failure it falls back to `GSettings` (`org.gnome.desktop.*`), and logs
  "Settings portal not found" when the session bus is unavailable. The probe
  under Wayland returned portal/GSettings values (`Breeze`, Colloid icon/cursor,
  `Google Sans`), while an isolated no-portal Wayland probe fell back to
  GSettings defaults for portal-backed keys rather than honoring the isolated
  `settings.ini` theme/font/icon (only unprovided values such as
  `gtk-application-prefer-dark-theme=true` remained from the isolated file).
- CSS: GTK loads theme `gtk-3.0/gtk.css`/`gtk-dark.css`; user
  `$XDG_CONFIG_HOME/gtk-3.0/gtk.css` is loaded as user CSS; `@import`
  statements resolve relative files such as `colors.css` and
  `serpantinum.css`. GTK 3 also loads `gtk-modules` named in settings.ini;
  current values reference modules installed under `/usr/lib/gtk-3.0/modules`
  by `kde-gtk-config`.
- GTK 3 supports legacy properties that GTK 4 removed, including
  `gtk-button-images`, `gtk-menu-images`, `gtk-toolbar-style`, `gtk-modules`,
  and other deprecated GTK 3 settings.

### GTK 4 model (installed GTK `4.24.2`)

- Official `GtkSettings` documentation states: on Wayland, settings are
  obtained via the settings portal part of the Linux desktop APIs; on X11
  through an XSETTINGS manager; in the absence of these sharing mechanisms,
  GTK reads `settings.ini` key files in `/etc/gtk-4.0`,
  `$XDG_CONFIG_DIRS/gtk-4.0`, and `$XDG_CONFIG_HOME/gtk-4.0` (plus theme
  `settings.ini`). Applications can override with `g_object_set()`.
- Observed: `gtk4-query-settings` on Wayland returned `Breeze` and portal/GSettings
  values; with `GDK_BACKEND=x11` returned `Breeze-Dark` and XSettings values;
  with an isolated `XDG_CONFIG_HOME`, no D-Bus session, and a test
  `gtk-4.0/settings.ini` it honored the isolated file's engine (`adw-gtk3-dark`,
  `Hack 12`, `Adwaita` icon, prefer-dark `FALSE`), confirming the documented
  settings.ini fallback when the portal is unavailable.
- GTK 4 removed `gtk-button-images`, `gtk-menu-images`, `gtk-toolbar-style`,
  and `gtk-modules` from `GtkSettings`; installed `kde-gtk-config` includes a
  `remove_deprecated_gtk4_option_v2` KDE config-update helper for this reason.
  Installed `gtk-4.0/settings.ini` correctly omits those GTK 3-only keys.
- GTK 4.20+ adds `gtk-interface-color-scheme`, `gtk-interface-contrast`,
  `gtk-interface-reduced-motion`, and `gtk-accent-color`; GTK 4.24 observes
  portal dark/accent values (`GTK_INTERFACE_COLOR_SCHEME_DARK`; accent from
  `org.freedesktop.appearance`). `gtk-application-prefer-dark-theme` is
  deprecated in GTK 4.20 but still observed active.
- GTK 4 has no `gtk-modules` loading equivalent; `gtk-theme-name` still exists
  and loads a theme's `gtk-4.0/gtk.css`, but current `gtk-4.0/settings.ini`
  does not include `gtk-theme-name`; on the live session the theme is supplied
  by portal/GSettings (Wayland) or XSettings (X11), not by settings.ini.
- Libadwaita applications use libadwaita's own Adwaita stylesheet resource and
  follow system dark/accent/high-contrast appearance (official libadwaita
  Styles & Appearance documentation), not arbitrary GTK theme CSS as plain GTK
  apps do. `adw-gtk3` supplies `libadwaita.css`/`libadwaita-tweaks.css` for GTK 4
  import, but it is not active and is not assumed as a replacement.

### Precedence and runtime consumer summary

| Consumer / session | Primary appearance source | Other layers | Observed consequence |
|---|---|---|---|
| GTK 3 on Wayland | `org.freedesktop.portal.Settings` → `org.gnome.desktop.*` from GTK portal backend (GSettings/dconf); `org.freedesktop.appearance` from KDE portal backend for dark/accent | settings.ini/theme fallback; application overrides | `Breeze`, `DarkForest-Colloid` icon (inheriting `Colloid-Green-Everforest-Dark`), `DarkForest-Graphite` cursor, `Google Sans`; dark via KDE portal; settings.ini is not authoritative for portal-backed keys |
| GTK 4 on Wayland | settings portal (same backend split), with settings.ini fallback if portal absent | theme CSS; application overrides; libadwaita own stylesheet | `Breeze` theme/font/icon/cursor from GSettings; dark/accent from KDE Forest portal; GTK 4 `gtk-theme-name` absent from settings.ini |
| GTK 3/4 on X11/XWayland | `xsettingsd` XSETTINGS (`xsettingsd.conf`) | settings.ini/theme for keys not in XSettings; application overrides | `Breeze-Dark`, `Google Sans,  10`, `DarkForest-Colloid` icon, `DarkForest-Graphite` cursor; values differ literally from Wayland |
| Libadwaita/Flatpak/portal-using apps | settings portal; libadwaita Adwaita stylesheet; GSettings/dconf and host portal | app-specific overrides; Flatpak sandbox visibility of host fonts/themes/icons | GTK widget theme selection is not a uniform override for libadwaita apps; portal is decisive on Wayland |
| `xsettingsd` | reads `xsettingsd.conf`, publishes XSETTINGS selection | reloaded via SIGHUP or restarted by `kde-gtk-config` | Only X11/XWayland GTK consumers see these values |
| dconf/GSettings | `$HOME/.config/dconf/user` user database | portal-gtk backend reads it; direct `gsettings` clients | Stores both appearance keys and private file-chooser state; must manage keys, never whole DB |

## KDE `kde-gtk-config` ownership and behavior (key finding)

Installed package: `kde-gtk-config 6.8.4-1.1` (`LGPL-2.0-or-later`,
`https://kde.org/plasma-desktop/`), kded plugin `gtkconfig.so` autoloaded and
observed loaded in `kded6`. Upstream `6.8.4` source inspected read-only
(`kded/gtkconfig.cpp`, `kded/config_editor/{settings_ini,xsettings,gsettings,
custom_css,utils}.cpp`, `kded/configvalueprovider.cpp`). On construction it
calls `applyAllSettings()` and watches `kdeglobals`, `kwinrc`, `kcminputrc`, and
`breezerc` for changes.

Mapping from KDE-owned source keys to GTK state written by the daemon:

| KDE source key/change | GTK files / keys written |
|---|---|
| `kdeglobals [General] font` / `fixed` | `gtk-3.0/settings.ini` and `gtk-4.0/settings.ini` `gtk-font-name`; GSettings `org.gnome.desktop.interface`: `font-name`, `document-font-name`, `monospace-font-name`; `xsettingsd.conf`: `Gtk/FontName` |
| `kdeglobals [Icons] Theme` | settings.ini `gtk-icon-theme-name`; GSettings `icon-theme`; XSettings `Net/IconThemeName` |
| `kcminputrc [Mouse] cursorTheme` / `cursorSize` | settings.ini `gtk-cursor-theme-name` / `gtk-cursor-theme-size`; GSettings `cursor-theme` / `cursor-size`; XSettings `Gtk/CursorThemeName` / `Gtk/CursorThemeSize` |
| `kdeglobals [Sounds] Theme` / `Enable` | settings.ini/GSettings/XSettings sound theme and event sounds keys |
| `kdeglobals [KDE] ShowIconsOnPushButtons`, `ShowIconsInMenuItems`, `Toolbar style ToolButtonStyle`, `AnimationDurationFactor`, `DoubleClickInterval`, `CursorBlinkRate`, `ScrollbarLeftClickNavigatesByPage` | settings.ini (GTK 3-only keys for button/menu/toolbar), GSettings where mapped, XSettings keys; GTK 4-only applicable settings |
| `kdeglobals [Colors:Window] BackgroundNormal` heuristic + `[General] ColorScheme` / `AccentColor` | settings.ini `gtk-application-prefer-dark-theme`; GSettings `color-scheme` (`prefer-dark`/`prefer-light`); XSettings `Net/ThemeName` (dark variant folder lookup, producing `Breeze-Dark`); invokes color CSS update |
| `kdeglobals [General] ColorScheme` / `AccentColor` (color set) | Appends `@import 'colors.css';` to both `gtk-3.0/gtk.css` and `gtk-4.0/gtk.css`; rewrites both `colors.css` with 60+ `*_breeze` color definitions; adds `colorreload-gtk-module` to GTK 3 `gtk-modules` |
| `kwinrc [org.kde.kdecoration2] ButtonsOnLeft` / `ButtonsOnRight` | settings.ini `gtk-decoration-layout`; GSettings `org.gnome.desktop.wm.preferences button-layout`; XSettings `Gtk/DecorationLayout` |
| `kwinrc [org.kde.kdecoration2] theme` / Breeze settings (Breeze GTK only) | Copies `/usr/share/themes/Breeze/window_decorations.css` to both GTK config dirs; generates/copies titlebutton SVGs to `gtk-3.0/assets`; adds `window-decorations-gtk-module` to GTK 3 `gtk-modules`; removes window-decoration CSS if theme is not `Breeze` |
| `kdeglobals [KDE] LookAndFeelPackage` (global theme) | Re-applies all of the above (`applyAllSettings`) |
| D-Bus `org.kde.GtkConfig.setGtkTheme(name)` (from Plasma style KCM) | settings.ini `gtk-theme-name`; GSettings `gtk-theme`; XSettings `Net/ThemeName`; GTK 2 theme; window decorations appearance |
| X11 scaling (`Xwayland` scale / KScreen scale) | settings.ini/GSettings/XSettings scaling and DPI values (`Gdk/WindowScalingFactor`, `Gdk/UnscaledDPI`, `gtk-xft-dpi`, etc.) |

The daemon also starts `xsettingsd` when absent and sends `SIGHUP` on changes.
It writes whole properties into `settings.ini` through `KSharedConfig`
(observed mode `600`), rewrites `colors.css`/`window_decorations.css`/`assets`,
and appends only the `colors.css` import to existing `gtk.css` user content.

Consequences for a GTK DeskSetup domain:

1. The current GTK state is **derived state owned by KDE sync**, not an
   independent configuration island. Any DeskSetup GTK domain that edits
   `gtk-3.0/settings.ini`, `gtk-4.0/settings.ini`, `xsettingsd.conf`,
   `colors.css`, `window_decorations.css`, `gtk.css`, or the same GSettings keys
   while `kde-gtk-config` remains active has a **_competing writer_**. The
   next KDE settings change, session start, or LookAndFeel change can overwrite
   or conflict with managed content.
2. KDE Appearance already owns the KDE-side inputs for icon theme (`kdeglobals
   [Icons] Theme`), cursor theme (`kcminputrc [Mouse] cursorTheme`), and Forest
   color scheme (`kdeglobals [General] ColorScheme`). KDE Plasma owns the KWin
   button-order keys. The current GTK icon/cursor/decoration values are
   propagated from those keys by the daemon; duplicating them in a separate
   domain without disabling that writer introduces drift by design.
3. `gtk.css` is a hybrid: KDE daemon appends generated import, while existing
   user content includes legacy `serpantinum.css` and Ghostty compact-tab
   styling. Whole-file management would either destroy user/other-domain
   content or require ownership coordination.
4. Breeze's current Forest appearance depends on daemon-generated `colors.css`
   derived from `Forest.colors`. A static managed `colors.css` would duplicate
   color values owned by KDE Appearance and drift on future color-scheme changes.

## Existing DeskSetup domain overlap analysis

| Existing domain | Owned paths/keys relevant to GTK | Overlap / separation finding |
|---|---|---|
| `kde-appearance` (`themes/dark-forest/kde-appearance/manifest.json`) | 105 regular files and 76 alias symlinks under data root (`color-schemes/Forest.colors`, `aurorae/themes/DarkForest/...`, `plasma/desktoptheme/DarkForest/...`, `icons/DarkForest-Graphite/...`, `icons/DarkForest-Colloid/...`) plus 142 repo-only cursor source inputs, and 5 config keys: `kdeglobals [General] ColorScheme=Forest`, `kdeglobals [Icons] Theme=DarkForest-Colloid` (inheriting `Colloid-Green-Everforest-Dark`), `kcminputrc [Mouse] cursorTheme=DarkForest-Graphite`, `kwinrc [org.kde.kdecoration2] library/theme`; original DarkForest Plasma Style package under `plasma/desktoptheme/DarkForest` (palette-aware, no `colors` file) | **No path/key collision** with GTK file paths or dconf paths. **Semantic dependency**: KDE input keys feed `kde-gtk-config` which writes GTK icon/cursor/color/decoration state; the Colloid base icon package is an external prerequisite while the GPL-3.0-only DarkForest-Graphite cursor theme (with upstream GNU GPL v3 `LICENSE` and complete adapted source) and nine reviewed GPL-derived DarkForest-Colloid overlay SVGs are bundled/managed by KDE Appearance. GTK domain must never edit these KDE keys/files; KDE Appearance remains KDE-side owner. If a separate GTK domain is created, it must reference the same prerequisites without copying GTK-derived assets and report mismatch as informational/explicit drift, not silently synchronize KDE files. |
| `kde-plasma` (`configurations/kde-plasma/resources/manifest.json`) | 8 managed KWin scripted effect files: 3 original MIT `darkforestgeometry` files and 5 close-only modified-upstream GPL-2.0-or-later `scale` override files including `LICENSE`; 24 keys: `kwinrc [Plugins]` restrained window motion flags with `darkforestgeometryEnabled=true` and Magic Lamp/Squash/Glide/Wobbly disabled, `kwinrc [Effect-scale]` (`Duration=200`, `CloseDuration=180`, `InScale=0.94`, `OutScale=0.975`), `[Effect-darkforestgeometry]` and `[Effect-slide]` supported options; `kwinrc [org.kde.kdecoration2] BorderSize`, `BorderSizeAuto`, `ButtonsOnLeft=` (empty), `ButtonsOnRight=IAX`; `plasmarc [Theme] name=DarkForest` | **No path collision.** Semantic overlap: KDE Plasma owns KWin button order/decoration keys, which `kde-gtk-config` translates into GTK `gtk-decoration-layout`/`button-layout`/`Gtk/DecorationLayout`. GTK domain must not edit `kwinrc`; if it manages GTK decoration layout it must document independent ownership and potential drift versus KWin. |
| `dolphin` | 4 files under data root (`applications/org.kde.dolphin.desktop`, launcher, `dolphin/forest.qss`, `icons/hicolor/scalable/apps/dark-forest-dolphin.svg`) and 24 keys in `dolphinrc` | **No path/key collision.** User-local `icons/Colloid-Green-Everforest-Dark/apps/scalable/org.kde.dolphin.svg` is an unowned machine-local overlay, not the Dolphin domain's hicolor asset; GTK/icon-theme domain must exclude it. |
| `ghostty` | `ghostty/config` (one config-root file), alternate `ghostty/config.ghostty` read-only conflict check, `ghostty/config.backup` preserved | **No path/key collision.** Semantic boundary: `gtk-4.0/gtk.css` currently contains Ghostty compact-tab rules; Ghostty docs explicitly exclude GTK runtime/CSS files. A GTK domain owning `gtk-4.0/gtk.css` would touch Ghostty appearance currently unowned by Ghostty domain; initial proposal excludes it / defers coordination. |
| `topbar` | Data/state/repo/tool tree under Top Bar; no GTK config files/keys | **No overlap.** Top Bar source/privacy scan also applies to new GTK docs/tests (no personal absolute paths, UUIDs, panel/applet IDs, private runtime state). |
| `dock` | User lib plugin + scoped systemd drop-in; no GTK config | **No overlap.** |

Existing CLI registry has six domains and no placeholder GTK domain; this audit
does not register one.

## Theme and resource provenance, licensing, and portability

### Provenance and licensing inventory

| Resource / package | Version observed | License metadata (package/evidence) | Upstream / provenance | Bundled / managed assets | Domain responsibility |
|---|---:|---|---|---|---|
| DeskSetup audit/docs | HEAD `c01d82b` | Repository `MIT` | Original project documentation | Docs only; no GTK assets | MIT; no third-party content copied |
| `breeze-gtk` (Breeze, Breeze-Dark GTK 3/4 themes) | `6.8.4-1` | `LGPL-2.0-or-later` | KDE Plasma desktop (`https://kde.org/plasma-desktop/`) | No / No | External widget theme prerequisite; never bundle or relicense |
| `gtk3` / `gtk4` toolkits | `1:3.24.52-2.1` / `1:4.24.2-1.1` | `LGPL-2.1-or-later` | `https://www.gtk.org/` | No / No | Runtime prerequisite; no install |
| `libadwaita` | `1:1.10.0-1.1` | `LGPL-2.1-or-later` | GNOME libadwaita | No / No | Runtime for GTK 4/libadwaita apps; not theme-managed |
| `libhandy` | `1.8.3-3.1` | `LGPL-2.1-or-later` | GNOME libhandy | No / No | Installed GTK 3 helper; not managed |
| `kde-gtk-config` | `6.8.4-1.1` | `LGPL-2.0-or-later` | KDE Plasma desktop | No / No | Provides active sync daemon and GTK 3 modules; competing writer unless disabled/coordinated |
| `xsettingsd` | `1.0.4-2.1` | `BSD-3-Clause` | `https://codeberg.org/derat/xsettingsd` | No / No | XSETTINGS daemon prerequisite if XSettings keys are managed; do not restart automatically |
| `dconf` | `51.0-1.1` | `LGPL-2.1-or-later` | GNOME dconf | No / No | GSettings backend prerequisite; selected keys only |
| `gsettings-desktop-schemas` | `51.0-1` | `LGPL-2.1-or-later` | GNOME gsettings-desktop-schemas | No / No | Schema prerequisite; no schema copied |
| `xdg-desktop-portal` | `1.22.2-1.1` | `LGPL-2.1-or-later` | flatpak/xdg-desktop-portal | No / No | Wayland settings portal runtime |
| `xdg-desktop-portal-gtk` | `1.15.3-2.1` | `LGPL-2.0-or-later` | flatpak/xdg-desktop-portal-gtk | No / No | Serves `org.gnome.desktop.*` settings from GSettings/dconf |
| `xdg-desktop-portal-kde` | `6.8.4-1.1` | `LGPL-2.0-or-later` | KDE Plasma desktop | No / No | Serves `org.freedesktop.appearance` from KDE color scheme |
| `colloid-everforest-theme` | `2026.08.10-1` | `GPL-3.0-or-later` | `https://github.com/vinceliuice/Colloid-icon-theme` | No / No | External icon theme prerequisite; selection identifier only; managed with KDE Appearance; no assets bundled |
| `graphite-dark-forest-cursors` | source commit `0249b10` / KDE Store `1651517` | `GPL-3.0-only` (upstream `LICENSE` GNU GPL v3) | `https://github.com/vinceliuice/Graphite-cursors` | Yes / Yes | Bundled Dark Forest-adapted Graphite dark Xcursor resources (47 shapes, 71 aliases, `index.theme`, upstream `LICENSE`, 142 repo-only adapted source inputs) managed by `kde-appearance`; other variants excluded |
| `adw-gtk-theme` (`adw-gtk3`, `adw-gtk3-dark`) | `6.5-1` | `LGPL-2.1-only` | `https://github.com/lassekongo83/adw-gtk3` | No / No | Installed but inactive optional alternative; not selected; no theme replacement proposed |
| `ocean-sound-theme` | `6.8.4-1` | `LGPL-2.0-or-later` | KDE Plasma desktop | No / No | External non-visual sound theme; excluded from initial visual scope |
| `ttf-hack` (Hack) | `3.003-7` | `custom:ttf-hack` | `https://sourcefoundry.org/hack/` | No / No | External monospace font prerequisite; no font files bundled |
| Google Sans font | no package owner | **Unresolved / unverified** (existing `docs/topbar-licensing.md`/inventory records system asset, terms unverified) | `/usr/share/fonts/TTF/...` locally installed; no package owner reported | No / No | External font prerequisite with unresolved provenance/license; never bundle; fontconfig fallback if absent |
| Legacy `serpantinum.css` (GTK 3/4 copies) | no package version | **Unresolved** (no package owner, no embedded provenance found) | user config only; not in repository | No / No | Excluded; do not copy into public defaults |
| Generated GTK CSS/assets (`colors.css`, `window_decorations.css`, `gtk-3.0/assets/`) | generated at runtime | Derived from KDE color scheme/KWin/Breeze package; repository has no license claim | `kde-gtk-config` output; Breeze resource copy | No / No | Exclude as generated derived state; do not treat as original project assets |
| `breeze-icons`, `adwaita-icon-theme`, `adwaita-cursors`, `adwaita-fonts` | installed | `LGPL-3.0-or-later`/`LGPL-2.1-only`, `CC-BY-SA-3.0 OR LGPL-3.0-only`, `OFL-1.1` | respective upstream | No / No | Runtime fallback/external assets; not actively selected GTK theme/key resources; no bundle |

### Portability assessment

- **Breeze as widget theme**: complete installed GTK 3 + GTK 4 theme with
  `Breeze`/`Breeze-Dark` variants; stays an external prerequisite. No repository
  theme files should be created or bundled; no theme replacement is proposed.
  Forest tinting currently comes from KDE's generated `colors.css`; a static
  portable copy would duplicate KDE Appearance-owned `Forest.colors` semantics
  and requires explicit ownership/design decision.
- **Icons/cursors**: selections are identifier strings referencing external
  GPL packages already used by KDE Appearance. No asset trees belong in the
  repository; user-local overlays are machine state.
- **Fonts**: `Google Sans` is referenced by the current UI setting but has no
  package owner and unresolved license; `Hack` is package-owned with custom
  license. A domain must reference font names/fallbacks and check availability
  without installing or bundling fonts. Because font terms are unresolved,
  exact visual parity on a clean machine is not guaranteed by repository
  defaults alone.
- **CSS**: current `gtk.css`/`colors.css`/`window_decorations.css`/`serpantinum.css`
  are not portable repository assets as-is. `colors.css`/decorations are
  generated from KDE state; `serpantinum.css` has unresolved provenance and
  saturated green surfaces that do not match the stated neutral dark forest
  direction; `gtk.css` mixes legacy, generated, and Ghostty-specific content.
  No CSS asset should be bundled until provenance and a reviewed neutral visual
  specification are accepted.
- **Machine/private values** that must never enter public defaults: display
  scale/DPI (`gtk-xft-dpi`, `Gdk/UnscaledDPI`, `Gdk/WindowScalingFactor`,
  `scaling-factor`, `text-scaling-factor`), font antialiasing/hinting/RGBA/order
  if treated as machine rendering state, `org.gtk.settings.file-chooser`
  geometry/columns/hidden-file state, color-chooser custom/selected colors,
  `gtk-3.0/bookmarks`, session/environment drop-ins, user cursor/icon/theme
  directories, generated assets, and any full live config/dconf copy.

### GTK 3 / GTK 4 differences and application limitations

- GTK 3-only properties (`gtk-button-images`, `gtk-menu-images`,
  `gtk-toolbar-style`, `gtk-modules`, and other deprecated properties) have no
  GTK 4 effect; GTK 4 removed them and KDE ships a cleanup updater. A GTK
  domain must maintain separate key sets for GTK 3 and GTK 4 or explicitly mark
  per-version applicability.
- GTK 4 dark preference is moving toward `gtk-interface-color-scheme`/portal
  appearance; `gtk-application-prefer-dark-theme` is deprecated since GTK 4.20
  although still observed on 4.24. GTK 4 accent color follows portal/KDE
  appearance (`#596650` observed) when available.
- `gtk-theme-name` is supported by GTK 4 properties but current GTK 4
  `settings.ini` omits it; Wayland currently gets theme from portal/GSettings
  and X11 from XSettings. A portable fallback should explicitly define it for
  both GTK versions, but that is a behavior/acceptance decision.
- Libadwaita apps use libadwaita's own stylesheet and system appearance
  (dark/accent/high-contrast); they are not made to match arbitrary GTK widget
  themes by `gtk-theme-name`. Flatpak/portal apps see host portal/GSettings and
  system font/icon/cursor availability according to sandbox exports; no
  sandbox export or portal configuration should be managed by this domain.
- XWayland/X11 clients see XSETTINGS (`xsettingsd`) values that differ from
  Wayland portal/GSettings values (e.g. `Breeze-Dark` vs `Breeze`,
  `Google Sans,  10` vs `Google Sans  10`); both paths must be considered for
  complete appearance parity or documented as separate consumers.
- GTK 3 modules (`colorreload-gtk-module`, `window-decorations-gtk-module`) load
  native modules from `kde-gtk-config`; GTK 4 has no equivalent. Appearance
  integration on X11 may show module warnings if packages are unavailable.
- `serpantinum.css` legacy CSS still imported by GTK 3 `gtk.css` defines plain
  named colors with saturated green surfaces; GTK 4 does not import it. Its
  actual visual effect on Breeze-widget apps (which reference `*_breeze` names)
  was not visually validated; it must not be assumed inert or copied into
  public defaults.

## Explicit exclusions and privacy boundaries

Hard exclusions for any future GTK domain and for this audit:

- **Never copy, commit, back up whole, or fixture**:
  - `gtk-3.0/bookmarks` or similar GTK file-chooser places/bookmarks;
  - the full binary `dconf/user` database;
  - private dconf keys (`org.gtk.settings.file-chooser` window size, position,
    column widths, hidden-file state; `org.gtk.settings.color-chooser`
    custom/selected colors; any other schema outside reviewed appearance keys);
  - personal `environment.d` drop-ins or session environment files (including
    the drop-in that sets `GTK_USE_PORTAL=1`);
  - `serpantinum.css` (unresolved provenance) and user-specific CSS/assets;
  - generated `colors.css`, `window_decorations.css`, `gtk-3.0/assets/`,
    `gtk-4.0/assets/` runtime copies;
  - user-local icon overlays (`icons/Colloid-Green-Everforest-Dark/...`),
    user cursor/icon/theme directories, wallpaper/font/package asset trees;
  - full live `settings.ini`/`gtk.css` copies, user paths, UUIDs, panel/applet
    identifiers, session state, shell/terminal/editor configuration.
- **Never manage or modify**: KDE `kdeglobals`/`kcminputrc`/`kwinrc`/
  `plasmarc`/`Forest.colors`/Aurorae assets (owned by KDE Appearance/KDE
  Plasma), Dolphin/QSS/icon assets, Ghostty config/config.ghostty/backup,
  Top Bar, dock plugin/systemd drop-ins, Qt/Kvantum settings, fonts/packages,
  GTK/Fontconfig/system font files, compositor, portals, or system services.
- **No automatic actions**: no package install/removal, no system or user
  service restart, no `kded6` module disabling, no `xsettingsd` restart, no
  portal restart, no app restart, no live GTK/KDE setting changes.
- **No attribution invention**: do not extract/invent named theme attribution or
  relicense Breeze, Colloid, `adw-gtk3`, fonts, KDE, GTK, or `serpantinum.css`.
  Do not include unverified third-party assets in repository resources.
- **Privacy in repository docs/tests**: use placeholders (`~`, `<config-root>`),
  observed package versions, public upstream URLs, and hashes of reviewed files;
  never include personal absolute paths, UUIDs, bookmarks, window geometry, or
  private dconf values.

## Risks, unresolved questions, and limitations

| Risk / unresolved question | Evidence / impact | Needed resolution |
|---|---|---|
| Active competing writer `kde-gtk-config` | `gtkconfig` loaded in `kded6`; autoload true; writes settings.ini, GSettings/dconf, xsettingsd.conf, colors.css, window decorations, gtk.css import on startup and KDE config changes | Explicit ownership decision: either disable/coordinate KDE GTK sync (external service state) and verify no KDE Appearance propagation is desired, or keep GTK appearance as derived KDE state and do not create an independent domain |
| Breeze Forest colors derived from KDE `Forest.colors` | Generated `colors.css` contains `*_breeze` values from KDE color scheme; static duplication would drift | Decide whether GTK domain excludes `colors.css`/color management (relying on Breeze+KDE color or external) or takes ownership of a reviewed neutral palette with generation/ownership rules |
| Legacy CSS provenance | `serpantinum.css` no package owner/origin; green surfaces conflict with stated neutral direction; GTK 3 imports it, GTK 4 does not | Provenance/license review and explicit cleanup/acceptance decision; no copy into public defaults |
| Font provenance | Google Sans has no package owner; license terms unverified in existing topbar licensing docs | Decide whether unresolved external font prerequisite is acceptable with fontconfig fallback, or select a reviewed package-owned font alternative |
| Ghostty CSS boundary | `gtk-4.0/gtk.css` contains Ghostty compact-tab rules; Ghostty domain explicitly excludes GTK CSS | Decide ownership: keep `gtk.css` unmanaged, create a coordinated reviewed CSS resource, or assign snippet to Ghostty domain later |
| XSettings vs portal divergence | X11 GTK probes show `Breeze-Dark`/`Google Sans,  10`; Wayland probes show `Breeze`/`Google Sans  10`; xsettingsd is started/reloaded by kded gtkconfig | Decide managed XSettings key policy and whether `xsettingsd` lifecycle is external prerequisite/manual reload; avoid automatic process control |
| GTK 4 fallback gap | Live `gtk-4.0/settings.ini` has no `gtk-theme-name`; effective theme comes from portal/XSettings; isolated fallback test used custom settings.ini | Decide whether proposed domain writes `gtk-theme-name=Breeze` into GTK 4 settings.ini for deterministic fallback and accept that change |
| `managed_resources` lacks XSettings/dconf backends | Existing shared lifecycle supports static files and INI single-line keys; XSettings is flat key/value with quoted strings; dconf is typed binary via GSettings/dconf | Approve a carefully isolated extension with new manifest key types, transaction/rollback/backup support, and tests using isolated DBus/dconf profiles; do not dump whole dconf DB |
| `GTK_USE_PORTAL=1` environment dependency | Set via a user `environment.d` drop-in; affects whether Wayland GTK uses portal vs GSettings/XSettings | Decide whether portal usage is external session prerequisite/environment assumption; do not manage personal environment drop-in |
| Libadwaita/app-specific limitations | Libadwaita uses own stylesheet/system appearance; arbitrary GTK theme not universal; Flatpak/portal sandbox differences | Document accepted limitations; no guarantee of uniform widget theming across all apps |
| Manual visual validation absent | Audit was strictly read-only; no GUI visual acceptance; current `serpantinum.css`/Breeze/Forest interaction not judged manually | Later manual acceptance checklist after any approved implementation; do not claim visual parity from static evidence alone |
| Audit scope limitations | Observed on one CachyOS/Plasma 6.8.4/GTK 3.24/4.24 machine; no full application-by-application rendering matrix; upstream KDE/GTK source inspected read-only for version 6.8.4/3.24.52; package versions dated 2026-12-28; no live state modified | Revalidate versions/targets on deployment machine; update audit if package versions change |

## Proposed GTK appearance domain design

This is a **conditional design**, not implemented in Milestone 11. It fits
existing DeskSetup conventions (explicit canonical manifest, shared lifecycle,
dry-run, adoption, backup/restore/recover, isolated tests) but must not be
implemented until the ownership and provenance decisions in
[Recommendation and decision gates](#recommendation-and-decision-gates) are
made.

### Identity, scope, and hard precondition

- Candidate domain id: `gtk-appearance`.
- Canonical resource root: `configurations/gtk-appearance/`.
Canonical manifest path: `configurations/gtk-appearance/resources/manifest.json`.
- Scope: reviewed GTK 3/GTK 4 appearance selection and behavior keys in
  GTK-native stores; preserves Breeze as the external widget theme; no theme,
  font, icon, cursor, or CSS assets bundled; no theme replacement; no changes to
  KDE/Qt/Kvantum/shell/terminal/other domains.
- **Hard precondition / external conflict guard**: the KDE GTK synchronization
  service (`kde-gtk-config` kded module `gtkconfig` / D-Bus
  `org.kde.GtkConfig`) must be inactive. The domain must detect the active
  service read-only and report a hard conflict in `status` and block
  `install`/`update` (and dry-run conflict plan) unless the user has explicitly
  disabled it outside DeskSetup. The domain must never unload/disable the kded
  module, modify `kded5rc`/`kded6rc` or KDE config, restart `kded6`, or
  silently race it. If the service remains required/active, do not implement a
  separate GTK domain.
- Missing theme/font/icon/cursor/module/command prerequisites are reported by
  `status`/validation; never installed automatically by the domain.
- Runtime activation (app restart, `xsettingsd` reload/restart, logout/login) is
  explicit manual post-deployment action; the domain never restarts services or
  apps.

### Candidate managed key-bearing files and exact setting keys

No managed static asset files are proposed initially (`files: []`). The
domain edits only reviewed single-line keys in existing config files/providers;
all unrelated content and unknown keys are preserved.

#### 1. GTK `settings.ini` keys (existing `managed_resources` INI key model)

GTK 3 — `<config-root>/gtk-3.0/settings.ini`, group `Settings`:

| Key | Proposed canonical value | Role / prerequisite |
|---|---|---|
| `gtk-theme-name` | `Breeze` | External `breeze-gtk` theme selection; not replaced |
| `gtk-application-prefer-dark-theme` | `true` | Accepted dark Breeze variant preference |
| `gtk-icon-theme-name` | `Colloid-Green-Everforest-Dark` | Base Colloid selection (KDE key now points to `DarkForest-Colloid` overlay inheriting it; GTK settings unchanged pending daemon reload) |
| `gtk-cursor-theme-name` | `DarkForest-Graphite` | Bundled DarkForest Graphite selection; managed with KDE Appearance |
| `gtk-cursor-theme-size` | `24` | Accepted cursor size |
| `gtk-cursor-blink` | `true` | Accepted cursor behavior |
| `gtk-cursor-blink-time` | `1000` | Accepted cursor blink timing |
| `gtk-font-name` | `Google Sans, 10` | Canonical accepted font family/size; current live spacing `Google Sans,  10`; external font prerequisite with unresolved license |
| `gtk-enable-animations` | `true` | Accepted animation behavior |
| `gtk-decoration-layout` | `:minimize,maximize,close` | Accepted titlebar layout; semantic overlap with KDE Plasma KWin button keys |
| `gtk-primary-button-warps-slider` | `true` | Accepted GTK behavior |
| `gtk-button-images` | `true` | GTK 3-only accepted setting |
| `gtk-menu-images` | `true` | GTK 3-only accepted setting |
| `gtk-toolbar-style` | `3` | GTK 3-only accepted toolbar style (`BOTH_HORIZ`) |
| `gtk-modules` | `colorreload-gtk-module:window-decorations-gtk-module` | GTK 3-only KDE module integration; external `kde-gtk-config` package prerequisite |

GTK 4 — `<config-root>/gtk-4.0/settings.ini`, group `Settings`:

| Key | Proposed canonical value | Role / prerequisite |
|---|---|---|
| `gtk-theme-name` | `Breeze` | Proposed explicit fallback for parity; currently absent in live GTK 4 file (effective theme comes from portal/XSettings) — requires acceptance |
| `gtk-application-prefer-dark-theme` | `true` | Accepted dark preference (deprecated in GTK 4.20 but observed on 4.24) |
| `gtk-icon-theme-name` | `Colloid-Green-Everforest-Dark` | External icon theme selection |
| `gtk-cursor-theme-name` | `DarkForest-Graphite` | Bundled DarkForest Graphite cursor selection |
| `gtk-cursor-theme-size` | `24` | Accepted cursor size |
| `gtk-cursor-blink` | `true` | Accepted cursor behavior |
| `gtk-cursor-blink-time` | `1000` | Accepted cursor blink timing |
| `gtk-font-name` | `Google Sans, 10` | Canonical accepted font family/size |
| `gtk-enable-animations` | `true` | Accepted animation behavior |
| `gtk-decoration-layout` | `:minimize,maximize,close` | Accepted titlebar layout |
| `gtk-primary-button-warps-slider` | `true` | Accepted GTK behavior |

Explicitly excluded from `settings.ini` key management:

- `gtk-xft-dpi` and scaling/DPI values (machine/display-derived; current
  `98304` is accepted only for the observed 1× 96 DPI environment);
- `gtk-sound-theme-name` and sound preferences (non-visual; external
  `ocean-sound-theme`; preserved as unrelated content);
- GTK 3-only keys in GTK 4 and GTK 4-only settings in GTK 3;
- any unknown/user-specific keys and all other GTK file content.

#### 2. XSettings keys (`<config-root>/xsettingsd/xsettingsd.conf`)

Proposed new flat-key setting kind in the shared lifecycle (file syntax is
`Namespace/Key value`, quoted strings, integer/boolean numbers; comments and
unknown keys preserved). If implemented, the file remains mode `0644`; the
running `xsettingsd` binary is an external prerequisite, not started/stopped by
the domain.

| XSettings key | Proposed value | Notes |
|---|---|---|
| `Net/ThemeName` | `"Breeze-Dark"` | Preserve observed X11/XWayland effective value; semantically equivalent to `Breeze` + dark preference on Wayland; decide canonical policy before implementation |
| `Net/IconThemeName` | `"Colloid-Green-Everforest-Dark"` | External icon package |
| `Gtk/CursorThemeName` | `"DarkForest-Graphite"` | Bundled DarkForest Graphite cursor theme |
| `Gtk/CursorThemeSize` | `24` | Accepted size |
| `Gtk/FontName` | `"Google Sans, 10"` | Canonical value; observed live string has double space `"Google Sans,  10"` |
| `Gtk/EnableAnimations` | `1` | Accepted behavior |
| `Gtk/PrimaryButtonWarpsSlider` | `1` | Accepted behavior |
| `Gtk/DecorationLayout` | `":minimize,maximize,close"` | Accepted layout |
| `Net/CursorBlink` | `1` | Accepted behavior |
| `Net/CursorBlinkTime` | `1000` | Accepted timing |
| `Gtk/ButtonImages` | `1` | GTK 3-only via XSettings; preserve accepted |
| `Gtk/MenuImages` | `1` | GTK 3-only via XSettings; preserve accepted |
| `Gtk/ToolbarStyle` | `3` | GTK 3-only via XSettings; preserve accepted |

Excluded from XSettings management: `Gdk/WindowScalingFactor`,
`Gdk/UnscaledDPI` (machine display scaling), `Net/SoundThemeName` (non-visual),
and any additional keys in the file (preserved).

#### 3. dconf/GSettings keys (selected keys only)

Proposed new typed `dconfKeys` manifest kind with a dedicated backend that
reads/writes/resets individual keys via `dconf` (or `gsettings`) operations with
strict isolation; it never copies or dumps the whole `dconf/user` database.
Schema values use exact dconf/GSettings string/integer/boolean syntax.

| dconf path | Proposed value | Role / prerequisite |
|---|---|---|
| `/org/gnome/desktop/interface/gtk-theme` | `'Breeze'` | External Breeze GTK theme |
| `/org/gnome/desktop/interface/icon-theme` | `'Colloid-Green-Everforest-Dark'` | External Colloid icon theme |
| `/org/gnome/desktop/interface/cursor-theme` | `'DarkForest-Graphite'` | Bundled DarkForest Graphite cursor theme (managed by `kde-appearance`) |
| `/org/gnome/desktop/interface/cursor-size` | `24` | Cursor size |
| `/org/gnome/desktop/interface/cursor-blink` | `true` | Cursor behavior |
| `/org/gnome/desktop/interface/cursor-blink-time` | `1000` | Cursor timing |
| `/org/gnome/desktop/interface/font-name` | `'Google Sans  10'` | UI font |
| `/org/gnome/desktop/interface/document-font-name` | `'Google Sans  10'` | Document font |
| `/org/gnome/desktop/interface/monospace-font-name` | `'Hack  10'` | External `ttf-hack` font |
| `/org/gnome/desktop/interface/color-scheme` | `'prefer-dark'` | Dark preference (on Wayland KDE portal supplies `org.freedesktop.appearance` color-scheme/accent; decide precedence documentation) |
| `/org/gnome/desktop/interface/enable-animations` | `true` | Animation behavior |
| `/org/gnome/desktop/wm/preferences/button-layout` | `':minimize,maximize,close'` | Titlebar layout; semantic overlap with `kde-plasma` KWin keys |

Excluded dconf keys: `scaling-factor`, `text-scaling-factor`, `font-antialiasing`,
`font-hinting`, `font-rendering`, `font-rgba-order`, `cursor-blink-timeout`,
`toolbar-style`/`toolbar-*` (not user-set/defaults; GTK 3-only), `accent-color`
(KDE portal appearance supplies Forest accent), `org.gnome.desktop.sound/*`
(non-visual), `org.gtk.settings.file-chooser/*`, `org.gtk.settings.color-chooser/*`,
and all non-appearance keys.

#### 4. Conditional CSS/resource files (deferred, not initial assets)

Initial proposal excludes:
- `gtk-3.0/serpantinum.css`, `gtk-4.0/serpantinum.css` (provenance unresolved,
  legacy green surfaces);
- generated `colors.css`, `window_decorations.css`, and `assets/`;
- current `gtk-3.0/gtk.css` and `gtk-4.0/gtk.css` (mixed manual/legacy/
  Ghostty-specific content and competing daemon import writer);
- all themes/fonts/icons/cursors/sound assets.

If a future visual milestone approves a reviewed neutral dark-forest GTK CSS
overlay, candidate resource files could be added under
`configurations/gtk-appearance/resources/` with explicit checksum, license,
neutral palette provenance, and coordination for the Ghostty compact-tab rules;
until then `gtk.css` is not managed and existing user/Ghostty content is
preserved.

### Proposed manifest and resource layout

```text
configurations/gtk-appearance/
├── README.md
└── resources/
    └── manifest.json
```

No static asset payload files initially. Proposed manifest shape (schema
extension beyond current `files`/`settings` fields; validated strictly):

```json
{
  "domain": "gtk-appearance",
  "license": "MIT",
  "provenance": {
    "summary": "Repository-owned declaration only; Breeze GTK, Colloid icon theme, fonts, modules, portals and GTK runtimes are external prerequisites and are never bundled. The reviewed DarkForest-Graphite cursor theme is bundled under GPL-3.0-only with its upstream GNU GPL v3 LICENSE and complete adapted source.",
    "excluded": [
      "Generated colors.css/window_decorations.css/assets",
      "Legacy serpantinum.css and live gtk.css copies",
      "User bookmarks, full dconf database, environment.d drop-ins and machine-specific scaling state"
    ]
  },
  "prerequisites": [
    {
      "id": "breeze-gtk",
      "kind": "external-system-package",
      "identifier": "Breeze",
      "package": "breeze-gtk",
      "observedVersion": "6.8.4-1",
      "upstream": "https://kde.org/plasma-desktop/",
      "license": "LGPL-2.0-or-later",
      "required": true,
      "bundled": false,
      "managedAssets": false,
      "purpose": "GTK 3/4 widget theme selection; not bundled."
    }
  ],
  "files": [],
  "settings": [
    {
      "configFile": "gtk-3.0/settings.ini",
      "group": "Settings",
      "key": "gtk-theme-name",
      "value": "Breeze",
      "role": "GTK 3 widget theme selection"
    }
  ],
  "xsettings": [
    {
      "file": "xsettingsd/xsettingsd.conf",
      "key": "Net/ThemeName",
      "value": "\"Breeze-Dark\"",
      "type": "string",
      "role": "X11/XWayland GTK theme selection"
    }
  ],
  "dconf": [
    {
      "path": "/org/gnome/desktop/interface/gtk-theme",
      "value": "'Breeze'",
      "type": "string",
      "role": "Portal/GSettings GTK theme selection"
    }
  ],
  "ownedDirectories": [],
  "validation": {
    "observedRuntimes": {
      "gtk3": "1:3.24.52-2.1",
      "gtk4": "1:4.24.2-1.1",
      "kde-gtk-config": "6.8.4-1.1",
      "xsettingsd": "1.0.4-2.1",
      "dconf": "51.0-1.1",
      "gsettings-desktop-schemas": "51.0-1"
    },
    "checks": [
      "settings.ini key values parsed and GTK4 isolated fallback verified with gtk4-query-settings",
      "XSettings flat-key parse/roundtrip preserves comments and unknown keys",
      "dconf keys read/backup/verify against isolated XDG/HOME/dconf session",
      "no live config, dconf, environment.d, KDE service, or other domain changes"
    ]
  }
}
```

Full prerequisite list in the implementation manifest would include at least
`breeze-gtk`, `colloid-everforest-theme`, DarkForest-Graphite (bundled, GPL-3.0-only),
`google-sans-font` (required-for-exact-appearance, license unresolved),
`ttf-hack`, `kde-gtk-config` (GTK 3 modules), `gtk3`, `gtk4`,
`gsettings-desktop-schemas`, `dconf`, `xsettingsd`, `xdg-desktop-portal`,
`xdg-desktop-portal-gtk`, `xdg-desktop-portal-kde`; all `bundled: false`,
`managedAssets: false`, with observed version/upstream/license/purpose and
required/optional flags. `breeze-gtk`, Colloid, fonts, and KDE/GTK runtimes
remain under their own licenses; only selection/key declarations are MIT.
`adw-gtk-theme` and `ocean-sound-theme` would not be required initially (no
theme replacement; sound excluded).

### Conflict and adoption behavior

- **Active KDE GTK sync**: hard conflict; status reports
  `kde-gtk-config`/`gtkconfig` active and blocks deployment. Detection is
  read-only (e.g., `org.kde.kded6` loaded/autoload state and/or
  `org.kde.GtkConfig` service presence); no auto-disable or unload.
- **Existing unmanaged target keys/files**: like existing domains, existing
  managed keys with differing/unowned state require explicit
  `--adopt-existing`; dry-run reports `changes.conflict` and no backup/created
  files; adoption backs up original typed values/absence and original config
  file existence/modes under `<state-root>/gtk-appearance/backups/<id>-pre-install/`.
- **Unrelated content preservation**: key-level editing preserves all
  unmanaged lines/keys/comments in `settings.ini`, `xsettingsd.conf`, and
  unrelated dconf keys; non-regular/symlink/unreadable/non-UTF-8 config files
  are conflicts; duplicate INI definitions follow shared lifecycle rejection.
- **Missing prerequisites**: status/validation report unavailable/warnings
  with names/observed values; no package manager calls, no font/theme installs,
  no downloads; exact appearance may fall back (e.g., fontconfig) and is
  documented.
- **Optional `--source-dir`/`--inventory`**: rejected as Top Bar-only, matching
  other domains with canonical manifests.

### Backup, restore, verification, and recovery strategy

- Reuse shared `managed_resources` transaction engine, state layout
  `<state-root>/gtk-appearance/{installation.json,backups/<timestamp>-<label>/,
  transactions/<id>.json}`, and `status`/`build`/`validate`/`install`/`update`/
  `backup`/`verify`/`restore`/`recover` capabilities.
- Backups store:
  - INI key states (file/group/key, original value/absence) plus referenced
    config file existence/mode records (`configFiles`) — never full config
    files;
  - XSettings key states (original line/value/absence) plus file existence/mode;
  - dconf key states (typed original value or absence marker per exact dconf
    path) — never the binary `dconf/user` database;
  - no bookmarks, CSS, assets, environment.d, or private files.
- Apply actions are journaled and rolled back on failure; interrupted
  transactions are detected and recovered (`recover --dry-run` preview, then
  apply) with pre-operation backup validation and post-operation verification.
- Restore replays only managed entries; restores original key values/absence
  (`dconf reset` for originally absent dconf keys), restores original file
  modes, and removes config files created by the domain only when no unrelated
  content remains; preserves all unrelated files/keys (including `gtk.css`,
  CSS/assets, `bookmarks`, environment drop-ins, unrelated dconf keys).
- Verify checks installed managed entries (values match canonical manifest,
  modes/file states), reports missing/modified/ok counts, and verifies backup
  manifests/content digests; `status` reports lifecycle state, managed counts,
  backup count, pending recovery, prerequisite availability, and sync conflict.
  No runtime service/process is restarted or signaled.
- `dconf` backend operations must not touch the live database in build/validate
  or dry-run; tests/validation use isolated temporary `HOME`/`XDG_CONFIG_HOME`/
  dconf profile (and isolated session bus if needed). Live install/update only
  writes selected keys after explicit approval; restore/backups store key
  states, never DB copies.

### Required automated tests (future implementation)

Following existing suites (unittest, repo-only, isolated roots, no live
desktop, SPDX headers, paths with spaces):

1. **Manifest/documentation invariants**: canonical manifest schema validation;
   exact key/values/roles; `files: []`, `ownedDirectories: []`; prerequisites all
   `bundled=false`, `managedAssets=false`, license metadata retained,
   Google Sans unresolved, Colloid icon GPL, Breeze LGPL; DarkForest Graphite cursor
   MIT assets are bundled with their upstream LICENSE; no fonts/GTK CSS bundle
   in repo; docs/README/CLI domain list and version bump at integration;
   privacy scan for personal paths/UUIDs/private dconf/bookmark content.
2. **INI key editing**: isolated `settings.ini` files; create/replace/remove
   preserve unrelated keys/comments/modes; GTK 3-only vs GTK 4 key sets; invalid
   UTF-8/symlink/dir conflicts; duplicate definitions; `--source-dir` rejection;
   paths with spaces and arbitrary XDG roots.
3. **XSettings flat-key parser/editor**: quote/string/integer/boolean parsing and
   formatting, comments/blank lines/unknown keys preserved, absent-line creation,
   malformed lines rejection, adoption/restore.
4. **dconf backend isolation**: typed read/create/replace/remove/reset for all
   candidate dconf keys under isolated temporary HOME/XDG config and dedicated
   dconf profile/session; absence restoration; unrelated dconf keys (e.g.
   file-chooser geometry/custom colors) preserved; no calls to live user
   dconf/DBus; backup/verify manifest includes typed state and no DB copy.
5. **KDE sync conflict guard**: simulated/active `kde-gtk-config` conflict in
   status/dry-run/install/update; no kded/DBus mutation, no service restart;
   missing prerequisite availability reporting without package installs;
   read-only dry-run leaves config/state/backups absent.
6. **Lifecycle**: clean install; dry-run; idempotence; update drift repair;
   pre-install backup verification; adoption records original values/absence and
   file modes; restore to pre-install absent state removes created keys/files
   and preserves adjacent/unrelated files; injected failure rollback; interrupted
   transaction recovery; ownership-bounded removal; multi-domain coexistence
   with existing six domains.
7. **Effective-config validation**: isolated GTK 4 settings.ini fallback probe
   using `gtk4-query-settings` with no portal (skip/report if binary absent;
   never claim visual acceptance); XSettings value verification via
   `dump_xsettings` against isolated xsettingsd only if safe/available; GTK 3/4
   property/deprecation checks; no live desktop writes. Manual visual acceptance
   remains a separate checklist after approved deployment.

### Clear separation from KDE Appearance ownership

| Ownership area | KDE Appearance / KDE Plasma / existing domains | Proposed `gtk-appearance` domain |
|---|---|---|
| KDE config keys | `kde-appearance`: `kdeglobals [General] ColorScheme`, `[Icons] Theme`, `kcminputrc [Mouse] cursorTheme`, `kwinrc` decoration library/theme; `kde-plasma`: KWin effects/border/button keys, `plasmarc [Theme] name`, plus managed effect files under `kwin/effects/darkforestgeometry/` and `kwin/effects/scale/` | Never edits any KDE config file/key, `Forest.colors`, or Aurorae assets |
| GTK-side selection keys | Not owned by existing domains | Owns only reviewed GTK keys in `gtk-3.0/settings.ini`, `gtk-4.0/settings.ini`, `xsettingsd/xsettingsd.conf`, selected dconf paths |
| KDE Appearance cursor/icon resources | KDE Appearance declares the Colloid icon package as an external prerequisite and bundles GPL-3.0-only DarkForest-Graphite cursor assets with upstream GNU GPL v3 LICENSE and complete adapted source | References the same KDE selection identifiers in GTK selection keys; never copies GTK-derived assets; may report informational drift against KDE values |
| Breeze/GTK theme assets | External `breeze-gtk`; not managed | References `Breeze`/`Breeze-Dark`; no bundle/replacement |
| Ghostty/Dolphin/Top Bar/Dock | Existing domains unchanged | No path/key overlap; excludes Ghostty tab CSS, Dolphin/icon overlays, Top Bar/dock resources |
| KDE sync service | `kde-gtk-config` active system KDE service (not owned by existing domains) | Treated as hard external conflict; never disabled/modified by GTK domain; ownership must be resolved before implementation |

## Recommendation and decision gates

**Recommendation: Defer pending missing evidence.** Do not implement the GTK
domain in this milestone. The audit found that GTK 3/4 appearance is technically
inspectable and many values can be represented portably, but it is not currently
a clean independent ownership island:

1. **Ownership conflict (blocking)**: KDE's autoloaded `gtkconfig` daemon
   actively writes the same settings files, GSettings/dconf keys, XSettings
   config, generated CSS, and assets from KDE Appearance/KDE Plasma inputs.
   A DeskSetup GTK domain would race/duplicate this writer. Before implementation
   the project must explicitly decide one of:
   - approve a controlled external opt-out of KDE GTK synchronization (and
     document the loss of automatic KDE→GTK propagation; the GTK domain must
     guard against re-enablement without touching KDE services); or
   - keep KDE GTK sync authoritative, in which case **do not create a separate
     GTK domain** and treat GTK state as derived KDE state (documented here).
2. **Missing/ unresolved evidence**:
   - provenance/license resolution for the active Google Sans font files (no
     package owner; terms unverified) and the legacy `serpantinum.css` copies
     (no package owner/origin);
   - explicit acceptance of the GTK CSS/visual scope: Breeze remains external
     widget theme, generated `colors.css` stays excluded/derived, legacy green
     CSS is not eligible, and Ghostty compact-tab styling in `gtk-4.0/gtk.css`
     needs an ownership/coordination decision;
   - decision on XSettings canonical theme value (`Breeze` vs `Breeze-Dark`)
     and GTK 4 `gtk-theme-name` fallback addition;
   - decision on whether sound (`ocean`) and font rendering/DPI settings remain
     excluded (proposed excluded);
   - approval for adding typed XSettings/dconf key backends to shared lifecycle
     and isolated DBus/dconf test infrastructure.
3. **Proceed condition**: once the ownership decision and the above evidence
   are accepted, the concrete design in
   [Proposed GTK appearance domain design](#proposed-gtk-appearance-domain-design)
   is ready for an implementation milestone as a seventh domain using explicit
   external prerequisites, key-level management, hard KDE-sync conflict
   detection, no bundled assets, and isolated lifecycle/effective-setting tests.
4. **Do not create separate domain condition**: if KDE GTK synchronization is to
   remain active and authoritative (the default on the observed machine), a
   separate GTK domain would violate single-owner discipline; do not create one.
   Keep GTK appearance as KDE-derived state and only revisit a narrow exception
   if the ownership model changes.

No live deployment, staging, or implementation of a GTK domain is authorized or
performed by this audit.

## Reproducible read-only evidence appendix

Representative read-only commands used (run from the repository with the
observed desktop session; outputs shown in sections above; no commands modified
state):

```sh
# Repository baseline
git rev-parse HEAD
git status --short --branch

# File inventory and checksums (placeholders avoid personal paths)
stat -c '%a %s %n' "$HOME"/.config/gtk-3.0/settings.ini \
  "$HOME"/.config/gtk-4.0/settings.ini "$HOME"/.config/gtk-3.0/gtk.css \
  "$HOME"/.config/gtk-4.0/gtk.css "$HOME"/.config/gtk-3.0/colors.css \
  "$HOME"/.config/gtk-4.0/colors.css "$HOME"/.config/gtk-3.0/serpantinum.css \
  "$HOME"/.config/gtk-4.0/serpantinum.css \
  "$HOME"/.config/gtk-3.0/window_decorations.css \
  "$HOME"/.config/gtk-4.0/window_decorations.css \
  "$HOME"/.config/xsettingsd/xsettingsd.conf
sha256sum "$HOME"/.config/gtk-3.0/settings.ini \
  "$HOME"/.config/gtk-4.0/settings.ini "$HOME"/.config/gtk-3.0/gtk.css \
  "$HOME"/.config/gtk-4.0/gtk.css "$HOME"/.config/gtk-3.0/colors.css \
  "$HOME"/.config/gtk-4.0/colors.css "$HOME"/.config/gtk-3.0/serpantinum.css \
  "$HOME"/.config/gtk-4.0/serpantinum.css \
  "$HOME"/.config/gtk-3.0/window_decorations.css \
  "$HOME"/.config/gtk-4.0/window_decorations.css \
  "$HOME"/.config/xsettingsd/xsettingsd.conf

# Effective settings and precedence
gtk-query-settings
gtk4-query-settings
GDK_BACKEND=x11 gtk-query-settings
GDK_BACKEND=x11 gtk4-query-settings
dump_xsettings
gsettings list-recursively org.gnome.desktop.interface
gsettings list-recursively org.gnome.desktop.wm.preferences
gsettings list-recursively org.gnome.desktop.sound
dconf dump /
gdbus call --session --dest org.freedesktop.portal.Desktop \
  --object-path /org/freedesktop/portal/desktop \
  --method org.freedesktop.portal.Settings.ReadAll \
  "['org.gnome.desktop.interface','org.gnome.desktop.wm.preferences','org.gnome.desktop.sound']"

# KDE sync and portal evidence
pgrep -a xsettingsd
qdbus6 org.kde.kded6 /kded org.kde.kded6.loadedModules
qdbus6 org.kde.kded6 /modules/gtkconfig
systemctl --user list-units --type=service --all --no-pager | grep -E 'portal|kded'
pacman -Qi gtk3 gtk4 libadwaita breeze-gtk adw-gtk-theme colloid-everforest-theme \
  kde-gtk-config xsettingsd dconf gsettings-desktop-schemas \
  xdg-desktop-portal-gtk xdg-desktop-portal-kde ocean-sound-theme ttf-hack
pacman -Ql kde-gtk-config
find /usr/share/themes -maxdepth 3 -type f | sort
pacman -Qoq /usr/share/themes/Breeze /usr/share/themes/adw-gtk3-dark
sha256sum /usr/share/themes/Breeze/window_decorations.css
```

Observed package/source versions and hashes in this audit are point-in-time
evidence for 2026-12-28 on the observed workstation; re-run the commands on the
target machine before implementation acceptance.
