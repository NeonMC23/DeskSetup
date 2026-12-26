# Dark Forest Top Bar — Lifecycle Integration (Milestone 2.3)

Status: **Top Bar-specific lifecycle implemented, tested in isolation, and
manually accepted after deployment.** The complete five-applet Top Bar can be
built, validated, installed, updated, backed up, verified, restored, and
inspected as one DeskSetup-managed component. Deployment and panel integration
are explicit user-authorized actions; machine-specific installation state,
backups, and panel configuration stay outside the repository.

The global DeskSetup CLI integrates this lifecycle as the `topbar` domain
(`desksetup --domain topbar <command>`); see [`cli.md`](cli.md). The direct
lifecycle tool remains supported and is the domain's implementation.

## Manual visual acceptance (user-confirmed)

Date: 2026-12-26

After lifecycle installation and manual Plasma panel integration, the user
manually validated the deployed Top Bar and confirmed that the layout and
visual appearance are accepted, including:

- Left section order: **Launcher → Workspaces → Active Window Indicator**.
- Center composition preserved: **MONOL → MPRIS → Clock / Date → Weather →
  rightVisualizer**.
- Existing right section and Show Desktop preserved.
- Overall Top Bar appearance and integration of the Active Window Indicator
  manually accepted.

This record is **manual acceptance evidence only**.
It was not produced by an automated test and is not reproducible by CI.
Automated suites verify source, staging, licensing, package, Active Window QML
behavior, and lifecycle integrity, not visual appearance or live panel
arrangement. Machine-specific backup paths, panel IDs, activity IDs, and
runtime state are intentionally not recorded here.

## Architecture

`tools/topbar/lifecycle.py` is the Top Bar lifecycle layer. It imports and
reuses `tools/topbar/build_stage.py` for staging builds and validation; no
build logic is duplicated.

- **Managed target root:** default `~/.local/share` (only manifest-listed
  `plasma/topbar/` and `plasma/plasmoids/org.darkforest.topbar.*` files are
  written).
- **Local lifecycle state:** default `~/.local/state/desksetup/topbar/`.
  - `installation.json` — exact managed file paths, checksums, sizes, package
    digest, source-manifest metadata, and applet list.
  - `backups/<timestamp>-<label>/` — `BACKUP_MANIFEST.json` + `payload/`.
  - `transactions/<id>.json` — short-lived in-progress deployment journals for
    interrupted-deployment recovery.
- **Staging:** default `build/topbar-stage/`, managed by `build_stage.py`.
- **Private state boundary:** lifecycle metadata/backups contain only managed
  Top Bar files and portable manifest metadata. They do not read or write
  panel IDs, activity UUIDs, screen mappings, weather coordinates/location
  labels, personal paths, or user-specific settings.

## Commands

Run from the repository root:

```sh
# Build and validate a staging tree through build_stage.py
python3 tools/topbar/lifecycle.py build
python3 tools/topbar/lifecycle.py validate

# Inspect installation, drift, applets, staging, backups, pending transactions
python3 tools/topbar/lifecycle.py status

# Dry-run planning (no target, backup, or state writes)
python3 tools/topbar/lifecycle.py install --dry-run
python3 tools/topbar/lifecycle.py update --dry-run

# Explicit deployment after reviewing the dry-run report and authorizing it
python3 tools/topbar/lifecycle.py install
python3 tools/topbar/lifecycle.py backup --label pre-deploy
python3 tools/topbar/lifecycle.py verify
python3 tools/topbar/lifecycle.py restore --backup <backup-dir> --dry-run
python3 tools/topbar/lifecycle.py restore --backup <backup-dir>
python3 tools/topbar/lifecycle.py recover --dry-run
python3 tools/topbar/lifecycle.py recover
```

Every command supports `--json` for machine-readable output and
`--target-root`, `--state-dir`, and `--stage-dir` for isolated testing or
explicit local overrides. `install`/`update` accept `--use-existing-stage` to
validate an existing stage tree instead of rebuilding; `install` accepts
`--adopt-existing` only when the user explicitly authorizes backing up and
adopting existing unmanaged Top Bar files. `--adopt-existing` never covers
unrelated Plasma files.

The same operations are available through the global entry point, which
delegates to these lifecycle functions and maps the global state root to the
unchanged `topbar/` state directory:

```sh
./desksetup status --domain topbar
./desksetup build --domain topbar
./desksetup install --domain topbar --dry-run
./desksetup verify --domain topbar
./desksetup restore --domain topbar --backup <backup-dir> --dry-run
```

See [`cli.md`](cli.md) for global options, JSON output, statuses, and exit
codes.

## Ownership, conflicts, and installation/update

### Staged-to-installation consistency

The lifecycle validates the staged manifest before deployment and checks every
staged file path is under Top Bar ownership:

- `plasma/topbar/...` shared resources.
- `plasma/plasmoids/org.darkforest.topbar.{center,tray,workspaces,showdesktop,activewindow}/...`.

The installation records the exact manifest files with SHA-256 and size.
After deployment, all deployed files are verified against the staged manifest;
copy completion alone is not treated as success.

### Existing installations and conflicts

- A DeskSetup-managed installation is detected by a valid
  `installation.json`; its recorded paths are the only paths considered owned.
- Existing regular files at staged paths that are not recorded as managed are
  conflicts. Installation/update refuses by default and reports them.
- `--adopt-existing` backs up those exact files first and then adopts only
  those target paths; other applets/files are preserved.
- Directories/symlinks at file target paths are conflicts and are never
  overwritten or recursively removed.
- Unmanaged files anywhere under the managed roots are preserved and reported
  by status/dry-run; obsolete managed paths are removed only by exact path
  from the previous managed manifest (never broad recursive deletion).

### Safe updates and rollback

- `update` requires an existing managed installation and compares the
  deterministic package digest and staged files; unchanged packages are a
  no-op.
- Before modifying target files, a full pre-deployment backup is created under
  `backups/` (including all previous managed files and absent markers for new
  files so rollback can remove newly created files).
- A transaction journal is written before applying changes. Each target file
  is written to a same-directory temporary file, checksum-verified, and
  atomically moved into place (`os.replace`). Installation metadata is written
  atomically after files and verified.
- If deployment or post-deploy verification fails, lifecycle automatically
  restores the pre-deployment backup and reports the original failure and
  rollback result.
- If deployment is hard-interrupted (process killed), the journal remains and
  `status` reports `interruptedDeployment`. `recover` validates and restores the
  transaction backup, verifies restored files/metadata, and clears the journal.
  `recover --dry-run` previews recovery.

## Backup and restore format

A backup directory contains:

```text
<backup-dir>/
├── BACKUP_MANIFEST.json
└── payload/
    └── plasma/...       # snapshots for entries that existed before backup
```

`BACKUP_MANIFEST.json` contains:

- `schemaVersion` (currently 1), `id` (`dark-forest-topbar-backup`), `format`
  (`desksetup-topbar-backup`), `createdAt`, `label`, and `contentDigest`
  (integrity checksum over the manifest body).
- `packageDigest`, `sourceManifest`, `applets`, and `installationMetadata`
  (version/manifest recovery metadata; `null` if backing up pre-first-install
  state).
- `entries`: exact managed/target paths with `existed`, `origin`
  (`managed`, `adopted-existing`, or `absent`), and payload `sha256`/`size`.
  Absent entries allow rollback of a first install to remove only files that
  were created by that install.
- No panel configuration, runtime IDs, weather location, or private data.

### Backup command

`backup` verifies the current managed installation first, writes a complete
snapshot of managed files/shared resources to a temporary directory, verifies
every payload checksum, and atomically renames it into `backups/`.
`verify --backup <path>` validates format/version, manifest content digest,
payload completeness/checksums, and previous installation metadata coverage.
Incompatible schema/format versions are rejected before any target changes.

### Restore command

`restore --backup <path> [--dry-run]`:

1. Validates backup format/version, manifest integrity, all payload checksums,
   and installation metadata compatibility before touching the target.
2. Builds a preview of exact `create`/`replace`/`remove`/`unchanged` actions,
   state restoration, and preserved unmanaged files.
3. Refuses directory/symlink conflicts; operates only on exact backup entries
   and never broad-deletes.
4. Applies atomically per file, snapshots current touched files for safety,
   restores/removes installation metadata from `installationMetadata`, and
   verifies restored files, checksums, metadata, and absence markers afterward.
5. If restore fails midway, attempts safety rollback; success is only reported
   after post-restore verification passes.

## Panel integration (manual and reversible)

The intended composition is:

- **Left:** Launcher → Workspaces → Active Window Indicator
- **Center:** MONOL → MPRIS → Clock / Date → Weather → rightVisualizer
- **Right:** Existing tray controls, background applications, Show Desktop

Automatic panel editing is intentionally **not** implemented: panel IDs,
activity UUIDs, screen assignments, and nested tray containment state are
machine-specific and cannot be safely rewritten generically. `install`/
`update` never recreate, overwrite, or reconfigure panels. `status`, dry-run,
and lifecycle plan reports include the intended composition and manual
procedure:

1. Complete lifecycle installation first and let Plasma discover the applet.
2. Open Plasma panel Edit Mode; do not edit `appletsrc` while Plasma is
   running.
3. Add the **Top Bar Active Window** applet and place it immediately after the
   existing Workspaces applet.
4. Leave center/right applets and existing panels untouched.
5. Apply and verify `Launcher → Workspaces → Active Window Indicator`.
6. Rollback: remove only the **Top Bar Active Window** applet in Edit Mode.

Explicit user authorization is required before any panel integration step.

## Deployment and panel integration authorization

Implementation and tests use temporary target/state roots only. The repository
never deploys or edits a panel automatically. Before any machine deployment,
update, or panel integration, run a dry-run report and review:

- exact target paths and create/replace/preserve lists;
- backup destination (dry-run does not create it);
- current applet installation state;
- panel integration requirements;
- rollback/recovery procedure.

Execute live deployment or modify panel configuration only after the user
reviews that report and explicitly authorizes it. Deployment evidence,
backups, and runtime panel state remain local and must not be committed.

## Tests

Run the lifecycle suite in isolation (temporary target/state/stage roots; no
live Plasma access):

```sh
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

It covers staging-to-installation consistency, manifest integrity, existing
installations, ownership/conflicts/adoption, safe updates/package versions,
backup integrity and incompatible backup rejection, restore preview/apply,
automatic rollback and interrupted deployment recovery, unmanaged Plasma file
preservation, private-state exclusion, and panel integration planning.
