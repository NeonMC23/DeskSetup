# Theme Management CLI and Operational Guide (Milestone 13)

Status: **Implemented.** The public `desksetup` interface is a minimal
theme manager; advanced domain lifecycle commands remain available through
`desksetup-maintenance` and internal Python APIs. Version:
`0.13.0-milestone13`.

## Public user experience

Run `desksetup` from the repository with no arguments:

```text
DeskSetup 0.13.0-milestone13 — Theme Manager
Active theme: none
1. Select theme
2. Restore previous state
3. Exit
Choose an option [1-3]:
```

The public CLI intentionally has only two meaningful actions plus exit:

1. **Select theme** — lists available themes and marks the active theme
   (`[active]`), then previews the declared domain composition, changes,
   conflicts, and unmanaged resources before asking for confirmation. The
   confirmation prompt is printed on its own line after a blank separator and
   flushed before input is read, so it always appears after the complete
   preflight summary and before the answer:

   ```text
   Apply theme "Dark Forest"? [y/N]:
   ```

   Enter, `n`, `no`, or EOF cancels without modifying the system. `y` or `yes`
   applies the theme and then prints the result and the menu again. Existing
   unmanaged resources require explicit adoption confirmation in the prompt (or
   `--adopt-existing` non-interactively).
2. **Restore previous state** — performs the one-way restoration described
   below. It reports success only after every participating domain is restored
   and verified; otherwise it clearly reports incomplete restoration and
   preserves the recovery point.
3. **Exit** — leaves without changes.

Non-interactive automation and tests use a deliberately small surface:

```sh
./desksetup --theme dark-forest
./desksetup --theme dark-forest --adopt-existing
./desksetup --theme dark-forest --json
./desksetup --restore
./desksetup --restore --json
./desksetup --version
./desksetup --help
```

Public CLI exit codes: `0` success, `1` operation/verification failure
(including conflicts or incomplete restoration), `2` usage error, `130`
interrupted.

### Active theme versus managed state

The active theme is explicit state in
`<state-root>/theme-manager/state.json`. It is **not** inferred from the
presence or verification status of domain installations. Running the theme
manager for the first time on a machine with existing managed domains reports
`Active theme: none` until a theme is selected. A drift or failed domain
verification does not change the recorded active theme; the menu marks the
recorded active theme and reports pending restoration separately when a
transition is incomplete. Selecting the active theme again still shows the full
preflight summary and confirmation prompt. If every managed resource already
matches, confirming reports the verified active state without replacing
resources or creating a new recovery point; cancelling leaves state and
resources untouched. If any managed resource has drifted, the preflight is
`ready` and applying repairs the drift with a new coherent recovery point while
preserving the same active theme identity.

## Theme definition and composition model

Themes remain small portable JSON definitions at `themes/<id>/theme.json`.
Theme-specific resources and values belong to the theme; generic domain
lifecycle implementations remain reusable and theme-independent.

Required theme metadata:

- `id` — lowercase kebab-case identifier matching the directory name.
- `name` — human-readable display name.
- `domains` — non-empty ordered list of domain composition entries.

Optional metadata: `description`, `defaultPalette` (a hint only).

Each domain entry is an object with:

- `id` — registered domain id (must be a known built-in domain).
- Optional `sourceDir` — repository-relative root for a domain that consumes
  theme-owned source assets (currently Top Bar).
- Optional `inventory` — repository-relative inventory JSON for that domain
  (currently Top Bar; requires `sourceDir`).
- Optional `resourceDir` — repository-relative canonical resource root for a
  shared manifest-driven domain. A theme cannot declare both `sourceDir` and
  `resourceDir`.

All path fields are validated as safe repository-relative paths inside the
repository root; unsafe paths, duplicates, unknown options, missing paths, or
unknown domains are rejected before any target change.

Dark Forest composition (`themes/dark-forest/theme.json`) is explicit and
deterministic:

| Order | Domain | Resource declaration |
|---:|---|---|
| 1 | `kde-appearance` | `resourceDir: themes/dark-forest/kde-appearance` |
| 2 | `kde-plasma` | `resourceDir: configurations/kde-plasma/resources` |
| 3 | `topbar` | `sourceDir: themes/dark-forest/plasma`, `inventory: docs/topbar-source-inventory.json` |
| 4 | `dock` | `resourceDir: configurations/dock/resources` |
| 5 | `dolphin` | `resourceDir: configurations/dolphin/resources` |
| 6 | `ghostty` | `resourceDir: configurations/ghostty/resources` |

KDE-derived GTK appearance remains under the existing KDE ownership model
(`docs/kde-gtk-integration.md`); there is no independent GTK domain and no GTK
configuration is declared as a theme-managed resource. Themes are not required
to include every domain. Generic orchestration contains no Dark Forest-specific
values or resource paths; all values come from the theme definition and the
selected domain adapters.

Adding a theme requires a new directory with a valid `theme.json` and explicit
domain entries pointing at its portable resources. Do not add private paths,
weather coordinates, activity UUIDs, bookmarks, runtime state, machine-specific
values, external packages, or generated CSS/assets to theme definitions.

## Theme application transaction

`ThemeManager` (`tools/desksetup/theme_manager.py`) orchestrates existing domain
adapters without changing their ownership or safety guarantees.

1. **Resolve and validate** the theme definition, declared domain composition,
   unique order, registered adapters, and required capabilities. If another
   theme transition/restoration is incomplete, a new theme application is
   blocked until previous state is restored/recovered.
2. **Preflight and stage everything before changing targets.** For each domain
   in declared order, the manager checks status/prerequisites, builds/validates
   its stage under `<state-root>/theme-manager/staging/<theme>/<domain>/`
   (no repository `build/` writes), and obtains a dry-run install/update plan.
   Missing prerequisites, compatibility failures, interrupted domain
   transactions, invalid metadata, unknown domains, and unavailable toolchains
   abort before any target/config change. Conflicts/unmanaged resources are
   listed; they block unless explicitly adopted.
3. **Create one coherent pre-change recovery point before any domain changes.**
   Each participating domain adapter creates and verifies a pre-change backup
   of its own resources through its existing format/ownership:
   - shared-resource domains snapshot the union of current managed resources
     and staged resources, including original file bytes, modes, config-key
     values/absence, owned-directory metadata, and prior installation metadata;
   - Top Bar snapshots its own file set and prior installation metadata with
     its existing backup format;
   - no full private config files, dconf databases, bookmarks, or unrelated
     files are copied.

   The theme transition record is written atomically at
   `<state-root>/theme-manager/transitions/<transition-id>/TRANSITION.json`
   with an integrity digest, the theme/previous active theme, ordered domain
   records, verified backup directories/content digests, pre-change domain
   statuses, and recovery-point path. This record is the single coherent
   recovery point for the transition; domain backups remain under each
   domain's normal `backups/` directory and are verified by digest.
4. **Apply domains in declared order.** Each domain uses its normal
   install/update implementation (including its own pre-change backup,
   transaction journal, atomic writes, verification, and internal rollback).
   The manager verifies each resulting installation and records progress in
   the transition record after each domain.
5. **Commit active theme state only after every domain succeeds.** Older
   applied transitions are marked `superseded` (evidence/backups retained), so
   only the latest successful theme change is restorable in the one-way model.
6. **Failure handling.** Any domain failure or interruption triggers theme-level
   rollback of all participating domains in reverse order using the coherent
   pre-change recovery point. If rollback succeeds, the transition becomes
   `rolled-back`, active theme remains the previous value, pending state is
   cleared, and the command exits nonzero with the domain failure and rollback
   result. If automatic rollback is incomplete, the transition becomes
   `recovery-required`, pending recovery state is preserved, the recovery point
   is retained, and the output explicitly reports incomplete rollback; the
   restore action can retry recovery. Partial failures are never reported as
   success.

### Recovery point and state layout

```text
<state-root>/theme-manager/
├── state.json
├── staging/<theme-id>/<domain-id>/       # per-domain staged payloads
└── transitions/<transition-id>/
    └── TRANSITION.json                   # recovery point + status + digest
<state-root>/<domain-id>/backups/...       # per-domain verified pre-change backups
<state-root>/<domain-id>/installation.json # per-domain managed state
```

`state.json` records the explicit `activeTheme`, `activeSince`,
`pendingTransitionId`, `restorableTransitionId`, last transition/restore info.
Transition statuses: `applying`, `applied`, `rolling-back`, `rolled-back`,
`recovery-required`, `restoring`, `restore-failed`, `restored`, `reverted`, and
`superseded`. Transition files are integrity-checked on read; corrupted or
tampered records/backups cause restoration to refuse before touching targets.

## Previous-state restoration semantics

Restoration is **one-way**, not a two-state toggle:

- After the latest successful theme change, **Restore previous state** returns
  all domains participating in that transition to the exact state captured
  before the change, and sets the active theme back to the previously active
  theme (or `none`). The successful theme is marked `restored`.
- A second restore immediately afterward reports `nothing-to-restore`; it does
  not reapply the theme or recursively restore older transitions. Older
  transitions are marked `superseded` when a newer successful theme change is
  committed.
- If an apply/restore was interrupted or left incomplete, restore targets that
  pending transition first to recover the complete pre-change state, then marks
  it `reverted` (for interrupted apply recovery) or resumes/retries restoration
  for an applied transition.

Restoration procedure:

1. Select pending unfinished transition first, otherwise the latest applied
   restorable transition recorded in state. If none exists, report
   `nothing-to-restore` with exit `0`.
2. Verify roots match the recorded target/config/lib roots and verify every
   domain backup manifest/payload digest before touching targets. Missing,
   tampered, or mismatched backups produce `restore-unavailable` with nonzero
   exit and no target changes; the recovery point remains preserved.
3. Write `restoring`/pending state, then restore domains in reverse composition
   order. A domain with a pending interrupted transaction is recovered first;
   its normal `restore` implementation then restores only recorded owned
   files/settings/modes/original absence and reports preserved unmanaged files.
   Unrelated files/keys outside recorded ownership/snapshot are never deleted
   or overwritten. A target conflict (for example a path changed to a
   directory) causes that domain restore to fail safely with its evidence
   preserved.
4. Verify each restored domain's post-restore status/lifecycle matches the
   recorded pre-change status and that restoration self-checks pass. If every
   domain succeeds, write `restored` (or `reverted`) with verification results,
   set active theme to the previous value, clear pending/restorable state, and
   keep the recovery point/backups/record as evidence. If any domain fails,
   write `restore-failed`, keep pending state and the recovery point, and report
   the exact subset restored and the failed domains with exit `1`/`130`; never
   report success for a partial restoration. Retrying restoration re-verifies
   the preserved recovery point and is idempotent for already-restored domains.

## Operational guide for OpenCode and maintainers

The public CLI is intentionally thin. All existing advanced lifecycle
functionality remains available via the separate maintenance interface:

```sh
./desksetup-maintenance --help
./desksetup-maintenance --version
./desksetup-maintenance status --json
./desksetup-maintenance build --domain topbar
./desksetup-maintenance install --domain kde-appearance --dry-run
./desksetup-maintenance verify --domain ghostty
./desksetup-maintenance restore --domain dock --backup <backup-dir> --dry-run
./desksetup-maintenance backup --domain dolphin --label manual
./desksetup-maintenance recover --domain topbar --dry-run
```

The maintenance CLI keeps the full existing domain command surface, JSON
output, isolated-root options, dry-run/adoption/backup/restore/recover flags,
and per-domain lifecycle guarantees documented in [`docs/cli.md`](cli.md). It
is not part of the normal two-action user flow.

Internal Python entry points:

- `tools.desksetup.themes` — theme definition loading/validation/composition.
- `tools.desksetup.theme_manager.ThemeManager` — `plan_theme`,
  `apply_theme`, `restore_previous`, `theme_status`, explicit `ThemeRoots`.
- `tools.desksetup.domains.*` — unchanged domain adapters; new optional
  `snapshot_prechange(request, label)` creates the verified per-domain backup
  used by theme transitions without changing targets.
- `tools.desksetup.managed_resources.create_prechange_snapshot` — shared
  pre-change backup helper for manifest-driven domains.
- `tools.desksetup.cli` — minimal public CLI (`main` accepts injectable
  manager/roots/stdin/stdout for isolated tests).
- `tools.desksetup.maintenance` — advanced CLI implementation.

Maintainer verification commands:

```sh
python3 tests/themes/test_theme_transitions.py
python3 tests/themes/test_theme_cli.py
python3 tests/cli/test_desksetup_cli.py
python3 tests/desksetup/test_managed_resources.py
python3 tests/dock/test_dock.py
python3 tests/ghostty/test_ghostty.py
python3 tests/dolphin/test_dolphin.py
python3 tests/dolphin/test_dolphin_activation.py
python3 tests/kde_appearance/test_kde_appearance.py
python3 tests/kde_plasma/test_kde_plasma.py
python3 tests/kde_gtk/test_kde_gtk_integration.py
python3 tests/topbar/static/test_topbar_sources.py
python3 tests/topbar/static/test_topbar_licensing.py
python3 tests/topbar/activewindow/test_topbar_activewindow.py
python3 tests/topbar/build/test_topbar_staging.py
python3 tests/topbar/lifecycle/test_topbar_lifecycle.py
```

For automated verification, use isolated temporary roots through `ThemeRoots`
or temporary `HOME`/`XDG_CONFIG_HOME`; `DESKSETUP_THEMES_ROOT` is an optional
test/development override for a fixture themes directory. Never point theme
tests or manual diagnostics at the live target/config/state roots when
verifying transitions, and never hand-edit active theme state or transition
records.

## Safety, exclusions, and limitations

- No live deployment is performed merely by implementing/testing this
  milestone. Theme selection changes only managed resources declared by the
  composed domains; it never restarts services/applications or reloads desktop
  components automatically.
- No standalone GTK domain is created; GTK remains KDE-derived where
  `kde-gtk-config` is authoritative. Generated GTK CSS/assets and private GTK
  state (bookmarks, dconf databases, geometry, fonts, external themes) are never
  included in theme resources or snapshots.
- Personal paths, weather coordinates, private state, runtime IDs, machine
  values, credentials, and external package assets are excluded from public
  theme definitions and repository manifests.
- Existing domain ownership, conflict/adoption semantics, backup formats,
  rollback, and recovery are preserved. Theme-level snapshot backups may store
  per-domain managed files as their existing domain backup formats require, but
  never full private configuration files or dconf databases.
- Application is not a single filesystem transaction across all domains.
  Coherence comes from the verified pre-change recovery point and reverse-order
  rollback/restoration; a hard kill mid-application leaves an `applying`
  transition + pending state that the restore action handles. Domain recovery
  and theme recovery are intentionally conservative: they prefer preserving
  evidence and refusing conflicts over overwriting unrelated data.
- Restoration is one-way and applies only to the latest successful theme change
  (or the pending incomplete transition). It does not toggle between two
  states, and older superseded transitions are retained only as evidence, not
  as automatic restore targets.
- Dock CMake discovery is configured through the explicit toolchain file /
  environment variables documented in [`docs/dock.md`](dock.md); both
  `desksetup` preflight and `desksetup-maintenance` resolve the same CMake
  executable.
- Prerequisite/toolchain failures (for example missing Ghostty or CMake),
  unavailable adapters, and conflicting unmanaged resources block application
  before target changes. Consent to adopt existing resources must be explicit
  (`y` prompt or `--adopt-existing`); the pre-change recovery point captures
  their original bytes/modes/absence.
- Visual appearance was not manually evaluated in this milestone; automated
  tests verify composition, file/setting/mode/absence restoration, snapshot
  integrity, conflict handling, rollback, interruption recovery, CLI flows,
  and existing domain lifecycle regressions.
