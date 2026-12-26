# DeskSetup Global CLI (Milestone 3)

Status: **Global CLI architecture implemented with the Dark Forest Top Bar as
the first fully integrated management domain.** Version:
`0.3.0-milestone3` (development milestone; no release artifact is created).

The repository-root `desksetup` executable is the unified entry point. It
reuses the existing Top Bar lifecycle under `tools/topbar/` instead of copying
its build, ownership, backup, restore, or recovery logic.

## Architecture

```text
desksetup                         executable Python entry point
tools/desksetup/
├── cli.py                        parsing, help, output, errors, exit codes
├── core.py                       registry, execution plans, orchestration
├── builtin_domains.py            explicit built-in domain registration
├── platform_profile.py           read-only OS/desktop/session profile
├── state.py                      <state-root>/<domain-id> layout
└── domains/
    ├── base.py                   domain contract, statuses, request/result types
    └── topbar.py                 adapter over tools/topbar/lifecycle.py
tools/topbar/lifecycle.py         existing canonical Top Bar lifecycle
tools/topbar/build_stage.py       existing canonical Top Bar build pipeline
```

Responsibilities stay separated:

- **CLI interface** (`cli.py`): command hierarchy, options, human/JSON output,
  usage validation, error formatting, and exit codes.
- **Core orchestration** (`core.py`): explicit domain registry, capability
  validation for every selected domain before execution, ordered per-domain
  execution plans, and aggregated outcomes.
- **Management domains** (`domains/`): independent components with explicit
  identifiers, supported capabilities, status semantics, and execution
  boundaries.
- **State and backup infrastructure** (`state.py` plus the domain lifecycle):
  per-domain state directories under a shared global root, with the owning
  domain retaining its managed manifests, checksum verification, backups,
  transaction journals, rollback, and recovery.
- **Platform profile** (`platform_profile.py`): read-only detection of OS,
  distribution, desktop, and session type for status and compatibility notes.
  It never reads panel configuration or private user state and never changes
  the environment.

## Commands

Run from the repository root (or invoke the `desksetup` executable directly):

```sh
./desksetup --help
./desksetup --version
./desksetup status
./desksetup build
./desksetup validate
./desksetup install
./desksetup update
./desksetup backup
./desksetup verify
./desksetup restore --backup <backup-dir>
./desksetup recover
```

All commands support:

- `--domain ID` — limit the operation to one domain. `status` shows every
  registered domain when omitted; non-status operations target every registered
  domain when omitted. Today the only registered domain is `topbar`.
- `--json` — emit machine-readable JSON.
- `--target-root PATH` — override the managed target root (default
  `~/.local/share`).
- `--state-root PATH` — override the DeskSetup state root (default
  `~/.local/state/desksetup`). Each domain uses `<state-root>/<domain-id>/`.

Global options may be placed before or after the subcommand.

The following options are domain-neutral command flags:

- `--stage-dir PATH` (`status`, `build`, `validate`, `install`, `update`) —
  override the selected domain's staging directory.
- `--dry-run` (`install`, `update`, `restore`, `recover`) — produce only a
  plan/preview without changing targets, state, or backups.
- `--use-existing-stage` (`install`, `update`) — validate and use an existing
  stage tree instead of rebuilding it.
- `--adopt-existing` (`install`, `update`) — explicitly authorize backing up
  and adopting unmanaged files at managed target paths. Never covers unrelated
  files.
- `--label LABEL` (`backup`) — optional backup label.
- `--backup PATH` (`verify`, required for `restore`) — verify or restore a
  specific backup directory.

The Top Bar domain additionally accepts these canonical staging overrides on
`build`, `validate`, `install`, and `update`:

- `--source-dir PATH` — override the Top Bar canonical source tree (default
  `themes/dark-forest/plasma`).
- `--inventory PATH` — override the Top Bar source inventory JSON (default
  `docs/topbar-source-inventory.json`).

These correspond directly to the existing `tools/topbar/lifecycle.py` options;
the direct lifecycle tool remains available for domain-specific use.

## Domain selection and status

Domain status values are distinct:

| Status | Meaning |
|---|---|
| `supported` | Domain is implemented/available and no managed installation or unmanaged files were detected; it is ready to install. |
| `installed` | A verified DeskSetup-managed installation exists. |
| `unmanaged` | Domain files exist at managed locations without DeskSetup ownership metadata. |
| `incomplete` | Managed state is degraded, metadata is invalid, verification failed, or an interrupted deployment needs recovery. |
| `unavailable` | The domain implementation or a required prerequisite is unavailable. |

Example:

```sh
./desksetup status --domain topbar
./desksetup status --domain topbar --json
```

Human output summarizes platform information and each domain's status,
capabilities, lifecycle state, managed file count, verification result,
unmanaged files, update availability, recovery state, backup count, staging
state, and panel-editing boundary. JSON output includes the same information
under `domains[]`.

Safe, isolated examples:

```sh
./desksetup status --target-root /tmp/target --state-root /tmp/state
./desksetup build --domain topbar --stage-dir /tmp/stage
./desksetup install --domain topbar --dry-run --use-existing-stage \
  --stage-dir /tmp/stage --target-root /tmp/target --state-root /tmp/state
./desksetup install --domain topbar --use-existing-stage \
  --stage-dir /tmp/stage --target-root /tmp/target --state-root /tmp/state
./desksetup verify --domain topbar --target-root /tmp/target --state-root /tmp/state
./desksetup backup --domain topbar --label manual-test \
  --target-root /tmp/target --state-root /tmp/state
./desksetup restore --domain topbar --backup /tmp/state/topbar/backups/<name> \
  --dry-run --target-root /tmp/target --state-root /tmp/state
```

`status` is read-only. It never creates the target root, state root, staging
directory, or backup directory.

## Top Bar integration

The `topbar` domain is a thin adapter in `tools/desksetup/domains/topbar.py`
over the existing functions in `tools/topbar/lifecycle.py`. It:

- maps the global state root to the unchanged Top Bar state directory
  `<state-root>/topbar/` (default `~/.local/state/desksetup/topbar/`);
- delegates `build`, `validate`, `install`, `update`, `backup`, `verify`,
  `restore`, and `recover` to the existing lifecycle command functions;
- preserves manifest ownership checks, unmanaged-file conflict detection,
  explicit adoption, checksum verification, per-file atomic writes,
  transaction journals, automatic rollback, backup integrity checks, restore
  safety snapshots, and interrupted-deployment recovery;
- never rewrites panel configuration and retains manual panel-integration
  instructions in `docs/topbar-lifecycle.md`;
- maps lifecycle states to global statuses: `not-installed` → `supported`,
  `managed-ok` → `installed`, `unmanaged-existing` → `unmanaged`, and
  `managed-degraded`, `invalid-installation-metadata`, or interrupted
  deployments → `incomplete`.

The existing Top Bar installation and state paths are therefore unchanged. No
Top Bar files, panels, applets, visuals, or live state are modified by this CLI
implementation or its tests.

## Dry-run and execution semantics

- `install`, `update`, `restore`, and `recover` require an explicit command
  invocation to change targets or state; they never apply changes implicitly.
- `--dry-run` on those commands returns the domain plan without changing
  targets, state, backups, or transaction journals. Staging builds may still
  write to the selected/build staging directory when a command is configured to
  rebuild staging.
- Domain capability validation and preflight checks run for every selected
  domain before any selected domain executes. Execution stops at the first
  failure; later domains are reported in `unexecutedDomains`.
- There is no cross-domain transaction or automatic global rollback yet. Each
  domain retains its own verified backup/rollback/recovery contract.
- `install`/`update` refuse unmanaged conflicts by default. Only explicit
  `--adopt-existing` authorizes backing up and adopting those exact paths.
- No command recursively deletes target directories or edits panel/runtime
  configuration.

## JSON and exit codes

Success JSON for operations has this shape:

```json
{
  "schemaVersion": 1,
  "command": "verify",
  "version": "0.3.0-milestone3",
  "ok": true,
  "exitCode": 0,
  "dryRun": false,
  "platform": {},
  "domains": [
    {
      "domain": "topbar",
      "ok": true,
      "exitCode": 0,
      "result": {}
    }
  ],
  "unexecutedDomains": []
}
```

`status --json` returns `schemaVersion`, `command`, `version`, `ok`,
`platform`, and `domains[]` status records. Usage/selection errors with
`--json` return an error object on stdout with `ok: false` and `exitCode`.

Exit codes:

- `0` — success.
- `1` — operation, verification, or domain failure.
- `2` — usage, selection, unknown-domain, or unsupported-capability error.
- `130` — interrupted.

## Registering future domains

Future domains register explicitly through `DomainRegistry`; there is no
automatic plugin loading or configuration language in this milestone:

1. Add an adapter under `tools/desksetup/domains/` implementing
   `DomainAdapter`:
   - `descriptor` with a lowercase kebab-case `id`, name, description,
     expected environment, and the exact supported capabilities from
     `build`, `validate`, `install`, `update`, `backup`, `verify`, `restore`,
     `recover`, and `status`;
   - `status(request)` returning a `DomainStatusReport` without changing state;
   - `execute(command, request)` delegating to the domain's own implementation;
   - optional `preflight(request)` and `format_result(command, result)`.
2. Register it in `tools/desksetup/builtin_domains.py` with
   `registry.register(MyDomain())`.
3. Store local state under `request.state_dir_for(domain_id)` so the shared
   state layout remains `<state-root>/<domain-id>/`.
4. Add isolated tests covering status classification, capability checks,
   dry-run behavior, conflict handling, backup/restore/verification, and
   failure paths.
5. Update documentation and state explicitly which operations are genuinely
   implemented; do not register placeholder domains as supported.

## Current coverage and future work

Genuinely supported today:

- **Top Bar (`topbar`)**: build/staging validation, status, install, update,
  backup, verify, restore, and recovery, using the existing audited lifecycle.

Not yet implemented as management domains:

- CachyOS system configuration and machine-specific profiles.
- KDE Plasma and KWin configuration.
- Panels, desktop components, and layout templates (manual only).
- Applications such as Dolphin.
- Shell environment (Bash, ble.sh, Starship, Fastfetch) and user tools.
- Themes, icons, palettes, wallpaper, and visual configuration adapters.
- Additional managed component packages and cross-domain combined backups.

## Tests

```sh
python3 tests/cli/test_desksetup_cli.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

CLI tests use isolated temporary target/state/stage roots and verify command
parsing, orchestration, status classification, Top Bar delegation, dry-run
safety, conflicts/adoption, backup/verify/restore/update/recovery behavior,
platform/state helpers, and license headers. They never touch the live
desktop.
