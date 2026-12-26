# Portable KDE / Plasma Settings Domain (Milestone 8)

Status: **Implemented and tested in isolation as the fourth global CLI management
domain. Deployment to the live KDE/Plasma configuration is pending explicit
user approval.** No live KDE/Plasma settings were modified during audit,
implementation, or automated testing.

## Purpose and ownership boundaries

The domain manages a deliberately narrow, keys-only subset of portable KDE
Plasma/KWin settings. It edits exact single-line keys while preserving all
unrelated configuration content, never copies full KDE configuration files, and
does not bundle third-party assets.

It does not manage panels, widgets, panel IDs, applets, activities, virtual
desktops, tiling, display/output/GPU state, hardware/input devices, wallpaper,
fonts, font rendering, locale, bookmarks, history, sessions, window geometry,
MIME associations, shortcuts, notifications, security settings, or terminal
configuration. Existing `topbar`, `kde-appearance`, and `dolphin` ownership is
preserved without overlap.

## Read-only audit baseline

Audit baseline: `478741749d7cacf16483f0f854c6fadc3434a74b` (version
`0.7.0-milestone7` prior to this milestone's implementation).

- Live config inspected read-only: `kdeglobals`, `kwinrc`, `plasmarc`,
  `plasma-localerc`, `kcminputrc`, and supporting KDE/Plasma configuration
  metadata.
- Existing `kde-appearance` ownership checked and preserved:
  `kdeglobals [General] ColorScheme`, `kdeglobals [Icons] Theme`,
  `kcminputrc [Mouse] cursorTheme`, `kwinrc [org.kde.kdecoration2] library` and
  `theme`.
- Live `dolphin` and Top Bar ownership checked separately; no overlap.
- Audit was read-only; no live files were modified and no private values/paths
  were copied into repository resources.

## Managed configuration keys (9 keys, 0 managed files)

Canonical source root: `configurations/kde-plasma/resources/`.

Canonical manifest: `configurations/kde-plasma/resources/manifest.json`.

| File | Group | Key | Portable value | Rationale |
|---|---|---|---|---|
| `kwinrc` | `Plugins` | `glideEnabled` | `true` | Accepted built-in KWin glide window effect |
| `kwinrc` | `Plugins` | `magiclampEnabled` | `true` | Accepted built-in KWin magic lamp effect |
| `kwinrc` | `Plugins` | `scaleEnabled` | `false` | Preserve accepted effect behavior (scale disabled) |
| `kwinrc` | `Plugins` | `squashEnabled` | `false` | Preserve accepted effect behavior (squash disabled) |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSize` | `Tiny` | Matches accepted 1 px DarkForest window frame |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSizeAuto` | `false` | Keep explicit border sizing |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnLeft` | empty | Keep titlebar left button area empty |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnRight` | `IAX` | Accepted Minimize/Maximize/Close right order |
| `plasmarc` | `Theme` | `name` | `default` | Select distribution-provided default Plasma style |

No managed files are installed. No full `kwinrc`, `plasmarc`, `kdeglobals`,
`kcminputrc`, or `plasma-localerc` copies are stored in the repository or
domain backups.

### Compatibility assumptions and dependencies

- Accepted environment uses KDE Plasma 6 / KWin 6.8-series:
  `kwin 6.8.4-3.1`, `plasma-workspace 6.8.4-1.1`,
  `plasma-desktop 6.8.4-1.1`, `libplasma 6.8.4-1.1`.
- KWin built-in effects (glide, magiclamp, scale, squash) and default Plasma
  style metadata are supplied by the installed external KDE components; none
  are bundled or relicensed by DeskSetup.
- All three external components are `LGPL-2.0-or-later` and remain external
  prerequisites in the manifest.
- Restarting KWin/Plasma is never automatic. Applying settings may require a
  Plasma logout/login or targeted KDE refresh; visual verification is manual.

## Provenance and licensing

- Repository-owned content is the declarative manifest and documentation under
  the repository MIT license.
- KWin, plasma-workspace, plasma-desktop, and libplasma are external
  `LGPL-2.0-or-later` components; their binaries, built-in effects, and default
  theme assets are not distributed by DeskSetup.
- The key names/values are portable configuration declarations referencing
  installed KDE behavior; no third-party code or assets are copied.

## Audit classification and exclusions

### Portable defaults selected

The nine keys above only.

### Machine-specific settings excluded

- `kwinrc [Tiling]...` activity UUIDs, tiling state, virtual desktop layouts
  and screen mappings.
- `kwinrc [Desktops]` virtual desktop layout/names; `[Xwayland]` runtime state;
  `[NightColor]` location/time/display-dependent state.
- Display/output configuration (`kwinoutputconfig.json`), GPU/compositing
  backend/renderer state, and any display topology/scaling/refresh settings.
- `kcminputrc` device-specific `[Libinput][vendor][product][device]` entries
  and hardware/input tuning; only already-owned `Mouse/cursorTheme` belongs to
  `kde-appearance`.
- `kded5rc` module autoload/runtime state, `baloofilerc` index/database state,
  package/hardware-dependent settings.

### Personal preferences and private state excluded

- `kdeglobals [General] BrowserApplication`, personal font family/size choices
  (including external Google Sans dependency and `Xft*` font rendering).
- `plasma-localerc` language/locale preferences.
- `kscreenlockerrc` lock/timeout/wallpaper/security preferences.
- `ksmserverrc` saved sessions, application lists, geometry, IDs, user paths.
- `kglobalshortcutsrc`, `plasmanotifyrc`, `kwinrulesrc`, bookmarks/places,
  recent files, history, MIME associations, and session state.
- `plasmarc [Wallpapers]` personal wallpaper paths and slideshow state.
- Any full live KDE configuration file/directory copy.

### Runtime-generated / conflicting appearance state excluded

- `kdeglobals [General] ColorSchemeHash` and generated color-scheme color sets.
- `kdeglobals [KDE] LookAndFeelPackage` — global look-and-feel package can
  aggregate/override color scheme, icon, cursor, and Plasma style selections
  already owned by `kde-appearance`; excluded to avoid conflicting appearance
  frameworks.
- `kdeglobals [KDE] contrast` / `frameContrast` — undocumented/display- and
  style-dependent tuning; excluded pending stable specification.
- `kdeglobals [KDE] widgetStyle` — current value is the external default and not
  explicitly stored; excluded as redundant global style control.
- Panel/activity/applet state (`plasma-org.kde.plasma.desktop-appletsrc`,
  `plasmashellrc`) is categorically excluded.

## Architecture and capabilities

Implemented as `KdePlasmaDomain` in `tools/desksetup/domains/kde_plasma.py`
using the shared `tools/desksetup/managed_resources.py` lifecycle and
registered in `tools/desksetup/builtin_domains.py` alongside `topbar`,
`kde-appearance`, and `dolphin`.

Supported capabilities (all genuinely implemented):

- `status` — distinguishes `supported`, `installed`, `unmanaged`, `incomplete`,
  and `unavailable`, reporting managed file/setting counts, verification,
  unmanaged settings, staging, backups, recovery state, and external
  prerequisites.
- `build` — validates the zero-file manifest and writes a deterministic
  staging manifest (`build/kde-plasma-stage/` by default; 0 files, 9 settings).
- `validate` — validates an existing stage against the canonical manifest.
- `install` — plans/applies exact key create/replace/remove actions; dry-run
  previews; conflicts on existing unmanaged managed-key values unless adopted.
- `update` — requires a managed installation; repairs drift/updates keys with
  pre-update backup, journal, verification, and rollback; identical packages
  are safe no-ops.
- `backup` — creates integrity-checked snapshots of managed key states and
  config-file existence/mode metadata, never full config files.
- `verify` — verifies installed keys/config-file states or a backup.
- `restore` — previews/applies exact key/file-state restoration, preserving
  unrelated settings; supports rollback on failure.
- `recover` — previews/applies recovery from interrupted deployment journals.

State layout:

```text
<state-root>/kde-plasma/
├── installation.json
├── backups/<timestamp>-<label>/
│   └── BACKUP_MANIFEST.json      # key states + config-file existence/mode
└── transactions/<id>.json
```

Shared fixes published with this milestone:

- Backup format records whether each referenced config file existed and its
  original mode; restore/rollback removes config files newly created by an
  operation when they contain no unrelated content, and restores original modes
  of pre-existing files. Backups without this metadata remain compatible.
- Default config root honors absolute `XDG_CONFIG_HOME` values, falling back to
  `~/.config`.

## CLI examples

```sh
./desksetup status --domain kde-plasma --json
./desksetup build --domain kde-plasma
./desksetup validate --domain kde-plasma

./desksetup install --domain kde-plasma --dry-run
./desksetup install --domain kde-plasma --dry-run --use-existing-stage
./desksetup install --domain kde-plasma
./desksetup install --domain kde-plasma --adopt-existing

./desksetup update --domain kde-plasma --dry-run
./desksetup update --domain kde-plasma

./desksetup backup --domain kde-plasma --label pre-change
./desksetup verify --domain kde-plasma
./desksetup verify --domain kde-plasma --backup <backup-dir>

./desksetup restore --domain kde-plasma --backup <backup-dir> --dry-run
./desksetup restore --domain kde-plasma --backup <backup-dir>

./desksetup recover --domain kde-plasma --dry-run
./desksetup recover --domain kde-plasma
```

Isolated test/override example with spaces/arbitrary XDG root:

```sh
XDG_CONFIG_HOME="/tmp/config root with spaces" \
./desksetup install --domain kde-plasma --dry-run --use-existing-stage \
  --target-root "/tmp/share root" --state-root "/tmp/state root" \
  --stage-dir /tmp/stage
```

`--config-root` continues to work as an explicit CLI override. Top Bar-only
`--source-dir`/`--inventory` overrides are rejected. Multi-domain stage override
still requires `--domain`.

## Safety behavior

- Build, validate, status, tests, and dry-runs never modify live config.
- No live deployment occurs without explicit user approval and a required
  pre-operation backup.
- Existing unmanaged managed-key values conflict by default; adoption is
  explicit and backups preserve original values and config-file modes/existence.
- Exact-key edits preserve unrelated comments, blank lines, sections, keys,
  wallpaper paths, and configuration content.
- Backup files contain only key states and file metadata, not full config files.
- No recursive deletion, no package changes, no global Qt/KDE styling
  frameworks, no automatic service/KWin/Plasma restarts.

## Tests

```sh
python3 tests/kde_plasma/test_kde_plasma.py
python3 tests/desksetup/test_managed_resources.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/dolphin/test_dolphin.py
python3 tests/dolphin/test_dolphin_activation.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

KDE/Plasma tests use isolated temporary target/config/state/stage roots and
cover manifest/licensing boundaries, zero-file staging, missing config
files/groups, paths with spaces and arbitrary `HOME`/`XDG_CONFIG_HOME`,
conflict detection and adoption, exact-key isolation and preservation of
unrelated keys/wallpaper paths, backup/restore, fresh-file absence restoration,
update drift/no-op, automatic rollback, interrupted recovery, and four-domain
registration/status with all existing domains. They never touch live KDE
configuration.

## Deployment and limitations

Implementation and automated testing are complete. Live deployment preview,
explicit user approval, controlled deployment through `./desksetup`, backup and
post-deploy verification, and manual visual acceptance remain a separate
approval-gated stage.

Limitations: keys-only domain; no files/assets; KWin effect/Plasma style
behavior depends on compatible external KDE components; no automatic KWin/Plasma
restart; broader KDE/Plasma configuration, fonts, wallpaper, panels, hardware
profiles, and other applications remain outside scope. Future extension should
add only individually reviewed keys with verified portability and ownership.
