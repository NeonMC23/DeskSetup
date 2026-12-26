# Dark Forest Top Bar — Repository Source and Validation

Status: **Milestone 1 source import complete.** The repository now contains the
canonical source for the approved Dark Forest Top Bar files. Installation,
deployment, backup/restore commands, layout application, and live Plasma changes
are not implemented in this milestone.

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

## Static validation

Run the repository-only static validation suite from the repository root:

```sh
python3 tests/topbar/static/test_topbar_sources.py
```

The suite uses only the repository tree and Python standard library; it does
not read live Plasma files, transient test-harness directories, or backup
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
- governance boundaries (no repository LICENSE or CLI/deployment scripts yet).

## Boundaries and next steps

- Repository sources are authoritative; installed Plasma packages remain
  unmanaged deployment targets until future Milestones.
- Do not run installation/deployment tooling, edit live Plasma files, or
  restart Plasma as part of source/validation work.
- Milestone 2 (isolated build/package validation) may use this source tree in
  staging, but unresolved license/provenance decisions and the withheld launcher
  SVG remain owner decisions to settle before any public redistribution or
  deployment automation.
- Phase 12 remains unstarted.
