# Dolphin Configuration Domain (Milestone 6)

Status: **Dolphin configuration domain implemented and tested in isolation as
the third global CLI management domain.** No live Dolphin installation,
configuration, restart, or visual modification is performed by this milestone.

The domain manages a narrow, reviewed portable subset of Dolphin preferences
and original Dark Forest supporting assets. It does not export the live
Dolphin configuration directory or manage personal state.

## Managed resource inventory

Canonical source root:

`configurations/dolphin/resources/`

Canonical ownership manifest:

`configurations/dolphin/resources/manifest.json`

The manifest records every source path, target root/path, SHA-256 checksum,
byte size, origin, license/provenance note, reviewed config key, and external
application prerequisite.

### Managed files (2)

| Repository source | Target root | Target path | Role |
|---|---|---|---|
| `forest.qss` | config root (`~/.config`) | `dolphin/forest.qss` | Dark Forest Dolphin stylesheet |
| `assets/dark-forest-dolphin.svg` | data root (`~/.local/share`) | `icons/hicolor/scalable/apps/dark-forest-dolphin.svg` | Dark Forest Dolphin launcher icon |

The config-root file support in `managed_resources.py` is backward-compatible
with data-root-only domains; the KDE Appearance package digest remains
unchanged.

### Managed Dolphin configuration keys (24)

Only these exact single-line keys in `dolphinrc` are owned. All unrelated
sections, keys, comments, and ordering/content outside edited lines are
preserved.

Portable defaults/values:

| Section | Key | Value |
|---|---|---|
| `General` | `AlwaysShowTabBar` | `true` |
| `General` | `LockPanels` | `false` |
| `General` | `ShowCloseButtonOnTabs` | `true` |
| `General` | `ShowFullPath` | `false` |
| `General` | `ShowFullPathInTitlebar` | `false` |
| `General` | `ShowToolTips` | `true` |
| `General` | `TabStyle` | `AutoSize` |
| `ColumnsMode` | `DynamicColumnWidth` | `true` |
| `ColumnsMode` | `IconSize` | `22` |
| `ColumnsMode` | `MaxVisibleColumns` | `4` |
| `ColumnsMode` | `MinColumnWidth` | `300` |
| `ColumnsMode` | `PreviewSize` | `48` |
| `CompactMode` | `IconSize` | `22` |
| `CompactMode` | `MaximumTextWidthIndex` | `2` |
| `CompactMode` | `PreviewSize` | `48` |
| `DetailsMode` | `IconSize` | `32` |
| `DetailsMode` | `PreviewSize` | `32` |
| `DetailsMode` | `RightPadding` | `0` |
| `IconsMode` | `CompactSpacing` | `false` |
| `IconsMode` | `IconSize` | `48` |
| `IconsMode` | `MaximumTextLines` | `2` |
| `IconsMode` | `PreviewSize` | `64` |
| `IconsMode` | `TextWidthIndex` | `1` |
| `PlacesPanel` | `IconSize` | `24` |

### External application prerequisite

| Id | Package | Observed version | Upstream | License | Bundled / assets managed |
|---|---|---|---|---|---|
| `dolphin-application` | `dolphin` | `26.12.0-1.1` | `https://apps.kde.org/dolphin/` | `LGPL-2.0-or-later` | No / No |

Dolphin and KDE/Qt libraries are external applications/dependencies retaining
their own licenses. They are not bundled, relicensed, or modified.

## Provenance and licensing findings

- **Forest QSS** — original Dark Forest project asset; local header identifies
  Dolphin-only visual polish with colors derived from the Forest palette and no
  global theme changes. It matches the accepted Phase 5.7 evidence checksum.
  No third-party attribution is embedded.
- **Dolphin icon** — original Dark Forest project artwork matching the accepted
  Phase 5.3 chosen-icon evidence checksum. No embedded third-party attribution
  or external package ownership was identified.
- Both original assets are covered by repository MIT policy as original Dark
  Forest project resources. Their files carry no embedded license header, so
  the ownership manifest and this document are the explicit provenance record.
- QSS colors are static Forest palette values from `palettes/forest-sage/`;
  tests verify every hex/rgba color maps to a palette token. A future milestone
  may introduce a reviewed palette-token generator while preserving accepted
  appearance.

## Audit classification and exclusions

| Candidate | Classification | Decision / reason |
|---|---|---|
| `forest.qss` | Original Dark Forest project asset | Included as exact reviewed file. |
| `dark-forest-dolphin.svg` | Original Dark Forest project asset | Included as exact reviewed file. |
| 24 selected `dolphinrc` keys | Portable user preferences | Included through explicit key-level ownership. |
| Full `dolphinrc` file | Mixed portable/personal/runtime state | Excluded; only reviewed keys are edited. |
| `KFileDialog Settings` keys | File-dialog preferences | Excluded from initial main-window scope. |
| `MenuBar` root and `[MainWindow]` values | Ambiguous duplicate layout state | Excluded; menu/toolbar layout is local UI state. |
| `GlobalViewProps`, `Version`, `ViewPropsTimestamp` | Runtime/generated view-state metadata | Excluded. |
| `[PreviewSettings] Plugins` | Machine/package-dependent plugin availability | Excluded. |
| `dolphinui.rc` | Version-specific KXmlGui UI layout with Ghostty service-menu action coupling | Excluded. |
| `org.kde.dolphin.desktop` launcher override | Contains a personal absolute QSS path and local launcher state | Excluded; QSS activation remains a local/manual launcher concern. |
| `view_properties/global` | Per-directory metadata/xattrs | Excluded machine state. |
| `dolphinstaterc`, session file, open tabs/splits, current locations | Runtime/session state | Excluded. |
| `user-places.xbel`, bookmarks, recent files/history | Personal data/paths | Excluded. |
| `mimeapps.list`, MIME associations | Machine-specific associations | Excluded. |
| Existing `~/.dark-forest-backups/` | Historical local backups/evidence | Never imported as sources; preserved locally. |

## Architecture and capabilities

Implemented as `DolphinDomain` in `tools/desksetup/domains/dolphin.py`, using
`tools/desksetup/managed_resources.py` for the lifecycle and registered in
`tools/desksetup/builtin_domains.py` beside `topbar` and `kde-appearance`.

Supported capabilities (all genuinely implemented):

- `status` — distinguishes `supported`, `installed`, `unmanaged`, `incomplete`,
  and `unavailable`; reports managed files/settings, verification, unmanaged
  resources, staging, backups, recovery state, and external prerequisite.
- `build` — validates manifest/source checksums and creates a deterministic
  staging tree (`build/dolphin-stage/` by default) with `STAGE_MANIFEST.json`
  and payload copies (2 files, 24 settings).
- `validate` — validates an existing staging tree against the canonical
  ownership manifest without writing.
- `install` — previews/applies exact files and config keys; conflicts on
  existing unmanaged files/keys unless explicitly adopted.
- `update` — requires managed installation; repairs drift/updates resources
  with pre-update backup, journal, rollback, and verification; identical
  updates are safe no-ops.
- `backup` — verifies current installation then creates an integrity-checked
  snapshot of managed assets and config-key states/absence markers.
- `verify` — verifies installed assets/checksums and keys, or verifies a backup.
- `restore` — previews/applies exact file/key actions while preserving
  unrelated settings and unmanaged files; supports rollback on failure.
- `recover` — previews/applies recovery from interrupted deployment journals.

State layout:

```text
<state-root>/dolphin/
├── installation.json
├── backups/<timestamp>-<label>/
│   ├── BACKUP_MANIFEST.json
│   └── payload/                 # only backed-up managed asset files
└── transactions/<id>.json
```

Backups store managed file payloads and explicit original values/absence
markers for the 24 managed keys, never full `dolphinrc` contents. Unrelated
Dolphin preferences therefore remain outside domain backups.

## CLI examples

```sh
./desksetup status --domain dolphin
./desksetup status --domain dolphin --json

./desksetup build --domain dolphin
./desksetup validate --domain dolphin

./desksetup install --domain dolphin --dry-run
./desksetup install --domain dolphin --dry-run --use-existing-stage
./desksetup install --domain dolphin
./desksetup install --domain dolphin --adopt-existing

./desksetup update --domain dolphin --dry-run
./desksetup update --domain dolphin

./desksetup backup --domain dolphin --label pre-change
./desksetup verify --domain dolphin
./desksetup verify --domain dolphin --backup <backup-dir>

./desksetup restore --domain dolphin --backup <backup-dir> --dry-run
./desksetup restore --domain dolphin --backup <backup-dir>

./desksetup recover --domain dolphin --dry-run
./desksetup recover --domain dolphin
```

Isolated roots/options:

```sh
./desksetup install --domain dolphin --dry-run --use-existing-stage \
  --target-root /tmp/share --config-root /tmp/config \
  --state-root /tmp/state --stage-dir /tmp/stage
```

`--config-root` defaults to `~/.config`; the QSS target lives under that root,
while the icon target lives under `--target-root` (`~/.local/share`). The
Top Bar-only `--source-dir`/`--inventory` overrides are rejected. When multiple
domains are selected, an explicit `--stage-dir` requires `--domain`.

## Safety behavior

- No live Dolphin files/config are touched by build, validation, status, tests,
  or dry-run plans.
- `install`, `update`, `restore`, and `recover` modify target/config/state only
  on explicit non-dry-run execution.
- Existing unmanaged QSS/icon files or managed keys conflict by default;
  `--adopt-existing` must be explicit and backs up original contents/values
  first.
- Key edits preserve unrelated config content and use atomic file replacement.
  Asset writes verify checksum/size and atomically replace exact target paths.
- No recursive or ambiguous deletion; no Dolphin restart or UI activation.
- Failed deploy attempts rollback from the pre-operation backup; interrupted
  transactions are reported by status and recovered by `recover`.
- Manifest validation enforces exactly 2 files, 24 keys, root placement,
  provenance metadata, runtime activation unsupported, and non-bundled external
  Dolphin dependency.

## Tests

```sh
python3 tests/dolphin/test_dolphin.py
python3 tests/desksetup/test_managed_resources.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

Dolphin tests use isolated temporary target/config/state/stage roots and cover
manifest/licensing/palette constraints, staging validation, status states,
dry-run isolation, conflict/adoption, pre-install restore, backup/verify/restore,
settings preservation, update drift/no-op, automatic rollback, interrupted
recovery, and three-domain registration/status with Top Bar and KDE Appearance.
They never touch the live Dolphin configuration.

## Limitations and future extensions

This milestone is implementation and isolated testing only: there is no live
deployment, Dolphin restart, or visual acceptance claim. The desktop launcher
override that injects the QSS is excluded because it contains a personal
absolute path; activating the QSS on a fresh machine remains a documented
manual launcher step. Palette-token QSS generation, `dolphinui.rc`, menu/toolbar
layout, `KFileDialog Settings`, preview plugin lists, personal shortcut/state
migration, and other application domains remain future work.
