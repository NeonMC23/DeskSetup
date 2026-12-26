# Dolphin Portable QSS Activation Audit and Design (Milestone 7)

Status: **Deployment audit, portable activation design, implementation,
isolated testing, controlled deployment, and user-confirmed manual visual
acceptance complete (2026-12-26).** The pre-deployment audit was read-only; all
live changes were made only through the DeskSetup global CLI with explicit
adoption and a pre-install backup.

## Phase 1 — Read-only deployment audit

Baseline at `faeec026528eed56ab2395927250b965b8ae1947`:

- Git branch `main`, clean worktree, synchronized with `origin/main`.
- Dolphin domain status: `unmanaged`; no managed installation or Dolphin state
  directory/backup exists.
- Live `forest.qss`, `dolphinrc`, and custom Dolphin icon hashes exactly match
  the Dolphin manifest source assets.
- All 24 selected `dolphinrc` keys already exist with the manifest values.
  Unrelated `dolphinrc` keys (for example menu-bar layout, global view
  properties/version/timestamp, preview plugin list, and file-dialog settings)
  exist only in the live file and are not owned by the domain.
- `dolphin` package: `26.12.0-1.1`; system desktop entry
  `/usr/share/applications/org.kde.dolphin.desktop` uses `Exec=dolphin %u` and
  has no D-Bus activation key.
- The existing user-level override at
  `~/.local/share/applications/org.kde.dolphin.desktop` is the only mechanism
  currently activating QSS. Its `Exec` invokes `/usr/bin/dolphin` with
  `-stylesheet` and a personal absolute home/config path, and its `Icon` points
  to `dark-forest-dolphin`. The audit does not copy that personal path into
  repository files.
- The live custom Dolphin icon is an original Dark Forest project asset with no
  embedded third-party attribution.
- Top Bar (45/45) and KDE Appearance (10/10 files and 5/5 keys) verified
  unchanged; Top Bar backup verified.

Qt 6 Widgets in this environment exposes `-stylesheet` and `-stylesheet=`
options; Dolphin accepts Qt generic options and starts cleanly with
`-stylesheet <path>`. Dolphin itself has no configuration key for a
per-application stylesheet.

## Phase 2 — Portable QSS activation design

### Options evaluated

| Option | Result | Reason |
|---|---|---|
| Personal absolute path in desktop `Exec` (current state) | Rejected | Not portable across usernames/homes and embeds personal paths. |
| Global Qt/KDE stylesheet or environment variable | Rejected | Would affect unrelated KDE/Qt applications; no reliable per-app stylesheet env var exists in this build. |
| Wrapper executable found through `PATH` | Rejected for activation | Depends on user shell PATH ordering and can be shadowed or absent in desktop sessions. |
| Direct Dolphin wrapper plus portable user-level desktop override | **Selected** | No personal paths; uses standard `$HOME`/`XDG_CONFIG_HOME`; explicit managed files; backup/conflict/rollback support. |
| Dolphin config-managed stylesheet option | Not available | No Dolphin `dolphinrc` key controls per-app Qt stylesheets. |
| System package modification | Rejected | Hard boundary and non-portable. |

### Selected portable mechanism

Add two managed files to the Dolphin domain, both under the data root:

1. `desksetup/dolphin/dark-forest-dolphin` (executable wrapper, mode `0755`):
   - Resolves config home as `${XDG_CONFIG_HOME:-${HOME:?HOME is not set}/.config}`.
   - Uses `"$config_home/dolphin/forest.qss"` with proper quoting for paths
     containing spaces or arbitrary usernames.
   - When QSS exists and is readable, executes
     `/usr/bin/dolphin -stylesheet "$qss" "$@"`.
   - When QSS is missing/unreadable, prints a clear warning and falls back to
     `/usr/bin/dolphin "$@"` so Dolphin still launches rather than being broken.
   - Uses only standard POSIX shell and standard `$HOME`/`XDG_CONFIG_HOME`
     variables; no personal absolute paths or undocumented shell environment.
2. `applications/org.kde.dolphin.desktop` (original minimal user-level entry):
   - Shadows only `org.kde.dolphin.desktop` at the user level; the system
     desktop entry and package are never modified.
   - Uses `Exec=/bin/sh -c "exec \"\$HOME/.local/share/desksetup/dolphin/dark-forest-dolphin\" \"\$@\"" sh %U`,
     so desktop entry quoting is handled per FreeDesktop rules and `$HOME` is
     expanded by the spawned `/bin/sh`, not embedded personally.
   - Keeps `Type=Application`, `Icon=dark-forest-dolphin`, `Terminal=false`,
     standard Dolphin categories, `MimeType=inode/directory`, and
     `StartupWMClass=dolphin`.
   - Does not modify other application launchers, MIME associations, or global
     Qt/KDE styling.

The design was verified in an isolated fake HOME containing spaces and an
arbitrary username using `Gio.DesktopAppInfo.launch_uris` and a logger wrapper:
the desktop entry expanded correctly, launched the wrapper at the `$HOME`
location, preserved the URI argument containing a space, and did not require
any personal path in the desktop file. `desktop-file-validate` accepted the
entry.

### Installation, update, backup, and rollback semantics

- Both activation files are explicit manifest entries with checksums, sizes,
  source metadata, and target roots. The wrapper is mode-managed (`0755`).
- Install/update previews show exact create/replace/conflict actions. An
  existing user-level override is a conflict unless explicitly adopted.
- Adoption/pre-operation backups preserve the original override file (including
  the pre-existing personal-path version locally, outside the repository) and
  original file modes; backups contain only the managed activation files and
  explicit key states, never unrelated config.
- Restore returns the original override file exactly on request, with safety
  rollback on failure; interrupted deployments remain recoverable.
- Installing the QSS file alone is not treated as activation. Activation is
  verified by the managed desktop override pointing to the wrapper and the
  wrapper invocation logic, while live visual verification remains manual.
- A Plasma logout/login may be needed on a live session for KDE's launcher
  cache to notice the updated user desktop entry; KDE/Qt applications other
  than Dolphin are unaffected.
- On a fresh machine, the standard target root is `~/.local/share` and config
  root is `~/.config`; `$HOME`/`XDG_CONFIG_HOME` are resolved at launch time.

## Implementation and deployment record (2026-12-26)

The selected mechanism was implemented as four managed files total (QSS, icon,
wrapper mode `0755`, portable user desktop entry mode `0644`) plus the 24
managed `dolphinrc` keys. Explicit file modes are manifest-managed and
backup/restore preserves original adopted modes.

Deployment preview:

- Without adoption: exactly 27 conflicts (QSS, icon, existing user override,
  and 24 existing keys) plus one wrapper creation; no backup, no live writes.
- With `--adopt-existing --dry-run`: exactly 27 replacements + 1 wrapper
  creation, 0 conflicts, 0 removals, 0 unchanged; exact 4-file/24-key scope;
  required pre-install backup planned; no unrelated launcher or config actions;
  zero of 115 audited baseline files changed.

Controlled deployment command:

```sh
./desksetup install --domain dolphin --adopt-existing --use-existing-stage --json
```

Execution evidence:

- Exit `0`; state `managed-ok`; changes: 1 create, 27 replace, 0 remove,
  0 conflict; package digest
  `bd79736000811f3e4e4fb9125766dd9a77d3f5869283891ba358b4e359cd3b46`.
- Pre-install backup: 28 entries (4 files + 24 settings; 27
  `adopted-existing`, 1 absent wrapper), content digest
  `2d5eb5bb41650ac227469081f51884a6e2b34178d5e259662130909a122ac85e`.
  Backup file hashes match the pre-deployment baseline; the original override's
  private content and mode remain local only.
- Post-deploy verification: 4/4 files and 24/24 keys verified; wrapper mode
  `0755`; desktop entry mode `0644`; `desktop-file-validate` passed;
  `sh -n` passed; wrapper `--version` invocation returned Dolphin
  `26.12.0`; deployed desktop entry contains no `/home/` or `/Users/` path;
  system desktop entry/package was not modified.
- Rollback dry-run from pre-install backup: 1 replace (old user override),
  1 remove (wrapper), 26 unchanged, state removal; snapshot before/after
  identical, so the rollback preview had no side effects.
- No pending transactions; `dolphinrc` content remained byte-identical;
  Top Bar (45/45 + backup) and KDE Appearance (10/10 files + 5/5 keys) remained
  intact. Of 115 audited baseline files, only the intended user-level Dolphin
  desktop override content changed.

Manual visual acceptance (user-confirmed, 2026-12-26):

- Dolphin launches normally from the application launcher.
- Forest QSS styling is visibly loaded.
- Existing tabs, Places, Information panel, and navigation remain correct.
- Custom Dolphin icon is correct.
- No other KDE/Qt application inherited Dolphin styling.
- This is **manual acceptance evidence only**, not automated/CI evidence, and
  applies to the current deployed state. If KDE's launcher cache does not
  refresh immediately, a normal Plasma logout/login is the safe fallback.

No remaining activation limitation blocks normal fresh-user use under the
standard `$HOME/.local/share` and `$HOME/.config` layout.
