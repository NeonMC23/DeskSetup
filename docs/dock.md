# Dark Forest Dock Domain (Milestone 9)

Status: **Implemented, deployed through DeskSetup on 2026-12-26 using explicit
adoption with a pre-install backup, and accepted by the user for the current
deployment.** After Plasma activation the user explicitly confirmed that the
resulting Dock appears correct and functional. This domain makes that accepted
implementation reproducible, portable, version-aware, deployable and
recoverable without changing the accepted visuals, native Task Manager backend
or panel/applet layout.

## Purpose and ownership boundaries

The domain owns exactly two deployed resources:

1. a user-local build of the native Plasma Task Manager plugin with the
   Dark Forest dock QML embedded;
2. a scoped systemd user drop-in that sets `QT_PLUGIN_PATH` for
   `plasma-plasmashell.service`.

It deliberately does **not** own or modify:

- panel layout, panel IDs, panel height, floating/auto-hide settings or
  panel geometry;
- applet instances, Task Manager applet configuration, pinned launcher lists,
  `iconSpacing`, hover configuration or window/application state;
- the system-wide plugin directory, KDE packages, Qt/KF6 libraries, Plasma
  themes, icons, cursors, window decoration, Top Bar, Dolphin, wallpaper,
  terminal or shell configuration;
- the local source-only plasmoid package or old ad-hoc build directories on
  the accepted workstation.

The accepted dock's geometry and panel IDs are evidence from the live
workstation, not portable configuration defaults. The domain does not create a
dock panel or add a Task Manager applet; those remain user desktop layout.

## Read-only audit baseline

Baseline repository state before Milestone 9:
`0658e072b42aa07eec338d68883fe9a7fb7137d9` (`0.8.0-milestone8`).

The accepted live implementation used:

- KDE Plasma 6.8.4, KWin 6.8.4, Wayland;
- a bottom Plasma panel with an existing Icons-Only Task Manager applet
  (`org.kde.plasma.icontasks`);
- a user-local native plugin built from the Plasma 6.8.4 Task Manager sources
  with the customized dock QML embedded;
- a scoped systemd drop-in setting `QT_PLUGIN_PATH` for
  `plasma-plasmashell.service`.

Critical audit finding: the earlier local `org.kde.plasma.icontasks` QML
override was not actually loaded by Plasma. The Task Manager C++ plugin embeds
its QML at build time, and `X-Plasma-RootPath: org.kde.plasma.taskmanager`
causes Plasma to load that plugin and its embedded QML. The accepted solution
therefore builds a user-local copy of the same native plugin with the custom
QML embedded and puts its plugin directory first through `QT_PLUGIN_PATH`.
The existing applet identity, panel layout and applet configuration remain
unchanged.

## Canonical source inventory and provenance

Canonical source root: `configurations/dock/resources/`.

Ownership manifest: `configurations/dock/resources/manifest.json`.

Compatibility metadata: `configurations/dock/resources/compatibility.json`.

The manifest records 128 build-input source files and 2 generated deployment
targets. The canonical source tree contains no `.so`, `.moc`, `.o`, build
directories or personal absolute paths.

| Area | Canonical path | Classification | License |
|---|---|---|---|
| Dark Forest dock modifications | `qml/main.qml`, `qml/Task.qml`, `qml/ConfigAppearance.qml` | Modified upstream KDE Plasma 6.8.4 Task Manager QML; accepted live hashes recorded | `GPL-2.0-or-later` |
| Unchanged Task Manager QML/JS | other `qml/**` files | Upstream KDE Plasma 6.8.4, byte-identical | `GPL-2.0-or-later` or `LGPL-2.0-or-later` per SPDX header |
| Native plugin backend | `plugin/backend.*`, `plugin/smartlauncherbackend.*`, `plugin/smartlauncheritem.*` | Upstream KDE Plasma 6.8.4, byte-identical | `GPL-2.0-or-later` |
| Plugin metadata | `plugin/metadata.json` | Upstream KDE Plasma 6.8.4, byte-identical | `GPL-2.0-or-later` (`GPL-2.0+` metadata field) |
| Plugin config schema | `plugin/main.xml` | Upstream schema modified with seven Dark Forest dock token entries | `GPL-2.0-or-later` |
| Build recipe | `plugin/CMakeLists.txt` | Derived from upstream Task Manager build recipe; adapted for vendored ECM, `Plasma_DIR` and deterministic build flags | `GPL-2.0-or-later` |
| KConfigXT support | `plugin/kcms/recentFiles/*` | Upstream KDE Plasma 6.8.4 support files | `LGPL-2.0-or-later` |
| Build modules | `ecm/modules/`, `ecm/kde-modules/` | Vendored extra-cmake-modules build-only modules | BSD/CC0/MIT per file; ECM copying notice and license texts included |
| Compatibility metadata | `compatibility.json` | Original DeskSetup metadata | `MIT` |
| Upstream license texts | `licenses/GPL-2.0-or-later.txt`, `licenses/LGPL-2.0-or-later.txt` | Verbatim upstream KDE license texts | Respective license texts |

Upstream provenance:

- **KDE plasma-desktop** tag `v6.8.4`, commit
  `01c1dbab35ac4c89d0235ef0420924f2c8b0f6ad`,
  `applets/taskmanager/` and `kcms/recentFiles/` support files. Copyright
  notices are retained in each source file; `GPL-2.0-or-later.txt` and
  `LGPL-2.0-or-later.txt` are included.
- **KDE extra-cmake-modules** commit
  `f24e14bfb085d85decec1f142f3c93d1464b53a4`, vendored only for reproducible
  CMake configuration. The `modules/` and `kde-modules/` build recipes retain
  their SPDX headers; `ecm/COPYING-CMAKE-SCRIPTS` and the ECM license texts are
  included.

DeskSetup's repository MIT license does not relicense the upstream KDE source
files; those files remain under their own GPL/LGPL terms. The generated plugin
combines the GPL-2.0-or-later Task Manager backend and QML and is therefore
treated as `GPL-2.0-or-later`. No prebuilt plugin binary is committed or
distributed as a portable source resource.

## Compatibility matrix and dependencies

| Component | Supported range | Observed in accepted environment | Notes |
|---|---|---|---|
| Plasma (`plasmashell`) | `6.8.4` exactly | `6.8.4` | Embedded QML and C++ are pinned to the plasma-desktop v6.8.4 source; wider ranges require a reviewed rebase. |
| Qt (`Qt6Core`, `Qt6Qml`) | `6.12.0`–`6.12.99` | `6.12.1` | Built against the Qt 6.12 QML/Quick ABI. |
| KF6 (`KF6CoreAddons` and required KF6 modules) | `6.33.0`–`6.33.99` | `6.33.0` | Required KF6 development modules for configure/build. |
| CMake | `>= 3.16` | `3.31.6` (verified user-local configured toolchain) | Build tool only; not bundled. |
| C++ compiler | C++17 capable | GCC 16.2.1 | Build tool only; not bundled. |
| `make` | present | present | CMake Unix Makefiles generator. |
| `pkg-config` | present | present | Used for version/dependency detection. |

Build dependencies also include the development packages for Qt6
Core/Qml/Quick, KF6 Config/CoreAddons/GuiAddons/GlobalAccel/I18n/KIO/
Notifications/Service/WindowSystem/XmlGui/PulseAudioQt, Plasma/PlasmaQuick,
Plasma Activities/ActivitiesStats, KSysGuard and LibNotificationManager, as
used by the upstream Task Manager plugin recipe. The build fails clearly before
compiling when the Plasma/Qt/KF6 compatibility ranges or required tools or
development packages are missing. Packages are never installed automatically.

## CMake and toolchain discovery

The Dock domain resolves the CMake executable without installing or downloading
anything automatically. Both the public theme manager (`desksetup`) and
`desksetup-maintenance` use the same discovery order in
`tools/desksetup/domains/dock_build.py`:

1. `DESKSETUP_DOCK_CMAKE` — explicit Dock-specific executable path;
2. `CMAKE_BIN` — existing explicit build-tool override;
3. an explicit DeskSetup toolchain configuration file:
   - `DESKSETUP_TOOLCHAIN_CONFIG` when set, otherwise
   - `<XDG_CONFIG_HOME>/desksetup/toolchain.json` when `XDG_CONFIG_HOME` is
     absolute, otherwise
   - `~/.config/desksetup/toolchain.json`;
4. `cmake` on `PATH`.

The user configuration file is JSON with `schemaVersion` `1` and an absolute
or `~/`-relative `cmake` executable path, for example:

```json
{
  "schemaVersion": 1,
  "cmake": "~/.local/share/desksetup/toolchains/cmake-3.31.6/bin/cmake"
}
```

A malformed configuration, unsupported schema version, or missing/non-executable
configured path fails clearly before building rather than silently falling back
to an unverified binary. Environment variables keep precedence for explicit
per-invocation automation. The configuration file is user-local; no personal
absolute path or CMake binary is stored in the repository.

The accepted current environment uses a verified Kitware CMake `3.31.6`
user-local toolchain extracted from the official
`cmake-3.31.6-linux-x86_64.tar.gz` release at
`https://cmake.org/files/v3.31/` (official SHA-256
`5a1133ff103c71eb5120e2cc3de922733e7d8a26a98ae716397e8676adb367bf`), recorded
through the local `desksetup/toolchain.json` configuration. CMake `3.16+` is
required by the Dock build recipe and compatibility checks still reject
unsupported versions. The existing user-local Android SDK CMake `3.22.1` and
cached package-root CMake `4.5.1` were not selected; the documented explicit
configuration makes selection reproducible without system package changes.

## Portable build and staging

The domain is implemented in `tools/desksetup/domains/dock.py` with portable
build checks in `tools/desksetup/domains/dock_build.py`. Both use the shared
`tools/desksetup/managed_resources.py` lifecycle.

`./desksetup build --domain dock`:

1. validates the source manifest, checksums, modes and source-tree inventory;
2. detects Plasma, Qt, KF6, CMake, compiler, `make` and `pkg-config` versions;
3. rejects unsupported versions before compiling;
4. copies canonical sources and the QML tree into an isolated temporary build
   directory, keeping canonical resources untouched;
5. configures and builds the native plugin in the temporary tree;
6. verifies the generated artifact is an ELF shared object containing the
   expected Task Manager plugin identity metadata;
7. generates the scoped systemd drop-in content for the resolved user-local
   plugin directory;
8. writes a stage manifest (`STAGE_MANIFEST.json`) with exact hashes, sizes,
   modes, toolchain, compatibility and upstream source provenance.

Default staging is `build/dock-stage/` (gitignored). `validate` verifies an
existing stage without rebuilding, including the generated artifact identity,
drop-in content and exact target plugin directory. Stage paths inside the
repository or its protected directories are rejected.

Bit-for-bit plugin binary reproducibility is not promised across different
build directories or toolchains; each stage records its exact artifact hash and
`packageDigest`, and install/update/backup/restore are hash-verified. The build
does not embed machine-specific home paths in canonical sources.

## Managed deployment resources

| Root | Target path | Mode | Origin | Description |
|---|---|---|---|---|
| `lib` (`~/.local/lib/qt6`) | `plugins/plasma/applets/org.kde.plasma.taskmanager.so` | `0755` | Generated | User-local native Task Manager plugin with Dark Forest QML embedded |
| `config` (`~/.config`) | `systemd/user/plasma-plasmashell.service.d/10-darkforest-dock-plugin.conf` | `0644` | Generated | Scoped user systemd drop-in setting `QT_PLUGIN_PATH` |

The drop-in content is generated at staging time from the resolved plugin
directory, quoted for systemd, for example:

```ini
[Service]
Environment="QT_PLUGIN_PATH=/path/to/.local/lib/qt6/plugins"
```

`QT_PLUGIN_PATH` puts the user-local plugin directory first in Qt's plugin
search path, so the existing `org.kde.plasma.icontasks` applet loads the
user-local `org.kde.plasma.taskmanager.so` while the system plugin remains
untouched. The systemd user service unit itself is never replaced or edited.
Unrelated drop-ins and unrelated environment variables are preserved.

There is no automatic service restart. Deployment only writes the managed
files and state; activation requires a disclosed, explicit
`systemctl --user daemon-reload` and `systemctl --user restart
plasma-plasmashell.service` (or a normal logout/login) after approval.

## Lifecycle and safety

The domain supports all global capabilities: `status`, `build`, `validate`,
`install`, `update`, `backup`, `verify`, `restore`, and `recover`.

- **Status** distinguishes `supported`, `installed`, `unmanaged`, `incomplete`
  and `unavailable`; reports managed/unmanaged resources, verification,
  staging, backups, pending recovery, compatibility and activation paths.
- **Dry-run** is read-only for targets/state/backups and shows create, replace,
  remove, conflict and preserved actions.
- **Install/update** plan exact file actions, detect unmanaged existing plugin
  or drop-in paths and refuse them without `--adopt-existing`. Adoption backs
  up original bytes/modes first. Installs and updates are idempotent when the
  staged package is already up to date.
- **Systemd conflict protection**: any other drop-in, user unit or system unit
  that sets or may affect `QT_PLUGIN_PATH` is a hard conflict and is never
  merged or overwritten. An existing drop-in at the managed path containing
  unrelated directives or environment variables is also a hard conflict even
  with adoption. Unrelated drop-ins and the user unit are reported as
  preserved.
- **Backup** stores exact managed plugin/drop-in bytes, modes and absence
  markers. Pre-install backups restore original files and absent resources
  correctly. `verify --backup` checks backup integrity.
- **Rollback/recovery** use the shared transaction journal and backup
  machinery. Failed deployment rolls back automatically; interrupted
  transactions are detected by status and recovered with `recover`.

State layout:

```text
<state-root>/dock/
├── installation.json
├── backups/<timestamp>-<label>/
│   ├── BACKUP_MANIFEST.json
│   └── payload/...
└── transactions/<id>.json
```

## CLI examples

```sh
./desksetup status --domain dock --json
./desksetup build --domain dock
./desksetup validate --domain dock

./desksetup install --domain dock --dry-run
./desksetup install --domain dock --dry-run --adopt-existing
./desksetup install --domain dock

./desksetup update --domain dock --dry-run
./desksetup update --domain dock

./desksetup backup --domain dock --label pre-change
./desksetup verify --domain dock
./desksetup verify --domain dock --backup <backup-dir>

./desksetup restore --domain dock --backup <backup-dir> --dry-run
./desksetup restore --domain dock --backup <backup-dir>
./desksetup recover --domain dock --dry-run
./desksetup recover --domain dock
```

Isolated example with paths containing spaces and explicit user-local roots:

```sh
./desksetup install --domain dock --dry-run --use-existing-stage \
  --stage-dir "/tmp/dock stage" \
  --target-root "/tmp/dock share" \
  --config-root "/tmp/dock config" \
  --lib-root "/tmp/dock lib" \
  --state-root "/tmp/dock state"
```

`--lib-root` overrides the default `~/.local/lib/qt6` user library prefix for
the dock domain. `--config-root` defaults to `XDG_CONFIG_HOME` when absolute,
otherwise `~/.config`. Top Bar-only `--source-dir`/`--inventory` overrides are
rejected by dock.

## Tests

```sh
python3 tests/desksetup/test_managed_resources.py
python3 tests/dock/test_dock.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/kde_plasma/test_kde_plasma.py
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/dolphin/test_dolphin.py
python3 tests/dolphin/test_dolphin_activation.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

`tests/dock/test_dock.py` uses isolated temporary target/state/config/lib/stage
roots and covers manifest/licensing/provenance invariants, accepted QML hashes
and semantic token regression checks, upstream C++ immutability, portable build
and staging, compatibility rejection, missing compiler/dependency failures,
paths with spaces, arbitrary `HOME`/`XDG_CONFIG_HOME`, user-local plugin
target, scoped drop-in creation and quoting, unrelated environment/drop-in
preservation, adoption and hard conflicts, exact modes, backup/restore
including original absence, failed build/deployment cleanup, interrupted
recovery, idempotent install/update, ownership-bounded removal, and
coexistence with the four existing domains. No automated test modifies the
live Plasma environment.

## Clean-machine restoration prerequisites

A clean machine needs:

- KDE Plasma 6.8.4 with an existing bottom panel containing an Icons-Only Task
  Manager applet (`org.kde.plasma.icontasks`); the domain does not create or
  edit panel/applet configuration;
- `plasma-desktop`, `plasma-workspace`, `kwin` and `libplasma` 6.8.4 runtime
  packages;
- Qt 6.12.x and KF6 6.33.x development packages required by the plugin build;
- CMake 3.16+ (via `CMAKE_BIN`, `DESKSETUP_DOCK_CMAKE`, or
  `desksetup/toolchain.json` as documented above), a C++17 compiler, `make` and
  `pkg-config`;
- a user systemd session for `plasma-plasmashell.service`.

On such a machine: build the stage, install with explicit user approval,
run `systemctl --user daemon-reload`, restart `plasma-plasmashell.service` or
log out/in, and verify the user-local plugin path is loaded and the dock still
matches the accepted behavior.

## Pre-deployment readiness evidence (historical)

Before the approved deployment, all implementation, tests and staging in this
milestone remained isolated from the live deployment resources. No live plugin,
systemd drop-in, Plasma service or panel/applet configuration was changed
during that phase.

### Isolated build and compatibility validation

`./desksetup build --domain dock` was run with an isolated staging directory
against the actual current environment. The stage validated successfully with
2 managed files, 2 generated files, and package digest
`0c8e5f349ef80cc3400795a43faebc25e0b3138b80c395c2154a99bcfbaee9dc`.

Detected toolchain/compatibility:

- Plasma `6.8.4` (within supported `6.8.4` exactly)
- Qt `6.12.1` (within supported `6.12.0`–`6.12.99`)
- KF6 `6.33.0` (within supported `6.33.0`–`6.33.99`)
- CMake `3.31.6` (within supported `>= 3.16`)
- C++ compiler GCC `16.2.1`; `make` and `pkg-config` present

The staged drop-in content is quoted for systemd and targets the resolved
user-local plugin directory.

### Dry-run previews against the accepted live environment

Read-only `status` reported `unmanaged` because the accepted live deployment
currently exists outside DeskSetup ownership:

- `<lib-root>/plugins/plasma/applets/org.kde.plasma.taskmanager.so`
- `<config-root>/systemd/user/plasma-plasmashell.service.d/10-darkforest-dock-plugin.conf`

Compatibility check: `ok`; staged generated resource count: 2.

Without adoption (`install --domain dock --dry-run --use-existing-stage`):

- 2 conflicts: both existing resources are unmanaged and require explicit
  `--adopt-existing` authorization;
- 0 creates, 0 replaces, 0 removes, 0 unchanged;
- no backup required or created;
- no live target/state/backup changes.

With adoption (`install --domain dock --dry-run --use-existing-stage
--adopt-existing`):

- 0 conflicts;
- 2 replaces for the existing unmanaged resources, mode `0755` for the
  plugin and `0644` for the drop-in;
- a required pre-install backup destination under
  `<state-root>/dock/backups/<timestamp>-pre-install` (not created by dry-run);
- unrelated systemd drop-ins/environment variables would be preserved; none
  are present as additional conflicts on the current workstation.

Exact resources that an approved deployment would change:

1. Replace the existing unmanaged user-local plugin at
   `<lib-root>/plugins/plasma/applets/org.kde.plasma.taskmanager.so` with the
   staged, hash-verified native Task Manager plugin (mode `0755`).
2. Replace the existing unmanaged scoped drop-in at
   `<config-root>/systemd/user/plasma-plasmashell.service.d/10-darkforest-dock-plugin.conf`
   with the generated quoted `QT_PLUGIN_PATH` drop-in (mode `0644`). The
   previous drop-in is backed up first.
3. Preserve every other systemd drop-in, the Plasma service unit, panel/applet
   configuration, launcher lists, Top Bar, KDE Appearance, Dolphin,
   KDE/Plasma settings, system plugin directory, themes, icons and cursors.

The dry-run generated no live state directory and left the live plugin and
drop-in hashes unchanged.

### Lifecycle, backup and rollback evidence

The full automated suite passed: 101 tests across the global CLI, shared
managed-resource lifecycle, dock, Top Bar, KDE Appearance, Dolphin and
KDE/Plasma suites, with 0 failures. The 13 dock tests include isolated
subprocess runs that verify:

- backup creation, integrity verification and restore to the exact pre-install
  state, including original file bytes/modes and original absence;
- explicit adoption of live-style unmanaged plugin/drop-in resources with
  pre-install backup of original bytes/modes;
- hard conflicts for unrelated drop-in settings, another drop-in affecting
  `QT_PLUGIN_PATH`, or a base unit setting `QT_PLUGIN_PATH`;
- automatic rollback after an injected deployment failure, leaving no
  installation state or pending journal;
- interrupted-deployment detection and recovery;
- idempotent repeat install/update without extra backups or changes;
- removal of only DeskSetup-owned resources while preserving unrelated files.

### Existing-domain preservation check

Read-only verification after all implementation and dry-run work:

- Top Bar: 45/45 files verified, 0 missing, 0 modified.
- KDE Appearance: 10/10 files and 5/5 selection keys verified.
- Dolphin: 4/4 files and 24/24 selection keys verified.
- KDE/Plasma: 9/9 settings verified.
- Live panel geometry/auto-hide state remained unchanged.

### Clean-machine readiness

A clean compatible KDE Plasma 6.8.4 machine with an existing bottom panel and
Icons-Only Task Manager applet is supported once the build/runtime
prerequisites listed above are installed. The domain does not create or alter
panel/applet layout and does not install packages automatically.

### Deployment and manual acceptance (2026-12-26)

Deployment was completed successfully through the DeskSetup CLI adoption path
using the pre-deployment dry-run plan. The deployment was not performed by
hand-copying files.

- **Backup:** a pre-install backup was created before adoption under the dock
  state backup directory, preserving the previously unmanaged plugin and
  drop-in state.
- **Managed resources:** both owned resources were installed and verified:
  the user-local plugin (`0755`) and the scoped systemd drop-in (`0644`).
- **Automated verification:** at acceptance inspection, `status` reported
  lifecycle state `managed-ok` with 2/2 managed files verified, no missing or
  modified resources, no pending recovery, and one recorded backup.
  `verify --domain dock` also reported 2/2 files verified.
- **Activation:** Plasma activation was completed through the disclosed user
  service reload/restart (or equivalent logout/login) so the user-local plugin
  path was loaded.
- **Manual visual/functional acceptance:** the user explicitly confirmed that
  the resulting Dock appears correct and functions correctly after activation.

Automated tests (101 total, including 13 dock tests) validate manifest,
build/staging, compatibility, conflict, backup, rollback, recovery and
preservation behavior in isolated roots. User acceptance confirms the observed
Dock appearance and functional behavior for this deployment; it is not a claim
that every possible interaction was exhaustively exercised.

## Known limitations

- Plasma 6.8.4, Qt 6.12.x and KF6 6.33.x are intentionally narrow initial
  targets; supporting another Plasma release requires rebasing the vendored
  Task Manager sources and reviewing QML/ABI compatibility.
- The plugin binary is recorded by exact hash per stage, but bit-for-bit
  reproducibility across different build paths/toolchains is not guaranteed.
- QML changes require rebuilding and reinstalling the plugin; editing the local
  plasmoid package alone does not change the active embedded QML.
- The domain does not automatically restart Plasma or create/modify a dock
  panel or applet.
- `EnvironmentFile=` references in unrelated systemd drop-ins are handled
  conservatively: if they cannot be read or contain `QT_PLUGIN_PATH`, they are
  reported as conflicts.
