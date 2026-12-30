# Dark Forest Top Bar — Repository Source and Validation

Status: **Top Bar lifecycle integration complete (Milestone 2.3); MIT
licensing formalized; Phase 12 Active Window Indicator implemented and
manually accepted; targeted visual refinements applied 2026-12-30
(weather icon/temperature spacing, ten-bar stereo visualizers, expanded
full-title active-window display).** The repository contains the canonical
Dark Forest Top Bar source, isolated build/staging pipeline, and a Top Bar-
specific lifecycle for install, update, backup, restore, verification, status,
recovery, and dry-run planning. The lifecycle never deploys or edits panels automatically;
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
  `AppId`), the window title when distinct (full when it fits, graceful right
  ellipsis only for genuinely long titles), and application decoration with a
  fallback icon/name for missing metadata;
- hides safely when no valid active window exists, including disappearance,
  desktop transitions, invalid indices, launchers, and startup entries;
- keeps minimized windows identifiable and provides a tooltip state;
- supports click/Enter/Space activation through `TasksModel.requestActivate`
  with keyboard focus, accessible name/description, and focus/hover/pressed
  visual states;
- uses only shared `TopBarStyle` tokens (Kirigami/Plasma theme-aware colors,
  typography, radii, and animation durations), with no hardcoded palette;
- offers `maxWidth` (default 480, clamped 120–480) so short and medium titles
  use the available left-side spacer fully; genuinely long titles cap at
  `maxWidth` with right ellipsis, while narrow layouts retain an elided
  application name;`fullContentFits` shows short titles even below the old
  40 px secondary minimum, and title changes/application switches recompute
  labels and width without moving the centered modules;
- is isolated from the accepted center composition, which remains
  **MONOL → MPRIS → Clock → Weather → rightVisualizer**.

Tests are isolated from the live Plasma session:

```sh
python3 tests/topbar/activewindow/test_topbar_activewindow.py
```

The QML suite covers active-window changes, identity/icon resolution, missing
metadata fallback, short/medium/long titles and constrained geometry, title
changes and application switches, rapid switching, window disappearance/desktop
transitions, minimized windows, theme-token bindings, and hover/pressed/focus/
keyboard interaction states.

## Targeted visual refinements (2026-12-30)

Narrowly scoped changes preserve module order, panel geometry, spacing outside
the noted pairs, animations, popup lifecycle, weather outline, Dark Glass
tokens and palette independence:

- **Weather module spacing**: `WeatherModule.qml` reduces `contentGap` from
  4 px to 2 px and tightens the right-aligned `temperatureWidth` slot from
  30 px to 24 px so the temperature sits substantially closer to its weather
  icon. The 15 px icon size, 12 px DemiBold temperature typography, 24 px
  module height, vertical centering, behavior, settings, tooltip, popup and
  all other spacing remain unchanged. Positive and negative two-digit
  temperatures fit the slot (runtime-verified).
- **MONOL / MONOR waveform bars**: each `MediaVisualizer` renders
  **10 bars per side** (exactly two more than the previous eight bars).
  DFAudio still provides eight real bands per channel (`bandsPerChannel: 8`);
  `barCount: bandsPerChannel + 2` samples that same low-to-high band span at
  ten evenly spaced positions with linear interpolation between neighboring
  bands, and the right visualizer mirrors the positions. Bar width 3 px, gap
  1 px, idle height 2 px, implicit height 22 px, colors, opacity, animation
  timings/easing and live level reactivity are unchanged; the active peak
  height was refined from 16 px to 19 px (+18.75%, within the requested
  15–20% amplitude adjustment) while bars remain vertically centered inside
  the unchanged 22 px component without clipping. The center section grows by
  16 px total and remains non-overlapping.
- **Active Window Indicator title display**: default `maxWidth` increases from
  260 to 480 (still clamped 120–480) so short and medium titles fit in the
  available left spacer while the centered composition stays fixed. A
  `fullContentFits` path shows complete short titles whose width is below the
  former `minimumSecondaryWidth` threshold and prevents primary/title width
  rounding truncation when the natural width fits; genuinely long titles cap
  at `maxWidth` and elide with `Text.ElideRight` without overflow. Title
  changes (`dataChanged`), application switches, missing-metadata fallbacks
  and narrow-layout hiding remain handled by the existing bindings/model.
- **Targeted tests**: `tests/topbar/center/test_topbar_center.py` /
  `CenterRefinementTests.qml` verify 10-bar symmetry, interpolation/audio
  reactivity and weather spacing/height/typography at runtime in isolation;
  `ActiveWindowTests.qml` adds short/medium/long-title, title-change and
  application-switch assertions; `test_topbar_sources.py` checks the canonical
  metrics/imports/inventory.

### Validation and deployment (2026-12-30)

- **Runtime weather check**: the live module rendered the unchanged 15×15 px
  icon and 12 px DemiBold temperature on the same vertical center with the
  temperature ink gap reduced from 18 px to 13 px at 1920×1080 (the 24 px
  temperature slot still fits both `11°` and `-20°`); module height remained
  24 px inside the 32 px panel, and the weather popup still opens.
- **Runtime visualizer/audio check**: idle and active capture at 1920×1080
  found exactly 10 bars in MONOL (x=706..744) and exactly 10 bars in MONOR
  (x=1173..1211), each 3 px wide with 1 px gaps, 39 px content width and
  unchanged 22 px implicit height. A temporary loudness-varying multi-tone
  playback produced changing bar heights across captures with mirrored
  left/right heights, confirming live audio reactivity; the temporary player
  was then closed.
- **Runtime active-window checks**: short title `Home` rendered fully at
  width 111 px; medium `Quarterly budget review and planning notes` rendered
  fully at width 311 px (beyond the old 260 px default); a genuinely long
  title capped at 474 px effective panel width with a right ellipsis. During
  those probes center/tray/show-desktop geometry stayed fixed
  (center x≈664, tray x=1390, show-desktop x=1885; left spacer adjusted
  422→222→59 px), and no overlap occurred. Changing the title live from
  `notes.txt` to the medium title grew the indicator 125→311 px and displayed
  the full text; activating Firefox switched identity/title with the full
  title visible.
- **Deployment**: final theme-manager transition
  `20261230T230305Z-d5432524` at
  `<state-root>/theme-manager/transitions/20261230T230305Z-d5432524`
  (applied `2026-12-30T23:03:06Z`; transition content digest
  `846c1f0658dd8f8cb83c1b5e272b2b7aa4275048950d10f90a9d1e752b74c13b`).
  Final `topbar` step replaced `ActiveWindowIndicator.qml` (1 replace,
  44 unchanged, 0 conflicts) on top of the first refinement transition
  `20261230T225334Z-e28478c7` (5 source files: weather, visualizer and active
  window files); both transition sets and backups remain recorded in the
  theme state. Topbar installed package digest
  `516b5f88e70292eedaeac9343e371349f5d2578fa54bc64bd0665993398e102d`,
  source manifest SHA-256
  `c792023dc470a4b56bb509bf10fd3732191cae0832c0ea59bc7421fc20c4ba7b`,
  source inventory SHA-256
  `88ed570917e060a813aa67d9fe95d16b67636754c380dad3010dd1694c1fe06a`;
  `verify` reports 45/45 files and `updateAvailable: false` after rebuilding
  and validating `build/topbar-stage` (45 files, 2 generated).
- **Recovery points**: final-transition `topbar` backup
  `20261230T230305Z-theme-pre-change-20261230T230305Z-d5432524` contains 45
  entries, content digest
  `18ade91e02c31a394648bb3467701aab886430e6741bddfc9ca7fcb09e3ba23f`,
  previous package digest
  `eb6c36ce2821e41bdb9c6c1573323811caf48b2224264ce12544bc5d2116954d`;
  backup verify passed and restore dry-run planned exactly 1 replacement and
  44 unchanged with no side effects. The earliest refinement backup
  `20261230T225334Z-theme-pre-change-20261230T225334Z-e28478c7`
  (digest `f2a6f6554a91e3b4126d30f43403a3b6e42e13fa6107f30e8c2074351fb0c34b`,
  previous package digest `001eca3c86f7e71fb77cb9e4bcb77d04cb597c007c0caeadd85a11774e45791f`)
  also verified and restores the pre-refinement 5-file state in dry-run.
  Final-transition neighboring domains were unchanged (`kde-appearance`
  backup `e97709138f4ea7dd11ab97af59cef166ebdd839419f3fe81e1ae45a4c856ea8b`,
  `kde-plasma` backup
  `6cd236a5b9b9d0704f32e6f3c5658c59c4dd5c4d071fa40f63753611dc1f453f`,
  `dolphin` backup
  `1af8cf9301810dce3ae926815aca502d06f97f026ad94940c96c28898b938f7d`,
  `ghostty` backup
  `61795806c95f34e12d720d7ce983659d00e371dd9c320ecf45391a9e333ccfc7`);
  `dock` again rebuilt only its known non-bit-reproducible generated plugin
  `.so` (backup
  `13dfc6f0e5f6d378e0dcad29f8ac23520afdf4a6058fa6861fe214f6a46b22c4`).
  All backup verifies and restore dry-runs passed.
- **Preservation**: `plasma-plasmashell.service` was restarted after each
  deployed QML batch to load the updated applets (no unit/config edits);
  panel geometry remains top bar height 32 (not floating) and Dock height 36
  (floating), module order unchanged, Meta shortcut, Ghostty, Dolphin, KWin
  blur, Dark Glass Plasma Style and all unrelated domains untouched.

### Waveform amplitude refinement (2026-12-31)

`MediaVisualizer.qml` increases the active peak bar height from 16 px to
19 px (+18.75%, within the requested 15–20% amplitude adjustment) by changing
`maxHeight` to 19; the 2 px idle bar, 3 px bar width, 1 px gap, 10 bars per
side, band mapping/interpolation, colors, opacity, 70/120 ms animations and
22 px implicit height are unchanged. The bars container now centers inside
the full 22 px height so idle bars keep their exact pixel rows and the
19 px peak remains vertically centered with 1.5 px top/bottom margins and no
clipping. No DFAudio backend/plugin source or other Top Bar module was
modified.

- **Runtime validation (1920×1080)**: idle screenshots showed exactly 10
  bars per side, all 2 px tall on rows 15–16 (same as before); multi-tone
  playback produced 10 visible responsive bars per side across captures,
  heights changed on every capture, mirrored heights matched within 1–2 px
  capture rounding, vertical centers stayed at 15.5–16.0 px inside the 22 px
  component, and observed peak height reached 14 px versus 12 px in the
  pre-refinement capture (configured peak 19 px vs 16 px). Temporary player
  was closed and sink volume left restored.
- **Tests**: full suite passed — 18 modules / 149 tests, 0 failures; center
  QML tests assert `maxHeight === 19`, 16→19 ratio within 15–20%, shared
  amplitude, unchanged 22 px height, 2 px idle height and 10-bar symmetry.
- **Deployment**: final transition `20261230T232023Z-c7f42417` at
  `<state-root>/theme-manager/transitions/20261230T232023Z-c7f42417`
  (applied `2026-12-30T23:20:23Z`; content digest
  `665c783631a7a7334dd486059bdc210bfeb213d89054c3e299f764c177fbd1dc`)
  replaced only `MediaVisualizer.qml` (1 replace, 44 unchanged, 0 conflicts)
  on top of `20261230T231828Z-87c13e9a`. Top Bar installed package digest
  `1f43d65d8c40802dd9a409b4978cd0d19f2c9eec5e9594a5e7c7dea3f5687c11`,
  source manifest SHA-256
  `4b0d024963df37ca5cfda2feaed150d8fed19e7bfd1410116f68867811958c59`,
  source inventory SHA-256
  `bcaeadd6fbcd77f349912d15a37e3f689612387fbc8f270cfaf8b5fe2c9e086c`;
  stage rebuilt/validated (45 files, 2 generated), status 45/45 verified,
  `updateAvailable: false`.
- **Recovery**: final-transition Top Bar backup
  `20261230T232023Z-theme-pre-change-20261230T232023Z-c7f42417` has 45
  entries, content digest
  `4eb363f7ce892dc34b1a573b22af00ff44325672a99c2944fbf8f3639d050149`,
  previous package digest
  `08522e878c2dc71e9eba4a6076d288e88132401478123a969b891e2da8e2f247`;
  backup verify and restore dry-run (1 replacement, 44 unchanged) passed.
  Pre-amplitude backup
  `20261230T231828Z-theme-pre-change-20261230T231828Z-87c13e9a`
  (digest `c30a798389cbd35c054a5625691c421aa7fa0103382effb6cbc21013a17e8a9a`,
  previous package digest
  `516b5f88e70292eedaeac9343e371349f5d2578fa54bc64bd0665993398e102d`)
  also verified and restores the prior 16 px amplitude in dry-run.
  Neighboring final-transition domains were unchanged (`kde-appearance`
  backup `7eb0a450d0ec0b39dfba937b83fdb8270c6dde3a6e870e7836ee3c882f4fbe30`,
  `kde-plasma` backup
  `960ececa7ecae8bf8b4fc69ad5b32a24b2a1f36396024b78a624482caed91f95`,
  `dolphin` backup
  `3fae27f374c2f623f213688366dcd560a9ac45255df24e9fb88723cc80286006`,
  `ghostty` backup
  `67170d36b94426f0450f83fb11fd33151801e4a418db30a2014a0b998e339275`);
  `dock` rebuilt only its known non-bit-reproducible generated `.so`.
  The earlier amplitude rollout transition had detected and repaired
  pre-existing Dolphin `dolphinrc [General] LockPanels=false` drift through
  the theme manager (1 create; effective behavior unchanged); the final
  transition left Dolphin unchanged. All backup verifies and restore dry-runs
  passed. No audio backend, DFAudio, Plasma Style, Dock QML, Ghostty,
  Dolphin, KWin or GTK configuration was edited.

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
python3 tests/topbar/center/test_topbar_center.py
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
