# Portable KDE / Plasma Settings Domain (Milestone 8)

Status: **Implemented as the fourth global CLI management domain, deployed
through the global CLI on 2026-12-26, and manually accepted for the current
state only (future changes are expected).** The pre-deployment audit,
implementation, and automated tests made no live changes; deployment used
explicit adoption of the nine existing reviewed keys and a required pre-install
backup. On 2026-12-28 the `plasmarc [Theme] name` selection was updated to the
managed **DarkForest** Plasma Style (assets owned by `kde-appearance`) through
the Dark Forest theme manager; manual visual acceptance of the new style is
pending. On 2026-12-31 the domain was extended with native KWin window
motion/effect selection and supported effect options (first 21-key restrained
deployment, then refined to 22 keys with expressive Scale, Magic Lamp, Slide
and warning elimination); see the dedicated [`docs/kwin-motion.md`](kwin-motion.md)
record for the audit, candidate comparison, selected native effects, operation
coverage, reduced-motion configuration and runtime evidence.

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

## GTK synchronization boundary

The KWin button-order keys feed GTK decoration layout through the external
`kde-gtk-config` daemon; the domain does not own GTK-derived files or keys. See
[`docs/kde-gtk-integration.md`](kde-gtk-integration.md) for the Milestone 12
ownership matrix, runtime behavior, drift risks, and exclusions.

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

## Managed configuration keys (22 keys, 0 managed files)

Canonical source root: `configurations/kde-plasma/resources/`.

Canonical manifest: `configurations/kde-plasma/resources/manifest.json`.

| File | Group | Key | Portable value | Rationale |
|---|---|---|---|---|
| `kwinrc` | `Plugins` | `scaleEnabled` | `true` | Use KWin Scale for expressive 2D window open/close |
| `kwinrc` | `Plugins` | `glideEnabled` | `false` | Disable Glide 3D tilt/travel and reversed easing |
| `kwinrc` | `Plugins` | `squashEnabled` | `false` | Disable center-only Squash and its zero-size Blur warnings |
| `kwinrc` | `Plugins` | `magiclampEnabled` | `true` | Use Magic Lamp spatial minimize/restore travel |
| `kwinrc` | `Plugins` | `maximizeEnabled` | `true` | Keep native maximize/restore geometry animation |
| `kwinrc` | `Plugins` | `fullscreenEnabled` | `true` | Keep native fullscreen geometry animation |
| `kwinrc` | `Plugins` | `slideEnabled` | `true` | Keep native virtual-desktop slide transition |
| `kwinrc` | `Plugins` | `slidingpopupsEnabled` | `true` | Keep native sliding popup/notification transition |
| `kwinrc` | `Plugins` | `fadingpopupsEnabled` | `true` | Keep native popup/menu fade transition |
| `kwinrc` | `Plugins` | `wobblywindowsEnabled` | `false` | Keep move/resize stable without wobble |
| `kwinrc` | `Effect-scale` | `Duration` | `340` | 340 ms open/close transition (scaled by global animation speed) |
| `kwinrc` | `Effect-scale` | `InScale` | `0.82` | Expressive 82% opening scale |
| `kwinrc` | `Effect-scale` | `OutScale` | `0.84` | Expressive 84% closing scale |
| `kwinrc` | `Effect-magiclamp` | `AnimationDuration` | `320` | 320 ms spatial minimize/restore (scaled by global animation speed) |
| `kwinrc` | `Effect-slide` | `HorizontalGap` | `96` | Clear 96 px separation/travel between horizontal desktops |
| `kwinrc` | `Effect-slide` | `VerticalGap` | `48` | Clear 48 px separation/travel between vertical desktops |
| `kwinrc` | `Effect-slide` | `SlideBackground` | `true` | Slide the desktop background with desktops |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSize` | `Tiny` | Matches accepted 1 px DarkForest window frame |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSizeAuto` | `false` | Keep explicit border sizing |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnLeft` | empty | Keep titlebar left button area empty |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnRight` | `IAX` | Accepted Minimize/Maximize/Close right order |
| `plasmarc` | `Theme` | `name` | `DarkForest` | Select the managed DarkForest Plasma Style whose assets are owned by `kde-appearance` |
No managed files are installed by this domain. The `DarkForest` Plasma Style
assets referenced by `plasmarc [Theme] name` are managed separately by
`kde-appearance` under `plasma/desktoptheme/DarkForest`; this domain remains
keys-only. No full `kwinrc`, `plasmarc`, `kdeglobals`, `kcminputrc`, or
`plasma-localerc` copies are stored in the repository or domain backups.

### Compatibility assumptions and dependencies

- Accepted environment uses KDE Plasma 6 / KWin 6.8-series:
  `kwin 6.8.4-3.1`, `plasma-workspace 6.8.4-1.1`,
  `plasma-desktop 6.8.4-1.1`, `libplasma 6.8.4-1.1`.
- KWin built-in effects (scale, magiclamp, maximize, fullscreen, slide,
  slidingpopups, fadingpopups, plus disabled glide/squash/wobblywindows) and
  long-tail Plasma Style fallback metadata/assets are supplied by the installed
  external KDE components; none are bundled or relicensed by this keys-only
  domain. The selected DarkForest Plasma Style package itself is original
  MIT-licensed artwork managed by `kde-appearance`.
- All three external components are `LGPL-2.0-or-later` and remain external
  prerequisites in the manifest.
- Restarting KWin/Plasma is never automatic. Applying settings may require a
  Plasma logout/login or targeted KDE refresh; visual verification is manual.
  For live activation without restarting the session, the native
  `org.kde.kwin.Effects` D-Bus `loadEffect`/`unloadEffect`/`reconfigureEffect`
  methods and `/KWin reconfigure` were used during validation; see
  [`docs/kwin-motion.md`](kwin-motion.md).

## Provenance and licensing

- Repository-owned content is the declarative manifest, documentation, and the
  original DarkForest Plasma Style assets (owned by `kde-appearance`) under the
  repository MIT license.
- KWin, plasma-workspace, plasma-desktop, and libplasma are external
  `LGPL-2.0-or-later` components; their binaries, built-in effects, and default
  fallback theme assets are not distributed by DeskSetup.
- The key names/values are portable configuration declarations referencing
  installed KDE behavior; no third-party code or assets are copied.

## Audit classification and exclusions

### Portable defaults selected

The 22 keys above only.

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
- `kwinrc [KDE] AnimationDurationFactor` — accessibility/global animation-speed
  preference (0 = Instant reduced motion); intentionally left unowned so the
  user can enable reduced motion without theme drift. See
  [`docs/kwin-motion.md`](kwin-motion.md).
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

## Deployment and manual acceptance (2026-12-26)

Deployment preview:

- Without adoption: 9 conflicts (all nine existing managed keys), 0 creates,
  0 replaces, 0 removes; no backup; no live writes.
- With `--adopt-existing --dry-run`: 9 replacements, 0 creates, 0 removes,
  0 conflicts, 0 unchanged, 0 managed files, exactly 9 managed keys; required
  pre-install backup planned; 0 of 121 audited baseline files changed; no live
  `kde-plasma` state created. All nine previewed values already matched the
  live values.
- All required external components were installed: `kwin 6.8.4-3.1`,
  `plasma-workspace 6.8.4-1.1`, `libplasma 6.8.4-1.1`; no package changes.

Explicit user approval was obtained before deployment. Executed through the
global CLI only:

```sh
./desksetup install --domain kde-plasma --adopt-existing --use-existing-stage --json
```

Execution result:

- Exit `0`; state `managed-ok`; changes: 0 create, 9 replace, 0 remove,
  0 conflict; package digest
  `4cdcfb7b703619bc9388037166b523d6ab6dda081123a794489cef9a9f8e960c`.
- Pre-install backup: 9 entries (0 files + 9 settings), all
  `adopted-existing`, content digest
  `2ead6a07d42055c3056c5392f97f25fd66a689bcc9388f3218e4bce858a30626`;
  config-file states recorded `kwinrc` and `plasmarc` existed with mode
  `0600`; no payload files and no full config content stored.
- Transaction journal cleared; no pending/interrupted operation.
- Post-deploy verify: `0/0` files and `9/9` settings verified; independent
  reads matched all nine expected values; status `installed` / `managed-ok`
  with no unmanaged settings, one backup, and no update available.
- Rollback dry-run from pre-install backup: 9 unchanged, 0 create/replace/remove,
  state removal planned; no live side effects.
- Preservation: all 121 audited baseline files retained identical content and
  mtime (no live config file needed rewriting because values matched);
  `kwinrc`/`plasmarc` content, unrelated keys, wallpaper paths, panels,
  activities, fonts, and hardware state were untouched. Top Bar (45/45 +
  backup), KDE Appearance (10/10 files + 5/5 keys), and Dolphin (4/4 files +
  24/24 keys) remained unchanged and verified.

Manual visual acceptance (user-confirmed):

- The user explicitly accepted the current KDE/Plasma deployment for the
  **current state only**, noting that future changes are expected.
- All nine effective values already matched the active configuration, so no
  visual change or logout/login was required for this deployment; a normal
  Plasma/KWin refresh or logout/login remains the fallback if settings are
  changed later.
- This is **manual acceptance evidence only**, not an automated/CI test, and
  does not claim the configuration will remain unchanged in future.

## DarkForest Plasma Style selection deployment (2026-12-28)

The existing Dark Forest theme manager applied the managed Plasma Style
selection through the public composition command:

```sh
./desksetup --theme dark-forest --json
```

Result: exit `0`, `ok: true`, `status: applied`, `activeTheme: dark-forest`,
transition `20261228T143201Z-28b1076a` (applied `2026-12-28T14:32:02Z`;
transition content digest
`aaf8201f5c5f8f394536ec95643be88d0f0dbc2f8ffdbfba4f43955832f8ce9f`).
`kde-plasma` replaced exactly 1 key (`plasmarc [Theme] name=DarkForest`), left
8 keys unchanged, created/removed no files, and verified `9/9` keys; package
digest `b86986afa20f64d35060a2da36ac8927e90b7b63842bb4c6eca4ac992e6f8dbe`,
source manifest SHA-256
`b52ea2dcfbf62dda4525707abfed4adf499897786f0906d80b691ae0d513084c`.
The `kde-plasma` pre-change backup
`20261228T143201Z-theme-pre-change-20261228T143201Z-28b1076a` contains 9 key
states, content digest
`b57bcb9f995ae60e674655f5c14f213873a95bf803ffcc50e04f51327849a536` and
previous package digest
`4cdcfb7b703619bc9388037166b523d6ab6dda081123a794489cef9a9f8e960c`; backup
verification passed and restore dry-run planned exactly 1 key replacement and
8 unchanged settings with no side effects.

On 2026-12-30 the theme manager deployed the DarkForest indicator SVG
regression fix through transition `20261230T215150Z-c1a6b08e` (only
`kde-appearance` replaced `bar_meter_horizontal.svg` and `slider.svg`);
`kde-plasma` remained unchanged and verified `9/9` keys, backup content digest
`4b10a6239457aa46e0c88790c0511f0b72e5a712ae4230d4186cbcb4f9d44912`. See
[`docs/kde-appearance.md`](kde-appearance.md).

On 2026-12-29 the theme manager deployed the strong Dark Glass / seam-free
DarkForest Plasma Style assets through transition `20261229T021742Z-4ab7d8d7`;
`kde-plasma` remained unchanged and verified `9/9` keys (backup content digest
`239c68e039e100ee68e3953a71612a49657deb06cbeb68cd87079b0aab0eb145`), with
`plasmarc [Theme] name=DarkForest` still selected. See
[`docs/kde-appearance.md`](kde-appearance.md) for the surface/evidence details.

The same transition created the 36-file `plasma/desktoptheme/DarkForest`
package under `kde-appearance` (see
[`docs/kde-appearance.md`](kde-appearance.md)); its installed files are
byte-identical to the repository, `plasmarc` remains `[Theme] name=DarkForest`
with personal wallpaper keys preserved, and `plasma-apply-desktoptheme
--list-themes` reports `DarkForest` as the current theme. No KWin/Plasma
service restart, compositor change, shortcut edit, or panel/widget/applet
configuration edit was performed; Plasma's running configuration watcher
applied the style live. `topbar` (45/45) and `ghostty` (1/1) remained
unchanged and verified; `dock` rebuilt only its known non-bit-reproducible
generated plugin; pre-existing missing default-false `dolphinrc [General]
LockPanels` drift was repaired transactionally by the theme manager with
effective behavior unchanged (24/24 Dolphin settings verified). Manual visual
acceptance of the new Plasma Style is pending and is not claimed by the
automated or technical verification evidence.

## KWin window motion selection deployment (2026-12-31)

The same theme manager deployed the native KWin window motion selection via
`./desksetup --theme dark-forest --json` in transition
`20261231T002336Z-d3a09b77` (applied `2026-12-31T00:23:36Z`, content digest
`6fd8ab8ebe38de3f6e9c42ee4b889b9cfbcc57cff8613fa0b8b17ab87a83c618`).
`kde-plasma` changed from 9 to 21 managed keys: 4 replaced effect flags, 12
created effect flags/options, 5 unchanged decoration/Plasma Style keys, 0
conflicts; verification `21/21` settings (`managed-ok`), package digest
`35dd3657e8d3700a22d9f34c37fa103ce64efe9d7105c10071cab3f3070848f2`, source
manifest SHA-256
`cd784f600bbc37cda160fb032703bb6131cfa6d867afcaf9a7e19ca3237cf4c1`.
Pre-change recovery backup content digest
`c2f4e59f9e2e8eab1ed2b6130b910f8f033758862717d75794b0f0098bc8d896`
(21 entries); backup verify passed and restore dry-run planned 4 replacements,
12 removals, 5 unchanged with no side effects. Neighboring domains remained
unchanged apart from the known non-bit-reproducible Dock generated plugin
rebuild; all backup verifications/restore dry-runs passed. Reduced-motion
commands and full technical evidence are recorded in
[`docs/kwin-motion.md`](kwin-motion.md).

## KWin expressive window motion refinement deployment (2026-12-31)

The refined expressive native KWin motion selection was deployed via the same
public theme workflow in transition `20261231T010023Z-5c071c54` (applied
`2026-12-31T01:00:23Z`, `ok: true`, `status: applied`, transition content digest
`c685959874275ef18ba182160a2a2591ef76ac2a0fb01df95c7a0957c07374c9`).
`kde-plasma` moved from 21 to 22 managed keys: 1 create
(`kwinrc [Effect-magiclamp] AnimationDuration=320`), 7 replacements
(`magiclampEnabled=true`, `squashEnabled=false`, Scale
`Duration=340`/`InScale=0.82`/`OutScale=0.84`, Slide `HorizontalGap=96`/
`VerticalGap=48`), 0 removes and 14 unchanged; verification `22/22` settings
(`managed-ok`), package digest
`73fd647e0906a2b6f58c945ed24df0e9976cf433a8c6e65516b356dbae66e191`
and source manifest SHA-256
`b9b8e0ca42b7855aa4bc45ff638bba8649916479a44418d3fe414f5b0bcc24be`.
The pre-change recovery backup contains 22 entries with content digest
`d775e7ae9ed946602f4f03519880e46491af75faff51fe11310f464d8020033d`
and previous package digest
`35dd3657e8d3700a22d9f34c37fa103ce64efe9d7105c10071cab3f3070848f2`;
backup verify passed and restore dry-run planned 7 replacements, 1 removal and
14 unchanged with no side effects. Neighboring domain backups verified:
`topbar` `9043a7e9…` (45 entries), `kde-appearance` `177d7a30…` (186),
`dolphin` `fc39d9bf…` (28), `ghostty` `72b4957c…` (1), and `dock`
`d4518061…` (2, known non-bit-reproducible generated plugin rebuild only).
Squash framebuffer warnings were eliminated by the native Magic Lamp switch;
candidate comparison, timing/amplitude details, runtime evidence and the
native Magic Lamp/Maximize/Fullscreen caveats are recorded in
[`docs/kwin-motion.md`](kwin-motion.md).

## Limitations and future extensions

Keys-only domain; no managed files or bundled assets. KWin effect and Plasma
style behavior depends on compatible external KDE components; no automatic
KWin/Plasma restart. Broader KDE/Plasma configuration, fonts/font rendering,
wallpaper, panels/widgets/activities, look-and-feel aggregation, hardware/
display profiles, locale, and other applications remain outside scope. Future
extension should add only individually reviewed keys with verified portability
and ownership.
