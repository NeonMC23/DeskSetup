# Dark Forest Top Bar — Milestone 0 Baseline and Governance

Status: **Milestone 0 governance baseline** (historical snapshot). The approved
source import and repository layout established in Milestone 1 are documented
in [`topbar.md`](topbar.md). This document remains the Milestone 0 inventory,
provenance, and compatibility baseline; no live Plasma files were modified
during Milestone 0.

**Licensing update (Milestone 2.2):** the original project and Top Bar sources
are now formalized under MIT (`LICENSE`, Copyright (c) 2026 NeonMC23), with
applet metadata updated from the historical GPL-2.0+ declaration and
SPDX/copyright notices added to in-scope original sources. The GPL references
and open ownership questions below are preserved as superseded audit history;
see [`topbar-licensing.md`](topbar-licensing.md) for the current licensing
position. The machine-readable source inventory was refreshed in Milestone 2.2
to track the current canonical repository files; the original Milestone 0/live
baseline remains in Git history.

Machine-readable source inventory and checksums:
[`topbar-source-inventory.json`](topbar-source-inventory.json).

## 1. Source inventory and checksums

The inventory was audited read-only from the installed source assets under
`~/.local/share/plasma/` plus the launcher icon under `~/.local/share/icons/`.
Paths in the JSON inventory are relative to `~/.local/share`.

| Component | Source root | Candidate files | Conditional files | Notes |
|---|---|---:|---:|---|
| Center applet | `plasma/plasmoids/org.darkforest.topbar.center/` | 20 | 1 | QML/JS, metadata, config schema, weather/audio documentation, DFAudio source/build files. `WeatherREADME.md` is conditional pending identifier sanitization. |
| Tray applet | `plasma/plasmoids/org.darkforest.topbar.tray/` | 8 | 0 | Metadata, config schema, QML/JS tray, monitor, and tile components. |
| Workspaces applet | `plasma/plasmoids/org.darkforest.topbar.workspaces/` | 3 | 0 | Metadata, config schema, QML. |
| Show Desktop applet | `plasma/plasmoids/org.darkforest.topbar.showdesktop/` | 3 | 0 | Metadata, config schema, QML. |
| Shared Top Bar styles | `plasma/topbar/` | 2 | 0 | `TopBarStyle.qml`, `TrayStyle.qml`. |
| Launcher SVG asset | `icons/hicolor/scalable/apps/` | 0 | 1 | Custom symbolic launcher icon; blocked pending authorship/rights confirmation. |
| **Total** | | **36** | **2** | **38 inventoried files**. |

Each of the 38 inventoried files has a SHA-256 digest in the JSON inventory.
The two generated DFAudio artifacts are excluded and are not checksummed as
candidate sources. Validation recomputes each digest from the live installed
file and verifies that every inventoried path exists and is a regular file.

No live source files are copied into the repository during Milestone 0. The
JSON inventory is the only machine-readable record of the installed files.

## 2. Exclusions

The following are explicitly excluded from the public source inventory:

- Generated DFAudio outputs:
  - `plasma/plasmoids/org.darkforest.topbar.center/contents/ui/audio/libdfaudio.so`
    — compiled shared library; must be rebuilt from source.
  - `plasma/plasmoids/org.darkforest.topbar.center/contents/ui/audio/dfaudio_plugin.moc`
    — generated MOC output; must be regenerated during build.
- Runtime/private Plasma configuration:
  - `~/.config/plasma-org.kde.plasma.desktop-appletsrc`
  - `~/.config/plasmashellrc`
- Panel IDs, applet IDs, activity IDs, screen mappings, desktop icon positions,
  live user preferences, personal paths, weather coordinates, and location
  labels.
- Unrelated local components such as the bottom dock applet, local theme
  overrides, and Dolphin-specific assets.

`WeatherREADME.md` contains example Plasma containment/applet identifiers in a
configuration snippet. It is inventoried as **conditional** and must be
sanitized before any Milestone 1 import. The launcher SVG is also conditional
because its authorship and redistribution rights are not yet established.

## 3. Provenance and license findings

### Applet metadata declarations

All four applet `metadata.json` files declare:

- `"Authors": [{"Name": "Dark Forest local"}]`
- `"License": "GPL-2.0+"`

The declared versions are `1.0` for center, workspaces, and Show Desktop, and
`7.1` for tray. No external repository, upstream commit, or separate
provenance record is referenced in the metadata.

### Source-file headers

No inventoried non-metadata source, configuration, shell, C++, header, QML,
JavaScript, Markdown, or SVG file contains a file-level copyright notice,
SPDX identifier, or explicit license grant. The `"GPL-2.0+"` declaration exists
only in the four applet `metadata.json` files.

### Shared styles and embedded DFAudio plugin

`TopBarStyle.qml`, `TrayStyle.qml`, the DFAudio source/build files, and
`qmldir` are not accompanied by separate author or license statements. The
center applet metadata is the only package-level license declaration near the
embedded plugin, and the shared styles live outside any applet package. Their
intended license coverage is therefore undocumented and requires owner
confirmation.

### Launcher SVG

`dark-forest-launcher-symbolic.svg` contains SVG paths and a symbolic
`currentColor` style class, with no author, copyright, license, source URL, or
embedded RDF/title/description metadata. Its authorship and redistribution
rights are not established by the artifacts themselves. It must not be
published until the owner confirms ownership and intended licensing, or
approves excluding/replacing it.

### Third-party dependencies and attribution

No vendored third-party source files were identified in the inventory. The Top
Bar uses system-provided Qt, KDE Frameworks/Plasma, KWin, PipeWire, and
WirePlumber APIs, plus system icon/theme/font resources. Those dependencies are
not bundled in this baseline and remain subject to their own upstream terms.

The weather integration uses Open-Meteo forecast and geocoding endpoints. The
source documentation records Open-Meteo data/place-search licensing under
CC BY 4.0 and the required “Weather data and place search by Open-Meteo.com”
attribution. The UI includes attribution in the weather popup footer and
tooltip. This is an attribution requirement for the weather service data, not a
license grant for the Top Bar code. Attribution must be preserved if the
weather module is published or redistributed.

### Repository-wide licensing implication

The DeskSetup repository currently has no `LICENSE` file. Publishing packages
whose metadata declares `GPL-2.0+` requires an explicit repository-wide
licensing decision compatible with those declarations, plus clear file-level
notices or an approved package-wide licensing statement. No license file or
license claim is added in Milestone 0 because that decision requires the
owner's approval.

## 4. Technical compatibility baseline

### Current component order

The installed center applet's `centerRow` source order is:

**MONOL (left audio visualizer) → MPRIS (MediaModule) → Clock/Date → Weather → right audio visualizer**

The left and right `MediaVisualizer` components are distinct channel-bound
instances (`leftChannel: true` and `leftChannel: false`). The order above is
verified from the installed QML layout structure; it is not a claim of visual
approval for the latest popup recovery or MONOL positioning.

### Compatibility baseline

Audited host baseline:

- Plasma Workspace / Plasma Desktop `6.8.4`
- KWin `6.8.4` (Wayland session)
- Qt `6.12.1` (`qt6-base`, `qt6-declarative`)
- Kirigami `6.33.0`, KItemModels `6.33.0`
- PipeWire / `libpipewire` `1.6.12`, WirePlumber `0.5.21`
- C++ toolchain: GCC `16.2.1`, Qt `moc` `6.12.1`
- Package metadata declares `X-Plasma-API-Minimum-Version: 6.0`; the tray
  package declares `X-Plasma-ContainmentType: CustomEmbedded`.

The minimum-version fields are package declarations, not a tested compatibility
matrix. Only the audited host baseline above is technically verified.

### Runtime dependencies

- Plasma/Qt QML runtime, `QtQuick`, `QtQuick.Controls`, `QtQuick.Layouts`,
  and QML `XMLHttpRequest`.
- KDE QML modules: Kirigami, KItemModels, `org.kde.ksysguard.sensors`,
  `org.kde.plasma.private.mpris`, `org.kde.kwindowsystem`,
  `org.kde.taskmanager`, and `org.kde.plasma.workspace.dbus`.
- Plasma Core/Plasmoid APIs and native Plasma popup rendering.
- KWin DBus integration for workspace switching; KWindowSystem for Show
  Desktop.
- PipeWire/WirePlumber and `libpipewire-0.3` runtime library for DFAudio.
- Network access to Open-Meteo HTTPS endpoints for weather data and geocoding;
  no API key is required.
- Native system tray backend and embedded Plasma applets for the custom
  embedded tray; the tray package depends on runtime containment configuration
  that is not portable panel state.

### Build dependencies and DFAudio assumptions

`audio/build.sh` assumes a POSIX shell, `moc` (default
`/usr/lib/qt6/moc`, overridable through `MOC`), `g++`, and `pkg-config` with
`Qt6Qml`, `Qt6Core`, and `libpipewire-0.3` development interfaces. It:

1. generates `dfaudio_plugin.moc` from `dfaudio_plugin.cpp`;
2. compiles `libdfaudio.so` as a position-independent shared library with
   C++17;
3. is loaded through the adjacent `qmldir` module `DFAudio`, plugin
   `dfaudio`, classname `DFAudioPlugin`.

The compiled plugin links Qt6 QML/Core (with Qt6 Network in its runtime
transitive dependencies) and `libpipewire-0.3`. Generated `.moc` and `.so`
outputs are build artifacts and are never repository sources.

### Relative QML import requirements

Each applet `contents/ui/main.qml` imports the shared style directory using a
relative path equivalent to `../../../../topbar`. The deployment layout must
therefore keep the shared directory at `~/.local/share/plasma/topbar/` as a
sibling of `~/.local/share/plasma/plasmoids/`; moving or packaging styles only
inside one applet would break the other applets. `TrayStyle.qml` imports its
sibling directory, and the center applet imports its local `audio` module and
`WeatherApi.js`.

### Weather attribution requirements

- Forecast endpoint: `https://api.open-meteo.com/v1/forecast`
- Geocoding endpoint: `https://geocoding-api.open-meteo.com/v1/search`
- Attribution must remain visible in the weather popup footer and tooltip:
  “Weather data and place search by Open-Meteo.com”.
- Weather README records the provider's CC BY 4.0 data attribution and public
  API limits.

### Theme and icon dependencies

- Top Bar color tokens derive from `Kirigami.Theme` at runtime; no palette
  color table is embedded in `TopBarStyle.qml`/`TrayStyle.qml`.
- Native popup backgrounds and blur rely on the active Plasma theme and KWin
  blur support (the accepted environment currently uses the stock `default`
  Plasma theme).
- Symbolic icon names are resolved through the system icon theme (including
  weather, media, navigation, Show Desktop, and tray overflow icons). The
  accepted environment uses `Colloid-Green-Everforest-Dark`; third-party icon
  themes are external prerequisites, not repository assets.
- Typography inherits the system font through `Kirigami.Theme.defaultFont`;
  the accepted font and icon themes are not bundled or licensed by this
  baseline.

### Verified vs pending manual acceptance

Verified for this baseline: installed source inventory, SHA-256 consistency,
JSON/XML/metadata parsing, installed center source order, relative import
target existence, and presence/versions of the host runtime modules.

Not verified or claimed as accepted: live rendering after the latest popup
recovery, MONOL positioning visual approval, popup transparency/blur
appearance, calendar/weather switching acceptance, tray icon appearance,
weather frame appearance, live audio visualization, panel geometry, or a
fresh-machine installation. These remain pending explicit manual visual
acceptance.

## 5. Integration boundaries

- Repository sources are authoritative once Milestone 1 begins; installed
  Plasma packages are managed deployment targets, not edited as sources.
- User applet preferences remain outside public defaults; `contents/config/main.xml`
  is the schema/default source and live `appletsrc` holds user values.
- Weather coordinates and location labels remain private and must never be
  committed, logged, included in checksums of public sources, or placed in
  public fixtures. Defaults remain unconfigured.
- Panel IDs, applet IDs, activity IDs, screen mappings, desktop positions, and
  machine-specific layout state are never portable configuration.
- Generated DFAudio binaries and MOC output are build artifacts, never
  committed; build scratch files stay outside the repository.
- Existing DeskSetup configuration, documentation, hardware fragments, palettes,
  themes, and unrelated environment components remain untouched by this
  baseline.
- Shared styles remain a single shared source; do not duplicate them into each
  applet package.
- Third-party assets and environment prerequisites are not imported merely
  because the accepted desktop currently uses them.

## 6. Unresolved owner decisions

1. **Repository-wide license:** Which license should DeskSetup use, and is it
   compatible with the four applet metadata declarations of `GPL-2.0+`?
   Decide whether to add a repository `LICENSE` and file-level notices during
   Milestone 1.
2. **Applet source ownership/coverage:** Confirm that the locally installed
   applet source files are original project work or identify any upstream
   origins, and confirm the intended license and copyright holder. Replace
   placeholder author label `"Dark Forest local"` with the owner-approved
   attribution where required.
3. **Shared styles and DFAudio licensing:** Confirm explicit licensing for
   `TopBarStyle.qml`, `TrayStyle.qml`, and the embedded DFAudio source/build
   files, which are not independently covered by a documented source header.
4. **Launcher SVG rights:** Confirm authorship, copyright ownership, and
   redistribution/license terms for `dark-forest-launcher-symbolic.svg`, or
   approve excluding/replacing it before Milestone 1.
5. **Weather documentation sanitization:** Approve replacing the example
   containment/applet identifiers in `WeatherREADME.md` with generic
   placeholders before it enters the public repository.
6. **External prerequisites policy:** Decide whether Colloid icon theme, system
   font choices, Plasma `default` theme/KWin blur, and other third-party
   environment resources remain documented prerequisites only (do not vendor
   uncertain assets), and confirm responsibility for maintaining weather
   attribution.

## 7. Conditions required before Milestone 1

- Owner approves the repository-wide license and confirms authorship/licensing
  for applet sources, shared styles, DFAudio, and the launcher SVG; or
  explicitly excludes or replaces any blocked asset.
- `WeatherREADME.md` is sanitized to remove example containment/applet IDs.
- The launcher SVG decision is recorded (approved asset with license notice, or
  excluded/replaced).
- The 38-file inventory checksums are re-verified against the immutable
  baseline immediately before import; any live changes require a new baseline
  review.
- Generated `.so`/`.moc` files remain excluded from repository and import
  procedures explicitly build them in staging.
- The Milestone 1 source layout preserves the relative shared-style import
  path and keeps public defaults separate from private/runtime configuration.
- Existing DeskSetup configuration and unrelated environment components remain
  untouched; Phase 12 remains unstarted.
