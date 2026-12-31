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
motion/effect selection, one original three-file KWin scripted effect package
(`darkforestgeometry`, 220 ms OutCubic geometry and restrained Dock-target
minimize/restore), and a minimal managed override of the native KWin Scale
effect for a close-only refinement (Scale open unchanged at 200 ms /
`InScale=0.94`; close `180 ms`, `OutQuad`, `OutScale=0.975`). Slide gaps stay
`0/0`; native Maximize/Fullscreen/Scale/Slide/Sliding Popups/Fading Popups
remain enabled and Magic Lamp/Squash/Glide/Wobbly stay disabled. It manages
**24 reviewed keys plus 8 managed effect files** (3 original
`darkforestgeometry` + 5 modified-upstream `scale` including its GPL license
text); the earlier expressive configuration is superseded. See
[`docs/kwin-motion.md`](kwin-motion.md) for the audit, architecture, effect
behavior, close-candidate comparison, operation coverage, reduced-motion
configuration and runtime evidence.

## Purpose and ownership boundaries

The domain manages a deliberately narrow subset of portable KDE Plasma/KWin
settings plus two effect packages: an original MIT-licensed
`darkforestgeometry` package and a minimal close-only override of the upstream
KWin 6.8.4 Scale effect (GPL-2.0-or-later with complete license text
preserved). It edits exact single-line keys while preserving all unrelated
configuration content, installs only the exact allowlisted effect files under
`<target-root>/kwin/effects/darkforestgeometry/` and
`<target-root>/kwin/effects/scale/`, never copies full KDE configuration
files, and introduces no new effect id or external dependency. KWin remains
the external scripted-effect host.

It does not manage panels, widgets, panel IDs, applets, activities, virtual
desktops, tiling state, display/output/GPU state, hardware/input devices,
wallpaper, fonts, font rendering, locale, bookmarks, history, sessions,
per-window geometry/session state, MIME associations, shortcuts,
notifications, security settings, or terminal configuration. Existing
`topbar`, `kde-appearance`, and `dolphin` ownership is preserved without
overlap.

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

## Managed configuration keys and effect files (24 keys, 8 managed files)

Canonical source root: `configurations/kde-plasma/resources/`.

Canonical manifest: `configurations/kde-plasma/resources/manifest.json`.

| File | Group | Key | Portable value | Rationale |
|---|---|---|---|---|
| `kwinrc` | `Plugins` | `scaleEnabled` | `true` | Restrained 2D window open/close; managed Scale override refines close only |
| `kwinrc` | `Plugins` | `glideEnabled` | `false` | Disable Glide 3D tilt/travel and reversed easing |
| `kwinrc` | `Plugins` | `squashEnabled` | `false` | Disable center-only Squash and its zero-size Blur warnings |
| `kwinrc` | `Plugins` | `magiclampEnabled` | `false` | Disable old-fashioned curved warp minimize/restore |
| `kwinrc` | `Plugins` | `darkforestgeometryEnabled` | `true` | Enable original Dark Forest geometry/minimize scripted effect |
| `kwinrc` | `Plugins` | `maximizeEnabled` | `true` | Keep native maximize/restore geometry animation |
| `kwinrc` | `Plugins` | `fullscreenEnabled` | `true` | Keep native fullscreen geometry animation |
| `kwinrc` | `Plugins` | `slideEnabled` | `true` | Keep native virtual-desktop slide transition |
| `kwinrc` | `Plugins` | `slidingpopupsEnabled` | `true` | Keep native sliding popup/notification transition |
| `kwinrc` | `Plugins` | `fadingpopupsEnabled` | `true` | Keep native popup/menu fade transition |
| `kwinrc` | `Plugins` | `wobblywindowsEnabled` | `false` | Keep move/resize stable without wobble |
| `kwinrc` | `Effect-scale` | `Duration` | `200` | Preserve the existing 200 ms opening animation and fallback close duration |
| `kwinrc` | `Effect-scale` | `CloseDuration` | `180` | Close-only 180 ms refined fade (scaled by global speed) |
| `kwinrc` | `Effect-scale` | `InScale` | `0.94` | Preserve the restrained 94% opening scale |
| `kwinrc` | `Effect-scale` | `OutScale` | `0.975` | Subtle 97.5% closing scale (2.5% shrink) for refined close |
| `kwinrc` | `Effect-darkforestgeometry` | `Duration` | `220` | 220 ms OutCubic geometry and minimize/restore motion |
| `kwinrc` | `Effect-slide` | `HorizontalGap` | `0` | Restore seamless horizontal desktop sliding |
| `kwinrc` | `Effect-slide` | `VerticalGap` | `0` | Restore seamless vertical desktop sliding |
| `kwinrc` | `Effect-slide` | `SlideBackground` | `true` | Slide the desktop background with desktops |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSize` | `Tiny` | Matches accepted 1 px DarkForest window frame |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSizeAuto` | `false` | Keep explicit border sizing |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnLeft` | empty | Keep titlebar left button area empty |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnRight` | `IAX` | Accepted Minimize/Maximize/Close right order |
| `plasmarc` | `Theme` | `name` | `DarkForest` | Select the managed DarkForest Plasma Style whose assets are owned by `kde-appearance` |

Managed effect package files (all mode `0644`):

| Source under `configurations/kde-plasma/resources/` | Target under `<target-root>/` | Origin / license | SHA-256 | Size |
|---|---|---|---|---:|
| `effects/darkforestgeometry/metadata.json` | `kwin/effects/darkforestgeometry/metadata.json` | original / MIT | `f38c3ee62fb2bb9846320ce5e36daaf84c9d4dbf786aacba19729299f6d47166` | 432 |
| `effects/darkforestgeometry/contents/config/main.xml` | `kwin/effects/darkforestgeometry/contents/config/main.xml` | original / MIT | `f5c81e0fe9939b40cf8a6a3dd08f37e2b24814504311a5173f8cca765f4d347a` | 506 |
| `effects/darkforestgeometry/contents/code/main.js` | `kwin/effects/darkforestgeometry/contents/code/main.js` | original / MIT | `ce21ab150ac428a927319840c598e4ca7ac9f1e8fa0cf615882c2a93ef7b1263` | 12554 |
| `effects/scale/metadata.json` | `kwin/effects/scale/metadata.json` | modified upstream KWin 6.8.4 / GPL-2.0-or-later | `c78cae39bf0c6f87f5dee93cf76600d67f1d830bb1aecfd5de834a08e542fca5` | 9357 |
| `effects/scale/contents/config/main.xml` | `kwin/effects/scale/contents/config/main.xml` | modified upstream KWin 6.8.4 / GPL-2.0-or-later | `a0394a697aa6a3b6c14102d4970fde73ed3db2ce17c3922207fad0024bc7db30` | 744 |
| `effects/scale/contents/ui/config.ui` | `kwin/effects/scale/contents/ui/config.ui` | modified upstream KWin 6.8.4 / GPL-2.0-or-later | `851195cdb40c0cb799095344ff938d48b64bd8c941c62a279c3f08971f66153f` | 3389 |
| `effects/scale/contents/code/main.js` | `kwin/effects/scale/contents/code/main.js` | modified upstream KWin 6.8.4 / GPL-2.0-or-later | `29faaee9ce9e16c9b54959904890f04eef0e982f1ccaca11245ad38317d10746` | 5826 |
| `effects/scale/LICENSE` | `kwin/effects/scale/LICENSE` | upstream GPL-2.0-or-later text | `b58671fb4d9e9efeb9a6af1bdba02e61ac69af654855b45a372efe8f52413f83` | 17277 |

The `scale` override is the smallest close-only change: the opening path,
blacklist, forced roles and shared Scale behavior are preserved; only
`CloseDuration` (default 0 → fallback to `Duration`) and `OutQuad` close easing
are added, with `OutScale=0.975` managed. It uses the existing `scale` effect
id (no additional effect). Upstream KWin 6.8.4 copyright/SPDX notices are
preserved and GNU GPL v2 license text is installed alongside the effect.

The `DarkForest` Plasma Style assets referenced by `plasmarc [Theme] name`
are managed separately by `kde-appearance` under
`plasma/desktoptheme/DarkForest`. No full `kwinrc`, `plasmarc`, `kdeglobals`,
`kcminputrc`, or `plasma-localerc` copies are stored in the repository or
domain backups; backups store managed file payload metadata/checksums and key
states, never full live configuration files.

### Compatibility assumptions and dependencies

- Accepted environment uses KDE Plasma 6 / KWin 6.8-series:
  `kwin 6.8.4-3.1`, `plasma-workspace 6.8.4-1.1`,
  `plasma-desktop 6.8.4-1.1`, `libplasma 6.8.4-1.1`.
- KWin built-in effects (maximize, fullscreen, slide, slidingpopups,
  fadingpopups, plus disabled magiclamp/squash/glide/wobblywindows) and
  long-tail Plasma Style fallback metadata/assets are supplied by the installed
  external KDE components; none are bundled or relicensed by this domain. KWin
  is also the external scripted-effect host for the original managed
  `darkforestgeometry` package. The `scale` package is a minimal modified copy
  of the installed KWin 6.8.4 Scale effect (GPL-2.0-or-later; see provenance),
  overriding the same effect id at user scope to separate close timing while
  preserving opening. The selected DarkForest Plasma Style package itself is
  original MIT-licensed artwork managed by `kde-appearance`.
- All three external components are `LGPL-2.0-or-later` and remain external
  prerequisites in the manifest.
- Restarting KWin/Plasma is never automatic. Applying settings may require a
  Plasma logout/login or targeted KDE refresh; visual verification is manual.
  For live activation without restarting the session, the native
  `org.kde.kwin.Effects` D-Bus `loadEffect`/`unloadEffect`/`reconfigureEffect`
  methods and `/KWin reconfigure` were used during validation; see
  [`docs/kwin-motion.md`](kwin-motion.md).

## Provenance and licensing

- Repository-owned original content is the declarative manifest,
  documentation, the original three-file `darkforestgeometry` KWin scripted
  effect source, and the original DarkForest Plasma Style assets (owned by
  `kde-appearance`) under the repository MIT license.
- KWin, plasma-workspace, plasma-desktop, and libplasma are external
  `LGPL-2.0-or-later` components; their binaries, built-in effects, and default
  fallback theme assets are not distributed by DeskSetup.
- The modified-upstream `scale` package is derived from installed KWin 6.8.4
  `/usr/share/kwin/effects/scale` (`SPDX-FileCopyrightText: 2018, 2021 Vlad
  Zahorodnii`; `SPDX-License-Identifier: GPL-2.0-or-later`). Upstream notices
  are retained, modifications are limited to close-only duration/easing and
  config/UI fields, and the complete GPL-2.0-or-later license text is bundled
  and installed as `kwin/effects/scale/LICENSE`. Repository MIT does not
  relicense this modified GPL file.
- The key names/values are portable configuration declarations referencing
  installed KDE behavior. The original `darkforestgeometry` effect is
  DeskSetup-authored JavaScript/XML/JSON metadata invoking only the documented
  KWin scripted effect API.

## Audit classification and exclusions

### Portable defaults selected

The 24 keys and 8 managed effect files above only.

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
- `build` — validates the allowlisted manifest and managed effect sources, then
  writes a deterministic staging manifest (`build/kde-plasma-stage/` by
  default; 8 files + 24 settings in the current state).
- `validate` — validates an existing stage against the canonical manifest.
- `install` — plans/applies exact key and allowlisted file create/replace/remove
  actions; dry-run previews; conflicts on existing unmanaged managed-key values
  unless adopted.
- `update` — requires a managed installation; repairs key/file drift and updates
  with pre-update backup, journal, verification, and rollback; identical
  packages are safe no-ops.
- `backup` — creates integrity-checked snapshots of managed key states, managed
  effect file checksums/sizes/modes/existence, and config-file existence/mode
  metadata; never full live config files.
- `verify` — verifies installed keys/files or a backup.
- `restore` — previews/applies exact key/file-state restoration, preserving
  unrelated settings and removing files newly created by an operation when
  appropriate; supports rollback on failure.
- `recover` — previews/applies recovery from interrupted deployment journals.

State layout:

```text
<state-root>/kde-plasma/
├── installation.json
├── backups/<timestamp>-<label>/
│   └── BACKUP_MANIFEST.json      # key states + file states + config-file modes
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
cover manifest/licensing boundaries, three-file allowlisted staging, missing
config files/groups, paths with spaces and arbitrary `HOME`/`XDG_CONFIG_HOME`,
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

## Restrained geometry motion and custom effect deployment (2026-12-31)

The final 2026-12-31 refinement restored the restrained native baseline and
added the original `darkforestgeometry` scripted effect. It was deployed in
two theme-manager transitions:

- `20261231T012950Z-db06c2b2` (applied `2026-12-31T01:29:50Z`) replaced the
  expressive motion keys, added `darkforestgeometryEnabled=true` and
  `[Effect-darkforestgeometry] Duration=220`, removed
  `[Effect-magiclamp] AnimationDuration`, restored Scale `200/0.94/0.96` and
  Slide gaps `0/0`, and created the three managed effect files. `kde-plasma`
  moved from 22 keys + 0 files to 23 keys + 3 files; post-deploy verification
  passed `3/3` files and `23/23` settings.
- `20261231T013924Z-30484aec` (final, applied `2026-12-31T01:39:25Z`,
  `ok: true`, `status: applied`, transition content digest
  `903f2ad2eb86c8e509a8b8255f496d5252280ba17f1918ec85b12197ed063e43`)
  replaced only `kwin/effects/darkforestgeometry/contents/code/main.js` with
  the finalized interactive move/resize guard: 1 replacement, 25 unchanged,
  0 creates/removes/conflicts. Final verification passed `3/3` files and
  `23/23` settings (`managed-ok`); package digest
  `5c1c48457367269c0b49b5839dcf0cba15ded282b67650ac28e5dfef9f3e08d5`,
  source manifest SHA-256
  `4619c5ea77edff1f0b67edae92b93fac1ac5ddb0311cb58eb15bb72d1ca3a473`.
  Live deployed `kwinrc` SHA-256 is
  `f3c2e6b9a05b375516022c1ac6188c8dd89bba9582585c02e0fd9b6514f354da`.

The final `kde-plasma` pre-change backup
`20261231T013924Z-theme-pre-change-20261231T013924Z-30484aec` contains 26
entries (3 files + 23 settings), content digest
`50453e0822a0d5071d97278f0acd4bbc476e0e5858fdc31640fc71ddbbbe6d56`, and
previous package digest
`f09f3a363fd3ddf890afd2c102c1179909df88c354bf58677d06db643dda74f1`.
Backup verification passed and restore dry-run planned exactly 1 replacement
(`main.js`), 25 unchanged, 0 conflicts and no side effects. Earlier
transition `20261231T012950Z-db06c2b2`'s 27-entry pre-change backup also
verified and restored cleanly. Neighboring final backups verified:
`topbar` 45 entries, `kde-appearance` 186 entries, `dolphin` 28 entries,
`ghostty` 1 entry, and `dock` 2 entries (known non-bit-reproducible generated
plugin rebuild only). Live activation used `/KWin reconfigure` plus
`org.kde.kwin.Effects` `loadEffect`/`reconfigureEffect`; no service restart,
package change, or unrelated desktop edit occurred. Restored restrained
settings, custom effect behavior, actual Meta+Arrow chord measurements, rapid
snap/minimize tests, mixed-window tests, reduced-motion evidence and remaining
limitations are recorded in [`docs/kwin-motion.md`](kwin-motion.md). Manual
visual acceptance remains pending.

## Close-animation refinement deployment (2026-12-31)

The close-only refinement was deployed through the same public theme workflow:

```sh
./desksetup --theme dark-forest --json
```

Result: exit `0`, `ok: true`, `status: applied`, active theme `dark-forest`,
transition `20261231T055852Z-4fcc5f1f` (applied `2026-12-31T05:58:53Z`,
transition content digest
`6dbfbab674e35ac8c059bdcb749b8d6400257cec50d947a23105c2cb6032f5b3`).
`kde-plasma` changed from 23 keys + 3 files to 24 keys + 8 files: 6 creates
(`kwin/effects/scale/LICENSE`, `contents/code/main.js`, `contents/config/main.xml`,
`contents/ui/config.ui`, `metadata.json`, and `kwinrc [Effect-scale]
CloseDuration=180`), 1 replacement (`kwinrc [Effect-scale] OutScale=0.975`),
0 removals and 0 conflicts, 25 unchanged. Post-deploy verification passed
`8/8` files and `24/24` settings (`managed-ok`); package digest
`a1a8faff8afbc5bdccbe5bf7761f2204bec61bad8cb5c66146bde97eccc1cb95`,
source manifest SHA-256
`f65c56fce2532239231188079d8f049c0b67069045101201bfa68f2771d63d0d`.
Live deployed `kwinrc` SHA-256 is
`252fb839ab3841bd20c74e874ef013db0165d57b1f4e7bd38f1d25a178bde845`.

The `kde-plasma` pre-change backup
`20261231T055852Z-theme-pre-change-20261231T055852Z-4fcc5f1f` contains 32
entries (8 files + 24 settings), content digest
`ffec725f9e55495606170b530f20bd1f2b8b43c25fd938bc5310e8ddc392591a`, and
previous package digest
`5c1c48457367269c0b49b5839dcf0cba15ded282b67650ac28e5dfef9f3e08d5`.
Backup verification passed and restore dry-run planned 1 replacement
(`OutScale`), 6 removals (5 Scale files + `CloseDuration`), 25 unchanged, 0
conflicts and no side effects. Neighboring domains verified unchanged except
the known non-bit-reproducible Dock plugin rebuild: `topbar` 45 entries
(backup `310da00b…`), `kde-appearance` 186 entries (`e119a9a2…`), `dolphin`
28 entries (`10f1fb93…`), `ghostty` 1 entry (`ace7248a…`), `dock` 2 entries
(`8a43de65…`). Opening code/config was preserved (`Duration=200`,
`InScale=0.94`), `darkforestgeometry` files are byte-identical, and other
motion systems were untouched. Closing candidate comparison, final measured
timings, app-type captures, geometry/minimize regression evidence, reduced
motion and limitations are recorded in
[`docs/kwin-motion.md`](kwin-motion.md). Manual visual acceptance of the
refined close remains pending.

## Limitations and future extensions

Narrow domain managing only the reviewed 24 keys and 8 managed effect files;
the original `darkforestgeometry` package is MIT and the close-only modified
upstream `scale` package is GPL-2.0-or-later with license text bundled.
KWin effect and Plasma style behavior depends on compatible external KDE
components; no automatic KWin/Plasma restart. The managed Scale override is
pinned to KWin 6.8.4's installed Scale package behavior and preserves its
opening path; the custom geometry effect relies on documented KWin scripted
effect APIs and carries the documented single-output/no-generic-native-geometry
limitations. Manual visual acceptance of the refined close is pending. Broader
KDE/Plasma configuration, fonts/font rendering, wallpaper,
panels/widgets/activities, look-and-feel aggregation, hardware/display
profiles, locale, and other applications remain outside scope. Future
extension should add only individually reviewed keys/files with verified
portability and ownership.
