# DeskSetup

DeskSetup is a public, CLI-first project for restoring and managing a complete
customized Linux desktop environment, starting with the Dark Forest setup on
CachyOS + KDE Plasma. The long-term goal is to rebuild the environment from a
fresh installation with a small number of commands, without becoming a
general-purpose configuration management framework.

- Repository: <https://github.com/NeonMC23/DeskSetup>
- Clone: `git clone https://github.com/NeonMC23/DeskSetup.git`

The global DeskSetup CLI is currently at the **DF-01 foundation** stage:
repository layout, metadata conventions, migration boundaries, and a
placeholder CLI entry point. The Dark Forest Top Bar source tree and its
dedicated lifecycle tooling are integrated alongside that foundation; other
Dark Forest files remain migration candidates and existing backups are not
modified automatically.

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
├── docs/                   # Metadata conventions and migration boundaries
├── desksetup               # Future CLI entry point (foundation stub only)
├── README.md
└── .gitignore
```

Top-level directories:

- `themes/` — one directory per theme identity, starting with `dark-forest/`.
- `palettes/` — one directory per palette, starting with `forest-sage/`.
- `configurations/` — portable application and desktop settings grouped by
  application. Hardware-dependent fragments live separately under
  `configurations/hardware/` and are never applied automatically.
- `docs/` — lightweight conventions and migration notes.
- `desksetup` — reserved CLI entry point; currently only reports foundation status.
- `docs/metadata.md` — minimal theme and palette metadata formats.
- `docs/migration.md` — portability/private-data boundaries and Dark Forest
  migration candidates.

## Intended workflow

The future workflow will be incremental and non-destructive:

1. Choose a theme and a palette independently.
2. Select the portable configurations to apply; review hardware-specific
   fragments separately.
3. Validate metadata and adapter output (including dry-run diffs).
4. Back up existing files before applying changes, preserving timestamps or
   manifests for rollback.
5. Apply only on explicit confirmation and leave private user data untouched.

None of the global backup, restore, validation, or adapter engine is
implemented in the DF-01 stub; `./desksetup` remains a placeholder for the
future global interface. Top Bar-specific lifecycle tooling is implemented
separately under `tools/topbar/` and documented in
[`docs/topbar-lifecycle.md`](docs/topbar-lifecycle.md).

## Boundaries

- Portable settings belong in `configurations/`; hardware-dependent settings
  are isolated in `configurations/hardware/`.
- Never commit passwords, tokens, private keys, personal histories, caches,
  machine-specific identifiers, or other private user data. See
  `docs/migration.md` and `.gitignore`.
- Existing configuration must never be overwritten blindly by a future restore
  operation.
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

- DF-01 foundation is established; the global DeskSetup CLI remains a
  placeholder.
- The Dark Forest Top Bar source (five applets including Active Window
  Indicator, plus shared styles) and its build/staging/lifecycle tooling are
  integrated; see [`docs/topbar.md`](docs/topbar.md) and
  [`docs/topbar-lifecycle.md`](docs/topbar-lifecycle.md).
- Other Dark Forest components remain migration candidates.
- Repository original project code is MIT-licensed; third-party material and
  the excluded launcher SVG remain separately governed as documented.
