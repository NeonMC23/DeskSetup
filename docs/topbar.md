# Dark Forest Top Bar — Repository Source and Validation

Status: **Top Bar lifecycle integration complete (Milestone 2.3); MIT
licensing formalized; Phase 12 Active Window Indicator implemented and
manually accepted.** The repository contains the canonical Dark Forest Top Bar
source, isolated build/staging pipeline, and a Top Bar-specific lifecycle for
install, update, backup, restore, verification, status, recovery, and dry-run
planning. The lifecycle never deploys or edits panels automatically;
machine-specific installation state, backups, and panel state stay outside the
repository.

The Milestone 0 inventory and governance snapshot remain in
[`topbar-baseline.md`](topbar-baseline.md) and
[`topbar-source-inventory.json`](topbar-source-inventory.json). Lifecycle
architecture, backup/restore format, recovery, and panel integration guidance
are detailed in [`topbar-lifecycle.md`](topbar-lifecycle.md).

## Repository source layout

Imported sources preserve the installed Plasma directory shape so the existing
relative QML import graph remains valid:

```text
themes/dark-forest/plasma/
├── topbar/
│   ├── TopBarStyle.qml
│   └── TrayStyle.qml
└── plasmoids/
    ├── org.darkforest.topbar.center/
    │   ├── metadata.json
    │   └── contents/
    │       ├── config/main.xml
    │       └── ui/
    │           ├── main.qml, MediaModule.qml, MediaButton.qml,
    │           │   MediaVisualizer.qml, ClockModule.qml,
    │           │   CalendarPopup.qml, CalendarMath.js, PopupState.qml
    │           ├── WeatherApi.js, WeatherSource.qml,
    │           │   WeatherGeocoder.qml, WeatherModule.qml,
    │           │   WeatherPopup.qml, WeatherREADME.md
    │           └── audio/
    │               ├── README.md, build.sh, dfaudio_dsp.h,
    │               │   dfaudio_plugin.cpp, qmldir
    ├── org.darkforest.topbar.tray/
    ├── org.darkforest.topbar.workspaces/
    ├── org.darkforest.topbar.showdesktop/
    └── org.darkforest.topbar.activewindow/
        ├── metadata.json
        └── contents/
            ├── config/main.xml
            └── ui/
                ├── main.qml, ActiveWindowModel.qml,
                │   ActiveWindowIndicator.qml, ActiveWindowFormat.js
```

The Active Window Indicator is a dedicated left-section applet placed
immediately after Workspaces: **Launcher → Workspaces → Active Window
Indicator**. It is installed through the lifecycle workflow; adding or
postponing the widget in a panel is an explicit manual Plasma Edit Mode action
because automatic panel editing is intentionally unsupported.

The deployment mapping is:

- `themes/dark-forest/plasma/topbar/` → `~/.local/share/plasma/topbar/`
- `themes/dark-forest/plasma/plasmoids/<package>/` →
  `~/.local/share/plasma/plasmoids/<package>/`

The applets continue to import the shared styles through
`../../../../topbar`, which resolves to the shared `topbar/` sibling when the
tree is deployed in that layout. Shared styles exist in one canonical location
and are not duplicated inside applet packages. Top Bar colors continue to derive
from `Kirigami.Theme` at runtime; no palette definitions are duplicated into QML
or JavaScript.

## Imported, conditional, and excluded files

- **43 source/config/documentation files** under `themes/dark-forest/plasma/`:
  - 37 files imported from the verified Milestone 0 baseline (36 original
    `candidate` files plus the sanitized `WeatherREADME.md`), now carrying
    Milestone 2.2 MIT SPDX/copyright notices and metadata updates where
    applicable.
  - 6 Phase 12 Active Window Indicator files added as original repository
    source (`org.darkforest.topbar.activewindow`), with current checksums
    recorded in `docs/topbar-source-inventory.json`.
- **Imported documentation cleanup:** `WeatherREADME.md` no longer contains
  live-style containment/applet identifiers. The weather configuration example
  now lists generic key/value defaults without machine-specific section IDs.
  The technical description and Open-Meteo attribution were preserved; the
  refresh text now refers to the center applet rather than the former tray
  location of the weather module.
- **Excluded generated build outputs:** `libdfaudio.so` and
  `dfaudio_plugin.moc` are not imported. They must be built from
  `dfaudio_plugin.cpp`/`build.sh` in the isolated staging step.
- **Excluded launcher SVG:** `dark-forest-launcher-symbolic.svg` remains
  conditional and is not imported; its authorship and redistribution rights are
  still unresolved.
- **Excluded runtime/private state:** Plasma applet/panel configuration,
  panel/applet IDs, activity IDs, screen mappings, personal paths, weather
  coordinates, and location labels are not imported or reproduced in
  repository docs or tests.

No live source drift was found between the Milestone 0 inventory and the
Milestone 1 import: all 38 live inventory entries matched their recorded
checksums before copying. The sanitized `WeatherREADME.md` was the only
intentional content difference at import. Milestone 2.2 subsequently added MIT
SPDX/copyright notices and updated applet metadata in the canonical repository
sources without modifying live Plasma files; current repository checksums are
recorded in the refreshed `docs/topbar-source-inventory.json`, and the original
Milestone 0/1 baseline remains in Git history.

## Transparency integration (2026-12-29)

The shared `TopBarStyle.qml` and `TrayStyle.qml` tokens were reduced to
integrate Top Bar modules and tray tiles into the translucent DarkForest
panel: base `moduleColor` / `appTileColor` 5% (was 56% / 42%), hover 14%,
pressed 22%, while borders, hover/active/focus/selection states, module
order, spacing, dimensions, animations, permanent weather outline/states,
popup lifecycle and applet behavior were preserved. Only these two shared
style files changed (43 other Top Bar files unchanged and verified `45/45`);
`docs/topbar-source-inventory.json` was refreshed (SHA-256
`70118017a7a4002e0a1729393b9d7fb2f6946d78a532d2fa41a02a42374813d8`). The
theme manager transition was `20261229T021742Z-4ab7d8d7`; Top Bar package
digest `001eca3c86f7e71fb77cb9e4bcb77d04cb597c007c0caeadd85a11774e45791f`.

## License and provenance status

Detailed evidence, historical audit findings, current MIT scope, third-party
dependency obligations, use contexts, and owner decision status are recorded in
[`topbar-licensing.md`](topbar-licensing.md) with the machine-readable
[`topbar-licensing-inventory.json`](topbar-licensing-inventory.json).

The repository's original project code and imported original Top Bar sources
are licensed under the **MIT License** (`LICENSE`, `Copyright (c) 2026
NeonMC23`). Current state:

- The five applet `metadata.json` files declare `"License": "MIT"` and
  `"Authors": [{"Name": "NeonMC23"}]`.
- In-scope original QML/JavaScript, shared styles, DFAudio C++/header/build
  files, config schemas, DeskSetup tools, and tests carry SPDX MIT identifiers
  and NeonMC23 copyright notices; JSON/docs are covered by root `LICENSE`.
- Third-party dependencies retain their own licenses and are not relicensed or
  bundled by DeskSetup's MIT grant.
- The launcher SVG remains excluded and is **not** MIT-licensed; its
  provenance/redistribution rights remain unresolved.
- Open-Meteo attribution remains preserved in `WeatherModule.qml`,
  `WeatherPopup.qml`, `WeatherApi.js`, and `WeatherREADME.md`; Open-Meteo data
  terms are separate from repository code licensing.
- Historical GPL licensing references in baseline/audit history are explicitly
  superseded and are not current license declarations.

## Phase 12 — Active Window Indicator

The left-section Active Window Indicator is implemented as the dedicated
`org.darkforest.topbar.activewindow` applet. It:

- reads `TaskManager.TasksModel.activeTask` and refreshes from model
  `activeTaskChanged`/`dataChanged` and related model signals, with no polling;
- works through Plasma's Wayland-compatible TaskManager model instead of
  X11-only window inspection;
- resolves application name (`AppName`, then `GenericName`, then readable
  `AppId`), window title when distinct and space permits, and application
  decoration with a fallback icon/name for missing metadata;
- hides safely when no valid active window exists, including disappearance,
  desktop transitions, invalid indices, launchers, and startup entries;
- keeps minimized windows identifiable and provides a tooltip state;
- supports click/Enter/Space activation through `TasksModel.requestActivate`
  with keyboard focus, accessible name/description, and focus/hover/pressed
  visual states;
- uses only shared `TopBarStyle` tokens (Kirigami/Plasma theme-aware colors,
  typography, radii, and animation durations), with no hardcoded palette;
- offers `maxWidth` (default 260, clamped 120–480) to constrain long titles
  while preserving an elided application name in narrow layouts;
- is isolated from the accepted center composition, which remains
  **MONOL → MPRIS → Clock → Weather → rightVisualizer**.

Tests are isolated from the live Plasma session:

```sh
python3 tests/topbar/activewindow/test_topbar_activewindow.py
```

The QML suite covers active-window changes, identity/icon resolution, missing
metadata fallback, long titles and constrained geometry, rapid switching,
window disappearance/desktop transitions, minimized windows, theme-token
bindings, and hover/pressed/focus/keyboard interaction states.

## Build and staging pipeline

The isolated pipeline is `tools/topbar/build_stage.py`. It reads only the
canonical source tree and the Milestone 0 source inventory, builds DFAudio in a
staging copy, validates the staged packages, and writes a deterministic
machine-readable manifest. It does not read or modify live Plasma files or
configuration.

Requirements for building the native plugin from the staged recipe:

- Python 3 (standard library only)
- POSIX shell and executable `build.sh`
- `moc` and Qt6 QML/Core development interfaces
- C++17 compiler (`g++` as used by the existing DFAudio build recipe)
- `pkg-config` with `Qt6Qml`, `Qt6Core`, and `libpipewire-0.3`

Commands, run from the repository root:

```sh
# Validate source integrity, build the plugin, stage and validate packages
python3 tools/topbar/build_stage.py stage

# Validate an existing staging directory and its manifest/checksums
python3 tools/topbar/build_stage.py validate

# Remove only the generated staging directory
python3 tools/topbar/build_stage.py clean
```

The default staging directory is `build/topbar-stage/` (git-ignored via
`/build/`). It mirrors the deployment prefix:

```text
build/topbar-stage/
├── STAGE_MANIFEST.json
└── plasma/
    ├── topbar/
    │   ├── TopBarStyle.qml
    │   └── TrayStyle.qml
    └── plasmoids/
        ├── org.darkforest.topbar.center/
        │   └── contents/ui/audio/{dfaudio_plugin.moc,libdfaudio.so}  # generated in stage only
        ├── org.darkforest.topbar.tray/
        ├── org.darkforest.topbar.workspaces/
        ├── org.darkforest.topbar.showdesktop/
        └── org.darkforest.topbar.activewindow/
```

`STAGE_MANIFEST.json` records:

- schema/id/milestone and source inventory hash/count;
- component paths for shared styles and all five applets;
- DFAudio build inputs with source and staged SHA-256 checksums;
- generated plugin outputs with checksums and sizes;
- relevant toolchain metadata (Python/platform, compiler, moc, pkg-config
  versions);
- every staged file with size and SHA-256, using relative POSIX paths only.

The manifest contains no absolute staging path or timestamp. Repeated staging
builds are expected to produce equivalent manifests excluding explicitly
variable toolchain metadata, and generated binaries are confined to the
staging directory. `clean` refuses to remove non-staging directories and
cannot remove the canonical source tree or protected repository directories.

## Lifecycle integration

The Top Bar-specific lifecycle tool is `tools/topbar/lifecycle.py`. It reuses
`tools/topbar/build_stage.py` for builds/validation and supports:

```sh
python3 tools/topbar/lifecycle.py build
python3 tools/topbar/lifecycle.py validate
python3 tools/topbar/lifecycle.py status
python3 tools/topbar/lifecycle.py install --dry-run
python3 tools/topbar/lifecycle.py install
python3 tools/topbar/lifecycle.py update --dry-run
python3 tools/topbar/lifecycle.py update
python3 tools/topbar/lifecycle.py backup --label <label>
python3 tools/topbar/lifecycle.py verify
python3 tools/topbar/lifecycle.py restore --backup <backup-dir> --dry-run
python3 tools/topbar/lifecycle.py restore --backup <backup-dir>
python3 tools/topbar/lifecycle.py recover --dry-run
python3 tools/topbar/lifecycle.py recover
```

It manages exact manifest-owned files under `~/.local/share/plasma/` and
tracks ownership/backups under `~/.local/state/desksetup/topbar/`, without
broad deletion or panel/config editing. Unmanaged Plasma files/applets are
preserved; conflicts require explicit `--adopt-existing` authorization; safe
updates use verified backups, transaction journals, per-file atomic writes,
automatic rollback on failure, and post-deploy checksum verification.
Backups contain only managed Top Bar files and manifest/installation metadata,
never panel IDs, activity UUIDs, weather location, or personal paths.
Deployment and panel integration are explicit user-authorized local actions;
see [`topbar-lifecycle.md`](topbar-lifecycle.md) for the full lifecycle
contract, manual panel-integration procedure, and manual acceptance record.

The global CLI exposes this lifecycle as the `topbar` domain
(`./desksetup --domain topbar <command>`) through the adapter under
`tools/desksetup/domains/topbar.py`; it delegates to the same lifecycle
functions and preserves the state path `~/.local/state/desksetup/topbar/`. See
[`cli.md`](cli.md).

## Static validation

Run the repository-only Top Bar test suites from the repository root:

```sh
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

The static suite uses only the repository tree and Python standard library; it
does not read live Plasma files, transient test-harness directories, or backup
directories. It checks:

- inventory JSON structure, counts, paths, and checksums;
- exact repository file set against approved inventory entries;
- exclusions (generated audio artifacts, launcher SVG, runtime state);
- applet metadata JSON and config XML schemas/defaults;
- package structure, DFAudio module descriptor/build recipe, and relative
  QML/JS imports;
- single canonical shared-style source and absence of hardcoded palette/hex
  values;
- sanitized weather documentation and preserved Open-Meteo attribution;
- forbidden private configuration, coordinates, panel/applet identifiers,
  activity UUIDs, personal paths, and generated binaries;
- governance boundaries (MIT `LICENSE` and consistent MIT metadata/notices;
  Top Bar lifecycle tooling lives under `tools/topbar/` and the global CLI
  architecture lives under `tools/desksetup/`).

The licensing-audit suite checks MIT `LICENSE`, applet metadata declarations,
SPDX/copyright metadata coverage, excluded-asset boundaries, dependency
inventory categories, and resolved/remaining owner decisions.

The build/staging suite additionally checks clean source-to-staging
completeness, package structure, metadata/config XML, staged import resolution,
DFAudio build success and output validation, missing/corrupt source detection,
manifest checksum/integrity validation, repeated-build manifest equivalence
(excluding toolchain metadata), and safe cleanup without source or live-system
modifications. It uses temporary isolated staging directories and never reads
live Plasma state.

## Boundaries and next steps

- Repository sources are authoritative; the lifecycle tool is the managed
  deployment implementation for the five Top Bar applets and shared styles,
  invoked directly or through the global `desksetup --domain topbar` interface.
- Implementation and tests use isolated temporary target/state roots only.
  Live deployment and panel integration require explicit user authorization
  after dry-run review and are never automatic.
- Automatic panel editing is intentionally unsupported; use the reversible
  manual Edit Mode procedure in `docs/topbar-lifecycle.md`.
- Automated tests validate source, staging, and lifecycle integrity; visual
  acceptance is manual-only and recorded separately in
  `docs/topbar-lifecycle.md`.
- Generated binaries and MOC output are permitted only under the git-ignored
  staging directory (or managed deployment targets when explicitly authorized)
  and must never be committed to the repository.
- Local lifecycle state/backups stay outside the repository; private user
  data and machine-specific panel/weather state are excluded.
- The launcher SVG remains excluded and unresolved; any binary redistribution
  must separately address third-party dependency notices/obligations.
- The global DeskSetup CLI architecture is implemented at Milestone 3 with
  Top Bar as the first supported domain; see [`cli.md`](cli.md). Future domains
  remain separate, explicitly registered implementations.
