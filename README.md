# DeskSetup

DeskSetup is a public, CLI-first project for restoring and managing a complete
customized Linux desktop environment, starting with the Dark Forest setup on
CachyOS + KDE Plasma. The long-term goal is to rebuild the environment from a
fresh installation with a small number of commands, without becoming a
general-purpose configuration management framework.

- Repository: <https://github.com/NeonMC23/DeskSetup>
- Clone: `git clone https://github.com/NeonMC23/DeskSetup.git`

The **theme-centric DeskSetup CLI** (`./desksetup`, version
`0.13.0-milestone13`) provides a minimal user workflow:
select a theme and apply it, or restore the previous state, or exit. Themes
compose six integrated management domains: **Top Bar** (`topbar`, Milestone 3),
**KDE Appearance** (`kde-appearance`, Milestone 4), **Dolphin** (`dolphin`,
Milestones 6–7), **KDE / Plasma Settings** (`kde-plasma`, Milestone 8),
**Dock** (`dock`, Milestone 9), and **Ghostty** (`ghostty`, Milestone 10).
The existing advanced domain lifecycle interface is preserved separately as
`./desksetup-maintenance` for OpenCode and maintainers. Other Dark Forest files
remain migration candidates, and the repository never modifies the live desktop
automatically.

## Core concepts

- **Themes** are complete visual identities and their associated component
  configurations. Theme components are designed to consume semantic palette
  tokens rather than hardcoded colors.
- **Palettes** are interchangeable semantic color token sets. They contain no
  application-specific configuration syntax; adapters translate tokens into
  each application's native format.
- **Configurations** are portable application and desktop settings, kept in
  their native formats wherever practical, so they can be backed up, reviewed,
  and restored incrementally.

Themes and palettes are independent. A theme may declare a `defaultPalette`
hint, but it must remain usable with a different palette without rebuilding its
components. Application adapters own the translation from palette tokens to
native syntax.

## Repository layout

```text
DeskSetup/
├── themes/                 # Theme metadata and managed theme resources
│   └── dark-forest/
│       ├── plasma/         # Accepted Top Bar applets and shared styles
│       └── kde-appearance/ # Reviewed Forest/DarkForest KDE appearance subset
├── palettes/               # Semantic token sets, independent of themes
│   └── forest-sage/
├── configurations/         # Portable native application/desktop configurations
│   ├── kde/
│   ├── dolphin/            # Reviewed Dolphin manifest + source assets
│   ├── dock/               # Dock QML + native plugin build sources
│   ├── ghostty/            # Reviewed portable Ghostty terminal config
│   ├── shell/
│   └── hardware/           # Hardware/display/device-specific fragments
├── tools/                  # Theme CLI, maintenance CLI, and domain implementations
│   ├── desksetup/
│   └── topbar/
├── tests/                  # Isolated CLI, KDE appearance, and Top Bar suites
├── docs/                   # CLI, metadata conventions, and migration boundaries
├── desksetup               # Unified global CLI entry point
├── README.md
└── .gitignore
```

Top-level directories:

- `themes/` — one directory per theme identity, starting with `dark-forest/`.
- `palettes/` — one directory per palette, starting with `forest-sage/`.
- `configurations/` — portable application and desktop settings grouped by
  application. Hardware-dependent fragments live separately under
  `configurations/hardware/` and are never applied automatically.
  `configurations/dolphin/resources/` contains the reviewed Dolphin manifest
  and source assets; `configurations/kde-plasma/resources/` contains the
  reviewed KDE/Plasma manifest and managed geometry/Scale effect packages;
  `configurations/dock/resources/`
  contains the accepted dock QML, vendored Plasma Task Manager plugin sources,
  compatibility metadata and explicit deployment manifest.
- `tools/desksetup/` — global CLI parsing, orchestration, state/platform
  helpers, reusable managed-resource lifecycle, and management domain adapters.
- `tools/topbar/` — existing Top Bar build/staging and lifecycle tooling.
- `themes/dark-forest/kde-appearance/` — narrow reviewed KDE appearance
  resources and explicit ownership manifest.
- `tests/` — isolated Top Bar, KDE appearance, Dolphin, dock, Ghostty and
  global CLI test suites.
- `docs/` — CLI, KDE appearance, Dolphin, dock, Ghostty, metadata conventions,
  and migration notes.
- `desksetup` — minimal theme-centric user CLI entry point.
- `desksetup-maintenance` — advanced domain lifecycle CLI for maintainers/OpenCode.
- `docs/cli.md` — CLI architecture, commands, statuses, safety, and examples.
- `docs/kde-appearance.md` — KDE appearance inventory, provenance/licensing,
  lifecycle, and examples.
- `docs/dolphin.md` — Dolphin audit, portable defaults, provenance/licensing,
  exclusions, lifecycle, and examples.
- `docs/dolphin-activation.md` — portable QSS activation audit/design,
  deployment evidence, and manual acceptance record.
- `docs/kde-plasma.md` — KDE/Plasma settings audit, owned keys and effect
  files, exclusions, compatibility, lifecycle, deployment evidence, and
  examples.
- `docs/kwin-motion.md` — restrained native KWin motion plus the original
  `darkforestgeometry` effect, candidate/architecture comparison, operation
  coverage, Squash warning investigation, reduced-motion commands, runtime
  evidence, and limitations.
- `docs/dock.md` — dock provenance/licensing, compatibility, portable plugin
  build, deployment, lifecycle, safety and clean-machine prerequisites.
- `docs/ghostty.md` — Ghostty scope, accepted settings, external dependencies,
  alternate-config conflict protection, lifecycle and acceptance checklist.
- `docs/theme-management.md` — public theme CLI, theme composition model,
  transition/recovery point semantics, one-way restoration, and maintainer
  operations.
- `docs/gtk-appearance-audit.md` — read-only GTK 3/GTK 4 appearance audit,
  KDE GTK sync/precedence analysis, licensing/provenance findings and
  conditional proposed domain design (Milestone 11; no implementation yet).
- `docs/kde-gtk-integration.md` — KDE/GTK appearance ownership matrix,
  `kde-gtk-config` synchronization model, Wayland/X11 runtime evidence, drift
  analysis, exclusions and refinement plan (Milestone 12; no GTK domain).
- `docs/metadata.md` — minimal theme and palette metadata formats.
- `docs/migration.md` — portability/private-data boundaries and migration
  candidates.

## Theme-Centric CLI and Maintenance CLI

Normal user workflow (`./desksetup`):

```sh
./desksetup
# Interactive:
# 1. Select theme
# 2. Restore previous state
# 3. Exit

./desksetup --theme dark-forest
./desksetup --restore
./desksetup --theme dark-forest --json
./desksetup --restore --json
```

Advanced domain lifecycle operations remain available through
`./desksetup-maintenance` for OpenCode and maintainers:

```sh
./desksetup-maintenance --help
./desksetup-maintenance --version
./desksetup-maintenance status
./desksetup-maintenance status --domain topbar --json
./desksetup-maintenance build --domain topbar
./desksetup-maintenance install --domain topbar --dry-run
./desksetup-maintenance verify --domain topbar
./desksetup-maintenance backup --domain topbar --label pre-deploy
./desksetup-maintenance restore --domain topbar --backup <backup-dir> --dry-run

./desksetup-maintenance status --domain kde-appearance
./desksetup-maintenance install --domain kde-appearance --dry-run
./desksetup-maintenance verify --domain kde-appearance

./desksetup-maintenance status --domain dolphin
./desksetup-maintenance install --domain dolphin --dry-run
./desksetup-maintenance verify --domain dolphin

./desksetup-maintenance status --domain kde-plasma
./desksetup-maintenance install --domain kde-plasma --dry-run
./desksetup-maintenance verify --domain kde-plasma

./desksetup-maintenance status --domain dock
./desksetup-maintenance build --domain dock
./desksetup-maintenance install --domain dock --dry-run
./desksetup-maintenance verify --domain dock

./desksetup-maintenance status --domain ghostty
./desksetup-maintenance build --domain ghostty
./desksetup-maintenance install --domain ghostty --dry-run
./desksetup-maintenance verify --domain ghostty
```

Theme composition, transition/recovery semantics, one-way restoration, and the
maintainer guide are documented in
[`docs/theme-management.md`](docs/theme-management.md). The advanced maintenance
interface is documented in [`docs/cli.md`](docs/cli.md).

Six domains are genuinely supported today:

- **Top Bar (`topbar`)** — preserves the existing ownership, checksum, conflict,
  backup, rollback, recovery, and manual-panel-integration safeguards. Shared
  `TopBarStyle`/`TrayStyle` fill tokens were reduced (base module/tray fill 5%,
  hover 14%, pressed 22%) so modules integrate into the translucent DarkForest
  panel without changing geometry, module order, weather states, popup
  lifecycle or applet behavior. The 2026-12-30 indicator SVG fix restored
  progress-bar/slider frames used by OSD gauges and Plasma controls without
  changing those Top Bar files. A later 2026-12-30 refinement tightened the
  weather icon/temperature gap, increased both audio visualizers to 10 bars
  per side from the same 8 DFAudio bands with a slightly taller active
  amplitude (2/19 px while keeping 22 px height), and expanded the Active
  Window Indicator to show full short/medium titles within a 480 px default
  cap
  (deployed through theme transitions ending at
  `20261230T230305Z-d5432524`, with the pre-refinement backup retained). A
  cohesive motion pass now shares timing/easing tokens across the Top Bar,
  respects Qt's reduced-motion preference, suppresses motion for unchanged
  weather/metadata refreshes, and distinguishes media track replacement from
  ordinary metadata updates (transition `20261230T233322Z-13e2709a`).
- **KDE Appearance (`kde-appearance`)** — manages a narrow reviewed subset:
  Forest color scheme, DarkForest Aurorae decoration (refined 12 px corners,
  1 px outline, icon-free hover-only semantic controls, translucent titlebar
  and real KWin blur mask, with squared maximized frames), the bundled
  GPL-3.0-only `DarkForest-Graphite` Xcursor theme adapted from
  `vinceliuice/Graphite-cursors` for Dark Forest surfaces (47 shapes + 71 alias
  symlinks + `index.theme` + upstream GNU GPL v3 `LICENSE` + complete adapted
  SVG/config source and original MIT build helper), the targeted
  `DarkForest-Colloid` application icon overlay (nine GPL-derived SVG overrides
  + five aliases inheriting the unchanged external
  `Colloid-Green-Everforest-Dark` base theme), the original **DarkForest
  Plasma Style** (`plasma/desktoptheme/DarkForest`, 36 palette-aware
  metadata/SVG files with 12 px corners, strong Dark Glass translucency
  — 60% dialogs, 56% panels, 64% tooltips with native KWin blur and no-blur
  fallbacks — seam-free nine-slice geometry with `hint-stretch-borders`,
  native blur masks, plus documented long-tail fallback), and five explicit
  KDE selection keys. The Colloid base icon theme remains a non-bundled
  `GPL-3.0-or-later` prerequisite; no Colloid cursor assets or defaults remain.
- **Dolphin (`dolphin`)** — manages the original Dark Forest Dolphin QSS/icon
  assets, a portable QSS wrapper plus user-level desktop activation, and 24
  explicit `dolphinrc` display/view keys; bookmarks, sessions, per-directory
  metadata, personal-path launcher content, and full live config copies are
  excluded.
- **KDE / Plasma Settings (`kde-plasma`)** — manages 24 reviewed portable
  keys across `kwinrc` and `plasmarc` plus 8 managed effect files: the original
  MIT `darkforestgeometry` package (`220 ms` OutCubic snap/minimize/restore)
  and a minimal close-only override of native KWin Scale (`180 ms` OutQuad,
  `OutScale=0.975`, GPL-2.0-or-later with license text bundled), preserving the
  accepted opening path and decoration border/button layout, plus `DarkForest`
  Plasma Style selection whose assets are owned by `kde-appearance`;
  panels/widgets, hardware/display, wallpaper, fonts, locale, personal state,
  full config copies, and unrelated assets are excluded.
- **Dock (`dock`)** — builds and manages a user-local native Plasma Task
  Manager plugin with the accepted Dark Forest dock QML embedded, plus a scoped
  systemd drop-in for `QT_PLUGIN_PATH`; panel/applet layout, launcher lists,
  system plugin directories and unrelated desktop settings are excluded. The
  domain supports Plasma 6.8.4 + Qt 6.12.x + KF6 6.33.x initially and includes
  compatibility rejection, transactional lifecycle, adoption conflicts,
  rollback and recovery.
- **Ghostty (`ghostty`)** — manages one reviewed portable Ghostty configuration
  file at `ghostty/config` with the accepted inline Forest Retro palette,
  font fallback order/size/style and 124×30 initial-window behavior. It checks
  Ghostty availability/version and validates staged config with Ghostty's own
  commands, and blocks deployment if `ghostty/config.ghostty` contains active
  overriding settings. Fonts, themes, shell configuration and runtime state are
  excluded.

Other desktop components (broader KDE/Plasma configuration outside the reviewed
subsets, other applications, shell, theme/palette adapters, machine profiles)
are future domains rather than placeholder implementations.

Top Bar-specific lifecycle tooling remains under `tools/topbar/` and is
documented in [`docs/topbar-lifecycle.md`](docs/topbar-lifecycle.md). KDE
appearance ownership, licensing boundaries, and lifecycle details are in
[`docs/kde-appearance.md`](docs/kde-appearance.md); Dolphin audit, defaults, and
lifecycle details are in [`docs/dolphin.md`](docs/dolphin.md), with
activation/deployment evidence in [`docs/dolphin-activation.md`](docs/dolphin-activation.md);
portable KDE/Plasma settings are documented in
[`docs/kde-plasma.md`](docs/kde-plasma.md), with the KWin window motion
system in [`docs/kwin-motion.md`](docs/kwin-motion.md); the dock domain, upstream source
provenance, compatibility and deployment architecture are documented in
[`docs/dock.md`](docs/dock.md); the Ghostty domain scope, external
dependencies, conflict protection and validation workflows are documented in
[`docs/ghostty.md`](docs/ghostty.md). See [`docs/cli.md`](docs/cli.md) for
the complete command/option reference, domain registration contract, status
model, JSON output, exit codes, and safety boundaries.

## Boundaries

- Portable settings belong in `configurations/`; hardware-dependent settings
  are isolated in `configurations/hardware/`.
- Never commit passwords, tokens, private keys, personal histories, caches,
  machine-specific identifiers, or other private user data. See
  `docs/migration.md` and `.gitignore`.
- Existing configuration must never be overwritten blindly by a restore or
  update operation.
- Preserve application-native formats and keep application-specific palette
  translation in adapters.

## License

Original DeskSetup project code and the imported original Dark Forest Top Bar,
KDE appearance, and Dolphin sources are licensed under the **MIT License**,
with copyright held by **NeonMC23** (`Copyright (c) 2026 NeonMC23`). See
[`LICENSE`](LICENSE).

Third-party dependencies, installed system assets, and external services are
not bundled and retain their own licenses; DeskSetup's MIT grant does not
relicense them. The vendored dock Task Manager sources retain their upstream
KDE `GPL-2.0-or-later` / `LGPL-2.0-or-later` terms (with bundled license
texts), and vendored extra-cmake-modules build modules retain their BSD/CC0/MIT
terms. The Ghostty configuration is a cleaned DeskSetup asset; its inline
“Everforest x Gruvbox” palette name is retained without invented attribution,
and Ghostty itself, Noto fonts and manually installed Iosevka NF remain
external dependencies with their own (in Iosevka NF's case, unresolved)
provenance/licensing. The excluded launcher SVG is not included and is not
licensed under MIT. The imported `DarkForest-Graphite` cursor resources are
adapted from `vinceliuice/Graphite-cursors` (KDE Store content `1651517`) and
bundled under `GPL-3.0-only`, with the upstream GNU GPL v3 `LICENSE` preserved
in `themes/dark-forest/kde-appearance/cursors/DarkForest-Graphite/LICENSE` and
the complete adapted SVG/config source plus original MIT build helper bundled
alongside. The Colloid Green Everforest Dark base icon theme remains an
external `GPL-3.0-or-later` package; nine derived `DarkForest-Colloid` overlay
SVGs are bundled with explicit GPL-3.0-or-later provenance and documented in
[`docs/kde-appearance.md`](docs/kde-appearance.md), while the installed Colloid
package and its upstream files remain unmodified. Colloid cursor management
has been removed, though Colloid is not yet fully removable until the base icon
theme dependency is handled later. See [`docs/topbar-licensing.md`](docs/topbar-licensing.md),
[`docs/kde-appearance.md`](docs/kde-appearance.md), [`docs/dolphin.md`](docs/dolphin.md),
[`docs/dock.md`](docs/dock.md) and [`docs/ghostty.md`](docs/ghostty.md) for scope,
dependency notes, and remaining caveats.

## Status

- Global CLI architecture and command interface implemented (Milestones 3–10,
  `0.13.0-milestone13`): status, build, validate, install, update, backup,
  verify, restore, and recover with domain-aware selection, dry-run support,
  human/JSON output, and explicit exit codes.
- **Supported domains:** `topbar`, `kde-appearance`, `dolphin`, `kde-plasma`,
  `dock`, and `ghostty`.
  - The Dark Forest Top Bar source (five applets including Active Window
    Indicator, plus shared styles) and its build/staging/lifecycle tooling are
    integrated; see [`docs/topbar.md`](docs/topbar.md) and
    [`docs/topbar-lifecycle.md`](docs/topbar-lifecycle.md).
  - KDE Appearance manages the audited Forest color scheme, DarkForest Aurorae
    decoration, bundled `DarkForest-Graphite` cursor theme, and five explicit
    selection keys; it was deployed through the global CLI on 2026-12-26 and
    visually accepted by the user for that earlier state only (manual
    acceptance evidence). On 2026-12-28 the Dark Forest theme manager deployed
    the GPL-3.0-only `DarkForest-Graphite` cursor theme for Dark Forest
    surfaces (with complete adapted source and upstream GNU GPL v3 `LICENSE`)
    and the targeted `DarkForest-Colloid` application icon overlay (nine
    reviewed overrides inheriting Colloid, with folder and unrelated icons
    unchanged). The DarkForest Aurorae decoration was also refined in place on
    2026-12-28 (12 px corners, icon-free hover-only semantic controls,
    translucent titlebar with real KWin blur mask, squared maximized frames;
    transition `20261228T131552Z-b67cc1a0`). The original DarkForest Plasma
    Style (36 palette-aware files with native blur masks, transition
    `20261228T143201Z-28b1076a`) was then added and selected via `kde-plasma`
    `plasmarc [Theme] name=DarkForest`. On 2026-12-29 the theme manager
    deployed the strong Dark Glass / seam-free Plasma Style update and Top Bar
    module/tray token reduction (transition `20261229T021742Z-4ab7d8d7`);
    the strong Dark Glass transparency was visually approved by the user on
    2026-12-30. On 2026-12-30 transition `20261230T215150Z-c1a6b08e` fixed
    zero-height slice placeholders in `widgets/bar_meter_horizontal.svg` and
    `widgets/slider.svg` that had hidden OSD gauges and Plasma slider/progress
    controls, restoring them without changing the approved opacity tier.
    Manual visual acceptance of the refined window decoration, cursor theme,
    seam fix, Top Bar integration, and the indicator restoration remains
    pending. The old cursor
    selection and managed assets were removed; the earlier visual acceptance
    does not carry forward. See
    [`docs/kde-appearance.md`](docs/kde-appearance.md), the
    [cursor contact sheet](docs/dark-forest-graphite-cursor-contact-sheet.png),
    and the [before/after icon sheet](docs/dark-forest-icon-refinement-contact-sheet.png).
  - Dolphin manages the original Dark Forest QSS/icon assets, portable QSS
    wrapper/user desktop activation, and 24 explicit portable `dolphinrc`
    display/view keys; deployed through the global CLI on 2026-12-26 and
    visually accepted by the user (manual acceptance evidence, current state
    only). See [`docs/dolphin.md`](docs/dolphin.md) and
    [`docs/dolphin-activation.md`](docs/dolphin-activation.md).
  - KDE / Plasma Settings manages 24 reviewed portable `kwinrc`/`plasmarc`
    keys plus 8 managed effect files (original MIT `darkforestgeometry` and a
    minimal GPL-2.0-or-later close-only override of native KWin Scale);
    originally deployed through the global CLI on 2026-12-26 with nine keys and
    manually accepted for the current state only (future changes expected). On
    2026-12-28 it selected the `kde-appearance`-owned DarkForest Plasma Style
    (`plasmarc [Theme] name=DarkForest`) through the theme manager; manual
    visual acceptance of the Plasma Style is pending. The KWin motion system
    was iterated through `20261231T002336Z-d3a09b77` (initial restrained
    baseline), `20261231T010023Z-5c071c54` (rejected expressive Magic Lamp
    direction), `20261231T012950Z-db06c2b2` (restrained baseline plus custom
    geometry effect), `20261231T013924Z-30484aec` (finalized geometry/minimize
    guard), and close-refined in transition `20261231T055852Z-4fcc5f1f`:
    opening preserved at 200 ms 0.94/OutCubic, close refined to 180 ms
    OutQuad with OutScale 0.975 (2.5% shrink), Slide gaps 0/0 with sliding
    background, native Maximize/Fullscreen/Scale/Slide/Sliding Popups/Fading
    Popups enabled, Magic Lamp/Squash/Glide/Wobbly disabled, custom
    `darkforestgeometry` 220 ms OutCubic snap/minimize/restore unchanged, and
    zero framebuffer warnings; see [`docs/kde-plasma.md`](docs/kde-plasma.md)
    and [`docs/kwin-motion.md`](docs/kwin-motion.md). Manual visual acceptance
    of the refined close is pending.
  - Dock builds and manages a user-local native Task Manager plugin with the
    accepted Dark Forest dock QML embedded and a scoped systemd `QT_PLUGIN_PATH`
    drop-in; implementation and tests are complete and isolated, with live
    deployment through the global CLI pending explicit approval. See
    [`docs/dock.md`](docs/dock.md).
  - Ghostty manages one reviewed portable configuration file with the accepted
    inline palette, fallback font order, size/style and 124×30 window target,
    using Ghostty validation and alternate-config conflict protection; live
    deployment through the global CLI is pending explicit approval. See
    [`docs/ghostty.md`](docs/ghostty.md).
- **Future domains:** CachyOS/system profiles, broader KDE Plasma/KWin
  configuration outside the reviewed appearance/settings subsets,
  panels/widgets, other applications beyond the narrow Dolphin subset, shell
  environment, and additional theme/palette/asset adapters are not yet
  implemented.
- Repository original project code is MIT-licensed; third-party material and
  the excluded launcher SVG remain separately governed as documented.
