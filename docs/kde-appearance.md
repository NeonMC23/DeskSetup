# KDE Appearance Domain

Status: **KDE Appearance domain implemented, deployed through the global CLI
and theme manager, and manually visually accepted for prior states.** The
latest deployment on 2026-12-28 replaced the previous external dark cursor
selection with the bundled official MIT-licensed **M3E Graphite** Xcursor
theme while keeping cursor size at 24 px and leaving the external
`Colloid-Green-Everforest-Dark` icon theme unchanged.

The domain intentionally manages a narrow, reviewed subset of Dark Forest KDE
appearance resources. It does not manage the whole Plasma desktop, panels,
widgets, activities, fonts, wallpaper, or private user configuration.

## M3E Graphite cursor replacement and deployment (2026-12-28)

Deployment was performed through the existing Dark Forest theme manager, not
by manually copying assets or editing configuration:

```sh
./desksetup --theme dark-forest --json
```

Upstream provenance and asset review:

- Upstream repository: `https://github.com/XDanfr/M3E-Cursors` (GitHub
  repository metadata reports `MIT`).
- Release: `v1.2.0`, tag commit
  `0461b3ebe0381b5b446e14b4d6bef413240963b9` (2026-11-15). The release asset
  `M3E-Graphite.tar.gz` was downloaded from
  `https://github.com/XDanfr/M3E-Cursors/releases/download/v1.2.0/M3E-Graphite.tar.gz`;
  GitHub's published digest and the locally computed SHA-256 both equal
  `9e5553a9f36185570734f5e7afee92ec66d66d115ea053f326bad41513499384`.
- License: MIT License, `Copyright (c) 2026 M3E Cursor contributors`. The
  upstream `LICENSE` from the `v1.2.0` tag is preserved verbatim as
  `themes/dark-forest/kde-appearance/cursors/M3E-Graphite/LICENSE` and installed
  with the theme as `icons/M3E-Graphite/LICENSE`.
- Imported scope: only the official Graphite dark Xcursor Linux theme —
  `index.theme`, the upstream `LICENSE`, 34 regular Xcursor shape files, and 80
  alias symlinks. The upstream macOS/Windows packages, Hyprcursor
  `manifest.hl`/`hyprcursors/`, other colour variants, SVG sources, previews,
  and build tooling were not imported.
- Theme identifier and metadata: `M3E-Graphite`; `index.theme` declares
  `Name=M3E Graphite`, `Comment=Material 3 Expressive cursors, graphite palette`,
  and `Inherits=breeze_cursors,Adwaita`.
- Supported nominal Xcursor sizes and image dimensions: `24 -> 32 px`,
  `32 -> 43 px`, `48 -> 64 px`, `64 -> 85 px`, and `96 -> 128 px`.
- Graphite palette verification: rendered 24 px cursor frames contain the
  Graphite body `#605D64`, tertiary accent `#F9DBE2`, tertiary glyph `#27171C`,
  and error badge `#8C1D18`, matching M3E's Graphite variant roles.
- Every imported Xcursor file was structurally verified: `Xcur` header, valid
  image chunks, all five nominal sizes, image/hotspot bounds, fixed hotspots
  per nominal size, static cursors with delay `0`, `copy` with 24 frames
  (2400 ms loop), and `progress`/`wait` with 140 frames (4665 ms loop).
- Every imported alias was verified as a direct symlink to a managed regular
  cursor shape using the upstream Linux alias map (for example `left_ptr ->
  default`, `xterm -> text`, `watch -> wait`, `hand2 -> pointer`). The raw
  upstream layout was preserved byte-for-byte.

Deployment result and recovery evidence:

- Command exit: `0`; theme result `ok: true`, `status: applied`,
  `activeTheme: dark-forest`, `previousActiveTheme: dark-forest`.
- Transition/recovery point:
  `20261228T025329Z-ab962d91` at
  `<state-root>/theme-manager/transitions/20261228T025329Z-ab962d91`;
  transition status `applied`, content digest
  `82f925bf4b08b818a27cb04e946e992ec2733b9bcd3120a70934e0cf586d1dcc`.
  The one-way previous-state restore remains available from this recovery point.
- `kde-appearance`: `applied verified=true`; pre-change backup captured 131
  entries (46 files + 80 symlink states + 5 key states), content digest
  `32b2a32e7b5b0674325a058e56c0361145c2535b39f8afa406b8d579f3bcfa49`.
  Desired plan: 116 creates (36 new files + 80 alias symlinks), 1 managed
  replacement (`kcminputrc [Mouse] cursorTheme`), 14 unchanged, 0 conflicts.
  Domain verification after deployment: `46/46` files, `80/80` aliases, and
  `5/5` keys verified.
- `kde-plasma`, `topbar`, `dolphin`, and `ghostty`: `unchanged verified=true`
  with no resource changes. `dock`: `applied verified=true`; only its
  generated `org.kde.plasma.taskmanager.so` was transactionally rebuilt from
  unchanged source/toolchain (Dock documents that its binary is not
  bit-reproducible across builds); no Dock source, QML, layout, or config
  changed.
- KDE source selection: `kcminputrc [Mouse] cursorTheme=M3E-Graphite`;
  `kdeglobals [Icons] Theme=Colloid-Green-Everforest-Dark` remained unchanged;
  `kwinrc` decoration keys remained unchanged. `cursorSize` remains unmanaged
  and absent (KDE default 24).
- Propagation through the existing KDE daemon: `kde-gtk-config`'s loaded
  `gtkconfig` kded module did not react to the atomic `kcminputrc` replacement,
  so the existing module was reloaded via `org.kde.kded6`
  (`unloadModule`/`loadModule`) without manually editing GTK, GSettings, or
  XSettings state. Verified results:
  - GTK 3 and GTK 4 `settings.ini`: `gtk-cursor-theme-name=M3E-Graphite`,
    `gtk-cursor-theme-size=24`, `gtk-icon-theme-name=Colloid-Green-Everforest-Dark`.
  - GSettings `org.gnome.desktop.interface`: `cursor-theme='M3E-Graphite'`,
    `cursor-size=24`, `icon-theme='Colloid-Green-Everforest-Dark'`.
  - `xsettingsd.conf` / live GTK runtime probes: `Gtk/CursorThemeName
    "M3E-Graphite"`, `Gtk/CursorThemeSize 24`, `Net/IconThemeName
    "Colloid-Green-Everforest-Dark"`.
- Installed theme at `<target-root>/icons/M3E-Graphite`: `index.theme`,
  `LICENSE`, 34 regular cursor shapes, and 80 alias symlinks, all managed and
  verified. The system-wide previous cursor theme under `/usr/share/icons` was
  not removed or modified; DeskSetup simply no longer selects or manages it.
- No manual backup copy was created for the previous cursor theme. The
  existing theme-manager/domain backup, transaction journal, verification, and
  one-way restore guarantees cover the old cursor key and all new M3E assets.

Colloid dependency status after this update:

- **Removed from DeskSetup-managed cursor assets/defaults:** no Colloid cursor
  identifiers, package references, or assets remain in the domain defaults,
  manifests, tests, or public theme resources.
- **Still required externally (icon theme only):**
  `Colloid-Green-Everforest-Dark` from `colloid-everforest-theme`
  (`GPL-3.0-or-later`) remains the selected icon theme and is intentionally
  unchanged. Colloid is therefore **not yet fully removable**;
  the icon-theme dependency will be handled in a later milestone.
- The system cursor package previously associated with Colloid was not
  uninstalled or modified (outside this deployment scope).

## Previous deployment and manual acceptance (2026-12-26)

This historical record is preserved as evidence for the earlier 10-file /
5-key deployment. The cursor selection from that acceptance was replaced by
M3E-Graphite on 2026-12-28; historical references remain deliberately scoped
to that earlier state only.

Deployment was performed through the global CLI, not by manually copying files
or editing KDE configuration:

```sh
./desksetup install --domain kde-appearance --adopt-existing --use-existing-stage --json
```

Preparation and preview evidence:

- Both external Colloid prerequisites were already installed at that time
  (`colloid-everforest-theme` and the previous external cursor package,
  observed version `2026.08.10-1`); no package installation or removal was
  performed.
- The preview without adoption reported exactly 15 conflicts: the 10 reviewed
  target files and 5 managed keys already existed as unmanaged resources.
- The preview with `--adopt-existing --dry-run` reported exactly 15
  replacement actions, 0 creates, 0 removals, 0 conflicts, and a required
  pre-install backup. Its scope matched the declared 10 files and 5 keys.
- The dry-run made no changes to the 99 audited baseline files and created no
  live `kde-appearance` state or backup directory.

Execution result:

- Command exit: `0`; lifecycle result state `managed-ok`; package digest
  `2803c0e6816b8c48224aeb8f226cd3a981230d66264a6e27904ce9b0834d533c`.
- Applied actions: 10 file replacements and 5 key replacements; 0 creates,
  0 removals, 0 conflicts.
- Pre-install backup created under
  `<state-root>/kde-appearance/backups/<backup-id>-pre-install/` with 15
  entries (10 files plus 5 key states), all recorded as
  `adopted-existing`, and content digest
  `7ca5e1089c67a3cc236d923a0d027587236f7466a8317d0937b6ea730eb164da`.
- Transaction journal cleared after verification; no pending or interrupted
  operation remained.

Post-deployment automated verification:

- Global CLI status: `installed` / lifecycle state `managed-ok`; 10 managed
  files, 5 managed settings, 1 backup, no pending recovery, no unmanaged
  resources, no update available.
- Global CLI verify: `10/10` files and `5/5` configuration keys verified;
  no missing or modified resources.
- Backup verify: 15/15 entries verified; backup file hashes and original key
  values matched pre-deployment baseline records.
- All 99 audited baseline files retained identical content; the three managed
  KDE config files retained identical content (unrelated sections/keys were
  untouched), and only the 10 managed asset files showed expected atomic-write
  timestamp changes.
- No unexpected target files or removals appeared; the unrelated
  `Ant-Dark.colors` and `LayanLight.colors` files were preserved.
- Top Bar remained unchanged: 45/45 managed files verified, its preserved
  pre-install backup verified, and all 86 audited Top Bar files/state/backup
  entries were unchanged.

Manual visual acceptance (user-confirmed):

- Date: 2026-12-26.
- The user visually confirmed that the **Forest color scheme**, **DarkForest
  window decoration**, **Colloid-Green-Everforest-Dark icon theme**, and the
  then-selected dark cursor theme were all visually correct.
- The user noted that the appearance may be changed in future; this acceptance
  applies to the earlier deployed state only.
- This is **manual acceptance evidence only**, not an automated test or CI
  artifact. Automated suites verify files, checksums, config keys, backups,
  restore/recovery, and preservation, not subjective visual appearance.
- Because the deployed assets matched the existing live assets and effective
  key values, no logout/login or panel refresh was required for that earlier
  acceptance; a normal Plasma logout/login remains the safest fallback after
  future appearance changes.
- No cursor size, fonts, wallpaper, panels, widgets, activities, Dolphin,
  terminal, shell, package, driver, kernel, NVIDIA, or storage configuration
  was modified.

## GTK synchronization boundary

GTK 3/GTK 4 appearance is derived from KDE through the external
`kde-gtk-config` daemon; this domain owns only the reviewed KDE source keys and
DarkForest/Forest/M3E resources, never GTK-generated files. See
[`docs/kde-gtk-integration.md`](kde-gtk-integration.md) for the Milestone 12
ownership matrix, runtime behavior, drift risks, and exclusions.

## Managed resource inventory

The canonical ownership manifest is:

`themes/dark-forest/kde-appearance/manifest.json`

It records every managed source path, target path, SHA-256 checksum, byte size,
symlink target, origin, license/provenance note, reviewed config key, and
external prerequisite.

### Managed files (46)

Targets are relative to the user data root (default `~/.local/share`, or
`--target-root`). The original 10 Dark Forest files are:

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

The 36 imported M3E Graphite regular files map
`cursors/M3E-Graphite/<path>` to `icons/M3E-Graphite/<path>`:

- `index.theme` — M3E Graphite theme metadata;
- `LICENSE` — upstream MIT license and attribution notice from tag `v1.2.0`;
- 34 Xcursor shape files — `alias`, `cell`, `col-resize`, `context-menu`,
  `copy`, `crosshair`, `default`, `e-resize`, `ew-resize`, `grab`, `grabbing`,
  `help`, `move`, `n-resize`, `ne-resize`, `nesw-resize`, `not-allowed`,
  `ns-resize`, `nw-resize`, `nwse-resize`, `pencil`, `pointer`, `progress`,
  `row-resize`, `s-resize`, `se-resize`, `sw-resize`, `text`, `up-arrow`,
  `vertical-text`, `w-resize`, `wait`, `zoom-in`, `zoom-out`.

### Managed alias symlinks (80)

Each alias maps `cursors/M3E-Graphite/cursors/<alias>` to
`icons/M3E-Graphite/cursors/<alias>` and is installed as a relative symlink to
its canonical managed shape. The complete reviewed alias map is recorded in
the manifest and enforced by `validate_manifest`; representative entries
include `left_ptr -> default`, `xterm -> text`, `watch -> wait`,
`hand2 -> pointer`, `fleur -> move`, `sb_h_double_arrow -> col-resize`, and
the hash-named Qt/GTK aliases from the upstream Linux name map.

Source paths above are relative to
`themes/dark-forest/kde-appearance/`; the manifest itself is not installed to
the user target.

Explicitly owned directories for unmanaged-file reporting are
`aurorae/themes/DarkForest` and `icons/M3E-Graphite`. Other color schemes,
icon themes, and cursor themes are unrelated user resources and are not
considered part of this domain.

### Managed KDE selection keys (5)

Targets are relative to the user config root (default `~/.config`, or
`--config-root`). Only these exact single-line keys are edited; all unrelated
sections, keys, comments, and line content in the config files are preserved.

| Config file | Group | Key | Value | Purpose |
|---|---|---|---|---|
| `kdeglobals` | `General` | `ColorScheme` | `Forest` | Select managed Forest color scheme |
| `kdeglobals` | `Icons` | `Theme` | `Colloid-Green-Everforest-Dark` | Select external Colloid icon theme |
| `kcminputrc` | `Mouse` | `cursorTheme` | `M3E-Graphite` | Select bundled M3E Graphite cursor theme |
| `kwinrc` | `org.kde.kdecoration2` | `library` | `org.kde.kwin.aurorae.v2` | Select Aurorae v2 decoration engine |
| `kwinrc` | `org.kde.kdecoration2` | `theme` | `__aurorae__svg__DarkForest` | Select managed DarkForest Aurorae theme |

`kcminputrc [Mouse] cursorSize` remains intentionally unmanaged; the accepted
effective cursor size remains 24 px through KDE's default and existing
GTK/GSettings/XSettings propagation.

Applying config keys does not restart Plasma/KWin or force runtime activation.
Activation and visual verification remain explicit manual steps after any
user-authorized installation; the KDE `gtkconfig` daemon may need its normal
reload to observe atomic config replacement immediately.

### External prerequisites (not bundled)

| Prerequisite id | Identifier | Package | Observed version | Upstream | License | Bundled / assets managed |
|---|---|---|---|---|---|---|
| `colloid-green-everforest-dark-icons` | `Colloid-Green-Everforest-Dark` | `colloid-everforest-theme` | `2026.08.10-1` | `https://github.com/vinceliuice/Colloid-icon-theme` | `GPL-3.0-or-later` | No / No |

The icon theme remains an external system prerequisite. It is never copied,
bundled, modified, or relicensed. No Colloid cursor prerequisite or asset is
managed by this domain.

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
- **M3E Graphite cursors** — official XDanfr/M3E-Cursors `v1.2.0` Linux asset
  for the Graphite variant, licensed `MIT` (`Copyright (c) 2026 M3E Cursor
  contributors`). The upstream license text is preserved verbatim in the theme
  tree and installed with the theme. Only the reviewed Xcursor files,
  `index.theme`, and alias symlinks were imported; other variants/platforms
  were excluded.
- **Colloid icon theme** — external third-party package with observed package
  metadata license `GPL-3.0-or-later`. It is not bundled and remains under its
  own license and distribution obligations. Only its selection identifier is
  managed.

### Excluded candidates and resources

The following were deliberately excluded from this domain:

- Colloid icon asset trees and local overlays (external GPL package, large
  asset set; local symlink/partial icon directory is machine state).
- Other M3E colour variants, macOS/Windows packages, Hyprcursor packages, SVG
  sources, previews, and build tooling not required for the KDE/GTK Xcursor
  theme.
- Other installed icon, cursor, color-scheme, Aurorae, look-and-feel, desktop
  theme, and splash assets (Ant-Dark, Layan, WhiteSur, etc.) — provenance and/or
  portability outside the reviewed scope.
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

It uses the reusable managed-resource lifecycle in
`tools/desksetup/managed_resources.py` for static files, static relative
symlinks, and reviewed single-line KDE-style config keys. Symlink entries are
validated, staged, installed atomically, verified by link target, backed up and
restored with their link state, included in pre-change snapshots, and covered
by rollback/recovery without weakening the Top Bar-specific lifecycle.

State layout:

```text
<state-root>/kde-appearance/
├── installation.json
├── backups/<timestamp>-<label>/
│   ├── BACKUP_MANIFEST.json
│   └── payload/                 # only backed-up managed regular asset files
└── transactions/<id>.json
```

Backups include regular file payloads, explicit symlink target states, and
explicit original values/absence markers for managed config keys. They do not
copy full config files, so unrelated private settings in `kdeglobals`,
`kwinrc`, or `kcminputrc` are not stored in domain backups.

### Capabilities implemented

`kde-appearance` genuinely supports all global lifecycle capabilities:

- `status` — distinguishes `supported`, `installed`, `unmanaged`, `incomplete`,
  and `unavailable`, reporting managed regular file/symlink/setting counts,
  verification, unmanaged resources, prerequisites, staging, and pending
  recovery.
- `build` — validates the ownership manifest/source checksums/symlink targets
  and creates a deterministic staging directory (`build/kde-appearance-stage/`
  by default) with `STAGE_MANIFEST.json`, payload copies, and symlinks.
- `validate` — validates an existing staging manifest/payload, including
  symlink targets, against the canonical source ownership manifest without
  writing.
- `install` — plans/applies files, symlinks, and config keys; dry-run previews
  exact changes and conflicts; unmanaged files/symlinks/keys conflict unless
  explicitly adopted.
- `update` — requires a managed installation; repairs drift/updates managed
  resources with pre-update backup, journal, verification, and rollback;
  identical packages are a no-op.
- `backup` — verifies the managed installation then creates an integrity-checked
  backup of managed files, symlinks, and config-key states.
- `verify` — verifies installed files/checksums, symlink existence/targets, and
  managed key values, or verifies a backup manifest/payload.
- `restore` — previews/applies exact file, symlink, and key
  create/replace/remove actions, preserving unmanaged resources; supports
  rollback on failure.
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
- Existing unmanaged asset files/symlinks and unmanaged managed-key values
  produce conflicts by default. `--adopt-existing` is required to back up and
  adopt those exact resources.
- Config edits are key-level, preserve unrelated file content, and use atomic
  file replacement. File installs write to a same-directory temporary file,
  verify checksum/size, and atomically replace the target. Symlinks are
  atomically replaced with their verified relative target.
- Pre-install/pre-update backups capture managed files, symlink states, and
  explicit key states/absence markers. No recursive or ambiguous deletion is
  performed.
- Failed deployment attempts rollback from the pre-operation backup. Interrupted
  deployments leave a journal that `status` reports and `recover` can restore.
- Manifest validation enforces the exact 46-file/80-symlink/5-key scope and the
  remaining external Colloid icon prerequisite; bundled M3E provenance and
  license metadata are validated.

## Tests

```sh
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/desksetup/test_managed_resources.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

The KDE suite uses isolated temporary target/config/state/stage roots and covers
manifest/licensing boundaries, M3E provenance/Xcursor/alias/hotspot/palette
verification, source/stage tamper detection, symlink and file lifecycle,
status distinction, dry-run/conflict/adoption behavior, settings preservation,
backup/verify/restore, update/no-op, automatic rollback, interrupted recovery,
and multi-domain registration/status with Top Bar. It never touches the live
desktop.

## Scope limitations and future work

This milestone does not manage panels, widgets, activities, fonts, wallpaper,
cursor size, full KDE config files, look-and-feel themes, application
preferences, or system packages. It does not force runtime activation or
restart Plasma/KWin. GTK/GSettings/XSettings remain KDE-daemon-generated
derived state; DeskSetup does not take ownership of those files.

The Colloid icon theme remains an external GPL prerequisite. This milestone
removes Colloid cursor management and defaults only; Colloid is not yet fully
removable until the icon-theme dependency is addressed in a later milestone.
