# Ghostty Configuration Domain (Milestone 10)

Status: **Implemented as the sixth DeskSetup management domain in Milestone 10;
isolated build/validation and lifecycle tests pass. Live deployment through
DeskSetup is pending explicit user approval.**

## Purpose and ownership

The Ghostty domain manages one reviewed, portable Ghostty configuration file:

- target root: config root (`~/.config`, or absolute `XDG_CONFIG_HOME`)
- target path: `ghostty/config`
- mode: `0644`
- canonical source: `configurations/ghostty/resources/config`
- ownership manifest: `configurations/ghostty/resources/manifest.json`

The domain owns the full managed file content. It does not own or modify:

- `ghostty/config.ghostty` or `ghostty/config.backup`;
- Ghostty themes, fonts, fontconfig files or shell integration;
- Bash, ble.sh, Starship or Fastfetch configuration;
- Ghostty desktop entries, autostart entries, running processes or window
  state;
- KWin/Plasma settings, Top Bar, KDE Appearance, Dolphin, KDE/Plasma settings
  or the Dock domain.

## Accepted managed settings

The cleaned configuration preserves the currently accepted appearance and
behavior, removing only duplicate `font-size` and Linux-ineffective macOS-only
`font-thicken` entries.

### Typography

| Setting | Value |
|---|---|
| `font-family` (fallback order) | `JetBrains Mono`, then `Iosevka NF` |
| `font-style` | `Medium` |
| `font-size` | `10` |

`JetBrains Mono` is not a mandatory prerequisite. Fontconfig may substitute an
available monospace font when it is absent. `Iosevka NF` is an external,
optional font prerequisite providing Nerd Font glyph coverage when installed.

### Window and startup

| Setting | Value |
|---|---|
| `window-theme` | `ghostty` |
| `window-decoration` | `auto` |
| `window-width` | `124` |
| `window-height` | `30` |
| `background-opacity` | `0.64` |
| `background-blur` | `true` |
| `window-padding-x` | `0` |
| `window-padding-y` | `0` |
| `window-padding-balance` | `true` |
| `gtk-wide-tabs` | `false` |
| `gtk-toolbar-style` | `flat` |

`window-save-state` is deliberately not set; existing geometry-restoration
behavior is preserved.

### Cursor, selection and colors

The exact inline “Forest Retro — Everforest x Gruvbox” palette is preserved
without extraction to a named theme or conversion to the KDE Forest scheme:

| Setting | Value |
|---|---|
| `background` | `#282828` |
| `foreground` | `#D3C6AA` |
| `cursor-style` | `block` |
| `cursor-color` | `#A7C080` |
| `cursor-text` | `#282828` |
| `selection-background` | `#4B565C` |
| `selection-foreground` | `#D3C6AA` |
| `palette 0`–`7` | `#282828`, `#E67E80`, `#A7C080`, `#DBBC7F`, `#7FBBB3`, `#D699B6`, `#83C092`, `#D3C6AA` |
| `palette 8`–`15` | `#4B565C`, `#F08383`, `#B7D18A`, `#E7C987`, `#8FC7BE`, `#DFABC5`, `#91CFA0`, `#F2EFDF` |

## Ghostty config load order and conflict protection

Ghostty `1.4.0` on Linux loads both `$XDG_CONFIG_HOME/ghostty/config` and
`$XDG_CONFIG_HOME/ghostty/config.ghostty` when both exist. The
`config.ghostty` file is loaded later and can override duplicate settings in
the managed `config` file; the installed manual also names `config.ghostty` as
the default configuration path.

Before deployment, the domain inspects the alternate file
`<config-root>/ghostty/config.ghostty`:

- absent, comments-only or blank-line-only files do **not** conflict;
- any active non-comment setting is a hard conflict with a clear explanation
  that it could override the managed `config`;
- symlinks, directories or unreadable/non-UTF-8 alternate paths are treated as
  conflicts because they cannot be verified safely;
- the alternate file is never modified, deleted, adopted or migrated
  automatically.

Comment detection treats blank lines and lines whose first non-whitespace
character is `#` as comments. Inline `#` characters in values (for example
`background = #282828`) and quoted/escaped values remain active settings.

## Validation and external dependencies

Ghostty is an external runtime and validation prerequisite. The domain checks
its availability and version without installing it. Where Ghostty is available,
staging and validation use Ghostty's own commands in isolated temporary
`HOME`/`XDG_CONFIG_HOME` directories:

- `ghostty +validate-config` validates the staged configuration;
- `ghostty +show-config` inspects the effective configuration and checks that
  the accepted settings remain in effect.

Compatibility evidence:

- Tested with Ghostty `1.4.0-2.1` (GTK runtime, `fontconfig_freetype`).
- No overconstrained version range is asserted; the installed Ghostty binary
  validates the managed configuration, and metadata/status report its observed
  version.

External prerequisites and fallback behavior:

| Dependency | Role | Bundled / managed |
|---|---|---|
| `ghostty` | Runtime and configuration validation | No; external package |
| `noto-fonts` | Fontconfig fallback (observed Latin rendering with Noto Sans Mono when JetBrains Mono is absent) | No; external package (`OFL-1.1-no-RFN`) |
| `noto-fonts-emoji` | Emoji fallback (observed Noto Color Emoji) | No; external package (`OFL-1.1-no-RFN`) |
| `Iosevka NF` | Optional Nerd Font glyph coverage fallback | No; manually installed on the accepted workstation; package ownership and licensing are unresolved and must not be claimed as verified |
| KWin/Wayland compositor with `ext-background-effect-v1` | Required for `background-blur` visual behavior on Wayland | No; runtime environment |

No fonts, packages or third-party themes are bundled or installed automatically.

## Explicit exclusions

- `~/.config/ghostty/config.ghostty` (alternate/override file; never modified).
- `~/.config/ghostty/config.backup` (historical backup; not loaded).
- Runtime/platform defaults not present in the managed file, including
  `command`, `working-directory`, `click-repeat-interval`,
  `gtk-single-instance`, `auto-update-channel` and running-process launch flags.
- Custom keybindings (none are configured; Ghostty package defaults apply).
- Shell integration, Bash, ble.sh, Starship and Fastfetch configuration.
- Fonts, fontconfig files, Ghostty themes directory, desktop entries,
  autostart files, window state, cache and local state.
- Personal paths, private comments, local absolute paths, machine-specific
  runtime state and secrets.

## Licensing and provenance caveats

- The cleaned managed config is original DeskSetup project content distributed
  under the repository MIT license.
- The descriptive inline palette name “Everforest x Gruvbox” is retained as
  observed; no named theme is extracted, no upstream theme assets are bundled
  and no third-party attribution is invented. Palette provenance/licensing
  caveats remain documented rather than asserted.
- Ghostty is an external MIT-licensed application and is not bundled.
- Noto fonts are external `OFL-1.1-no-RFN` packages and are not bundled.
- Iosevka NF provenance and licensing were not verified from local installed
  files; they remain explicitly unresolved and no font files are bundled.

## Workflows

```sh
./desksetup status --domain ghostty --json
./desksetup build --domain ghostty
./desksetup validate --domain ghostty

./desksetup install --domain ghostty --dry-run
./desksetup install --domain ghostty --dry-run --adopt-existing
./desksetup install --domain ghostty

./desksetup update --domain ghostty --dry-run
./desksetup update --domain ghostty

./desksetup backup --domain ghostty --label pre-change
./desksetup verify --domain ghostty
./desksetup verify --domain ghostty --backup <backup-dir>
./desksetup restore --domain ghostty --backup <backup-dir> --dry-run
./desksetup restore --domain ghostty --backup <backup-dir>
./desksetup recover --domain ghostty --dry-run
./desksetup recover --domain ghostty
```

Staging is isolated under `build/ghostty-stage/` by default. Install/update use
the shared transactional lifecycle engine with pre-install backups, conflict
detection, journaling, automatic rollback and interrupted-operation recovery.
The domain does not restart Ghostty; new windows or Ghostty's reload action
pick up configuration changes.

## Isolated staging and deployment-readiness evidence (pending approval)

No live Ghostty configuration, alternate template, backup file, Ghostty
process, package or font was modified during implementation, testing or
staging.

### Isolated build and Ghostty validation

`./desksetup build --domain ghostty` was run with an isolated staging
directory. The stage validated successfully with 1 managed file, 0 generated
files and package digest
`282ad29e6abb287a0861db0d1c7828a63c1c191ffe6c34fa1a78c52927998841`.

- Observed Ghostty binary version: `1.4.0-arch2.1`
- Tested package version recorded in metadata: `1.4.0-2.1`
- `ghostty +validate-config`: passed in an isolated temporary
  `HOME`/`XDG_CONFIG_HOME` tree.
- `ghostty +show-config`: 20 accepted effective keys matched the reviewed
  inline palette, font fallback list, cursor/selection, window dimensions,
  opacity/blur, padding and GTK tab/toolbar values.

### Live read-only dry-run previews

Read-only status against the accepted live environment reported `unmanaged`:

- managed target detected as an existing unmanaged file: `ghostty/config`;
- Ghostty prerequisite available: `1.4.0-arch2.1`;
- alternate `ghostty/config.ghostty`: `comments-only`, no conflict;
- adjacent `ghostty/config.backup`: preserved.

Without adoption (`install --domain ghostty --dry-run --use-existing-stage`):

- 1 conflict: existing unmanaged `ghostty/config` requires explicit
  `--adopt-existing` authorization;
- 0 creates, 0 replaces, 0 removes;
- no backup required or created;
- preserved files listed: `ghostty/config.backup`, `ghostty/config.ghostty`;
- no live target/state/backup changes.

With adoption (`install --domain ghostty --dry-run --use-existing-stage
--adopt-existing`):

- 0 conflicts;
- 1 replace for `ghostty/config` (mode `0644`, owner `adopted-existing`);
- required pre-install backup destination under
  `<state-root>/ghostty/backups/<timestamp>-pre-install` (not created by
  dry-run);
- unrelated adjacent `ghostty/config.ghostty` and `ghostty/config.backup`
  preserved.

Exact resource an approved deployment would replace:

1. `<config-root>/ghostty/config` — replace the existing unmanaged file with
   the reviewed portable configuration (mode `0644`), backing up original
   bytes/modes first.
2. Preserve `<config-root>/ghostty/config.ghostty`,
   `<config-root>/ghostty/config.backup`, all other Ghostty files, the Ghostty
   process, fonts/packages, shell configuration and every other DeskSetup
   domain.

The live Ghostty config/template/backup hashes and running process were
unchanged after dry-run, and no live `desksetup/ghostty` state directory was
created.

### Lifecycle, rollback and isolation evidence

The complete automated suite passed: **111 tests, 0 failures**, including
10 Ghostty tests. The Ghostty suite covers manifest/config integrity, Ghostty
`+validate-config`/`+show-config` validation including invalid-config
rejection, missing Ghostty prerequisite, active alternate-config conflicts,
comments-only templates, inline `#`/quoted/escaped value parsing, paths with
spaces, clean install/idempotence, explicit adoption with original bytes/mode
backup, dry-run read-only behavior, backup/restore including original absence,
injected-failure rollback, interrupted transaction detection/recovery,
ownership-bounded removal with adjacent-file preservation, six-domain
coexistence and documentation invariants. All tests use isolated temporary
HOME/XDG/target/state/stage roots and never target the live Ghostty config.

### Approval gate

Deployment through DeskSetup is **not** performed in this milestone. After
explicit approval, the controlled command is:

```sh
./desksetup install --domain ghostty --stage-dir <approved-stage-dir> \
  --use-existing-stage --adopt-existing
```

Then open a new Ghostty window or use Ghostty's reload action (`Ctrl+Shift+,`)
to apply the managed configuration; no Ghostty process restart is performed
automatically.

## Manual post-deployment acceptance checklist

After an explicitly approved deployment through DeskSetup:

1. Confirm `./desksetup verify --domain ghostty` reports 1/1 file verified and
   no missing/modified resources.
2. Open a new Ghostty window (or reload configuration) and confirm the accepted
   dark background, foreground, cursor, selection and 16-color palette.
3. Confirm font fallback order/Monospace rendering and Nerd Font glyph coverage
   when Iosevka NF is installed; note that fontconfig substitution may produce
   platform-dependent fallback.
4. Confirm block cursor, selection colors and cursor/selection appearance.
5. Confirm initial window target `124×30` when the window manager allows it,
   plus opacity, blur, padding/balance and GTK tab/toolbar behavior.
6. Confirm no active `config.ghostty` settings are overriding the managed file
   and that `config.backup` remains untouched.
7. Confirm Top Bar, KDE Appearance, Dolphin, KDE/Plasma, Dock and shell
   environments are unaffected.
8. Confirm behavior after a normal logout/login or new Ghostty process.

Automated tests and dry-run output are not a substitute for this manual
confirmation.
