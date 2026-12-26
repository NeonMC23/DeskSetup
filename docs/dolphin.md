# Dolphin Configuration Domain (Milestone 6)

Status: **Dolphin configuration domain implemented as the third global CLI
management domain, deployed through the global CLI on 2026-12-26, with portable
QSS activation installed and manually visually accepted.** Deployment adopted
27 existing reviewed resources, created the portable wrapper, and preserved the
pre-existing launcher override in the required pre-install backup.

The domain manages a narrow, reviewed portable subset of Dolphin preferences,
original Dark Forest supporting assets, and portable QSS activation. It does
not export the live Dolphin configuration directory or manage personal state.

## Managed resource inventory

Canonical source root:

`configurations/dolphin/resources/`

Canonical ownership manifest:

`configurations/dolphin/resources/manifest.json`

The manifest records every source path, target root/path, SHA-256 checksum,
byte size, origin, license/provenance note, reviewed config key, and external
application prerequisite.

### Managed files (4)

| Repository source | Target root | Target path | Mode | Role |
|---|---|---|---|---|
| `forest.qss` | config root (`~/.config`) | `dolphin/forest.qss` | `0644` | Dark Forest Dolphin stylesheet |
| `assets/dark-forest-dolphin.svg` | data root (`~/.local/share`) | `icons/hicolor/scalable/apps/dark-forest-dolphin.svg` | `0644` | Dark Forest Dolphin launcher icon |
| `bin/dark-forest-dolphin` | data root (`~/.local/share`) | `desksetup/dolphin/dark-forest-dolphin` | `0755` | Portable QSS launcher wrapper |
| `applications/org.kde.dolphin.desktop` | data root (`~/.local/share`) | `applications/org.kde.dolphin.desktop` | `0644` | Portable user-level Dolphin desktop entry |

The config-root file support in `managed_resources.py` is backward-compatible
with data-root-only domains; the KDE Appearance package digest remains
unchanged. Optional managed file modes preserve backward compatibility while
providing deterministic executable/readable activation files and mode-aware
backup/restore.

### Portable QSS activation

Installing `forest.qss` alone is not activation. The domain manages a portable
launcher chain with no personal absolute paths:

- the user-level `org.kde.dolphin.desktop` override uses
  `Exec=/bin/sh -c "exec \"\$HOME/.local/share/desksetup/dolphin/dark-forest-dolphin\" \"\$@\"" sh %U`
  and `Icon=dark-forest-dolphin`;
- the wrapper resolves `${XDG_CONFIG_HOME:-$HOME/.config}/dolphin/forest.qss`,
  invokes `/usr/bin/dolphin -stylesheet "$qss" "$@"` when readable, or warns and
  falls back to stock `/usr/bin/dolphin "$@"` if QSS is missing/unreadable;
- the system package entry `/usr/share/applications/org.kde.dolphin.desktop`
  and Dolphin binary/package are never modified;
- only the Dolphin desktop entry is overridden; no global Qt/KDE stylesheet or
  unrelated application launcher is touched.

See [`dolphin-activation.md`](dolphin-activation.md) for the audit, design
alternatives, isolated Gio/space-path evidence, and deployment/acceptance
record.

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
- **Portable activation files** — original DeskSetup wrapper and minimal
  user-level desktop entry authored for this project, MIT-licensed, containing
  no personal paths or copied third-party desktop translations/metadata.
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
| Pre-existing personal-path `org.kde.dolphin.desktop` override | Contained a personal absolute QSS path | Replaced by managed portable override on explicit adoption; original content/mode preserved only in local private pre-install backup, never public sources. |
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
  and payload copies (4 files, 24 settings).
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

Backups store managed file payloads (including original file modes) and
explicit original values/absence markers for the 24 managed keys, never full
`dolphinrc` contents. Unrelated Dolphin preferences therefore remain outside
domain backups.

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
  or dry-run plans. Runtime activation uses only the managed wrapper and user
  desktop entry; no system package/global Qt styling is changed.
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
- Manifest validation enforces exactly 4 files, 24 keys, root/mode placement,
  provenance metadata, runtime activation unsupported, and non-bundled external
  Dolphin dependency.

## Tests

```sh
python3 tests/dolphin/test_dolphin.py
python3 tests/dolphin/test_dolphin_activation.py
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
Activation tests additionally cover desktop-entry invariants, wrapper behavior
with spaces/arbitrary username/XDG_CONFIG_HOME/missing-or-unreadable-QSS
fallback, isolated Gio launch, activation adoption/mode preservation/restore,
and documentation invariants. No automated test operates on the live Dolphin
configuration.

## Deployment and manual acceptance (2026-12-26)

Deployment used the global CLI with explicit adoption of the 27 existing
reviewed resources after previewing the plan:

```sh
./desksetup install --domain dolphin --adopt-existing --use-existing-stage --json
```

- Preview without adoption: 27 conflicts (3 existing files + 24 keys) and 1
  wrapper creation.
- Preview with adoption: 27 replacements, 1 wrapper creation, 0 conflicts,
  0 removals; exactly 4 files + 24 keys; required pre-install backup; dry-run
  made no live changes.
- Deployment result: exit `0`; package digest
  `bd79736000811f3e4e4fb9125766dd9a77d3f5869283891ba358b4e359cd3b46`;
  verification 4/4 files and 24/24 keys; journal cleared.
- Pre-install backup: 28 entries (4 files + 24 key states; 27
  `adopted-existing` + 1 absent wrapper), content digest
  `2d5eb5bb41650ac227469081f51884a6e2b34178d5e259662130909a122ac85e`;
  original QSS/icon/override hashes and override mode preserved locally.
- Rollback dry-run: 1 replace (old launcher override), 1 remove (wrapper),
  26 unchanged, 0 conflicts, state removal planned; no live side effects.
- Baseline preservation: of 115 baseline files, only the user Dolphin desktop
  override content changed intentionally; `dolphinrc` content, QSS/icon
  contents, Top Bar (45/45) and KDE Appearance (10/10 files + 5/5 keys) plus
  Top Bar backup were unchanged; no pending transactions.

Manual visual acceptance (user-confirmed, 2026-12-26):

- Dolphin launches normally from the application launcher.
- Forest QSS styling is visibly loaded.
- Existing tabs, Places, Information panel, and navigation remain correct.
- The custom Dolphin icon is correct.
- No other KDE/Qt application inherited Dolphin styling.
- This is **manual acceptance evidence only**, not an automated/CI test, and
  applies to the current deployed state. If the launcher cache does not refresh
  immediately, a normal Plasma logout/login is the fallback.

## Limitations and future extensions

The wrapper requires the standard `~/.local/share` target root and a standard
`$HOME`/`XDG_CONFIG_HOME` desktop environment; custom target-root deployments
need a matching desktop-entry path design. Overriding the user desktop entry
uses minimal English metadata rather than copying the distribution's localized
desktop file. Palette-token QSS generation, `dolphinui.rc`, menu/toolbar layout,
`KFileDialog Settings`, preview plugin lists, personal shortcut/state migration,
and other application domains remain future work.
