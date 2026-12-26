# Dark Forest Top Bar — Repository Source and Validation

Status: **Milestone 2 build and staging pipeline complete.** The repository
contains the canonical source for the approved Dark Forest Top Bar files and an
isolated build/staging pipeline for validating them. Installation, deployment,
backup/restore commands, layout application, and live Plasma changes are not
implemented in this milestone.

The Milestone 0 inventory and governance snapshot remain in
[`topbar-baseline.md`](topbar-baseline.md) and
[`topbar-source-inventory.json`](topbar-source-inventory.json).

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
    └── org.darkforest.topbar.showdesktop/
```

The future deployment mapping remains:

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

- **37 source/config/documentation files imported** under
  `themes/dark-forest/plasma/`:
  - 36 byte-identical `candidate` files from the Milestone 0 inventory, with
    matching SHA-256 checksums.
  - 1 sanitized `WeatherREADME.md` copy.
- **Imported documentation cleanup:** `WeatherREADME.md` no longer contains
  live-style containment/applet identifiers. The weather configuration example
  now lists generic key/value defaults without machine-specific section IDs.
  The technical description and Open-Meteo attribution were preserved; the
  refresh text now refers to the center applet rather than the former tray
  location of the weather module.
- **Excluded generated build outputs:** `libdfaudio.so` and
  `dfaudio_plugin.moc` are not imported. They must be built from
  `dfaudio_plugin.cpp`/`build.sh` in a future staging step.
- **Excluded launcher SVG:** `dark-forest-launcher-symbolic.svg` remains
  conditional and is not imported; its authorship and redistribution rights are
  still unresolved.
- **Excluded runtime/private state:** Plasma applet/panel configuration,
  panel/applet IDs, activity IDs, screen mappings, personal paths, weather
  coordinates, and location labels are not imported or reproduced in
  repository docs or tests.

No live source drift was found between the Milestone 0 inventory and this
import: all 38 live inventory entries matched their recorded checksums before
copying. The sanitized `WeatherREADME.md` is the only intentional content
difference from its live copy; all other imported candidate files match the
recorded baseline byte-for-byte.

## License and provenance status

Detailed evidence, confidence levels, third-party dependency findings, use
contexts, and the owner decision list are recorded in
[`topbar-licensing.md`](topbar-licensing.md) with the machine-readable
[`topbar-licensing-inventory.json`](topbar-licensing-inventory.json).

The owner has not yet approved a repository-wide license or resolved the
provenance questions recorded in `docs/topbar-baseline.md`. Accordingly:

- No `LICENSE` file is added.
- The four applet `metadata.json` files retain their existing
  `"License": "GPL-2.0+"` and `"Author": "Dark Forest local"` declarations.
- Source files, shared styles, and embedded DFAudio files still lack
  file-level copyright/license headers; their inclusion here does not invent
  ownership or establish redistribution permission.
- The launcher SVG remains withheld.
- Open-Meteo attribution remains preserved in `WeatherModule.qml`,
  `WeatherPopup.qml`, `WeatherApi.js`, and `WeatherREADME.md`.
- Owner approval is required before publication assumptions, licensing
  notices, or redistribution of unresolved assets are changed.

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
`/build/`). It mirrors the future deployment prefix:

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
        └── org.darkforest.topbar.showdesktop/
```

`STAGE_MANIFEST.json` records:

- schema/id/milestone and source inventory hash/count;
- component paths for shared styles and all four applets;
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

## Static validation

Run the repository-only Milestone 1 and Milestone 2 test suites from the
repository root:

```sh
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/build/test_topbar_staging.py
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
- governance boundaries (no repository LICENSE or DeskSetup CLI/deployment scripts yet).

The build/staging suite additionally checks clean source-to-staging
completeness, package structure, metadata/config XML, staged import resolution,
DFAudio build success and output validation, missing/corrupt source detection,
manifest checksum/integrity validation, repeated-build manifest equivalence
(excluding toolchain metadata), and safe cleanup without source or live-system
modifications. It uses temporary isolated staging directories and never reads
live Plasma state.

## Boundaries and next steps

- Repository sources are authoritative; installed Plasma packages remain
  unmanaged deployment targets until future Milestones.
- Do not run installation/deployment tooling, edit live Plasma files, or
  restart Plasma as part of source/validation work.
- Generated binaries and MOC output are permitted only under the git-ignored
  staging directory and must never be committed or placed in the canonical
  source tree.
- Milestone 2 staging is local build/package validation only; it must not be
  treated as a release or distribution. Unresolved license/provenance decisions
  and the withheld launcher SVG remain owner decisions before public
  redistribution or deployment automation.
- Phase 12 remains unstarted.
