# Migration boundaries and Dark Forest inventory

This document records migration boundaries and remaining candidates for Dark
Forest components outside the completed Top Bar, narrow KDE Appearance,
Dolphin configuration, and portable KDE/Plasma settings integrations. The Top
Bar source and lifecycle are documented in `docs/topbar.md` and
`docs/topbar-lifecycle.md`; KDE Appearance is documented in
`docs/kde-appearance.md`, Dolphin in `docs/dolphin.md`, and portable KDE/Plasma
settings in `docs/kde-plasma.md`. Nothing is applied automatically and existing
live desktop state/backups are not modified implicitly.

## Data boundaries

### Portable configuration

Portable settings are user-facing preferences that do not depend on a specific
machine, display, device, or user identity. They belong in `configurations/`
in their application-native format. Before committing, review for personal
paths, hostnames, timestamps, and generated IDs.

### Hardware-specific configuration

Hardware-dependent settings are isolated in `configurations/hardware/`. They
are never applied automatically and must be reviewed or templated per machine.
Examples:

- monitor/output layout, scaling, refresh rate, HDR/VRR, GPU sync settings
- touchpad, mouse, tablet, keyboard/device mappings
- device serial numbers, battery/power tuning, host-specific kernel/audio flags
- per-host overrides

### Private data — never commit

Never commit passwords, tokens, API keys, private keys, certificates, shell or
application histories, browser/app profiles, contacts/messages, caches, logs,
databases, machine identifiers, or other private user data. `.gitignore`
provides a safety net only; review every addition manually.

Examples found in the current environment that must stay out: `.ssh/`,
`.gnupg/`, `.pki/`, `.npmrc`, Discord/Steam user data, shell histories,
`~/nas.sh`, logs, caches, and application state databases.

## Backup and restore expectations for future phases

A future domain/CLI integration must preserve native file formats and:

1. validate metadata and adapter inputs before touching the desktop;
2. show a dry-run/diff of proposed changes;
3. back up existing files with a recoverable manifest before applying;
4. avoid blind overwrites and support rollback;
5. keep hardware-specific and private data outside automatic portable restores.

The Milestone 3 global CLI exposes these expectations as consistent global
commands (`status`, `build`, `validate`, `install`, `update`, `backup`,
`verify`, `restore`, `recover`). The Top Bar lifecycle and the narrow KDE
Appearance domain are implemented managed domains and maintain verified
manifests, backups, rollback, and recovery; see `docs/cli.md` and
`docs/kde-appearance.md`.

## Dark Forest artifacts: integration status and remaining migration candidates

### Themes

- Top Bar applets
  (`org.darkforest.topbar.{center,tray,workspaces,showdesktop,activewindow}`)
  and shared `~/.local/share/plasma/topbar/{TopBarStyle,TrayStyle}.qml` styles
  are integrated into `themes/dark-forest/plasma/` under MIT licensing with
  managed build/staging/lifecycle tooling; see `docs/topbar.md` and
  `docs/topbar-lifecycle.md`. They consume `Kirigami.Theme` tokens rather than
  a duplicated palette table.
- KDE appearance subset — the Forest color scheme
  (`~/.local/share/color-schemes/Forest.colors`), original DarkForest Aurorae
  decoration (`~/.local/share/aurorae/themes/DarkForest/`), the bundled
  GPL-3.0-only DarkForest-Graphite Xcursor theme (`icons/DarkForest-Graphite/`,
  adapted from vinceliuice/Graphite-cursors with 47 shapes, 71 alias symlinks,
  `index.theme`, upstream GNU GPL v3 LICENSE, and complete repo-only adapted
  SVG/config source + original MIT build helper), the targeted
  `DarkForest-Colloid` application icon overlay (nine reviewed GPL-derived SVG
  overrides + five aliases inheriting the external Colloid base theme),
  the original DarkForest Plasma Style package (`plasma/desktoptheme/DarkForest`,
  36 palette-aware files with native blur masks and fallback documentation),
  and five reviewed KDE selection keys (`kdeglobals`, `kcminputrc`, `kwinrc`)
  are integrated into `themes/dark-forest/kde-appearance/` with the
  `kde-appearance` domain. The Colloid Green Everforest Dark base icon theme
  remains an external `GPL-3.0-or-later` prerequisite and its installed files
  are never modified; Colloid cursor management/defaults were removed, and the
  base icon-theme dependency remains for a later milestone. See
  `docs/kde-appearance.md` for the exact inventory, provenance, licensing,
  exclusions, and lifecycle.
- `~/.local/share/plasma/plasmoids/org.kde.plasma.icontasks/` — locally modified
  Plasma icon-tasks applet. Candidate after upstream provenance and license
  review, and after palette token integration.
- Dolphin configuration subset — the original Dark Forest Dolphin stylesheet
  (`~/.config/dolphin/forest.qss`), original `dark-forest-dolphin.svg` icon,
  portable QSS wrapper plus minimal user-level `org.kde.dolphin.desktop`
  activation entry, and 24 reviewed `dolphinrc` display/view keys are integrated
  under `configurations/dolphin/resources/` with the `dolphin` domain and
  deployed through the global CLI; see `docs/dolphin.md` and
  `docs/dolphin-activation.md`. QSS colors are validated against Forest palette
  tokens; a generated palette-token QSS template remains future work. Bookmarks,
  session state, per-directory metadata, `dolphinui.rc`, personal-path launcher
  content, preview plugin lists, MIME associations, and full config copies
  remain excluded.

### Portable configurations

- `~/.config/kdeglobals` — reviewed `ColorScheme` and `Icons/Theme` keys are
  managed by `kde-appearance`; full-file export remains forbidden. Remaining
  font/font-rendering/look-and-feel/contrast candidates remain excluded pending
  portability and conflict review.
- `~/.config/kwinrc` — `kde-appearance` owns only the two Aurorae decoration
  selection keys; `kde-plasma` narrowly manages the built-in effect flags,
  decoration border/button keys, and the original three-file
  `darkforestgeometry` KWin effect package plus close-only modified-upstream
  `scale` override documented in `docs/kde-plasma.md` (deployed
  and manually accepted for current state only). Activity
  UUIDs, tiling state, display/output, and device-specific sections remain
  excluded.
- `~/.config/plasmarc` — `kde-plasma` manages only `[Theme] name=DarkForest`
  (selecting the `kde-appearance`-owned managed Plasma Style); personal
  wallpaper paths/slideshow state remain excluded.
- `~/.config/kcminputrc` — only the reviewed `Mouse/cursorTheme` selection key
  is managed by `kde-appearance`; device-specific input settings and cursor size
  remain out of scope.
- `~/.config/plasma-localerc` — language/locale remains a personal preference
  and is excluded.
- `~/.config/dolphinrc` — reviewed display/view keys are managed key-by-key
  by the `dolphin` domain; timestamps, view-state metadata, plugin lists,
  `KFileDialog Settings`, menu/toolbar layout, and full-file copies remain
  excluded. Portable Dolphin QSS activation is managed through the wrapper and
  user-level `org.kde.dolphin.desktop` override described in
  `docs/dolphin-activation.md`; the system desktop entry/package is untouched.
- `~/.config/ghostty/config` — reviewed portable Ghostty terminal settings
  managed by the `ghostty` domain; alternate `config.ghostty` active settings
  are a hard deployment conflict, fonts/themes/shell configuration remain
  excluded, and palette provenance caveats are documented in
  `docs/ghostty.md`.
- `~/.config/starship.toml`, `~/.config/fastfetch/config.jsonc`, and the
  portable prompt/tooling subset of `~/.bashrc`/`~/.zshrc` — candidates for
  `configurations/shell/`; exclude personal `PATH` entries, toolchain paths, and
  histories.

### Keep out of portable configuration

- `~/.config/plasma-org.kde.plasma.desktop-appletsrc` and
  `~/.config/plasmashellrc` — panel/applet IDs, activity IDs, monitor/panel
  layout, and desktop state are machine-specific. Recreate layout through
  documented setup steps or carefully reviewed templates in a later phase.
- `~/.config/kwinoutputconfig.json` — display/output hardware layout.
- `~/.config/kde-backup-*`, `~/.config/kde-theme-backups/`, and
  `~/.dark-forest-backups/` — historical/evidence copies; not repository
  sources.
- Third-party fonts, icon asset packages, look-and-feel themes, and
  wallpapers (for example Iosevka Nerd Font, Colloid icon assets, Ant-Dark
  assets, and the forest wallpaper) — do not migrate until redistribution
  terms, size, and provenance are explicitly reviewed. The Colloid icon theme
  remains an external system prerequisite for the `kde-appearance` domain; its
  installed files are not modified. The reviewed DarkForest-Graphite Xcursor
  theme (GPL-3.0-only, adapted from Graphite-cursors with complete adapted
  source and upstream LICENSE) and nine derived DarkForest-Colloid overlay SVGs
  (GPL-3.0-or-later, preserving original Colloid logos) are the reviewed
  third-party asset sets.

## Unresolved decisions

- Repository-wide license choice: **resolved in Milestone 2.2** — MIT License,
  Copyright (c) 2026 NeonMC23; see `LICENSE` and `docs/topbar-licensing.md`.
- Redistribution/provenance review for third-party assets and modified upstream
  applets remains separate from the repository MIT license; excluded assets such
  as the launcher SVG remain withheld. KDE appearance integration is limited to
  the reviewed original Forest/DarkForest subset, the bundled GPL-3.0-only
  DarkForest-Graphite cursor theme, the reviewed GPL-derived DarkForest-Colloid
  icon overlay, and the remaining external `GPL-3.0-or-later` Colloid base icon
  prerequisite.
  Dolphin integration is limited to
  the reviewed original QSS/icon assets and 24 portable keys; Dolphin itself
  remains an external `LGPL-2.0-or-later` application.
- Final CLI implementation language and architecture: **resolved in Milestone
  3** — Python 3 standard library under `tools/desksetup/`, an executable root
  `desksetup` entry point, and the Top Bar lifecycle as the first supported
  domain. Global restore/update orchestration for future domains remains future
  work.
