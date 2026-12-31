# DeskSetup Maintenance CLI and Domain Lifecycle Reference (Milestones 3–13)

Status: **Advanced maintenance/domain lifecycle CLI implemented with six fully integrated
management domains: `topbar` (Milestone 3), `kde-appearance` (Milestone 4),
`dolphin` (Milestones 6–7, including portable QSS activation), `kde-plasma`
(Milestone 8, portable KDE/Plasma settings), `dock` (Milestone 9, portable
native Task Manager plugin with embedded Dark Forest dock QML), and `ghostty`
(Milestone 10, reviewed portable Ghostty terminal configuration).** Version:
`0.13.0-milestone13` (development milestone; no release artifact is created).

**Public CLI note (Milestone 13):** normal users run the minimal theme-centric
`./desksetup` interface documented in [`docs/theme-management.md`](theme-management.md).
This document describes the separate maintenance interface
`./desksetup-maintenance` and internal domain lifecycle APIs. Both entry points
preserve the same advanced capabilities, state, backups, and safety contracts.

The repository-root `desksetup-maintenance` executable is the advanced domain
lifecycle entry point for OpenCode and maintainers. The public
`desksetup` entry point is the theme-centric interface; see
[`docs/theme-management.md`](theme-management.md). The maintenance CLI reuses
the existing Top Bar lifecycle under `tools/topbar/` and the shared
managed-resource lifecycle. Each domain keeps its own source manifest, state,
backups, verification, and recovery contract.

## Architecture

```text
desksetup                         theme-centric public CLI entry point
desksetup-maintenance             advanced domain lifecycle entry point
tools/desksetup/
├── cli.py                        minimal theme-centric interactive/public CLI
├── maintenance.py                advanced domain lifecycle parser/output/errors
├── theme_manager.py              theme transition/recovery-point/restore manager
├── themes.py                     portable theme definition/composition model
├── core.py                       registry, execution plans, orchestration
├── builtin_domains.py            explicit built-in domain registration
├── platform_profile.py           read-only OS/desktop/session profile
├── state.py                      <state-root>/<domain-id> layout
├── managed_resources.py          reusable file + config-key lifecycle engine
└── domains/
    ├── base.py                   domain contract, statuses, request/result types
    ├── topbar.py                 adapter over tools/topbar/lifecycle.py
    ├── kde_appearance.py         KDE appearance asset/settings adapter
    ├── dolphin.py                Dolphin asset/settings adapter
    ├── kde_plasma.py             portable KDE/Plasma settings adapter
    ├── dock.py                   dock plugin/systemd lifecycle adapter
    ├── dock_build.py             portable dock plugin build/compatibility checks
    └── ghostty.py                Ghostty config validation/conflict adapter
tools/topbar/lifecycle.py         existing canonical Top Bar lifecycle
tools/topbar/build_stage.py       existing canonical Top Bar build pipeline
themes/dark-forest/kde-appearance/  reviewed KDE appearance resources + manifest
configurations/dolphin/resources/   reviewed Dolphin manifest + activation assets
configurations/kde-plasma/resources/ reviewed KDE/Plasma manifest + effect package
configurations/dock/resources/   dock QML + native Task Manager plugin sources
configurations/ghostty/resources/ reviewed portable Ghostty config + manifest
```

Responsibilities stay separated:

- **Theme CLI interface** (`cli.py`): minimal interactive Select theme /
  Restore previous state / Exit workflow plus `--theme`/`--restore`/`--json`
  automation options and explicit active-theme state.
- **Maintenance CLI interface** (`maintenance.py`): advanced command hierarchy,
  domain options, human/JSON output, usage validation, error formatting, and
  exit codes.
- **Theme composition/orchestration** (`themes.py`, `theme_manager.py`): explicit
  portable theme definitions, deterministic domain order, pre-change recovery
  points, failure rollback, verification, and one-way previous-state restore.
- **Core orchestration** (`core.py`): explicit domain registry, capability
  validation for every selected domain before execution, ordered per-domain
  execution plans, and aggregated outcomes.
- **Management domains** (`domains/`): independent components with explicit
  identifiers, supported capabilities, status semantics, and execution
  boundaries.
- **State and backup infrastructure** (`state.py` plus the domain lifecycle):
  per-domain state directories under a shared global root, with the owning
  domain retaining its managed manifests, checksum verification, backups,
  transaction journals, rollback, and recovery.
- **Platform profile** (`platform_profile.py`): read-only detection of OS,
  distribution, desktop, and session type for status and compatibility notes.
  It never reads panel configuration or private user state and never changes
  the environment.

## Commands

Run advanced domain lifecycle commands from the repository root via
`./desksetup-maintenance` (normal users use `./desksetup`, documented in
[`docs/theme-management.md`](theme-management.md)):

```sh
./desksetup-maintenance --help
./desksetup-maintenance --version
./desksetup-maintenance status
./desksetup-maintenance build
./desksetup-maintenance validate
./desksetup-maintenance install
./desksetup-maintenance update
./desksetup-maintenance backup
./desksetup-maintenance verify
./desksetup-maintenance restore --backup <backup-dir>
./desksetup-maintenance recover
```

All commands support:

- `--domain ID` — limit the operation to one domain. `status` shows every
  registered domain when omitted; non-status operations target every registered
  domain when omitted. Registered domains today are `topbar`, `kde-appearance`,
  `dolphin`, `kde-plasma`, `dock`, and `ghostty`.
- `--json` — emit machine-readable JSON.
- `--target-root PATH` — override the managed target root (default
  `~/.local/share`).
- `--state-root PATH` — override the DeskSetup state root (default
  `~/.local/state/desksetup`). Each domain uses `<state-root>/<domain-id>/`.
- `--config-root PATH` — override the user configuration root (default
  `~/.config`) for domains that manage reviewed config keys or user unit files.
- `--lib-root PATH` — override the user-local library prefix for the dock
  domain (default `~/.local/lib/qt6`); the plugin installs under
  `<lib-root>/plugins/plasma/applets/`.

Global options may be placed before or after the subcommand. When more than one
domain is selected, an explicit `--stage-dir` requires `--domain` because each
domain owns its own staging layout.

The following options are domain-neutral command flags:

- `--stage-dir PATH` (`status`, `build`, `validate`, `install`, `update`) —
  override the selected domain's staging directory.
- `--dry-run` (`install`, `update`, `restore`, `recover`) — produce only a
  plan/preview without changing targets, state, or backups.
- `--use-existing-stage` (`install`, `update`) — validate and use an existing
  stage tree instead of rebuilding it.
- `--adopt-existing` (`install`, `update`) — explicitly authorize backing up
  and adopting unmanaged files at managed target paths. Never covers unrelated
  files.
- `--label LABEL` (`backup`) — optional backup label.
- `--backup PATH` (`verify`, required for `restore`) — verify or restore a
  specific backup directory.

The `topbar` domain additionally accepts these canonical staging overrides on
`build`, `validate`, `install`, and `update`:

- `--source-dir PATH` — override the Top Bar canonical source tree (default
  `themes/dark-forest/plasma`).
- `--inventory PATH` — override the Top Bar source inventory JSON (default
  `docs/topbar-source-inventory.json`).

These correspond directly to the existing `tools/topbar/lifecycle.py` options;
the direct lifecycle tool remains available for domain-specific use. The
`kde-appearance`, `dolphin`, `kde-plasma`, `dock`, and `ghostty` domains
deliberately use their canonical ownership manifests and reject those Top
Bar-specific overrides.

## Domain selection and status

Domain status values are distinct:

| Status | Meaning |
|---|---|
| `supported` | Domain is implemented/available and no managed installation or unmanaged files were detected; it is ready to install. |
| `installed` | A verified DeskSetup-managed installation exists. |
| `unmanaged` | Domain files exist at managed locations without DeskSetup ownership metadata. |
| `incomplete` | Managed state is degraded, metadata is invalid, verification failed, or an interrupted deployment needs recovery. |
| `unavailable` | The domain implementation or a required prerequisite is unavailable. |

Example:

```sh
./desksetup-maintenance status --domain topbar
./desksetup-maintenance status --domain topbar --json
```

Human output summarizes platform information and each domain's status,
capabilities, lifecycle state, managed file count, verification result,
unmanaged files, update availability, recovery state, backup count, staging
state, and panel-editing boundary. JSON output includes the same information
under `domains[]`.

Safe, isolated examples:

```sh
./desksetup-maintenance status --target-root /tmp/target --state-root /tmp/state
./desksetup-maintenance build --domain topbar --stage-dir /tmp/stage
./desksetup-maintenance install --domain topbar --dry-run --use-existing-stage \
  --stage-dir /tmp/stage --target-root /tmp/target --state-root /tmp/state
./desksetup-maintenance install --domain topbar --use-existing-stage \
  --stage-dir /tmp/stage --target-root /tmp/target --state-root /tmp/state
./desksetup-maintenance verify --domain topbar --target-root /tmp/target --state-root /tmp/state
./desksetup-maintenance backup --domain topbar --label manual-test \
  --target-root /tmp/target --state-root /tmp/state
./desksetup-maintenance restore --domain topbar --backup /tmp/state/topbar/backups/<name> \
  --dry-run --target-root /tmp/target --state-root /tmp/state
```

`status` is read-only. It never creates the target root, state root, staging
directory, or backup directory.

## Top Bar integration

The `topbar` domain is a thin adapter in `tools/desksetup/domains/topbar.py`
over the existing functions in `tools/topbar/lifecycle.py`. It:

- maps the global state root to the unchanged Top Bar state directory
  `<state-root>/topbar/` (default `~/.local/state/desksetup/topbar/`);
- delegates `build`, `validate`, `install`, `update`, `backup`, `verify`,
  `restore`, and `recover` to the existing lifecycle command functions;
- preserves manifest ownership checks, unmanaged-file conflict detection,
  explicit adoption, checksum verification, per-file atomic writes,
  transaction journals, automatic rollback, backup integrity checks, restore
  safety snapshots, and interrupted-deployment recovery;
- never rewrites panel configuration and retains manual panel-integration
  instructions in `docs/topbar-lifecycle.md`;
- maps lifecycle states to global statuses: `not-installed` → `supported`,
  `managed-ok` → `installed`, `unmanaged-existing` → `unmanaged`, and
  `managed-degraded`, `invalid-installation-metadata`, or interrupted
  deployments → `incomplete`.

The existing Top Bar installation and state paths are therefore unchanged. No
Top Bar files, panels, applets, visuals, or live state are modified by this CLI
implementation or its tests.

## KDE Appearance integration

The `kde-appearance` domain is implemented in
`tools/desksetup/domains/kde_appearance.py` and registered beside `topbar`. It
uses `tools/desksetup/managed_resources.py` for a narrow managed set:

- 105 managed regular files: the Forest KDE color scheme (1), the DarkForest
  Aurorae window decoration files (9), the original DarkForest Plasma Style
  package (`plasma/desktoptheme/DarkForest`: metadata, plasmarc, README and 33
  palette-aware SVGs with native blur masks = 36), the DarkForest-Graphite
  Xcursor theme (`index.theme`, preserved upstream GNU GPL v3 `LICENSE`, and
  47 Xcursor shapes = 49), and the DarkForest-Colloid overlay (`index.theme` +
  nine reviewed app SVG overrides derived from Colloid under GPL-3.0-or-later
  provenance = 10);
- 76 managed alias symlinks: 71 for DarkForest-Graphite cursors and 5 for
  DarkForest-Colloid application icon names;
- 142 repo-only cursor source inputs (93 adapted SVG sources, 47 cursor
  hotspot/animation configs, upstream alias `cursorList`, and original MIT
  build helper) bundled for GPL source completeness/reproducibility and not
  installed to the user data root;
- 5 reviewed KDE selection keys in `kdeglobals`, `kcminputrc`, and `kwinrc`
  (including `kdeglobals [Icons] Theme=DarkForest-Colloid`, inheriting
  `Colloid-Green-Everforest-Dark`, and `kcminputrc [Mouse]
  cursorTheme=DarkForest-Graphite`; cursor size remains unmanaged at the
  accepted 24 px default);
- 1 external, non-bundled Colloid base icon prerequisite
  (`colloid-everforest-theme`, `GPL-3.0-or-later`) inherited by the overlay and
  never modified in place. Colloid cursor defaults/assets were removed.

Only exact managed files and exact single-line config keys are owned. Unrelated
files, config sections/keys, panels, widgets, activities, fonts, wallpaper,
application settings, and full live KDE config files are outside the domain.
Config edits preserve unrelated content and use atomic replacement; backups
store managed files and explicit original key values/absence markers rather than
full config files. See [`kde-appearance.md`](kde-appearance.md) for the exact
inventory, provenance/licensing findings, exclusions, and lifecycle details.

Example:

```sh
./desksetup-maintenance status --domain kde-appearance --json
./desksetup-maintenance build --domain kde-appearance
./desksetup-maintenance install --domain kde-appearance --dry-run
./desksetup-maintenance verify --domain kde-appearance
./desksetup-maintenance restore --domain kde-appearance --backup <backup-dir> --dry-run
```

## Dolphin integration

The `dolphin` domain is implemented in `tools/desksetup/domains/dolphin.py` and
registered beside `topbar` and `kde-appearance`. It uses
`tools/desksetup/managed_resources.py` for a narrow reviewed portable set:

- 4 managed files: original Dark Forest Dolphin `forest.qss` under the user
  config root (`dolphin/forest.qss`), `dark-forest-dolphin.svg` under the user
  data root (`icons/hicolor/scalable/apps/…`), an executable portable wrapper
  (`desksetup/dolphin/dark-forest-dolphin`, mode `0755`), and a minimal
  user-level `applications/org.kde.dolphin.desktop` override (mode `0644`) that
  invokes the wrapper without personal absolute paths;
- 24 explicit `dolphinrc` keys covering General display/navigation options,
  Columns/Compact/Details/Icons view appearance, and Places panel icon size;
- 1 external application prerequisite (`dolphin`, `LGPL-2.0-or-later`) that is
  never bundled or managed as an asset.

Only exact managed files and exact single-line `dolphinrc` keys are owned.
Bookmarks/places, recent files/history, open tabs/splits/sessions, window and
per-directory view metadata, personal-path content from pre-existing launcher overrides,
`dolphinui.rc`, preview plugin lists, MIME associations, and full live config
files are excluded. Backups store managed files and explicit original key
values/absence markers, never full `dolphinrc` content. See
[`dolphin.md`](dolphin.md) for the audit, defaults, provenance, exclusions, and
lifecycle details.

Example:

```sh
./desksetup-maintenance status --domain dolphin --json
./desksetup-maintenance build --domain dolphin
./desksetup-maintenance install --domain dolphin --dry-run
./desksetup-maintenance verify --domain dolphin
./desksetup-maintenance restore --domain dolphin --backup <backup-dir> --dry-run
```

## KDE / Plasma integration

The `kde-plasma` domain is implemented in `tools/desksetup/domains/kde_plasma.py`
and registered beside the existing domains. It uses
`tools/desksetup/managed_resources.py` for 24 reviewed portable keys and 8
managed effect files:

- 11 native KWin window motion/effect flags in `kwinrc [Plugins]`
  (`scaleEnabled`, `glideEnabled`, `squashEnabled`, `magiclampEnabled`,
  `darkforestgeometryEnabled`, `maximizeEnabled`, `fullscreenEnabled`,
  `slideEnabled`, `slidingpopupsEnabled`, `fadingpopupsEnabled`,
  `wobblywindowsEnabled`);
- 4 Scale override options in `kwinrc [Effect-scale]` (`Duration=200`,
  `CloseDuration=180`, `InScale=0.94`, `OutScale=0.975`), 1 geometry effect
  duration in `kwinrc [Effect-darkforestgeometry]` (`Duration=220`) and 3
  Slide options in `kwinrc [Effect-slide]` (`HorizontalGap=0`,
  `VerticalGap=0`, `SlideBackground=true`);
- 4 DarkForest-compatible decoration keys in
  `kwinrc [org.kde.kdecoration2]` (`BorderSize`, `BorderSizeAuto`,
  `ButtonsOnLeft`, `ButtonsOnRight`);
- 1 managed Plasma style selection in `plasmarc [Theme] name=DarkForest`,
  selecting the `kde-appearance`-owned original DarkForest Plasma Style;
- 3 original MIT-licensed KWin scripted effect files under
  `<target-root>/kwin/effects/darkforestgeometry/` (`metadata.json`,
  `contents/config/main.xml`, `contents/code/main.js`);
- 5 files for a minimal modified-upstream KWin 6.8.4 `scale` effect override
  under `<target-root>/kwin/effects/scale/` (`metadata.json`,
  `contents/config/main.xml`, `contents/ui/config.ui`, `contents/code/main.js`,
  `LICENSE`; GPL-2.0-or-later, opening path preserved, close-only
  `CloseDuration`/`OutQuad` refinement);
- external `kwin`, `plasma-workspace`, and `libplasma` components remain
  non-bundled LGPL prerequisites (long-tail Plasma assets fall back to the
  distribution `default` style).

No panels/widgets/activities, display/GPU state, hardware/input device tuning,
wallpaper paths, fonts/font rendering, locale, bookmarks/history, sessions,
shortcuts, MIME associations, global look-and-feel packages, or full KDE
configuration files are managed. Exact-key edits preserve unrelated content;
backups store key states plus config-file existence/mode metadata, never full
config files. The domain was deployed through the global CLI on 2026-12-26
and manually accepted for the current state only (future changes expected).
See [`kde-plasma.md`](kde-plasma.md) for audit, rationale, exclusions,
compatibility assumptions, lifecycle, deployment evidence, and acceptance
record.

Example:

```sh
./desksetup-maintenance status --domain kde-plasma --json
./desksetup-maintenance build --domain kde-plasma
./desksetup-maintenance install --domain kde-plasma --dry-run
./desksetup-maintenance verify --domain kde-plasma
./desksetup-maintenance restore --domain kde-plasma --backup <backup-dir> --dry-run
```


## Dock integration

The `dock` domain is implemented in `tools/desksetup/domains/dock.py` with
portable build/compatibility checks in
`tools/desksetup/domains/dock_build.py`. It uses the shared
`tools/desksetup/managed_resources.py` lifecycle for two generated targets:

- a user-local native Plasma Task Manager plugin
  (`<lib-root>/plugins/plasma/applets/org.kde.plasma.taskmanager.so`, mode
  `0755`) built from vendored Plasma 6.8.4 Task Manager sources with the
  accepted Dark Forest dock QML embedded;
- a scoped systemd user drop-in
  (`<config-root>/systemd/user/plasma-plasmashell.service.d/10-darkforest-dock-plugin.conf`,
  mode `0644`) setting `QT_PLUGIN_PATH` to the resolved plugin directory.

The canonical source root is `configurations/dock/resources/` with 128
source/build-input files and no prebuilt artifacts. Upstream Task Manager
sources retain GPL-2.0-or-later/LGPL-2.0-or-later notices; vendored
extra-cmake-modules build modules retain BSD/CC0/MIT notices; upstream license
texts are included. The build targets Plasma 6.8.4, Qt 6.12.x and KF6 6.33.x
initially and rejects incompatible versions before compiling or installing.

The domain owns only the plugin and drop-in; panel layout, panel/applet IDs,
applet configuration, pinned launchers, the system plugin directory, Top Bar,
KDE appearance, Dolphin, wallpaper, themes and unrelated systemd units/drop-ins
are outside its ownership. Existing unmanaged plugin/drop-in paths conflict by
default and require explicit `--adopt-existing`; an existing drop-in with
unrelated settings or another file that sets/affects `QT_PLUGIN_PATH` is a hard
conflict and is never merged or overwritten. Deployment never restarts Plasma
automatically. See [`dock.md`](dock.md) for provenance, compatibility, build
and deployment architecture, rollback/recovery and clean-machine prerequisites.

Example:

```sh
./desksetup-maintenance status --domain dock --json
./desksetup-maintenance build --domain dock
./desksetup-maintenance validate --domain dock
./desksetup-maintenance install --domain dock --dry-run
./desksetup-maintenance install --domain dock --dry-run --adopt-existing
./desksetup-maintenance verify --domain dock
./desksetup-maintenance backup --domain dock --label pre-change
./desksetup-maintenance restore --domain dock --backup <backup-dir> --dry-run
```


## Ghostty integration

The `ghostty` domain is implemented in `tools/desksetup/domains/ghostty.py`
and registered beside the existing five domains. It uses
`tools/desksetup/managed_resources.py` for one static config-root resource:

- `<config-root>/ghostty/config` (mode `0644`), built from
  `configurations/ghostty/resources/config` with the accepted fallback font
  order (`JetBrains Mono`, `Iosevka NF`), `font-style = Medium`,
  `font-size = 10`, inline Forest Retro palette, block cursor/selection,
  `124×30` initial-window target, opacity/blur, padding and GTK tab/toolbar
  settings;
- canonical manifest `configurations/ghostty/resources/manifest.json` with
  checksum, provenance, external prerequisites and Ghostty validation metadata.

Ghostty is checked for availability/version without automatic installation.
When available, build/validate/install/update use `ghostty +validate-config` and
`ghostty +show-config` in isolated temporary `HOME`/`XDG_CONFIG_HOME` trees.
Before deployment, active non-comment settings in the alternate
`<config-root>/ghostty/config.ghostty` file are reported as a hard conflict;
comments-only templates are allowed, and the alternate file is never modified,
adopted or deleted. `config.backup` and shell/font/theme configuration are
excluded. See [`ghostty.md`](ghostty.md) for accepted settings, font fallback
and external dependencies, licensing caveats, exclusions, lifecycle and manual
acceptance checklist.

Example:

```sh
./desksetup-maintenance status --domain ghostty --json
./desksetup-maintenance build --domain ghostty
./desksetup-maintenance validate --domain ghostty
./desksetup-maintenance install --domain ghostty --dry-run
./desksetup-maintenance install --domain ghostty --dry-run --adopt-existing
./desksetup-maintenance verify --domain ghostty
./desksetup-maintenance backup --domain ghostty --label pre-change
./desksetup-maintenance restore --domain ghostty --backup <backup-dir> --dry-run
```

## Dry-run and execution semantics

- `install`, `update`, `restore`, and `recover` require an explicit command
  invocation to change targets or state; they never apply changes implicitly.
- `--dry-run` on those commands returns the domain plan without changing
  targets, state, backups, or transaction journals. Staging builds may still
  write to the selected/build staging directory when a command is configured to
  rebuild staging.
- Domain capability validation and preflight checks run for every selected
  domain before any selected domain executes. Execution stops at the first
  failure; later domains are reported in `unexecutedDomains`.
- There is no cross-domain transaction or automatic global rollback yet. Each
  domain retains its own verified backup/rollback/recovery contract.
- `install`/`update` refuse unmanaged conflicts by default, including existing
  managed-key values in unmanaged config files. Only explicit
  `--adopt-existing` authorizes backing up and adopting those exact paths/keys.
- No command recursively deletes target directories or edits panel/runtime
  configuration.
- External prerequisites (for example the GPL-licensed Colloid base icon
  package) are never modified or relicensed by DeskSetup; only reviewed
  selection values are written. Bundled DarkForest-Graphite cursor assets are
  adapted from vinceliuice/Graphite-cursors under GPL-3.0-only with the
  upstream GNU GPL v3 `LICENSE` and complete adapted source preserved; the nine
  DarkForest-Colloid overlay SVGs retain their GPL-3.0-or-later provenance from
  Colloid.

## JSON and exit codes

Success JSON for operations has this shape:

```json
{
  "schemaVersion": 1,
  "command": "verify",
  "version": "0.13.0-milestone13",
  "ok": true,
  "exitCode": 0,
  "dryRun": false,
  "platform": {},
  "domains": [
    {
      "domain": "topbar",
      "ok": true,
      "exitCode": 0,
      "result": {}
    }
  ],
  "unexecutedDomains": []
}
```

`./desksetup-maintenance status --json` returns `schemaVersion`, `command`, `version`, `ok`,
`platform`, and `domains[]` status records. Usage/selection errors with
`--json` return an error object on stdout with `ok: false` and `exitCode`.

Exit codes:

- `0` — success.
- `1` — operation, verification, or domain failure.
- `2` — usage, selection, unknown-domain, or unsupported-capability error.
- `130` — interrupted.

## Registering future domains

Future domains register explicitly through `DomainRegistry`; there is no
automatic plugin loading or configuration language in this milestone:

1. Add an adapter under `tools/desksetup/domains/` implementing
   `DomainAdapter`:
   - `descriptor` with a lowercase kebab-case `id`, name, description,
     expected environment, and the exact supported capabilities from
     `build`, `validate`, `install`, `update`, `backup`, `verify`, `restore`,
     `recover`, and `status`;
   - `status(request)` returning a `DomainStatusReport` without changing state;
   - `execute(command, request)` delegating to the domain's own implementation;
   - optional `preflight(request)` and `format_result(command, result)`.
2. Register it in `tools/desksetup/builtin_domains.py` with
   `registry.register(MyDomain())`; `topbar`, `kde-appearance`, `dolphin`, and
   `kde-plasma` are currently registered.
3. Store local state under `request.state_dir_for(domain_id)` so the shared
   state layout remains `<state-root>/<domain-id>/`.
4. Reuse `managed_resources.py` when the domain is a narrow file/config-key set,
   or keep a domain-specific implementation for stronger semantics (as Top Bar
   does).
5. Add isolated tests covering status classification, capability checks,
   dry-run behavior, conflict handling, backup/restore/verification, failure
   paths, and multi-domain orchestration.
6. Update documentation and state explicitly which operations are genuinely
   implemented; do not register placeholder domains as supported.

## Current coverage and future work

Genuinely supported today:

- **Top Bar (`topbar`)**: build/staging validation, status, install, update,
  backup, verify, restore, and recovery, using the existing audited lifecycle.
- **KDE Appearance (`kde-appearance`)**: build/validate ownership manifest,
  status, install, update, backup, verify, restore, and recovery for the narrow
  Forest color scheme, DarkForest Aurorae theme, bundled GPL-3.0-only
  DarkForest-Graphite cursor theme and alias symlinks (plus repo-only adapted
  source inputs), DarkForest-Colloid overlay icons, and five reviewed KDE
  selection keys; the external Colloid base icon theme remains a prerequisite,
  not modified in place.
- **Dolphin (`dolphin`)**: build/validate ownership manifest, status, install,
  update, backup, verify, restore, and recovery for the original Dark Forest
  Dolphin QSS/icon assets, portable QSS wrapper/desktop-entry activation, and
  24 reviewed `dolphinrc` display/view keys; bookmarks, sessions, per-directory
  metadata, personal-path launcher content, and full live config copies are
  excluded.
- **KDE / Plasma (`kde-plasma`)**: build/validate the allowlisted manifest and
  managed KWin effect packages, status, install, update, backup, verify,
  restore, and recovery for 24 reviewed portable keys across `kwinrc` and
  `plasmarc` plus `darkforestgeometry` (original MIT, 220 ms OutCubic
  snap/minimize/restore) and the close-refined `scale` override (GPL-2.0-or-later,
  opening path unchanged, 180 ms OutQuad close), decoration border/button
  layout, default Plasma style; panels/widgets, hardware/display, wallpaper,
  fonts, locale, personal state, full config copies, and unrelated assets are
  excluded.
- **Dock (`dock`)**: build/stage the user-local native Task Manager plugin with
  embedded Dark Forest QML, generate the scoped systemd drop-in, and run
  status, install, update, backup, verify, restore, and recovery with
  compatibility checks and transaction safety; panel/applet layout, pinned
  launchers, system plugin directories and unrelated systemd resources are
  excluded.
- **Ghostty (`ghostty`)**: build/validate a single reviewed config-root file
  with Ghostty's own validation and effective-configuration inspection, block
  active alternate `config.ghostty` overrides, and run status, install, update,
  backup, verify, restore, and recovery for the accepted terminal config;
  fonts, themes, shell configuration and runtime state are excluded.

Not yet implemented as management domains:

- CachyOS system configuration and machine-specific profiles.
- Broader KDE Plasma/KWin configuration outside the reviewed appearance/settings
  subsets (panels, widgets, activities, fonts, wallpaper, display/output state,
  look-and-feel aggregation).
- Other applications and application-specific preferences beyond the reviewed
  Dolphin and Ghostty subsets (for example Dolphin
  `KFileDialog Settings`/`dolphinui.rc`, and broader terminal, shell and
  Fastfetch configuration).
- Shell environment (Bash, ble.sh, Starship, Fastfetch) and user tools.
- Theme/palette adapters beyond the reviewed KDE appearance/Dolphin subset,
  icon/cursor asset package management, palette-token QSS generation, and
  cross-domain combined backups.

## Tests

```sh
python3 tests/themes/test_theme_transitions.py
python3 tests/themes/test_theme_cli.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/desksetup/test_managed_resources.py
python3 tests/dock/test_dock.py
python3 tests/ghostty/test_ghostty.py
python3 tests/dolphin/test_dolphin.py
python3 tests/dolphin/test_dolphin_activation.py
python3 tests/kde_plasma/test_kde_plasma.py
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/center/test_topbar_center.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

CLI tests use isolated temporary target/state/config/stage roots and verify
command parsing, orchestration, status classification, Top Bar delegation,
dry-run safety, conflicts/adoption, backup/verify/restore/update/recovery
behavior, platform/state helpers, license headers, and multi-domain
registration. The KDE appearance and Dolphin suites add manifest/licensing
boundaries, config-root/data-root staging, managed executable modes,
allowlisted-file/missing-file domains, source integrity, lifecycle safety, settings
preservation, adoption, rollback, interrupted recovery, portable activation
behavior (space/XDG/missing-QSS fallback/desktop launch), and their
documentation invariants. The dock suite adds source/licensing/provenance
checks, accepted QML regression tokens, portable CMake/ECM plugin builds,
compatibility rejection, toolchain failure cleanup, generated artifact and
drop-in validation, spaces/HOME/XDG path handling, scoped systemd conflict
detection, adoption/backup/restore including absence, rollback, interrupted
recovery, and multi-domain coexistence. The theme management suite covers interactive/non-interactive public CLI navigation, active-theme state, theme composition/order, coherent pre-change recovery points, cross-domain apply/rollback, file/setting/mode/absence restoration, one-way restore semantics, conflict adoption preservation, failure/interruption recovery, snapshot tamper rejection, and privacy boundaries. The Ghostty suite adds reviewed-config
and manifest checks, Ghostty `+validate-config`/`+show-config` validation in
isolated XDG/HOME roots, missing-prerequisite failures, active alternate-config
conflict detection, comments/escaped-value parser coverage, spaces and
arbitrary XDG paths, lifecycle/adoption/backup/restore/rollback/recovery and
six-domain coexistence. No automated suite touches the live desktop.
