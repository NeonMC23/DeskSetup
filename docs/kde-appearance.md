# KDE Appearance Domain (Milestone 4)

Status: **KDE Appearance domain implemented and tested in isolation as the
second global CLI management domain.** No live KDE appearance configuration
was changed during this milestone.

The domain intentionally manages a narrow, reviewed subset of Dark Forest KDE
appearance resources. It does not manage the whole Plasma desktop, panels,
widgets, activities, fonts, wallpaper, or private user configuration.

## Managed resource inventory

The canonical ownership manifest is:

`themes/dark-forest/kde-appearance/manifest.json`

It records every managed source path, target path, SHA-256 checksum, byte size,
origin, license/provenance note, reviewed config key, and external prerequisite.

### Managed files (10)

Targets are relative to the user data root (default `~/.local/share`, or
`--target-root`):

| Repository source | Target path | Role |
|---|---|---|
| `color-schemes/Forest.colors` | `color-schemes/Forest.colors` | Forest KDE color scheme |
| `aurorae/DarkForest/DarkForestrc` | `aurorae/themes/DarkForest/DarkForestrc` | Aurorae layout/color configuration |
| `aurorae/DarkForest/README.md` | `aurorae/themes/DarkForest/README.md` | Aurorae provenance/specification |
| `aurorae/DarkForest/close.svg` | `aurorae/themes/DarkForest/close.svg` | Close button artwork |
| `aurorae/DarkForest/decoration.svg` | `aurorae/themes/DarkForest/decoration.svg` | Nine-slice frame artwork |
| `aurorae/DarkForest/maximize.svg` | `aurorae/themes/DarkForest/maximize.svg` | Maximize button artwork |
| `aurorae/DarkForest/metadata.desktop` | `aurorae/themes/DarkForest/metadata.desktop` | Aurorae metadata |
| `aurorae/DarkForest/metadata.json` | `aurorae/themes/DarkForest/metadata.json` | Aurorae KPlugin metadata |
| `aurorae/DarkForest/minimize.svg` | `aurorae/themes/DarkForest/minimize.svg` | Minimize button artwork |
| `aurorae/DarkForest/restore.svg` | `aurorae/themes/DarkForest/restore.svg` | Restore button artwork |

Source paths above are relative to
`themes/dark-forest/kde-appearance/`; the manifest itself is the eleventh file
in that source tree and is not installed to the user target.

The only directory explicitly owned for unmanaged-file reporting is
`aurorae/themes/DarkForest`. Other color schemes in `color-schemes/` are
unrelated user resources and are not considered part of this domain.

### Managed KDE selection keys (5)

Targets are relative to the user config root (default `~/.config`, or
`--config-root`). Only these exact single-line keys are edited; all unrelated
sections, keys, comments, and line content in the config files are preserved.

| Config file | Group | Key | Value | Purpose |
|---|---|---|---|---|
| `kdeglobals` | `General` | `ColorScheme` | `Forest` | Select managed Forest color scheme |
| `kdeglobals` | `Icons` | `Theme` | `Colloid-Green-Everforest-Dark` | Select external Colloid icon theme |
| `kcminputrc` | `Mouse` | `cursorTheme` | `Colloid-dark-cursors` | Select external Colloid cursor theme |
| `kwinrc` | `org.kde.kdecoration2` | `library` | `org.kde.kwin.aurorae.v2` | Select Aurorae v2 decoration engine |
| `kwinrc` | `org.kde.kdecoration2` | `theme` | `__aurorae__svg__DarkForest` | Select managed DarkForest Aurorae theme |

Applying config keys does not restart Plasma/KWin or force runtime activation.
Activation and visual verification remain explicit manual steps after any
user-authorized installation.

### External prerequisites (not bundled)

| Prerequisite id | Identifier | Package | Observed version | Upstream | License | Bundled / assets managed |
|---|---|---|---|---|---|---|
| `colloid-green-everforest-dark-icons` | `Colloid-Green-Everforest-Dark` | `colloid-everforest-theme` | `2026.08.10-1` | `https://github.com/vinceliuice/Colloid-icon-theme` | `GPL-3.0-or-later` | No / No |
| `colloid-dark-cursors` | `Colloid-dark-cursors` | `colloid-cursors` | `2026.08.10-1` | `https://github.com/vinceliuice/Colloid-icon-theme` | `GPL-3.0-or-later` | No / No |

The domain records these identifiers and packages as external system
prerequisites. It never copies, bundles, modifies, or relicenses their assets.
No repository-owned supporting Colloid assets are required for this selection
scope.

## Licensing and provenance findings

- **Forest color scheme** — owner-supplied local Dark Forest project asset with
  no embedded third-party attribution or package ownership. It is treated as
  original project source covered by the repository MIT policy. It carries no
  embedded license header, so the repository manifest/docs are the explicit
  provenance record.
- **DarkForest Aurorae theme** — original Dark Forest SVG artwork and
  configuration. `metadata.json` and `metadata.desktop` declare `MIT`; local
  metadata author label is `Neon`; the theme README states the artwork and
  configuration are original with no third-party theme files. Imported files
  are byte-for-byte copies of the owner-supplied local assets.
- **Colloid icon and cursor themes** — external third-party packages with
  observed package metadata license `GPL-3.0-or-later`. They are not bundled
  and remain under their own licenses and distribution obligations. Only
  selection identifiers are managed.

### Excluded candidates and resources

The following were deliberately excluded from this domain:

- Colloid icon and cursor asset trees (external GPL packages, large asset sets,
  not repository-owned; local symlink/partial icon directory is machine state).
- Other installed icon, cursor, color-scheme, Aurorae, look-and-feel, desktop
  theme, and splash assets (Ant-Dark, Layan, WhiteSur, etc.) — provenance and/or
  portability for this milestone is outside the reviewed scope.
- Wallpaper files and personal wallpaper paths.
- System fonts, icon themes, Plasma look-and-feel themes, and third-party visual
  assets.
- Plasma panel/applet config, panel IDs, activity UUIDs, screen mappings,
  window placement, and runtime session state.
- Full copies of live `kdeglobals`, `kwinrc`, `kcminputrc`, `plasmarc`,
  `plasmashellrc`, `plasma-org.kde.plasma.desktop-appletsrc`, or display/output
  configuration files.
- Dolphin, Ghostty, Bash, ble.sh, Starship, Fastfetch, and other application or
  shell configuration.

## Architecture

The domain is implemented as `KdeAppearanceDomain` in
`tools/desksetup/domains/kde_appearance.py` against the existing domain adapter
contract. It is registered in `tools/desksetup/builtin_domains.py` beside
`topbar`.

It uses a reusable managed-resource lifecycle in
`tools/desksetup/managed_resources.py` for domains managing static files plus
reviewed single-line KDE-style config keys. This improves the global
architecture without altering the Top Bar-specific lifecycle or weakening its
guarantees.

State layout:

```text
<state-root>/kde-appearance/
├── installation.json
├── backups/<timestamp>-<label>/
│   ├── BACKUP_MANIFEST.json
│   └── payload/                 # only backed-up managed asset files
└── transactions/<id>.json
```

Backups include asset payloads and explicit original values/absence markers for
managed config keys. They do not copy full config files, so unrelated private
settings in `kdeglobals`, `kwinrc`, or `kcminputrc` are not stored in domain
backups.

### Capabilities implemented

`kde-appearance` genuinely supports all global lifecycle capabilities:

- `status` — distinguishes `supported`, `installed`, `unmanaged`, `incomplete`,
  and `unavailable`, reporting managed file/setting counts, verification,
  unmanaged resources, prerequisites, staging, and pending recovery.
- `build` — validates the ownership manifest/source checksums and creates a
  deterministic staging directory (`build/kde-appearance-stage/` by default)
  with `STAGE_MANIFEST.json` and payload copies.
- `validate` — validates an existing staging manifest/payload against the
  canonical source ownership manifest without writing.
- `install` — plans/applies files and config keys; dry-run previews exact
  changes and conflicts; unmanaged files/keys conflict unless explicitly
  adopted.
- `update` — requires a managed installation; repairs drift/updates managed
  resources with pre-update backup, journal, verification, and rollback;
  identical packages are a no-op.
- `backup` — verifies the managed installation then creates an integrity-checked
  backup of managed files and config-key states.
- `verify` — verifies installed files/checksums and managed key values, or
  verifies a backup manifest/payload.
- `restore` — previews/applies exact file and key create/replace/remove actions,
  preserving unmanaged files/keys; supports rollback on failure.
- `recover` — previews/applies recovery from an interrupted deployment journal
  and its backup.

## Global CLI examples

```sh
./desksetup status --domain kde-appearance
./desksetup status --domain kde-appearance --json

./desksetup build --domain kde-appearance
./desksetup validate --domain kde-appearance

./desksetup install --domain kde-appearance --dry-run
./desksetup install --domain kde-appearance --dry-run --use-existing-stage
./desksetup install --domain kde-appearance

./desksetup update --domain kde-appearance --dry-run
./desksetup update --domain kde-appearance

./desksetup backup --domain kde-appearance --label pre-change
./desksetup verify --domain kde-appearance
./desksetup verify --domain kde-appearance --backup <backup-dir>

./desksetup restore --domain kde-appearance --backup <backup-dir> --dry-run
./desksetup restore --domain kde-appearance --backup <backup-dir>

./desksetup recover --domain kde-appearance --dry-run
./desksetup recover --domain kde-appearance
```

Isolated testing/override options:

```sh
./desksetup install --domain kde-appearance --dry-run --use-existing-stage \
  --target-root /tmp/target --config-root /tmp/config \
  --state-root /tmp/state --stage-dir /tmp/stage
```

`--config-root` defaults to `~/.config`. The Top Bar-only `--source-dir` and
`--inventory` overrides are rejected by this domain; it always uses its
canonical ownership manifest. When multiple domains are selected, an explicit
`--stage-dir` requires `--domain` because each domain owns its own stage.

## Safety behavior

- No live KDE changes occur during build, validation, status, tests, or
  dry-runs.
- `install`, `update`, `restore`, and `recover` change target/config/state only
  on explicit execution without `--dry-run`.
- Dry-run plans make no target, config, backup, state, or journal writes.
  Staging builds write only the selected stage directory.
- Existing unmanaged asset files and unmanaged managed-key values produce
  conflicts by default. `--adopt-existing` is required to back up and adopt
  those exact resources.
- Config edits are key-level, preserve unrelated file content, and use atomic
  file replacement. File installs write to a same-directory temporary file,
  verify checksum/size, and atomically replace the target.
- Pre-install/pre-update backups capture managed files and explicit key
  states/absence markers. No recursive or ambiguous deletion is performed.
- Failed deployment attempts rollback from the pre-operation backup. Interrupted
  deployments leave a journal that `status` reports and `recover` can restore.
- Manifest validation enforces the exact 10-file/5-key scope and rejects
  bundled or MIT-relicensed external prerequisites.

## Tests

```sh
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

The KDE suite uses isolated temporary target/config/state/stage roots and covers
manifest/licensing boundaries, source/stage tamper detection, status
distinction, dry-run/conflict/adoption behavior, settings preservation,
backup/verify/restore, update/no-op, automatic rollback, interrupted recovery,
and multi-domain registration/status with Top Bar. It never touches the live
desktop.

## Scope limitations and future work

This milestone does not manage panels, widgets, activities, fonts, wallpaper,
cursor sizes, icon/cursor asset packages, full KDE config files, look-and-feel
themes, application preferences, or system packages. It does not force runtime
activation or restart Plasma/KWin.

Future domains/milestones can reuse `managed_resources.py` for other narrow
file/config-key sets after explicit provenance/licensing review, or add
domain-specific implementations where stronger semantics are needed.
