# Migration boundaries and Dark Forest inventory

This document records migration boundaries and remaining candidates for Dark
Forest components outside the completed Top Bar integration. The Top Bar
source and lifecycle are documented in `docs/topbar.md` and
`docs/topbar-lifecycle.md`; nothing is applied automatically and existing live
desktop state/backups are not modified implicitly.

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
`verify`, `restore`, `recover`). The existing Top Bar lifecycle is the first
implemented domain and maintains its own verified manifests, backups,
rollback, and recovery; see `docs/cli.md`.

## Dark Forest artifacts: integration status and remaining migration candidates

### Themes

- Top Bar applets
  (`org.darkforest.topbar.{center,tray,workspaces,showdesktop,activewindow}`)
  and shared `~/.local/share/plasma/topbar/{TopBarStyle,TrayStyle}.qml` styles
  are integrated into `themes/dark-forest/plasma/` under MIT licensing with
  managed build/staging/lifecycle tooling; see `docs/topbar.md` and
  `docs/topbar-lifecycle.md`. They consume `Kirigami.Theme` tokens rather than
  a duplicated palette table.
- `~/.local/share/plasma/plasmoids/org.kde.plasma.icontasks/` — locally modified
  Plasma icon-tasks applet. Candidate after upstream provenance and license
  review, and after palette token integration.
- `~/.local/share/aurorae/themes/DarkForest/` — original Dark Forest Aurorae
  window decoration (SVG assets, config, metadata). Its local metadata declares
  MIT; verify provenance/attribution before repository-wide licensing is
  decided.
- `~/.local/share/color-schemes/Forest.colors` — native KDE color scheme and
  source for the initial `forest-sage` semantic palette tokens.
  `palettes/forest-sage/palette.json` records the semantic seed without copying
  the application-specific color scheme format.
- `~/.config/dolphin/forest.qss` — Dolphin-specific stylesheet candidate for
  `configurations/dolphin/`. It currently hardcodes Forest colors; a future
  adapter should render it from palette tokens instead of duplicating palette
  definitions.

### Portable configurations

- `~/.config/kdeglobals` — portable KDE/Plasma subset (for example color scheme
  selection, fonts, icon theme, widget style, contrast). Exclude generated
  color-scheme hashes and environment-specific entries.
- `~/.config/kwinrc` — only reviewed portable settings; exclude activity UUIDs,
  tiling state, display/output and input/device-specific sections.
- `~/.config/dolphinrc` — portable view/browser preferences; strip timestamps,
  personal paths, and state.
- `~/.config/ghostty/config` — portable terminal appearance/behavior settings
  for `configurations/ghostty/`; clean duplicate entries and route palette colors
  through a future adapter.
- `~/.config/starship.toml`, `~/.config/fastfetch/config.jsonc`, and the
  portable prompt/tooling subset of `~/.bashrc`/`~/.zshrc` — candidates for
  `configurations/shell/`; exclude personal `PATH` entries, toolchain paths, and
  histories.
- `~/.config/plasmarc` — currently contains personal wallpaper paths; do not
  copy as-is. Split wallpaper selection/assets into a reviewed theme asset and
  keep personal paths out of portable configuration.

### Keep out of portable configuration

- `~/.config/plasma-org.kde.plasma.desktop-appletsrc` and
  `~/.config/plasmashellrc` — panel/applet IDs, activity IDs, monitor/panel
  layout, and desktop state are machine-specific. Recreate layout through
  documented setup steps or carefully reviewed templates in a later phase.
- `~/.config/kwinoutputconfig.json` — display/output hardware layout.
- `~/.config/kde-backup-*`, `~/.config/kde-theme-backups/`, and
  `~/.dark-forest-backups/` — historical/evidence copies; not repository
  sources.
- Third-party fonts, icon themes, look-and-feel themes, and wallpapers (for
  example Iosevka Nerd Font, Colloid/Ant-Dark assets, and the forest wallpaper)
  — do not migrate until redistribution terms, size, and provenance are
  explicitly reviewed.

## Unresolved decisions

- Repository-wide license choice: **resolved in Milestone 2.2** — MIT License,
  Copyright (c) 2026 NeonMC23; see `LICENSE` and `docs/topbar-licensing.md`.
- Redistribution/provenance review for third-party assets and modified upstream
  applets remains separate from the repository MIT license; excluded assets such
  as the launcher SVG remain withheld.
- Final CLI implementation language and architecture: **resolved in Milestone
  3** — Python 3 standard library under `tools/desksetup/`, an executable root
  `desksetup` entry point, and the Top Bar lifecycle as the first supported
  domain. Global restore/update orchestration for future domains remains future
  work.
