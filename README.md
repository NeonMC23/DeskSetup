# DeskSetup

DeskSetup is a public, CLI-first project for restoring and managing a complete
customized Linux desktop environment, starting with the Dark Forest setup on
CachyOS + KDE Plasma. The long-term goal is to rebuild the environment from a
fresh installation with a small number of commands, without becoming a
general-purpose configuration management framework.

- Repository: <https://github.com/NeonMC23/DeskSetup>
- Clone: `git clone https://github.com/NeonMC23/DeskSetup.git`

The **global DeskSetup CLI** is implemented at **Milestone 3**
(`./desksetup`, version `0.3.0-milestone3`). It provides a unified,
domain-aware interface with the Dark Forest Top Bar as the first integrated
management domain, reusing the existing Top Bar lifecycle. Other Dark Forest
files remain migration candidates, and the repository never modifies the live
desktop automatically.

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
├── themes/                 # Theme metadata and, later, palette-agnostic components
│   └── dark-forest/
├── palettes/               # Semantic token sets, independent of themes
│   └── forest-sage/
├── configurations/         # Portable native application/desktop configurations
│   ├── kde/
│   ├── dolphin/
│   ├── ghostty/
│   ├── shell/
│   └── hardware/           # Hardware/display/device-specific fragments
├── tools/                  # Global CLI architecture and domain implementations
│   ├── desksetup/
│   └── topbar/
├── tests/                  # Isolated CLI and Top Bar test suites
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
- `tools/desksetup/` — global CLI parsing, orchestration, state/platform
  helpers, and management domain adapters.
- `tools/topbar/` — existing Top Bar build/staging and lifecycle tooling.
- `tests/` — isolated Top Bar and global CLI test suites.
- `docs/` — CLI, metadata conventions, and migration notes.
- `desksetup` — unified global CLI entry point.
- `docs/cli.md` — CLI architecture, commands, statuses, safety, and examples.
- `docs/metadata.md` — minimal theme and palette metadata formats.
- `docs/migration.md` — portability/private-data boundaries and migration
  candidates.

## Global CLI

`desksetup` is the unified command-line entry point for global lifecycle
management and domain-aware operations:

```sh
./desksetup --help
./desksetup --version
./desksetup status
./desksetup status --domain topbar --json
./desksetup build --domain topbar
./desksetup install --domain topbar --dry-run
./desksetup verify --domain topbar
./desksetup backup --domain topbar --label pre-deploy
./desksetup restore --domain topbar --backup <backup-dir> --dry-run
```

The Top Bar is the first genuinely supported management domain. Its adapter
preserves the existing ownership, checksum, conflict, backup, rollback,
recovery, and manual-panel-integration safeguards. Other desktop components
(Plasma/KWin configuration, apps, shell, themes/palettes, machine profiles)
are future domains rather than placeholder implementations.

Top Bar-specific lifecycle tooling remains under `tools/topbar/` and is
documented in [`docs/topbar-lifecycle.md`](docs/topbar-lifecycle.md). See
[`docs/cli.md`](docs/cli.md) for the complete command/option reference, domain
registration contract, status model, JSON output, exit codes, and safety
boundaries.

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

Original DeskSetup project code and the imported original Dark Forest Top Bar
sources are licensed under the **MIT License**, with copyright held by
**NeonMC23** (`Copyright (c) 2026 NeonMC23`). See [`LICENSE`](LICENSE).

Third-party dependencies, installed system assets, and external services are
not bundled and retain their own licenses; DeskSetup's MIT grant does not
relicense them. The excluded launcher SVG is not included and is not licensed
under MIT. See [`docs/topbar-licensing.md`](docs/topbar-licensing.md) for scope,
dependency notes, and remaining caveats.

## Status

- Global CLI architecture and command interface implemented (Milestone 3,
  `0.3.0-milestone3`): status, build, validate, install, update, backup,
  verify, restore, and recover with domain-aware selection, dry-run support,
  human/JSON output, and explicit exit codes.
- **Supported domain:** `topbar` only. The Dark Forest Top Bar source
  (five applets including Active Window Indicator, plus shared styles) and its
  build/staging/lifecycle tooling are integrated; see
  [`docs/topbar.md`](docs/topbar.md) and
  [`docs/topbar-lifecycle.md`](docs/topbar-lifecycle.md).
- **Future domains:** CachyOS/system profiles, KDE Plasma/KWin, panel/desktop
  components, applications, shell environment, and theme/icon/palette adapters
  are not yet implemented.
- Repository original project code is MIT-licensed; third-party material and
  the excluded launcher SVG remain separately governed as documented.
