# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Theme transition orchestration and previous-state restoration.

The manager composes existing domain adapters without changing their ownership
boundaries. It creates one verified pre-change recovery point per theme
transition, applies domains in the theme's declared order, verifies the result,
and supports one-way restoration of the state captured before the latest
successful theme change.
"""

from __future__ import annotations

import copy
import json
import uuid
from dataclasses import dataclass
from pathlib import Path

from . import managed_resources as resources
from .builtin_domains import builtin_registry
from .domains.base import (
    DomainError,
    DomainStatus,
    DomainUnavailableError,
    OperationRequest,
)
from .platform_profile import (
    default_config_root,
    default_lib_root,
    default_state_root,
    default_target_root,
)
from .themes import (
    ThemeDefinition,
    ThemeDomainRef,
    ThemeError,
    ThemeNotFoundError,
    ThemeValidationError,
    load_theme,
    load_theme_definitions,
    validate_theme_composition,
)

SCHEMA_VERSION = 1
STATE_ID = "desksetup-theme-state"
STATE_FORMAT = "desksetup-theme-state"
TRANSITION_ID = "desksetup-theme-transition"
TRANSITION_FORMAT = "desksetup-theme-transition"
TRANSITION_FILE = "TRANSITION.json"
MANAGER_DIR = "theme-manager"
UNAPPLIED_STATUSES = {
    "applying",
    "rolling-back",
    "recovery-required",
    "restoring",
    "restore-failed",
}
APPLY_UNFINISHED_STATUSES = {"applying", "rolling-back", "recovery-required"}
RESTORE_UNFINISHED_STATUSES = {"restoring", "restore-failed"}
RESTORABLE_STATUSES = {"applied"}


@dataclass(frozen=True)
class ThemeRoots:
    target_root: Path
    state_root: Path
    config_root: Path
    lib_root: Path
    stage_root: Path | None = None

    def resolved(self) -> "ThemeRoots":
        return ThemeRoots(
            target_root=self.target_root.resolve(),
            state_root=self.state_root.resolve(),
            config_root=self.config_root.resolve(),
            lib_root=self.lib_root.resolve(),
            stage_root=(
                self.stage_root.resolve() if self.stage_root is not None else None
            ),
        )


def default_theme_roots() -> ThemeRoots:
    return ThemeRoots(
        target_root=default_target_root(),
        state_root=default_state_root(),
        config_root=default_config_root(),
        lib_root=default_lib_root(),
    )


def _default_state() -> dict:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "id": STATE_ID,
        "format": STATE_FORMAT,
        "activeTheme": None,
        "activeSince": None,
        "pendingTransitionId": None,
        "restorableTransitionId": None,
        "lastTransitionId": None,
        "lastRestore": None,
    }


class ThemeManager:
    """Resolve themes, apply their domains, and restore previous state."""

    def __init__(
        self,
        registry=None,
        *,
        themes_root: Path | None = None,
        repo_root: Path | None = None,
    ) -> None:
        self.registry = registry if registry is not None else builtin_registry()
        from .themes import REPO as THEME_REPO

        self.repo_root = (THEME_REPO if repo_root is None else Path(repo_root)).resolve()
        self.themes_root = (
            self.repo_root / "themes"
            if themes_root is None
            else Path(themes_root).resolve()
        )

    # ------------------------------------------------------------------
    # Theme definitions and persistent state
    # ------------------------------------------------------------------
    def list_themes(self) -> list[ThemeDefinition]:
        return load_theme_definitions(self.themes_root, repo_root=self.repo_root)

    def get_theme(self, theme_id: str) -> ThemeDefinition:
        return load_theme(theme_id, self.themes_root, repo_root=self.repo_root)

    def _manager_root(self, roots: ThemeRoots) -> Path:
        return roots.resolved().state_root / MANAGER_DIR

    def _state_path(self, roots: ThemeRoots) -> Path:
        return self._manager_root(roots) / "state.json"

    def _transitions_dir(self, roots: ThemeRoots) -> Path:
        return self._manager_root(roots) / "transitions"

    def _transition_dir(self, roots: ThemeRoots, transition_id: str) -> Path:
        return self._transitions_dir(roots) / transition_id

    def _staging_root(self, roots: ThemeRoots) -> Path:
        resolved = roots.resolved()
        if resolved.stage_root is not None:
            return resolved.stage_root
        return self._manager_root(roots) / "staging"

    def _load_state(self, roots: ThemeRoots) -> dict:
        path = self._state_path(roots)
        if not path.exists():
            return _default_state()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ThemeError(f"cannot read theme state {path}: {exc}") from exc
        if not isinstance(data, dict):
            raise ThemeError("theme state must be an object")
        for key, expected in (
            ("schemaVersion", SCHEMA_VERSION),
            ("id", STATE_ID),
            ("format", STATE_FORMAT),
        ):
            if data.get(key) != expected:
                raise ThemeError(f"invalid theme state {key}")
        if data.get("activeTheme") is not None and not isinstance(data.get("activeTheme"), str):
            raise ThemeError("theme state activeTheme must be a string or null")
        return data

    def _write_state(self, roots: ThemeRoots, state: dict) -> None:
        path = self._state_path(roots)
        path.parent.mkdir(parents=True, exist_ok=True)
        resources.atomic_write_json(path, state, mode=0o600)

    @staticmethod
    def _transition_digest(transition: dict) -> str:
        body = {
            key: value
            for key, value in transition.items()
            if key != "contentDigest"
        }
        return resources.sha256_json(body)

    def _write_transition(self, roots: ThemeRoots, transition: dict) -> None:
        directory = self._transition_dir(roots, transition["transitionId"])
        directory.mkdir(parents=True, exist_ok=True)
        payload = copy.deepcopy(transition)
        payload["contentDigest"] = self._transition_digest(payload)
        path = directory / TRANSITION_FILE
        resources.atomic_write_json(path, payload, mode=0o600)
        transition["contentDigest"] = payload["contentDigest"]

    def _read_transition_file(self, path: Path) -> dict:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ThemeError(f"cannot read theme transition {path}: {exc}") from exc
        if not isinstance(data, dict):
            raise ThemeError(f"theme transition must be an object: {path}")
        for key, expected in (
            ("schemaVersion", SCHEMA_VERSION),
            ("id", TRANSITION_ID),
            ("format", TRANSITION_FORMAT),
        ):
            if data.get(key) != expected:
                raise ThemeError(f"invalid theme transition metadata: {path}")
        digest = data.get("contentDigest")
        if not isinstance(digest, str) or digest != self._transition_digest(data):
            raise ThemeError(f"theme transition integrity check failed: {path}")
        if not isinstance(data.get("domains"), list) or not data["domains"]:
            raise ThemeError(f"theme transition has no domain records: {path}")
        if not isinstance(data.get("transitionId"), str):
            raise ThemeError(f"theme transition id is missing: {path}")
        return data

    def _list_transitions(self, roots: ThemeRoots) -> list[dict]:
        directory = self._transitions_dir(roots)
        if not directory.is_dir():
            return []
        transitions = []
        for path in sorted(directory.glob(f"*/{TRANSITION_FILE}")):
            transitions.append(self._read_transition_file(path))
        transitions.sort(
            key=lambda item: (item.get("createdAt", ""), item.get("transitionId", ""))
        )
        return transitions

    def _find_pending_transition(self, roots: ThemeRoots) -> dict | None:
        transitions = self._list_transitions(roots)
        pending = [
            item
            for item in transitions
            if item.get("status") in UNAPPLIED_STATUSES
        ]
        if not pending:
            return None
        pending.sort(
            key=lambda item: (item.get("createdAt", ""), item.get("transitionId", ""))
        )
        return pending[-1]

    def theme_status(self, roots: ThemeRoots) -> dict:
        roots = roots.resolved()
        state = self._load_state(roots)
        themes = self.list_themes()
        by_id = {theme.id: theme for theme in themes}
        active_id = state.get("activeTheme")
        pending = self._find_pending_transition(roots)
        restorable_id = state.get("restorableTransitionId")
        restorable = None
        if restorable_id:
            try:
                candidate = self._read_transition_file(
                    self._transition_dir(roots, restorable_id) / TRANSITION_FILE
                )
            except ThemeError:
                candidate = None
            if candidate is not None and candidate.get("status") in RESTORABLE_STATUSES:
                restorable = candidate
        active_theme = by_id.get(active_id) if active_id else None
        return {
            "activeTheme": active_id,
            "activeThemeName": active_theme.name if active_theme else active_id,
            "activeThemeAvailable": active_theme is not None if active_id else False,
            "activeSince": state.get("activeSince"),
            "pendingTransition": (
                {
                    "transitionId": pending.get("transitionId"),
                    "themeId": pending.get("themeId"),
                    "themeName": pending.get("themeName"),
                    "status": pending.get("status"),
                }
                if pending is not None
                else None
            ),
            "restorableTransition": (
                {
                    "transitionId": restorable.get("transitionId"),
                    "themeId": restorable.get("themeId"),
                    "themeName": restorable.get("themeName"),
                    "previousActiveTheme": restorable.get("previousActiveTheme"),
                }
                if restorable is not None
                else None
            ),
            "restoreAvailable": bool(pending is not None or restorable is not None),
            "lastRestore": state.get("lastRestore"),
            "themes": [
                {
                    "id": theme.id,
                    "name": theme.name,
                    "description": theme.description,
                    "defaultPalette": theme.default_palette,
                    "active": theme.id == active_id,
                    "domains": [
                        ref.id for ref in theme.domains
                    ],
                }
                for theme in themes
            ],
        }

    # ------------------------------------------------------------------
    # Request construction and planning
    # ------------------------------------------------------------------
    def _request_for_ref(
        self,
        theme: ThemeDefinition,
        ref: ThemeDomainRef,
        roots: ThemeRoots,
        command: str,
        *,
        dry_run: bool = False,
        adopt_existing: bool = False,
        use_existing_stage: bool = False,
        backup: Path | None = None,
        label: str | None = None,
        stage_dir: Path | None = None,
    ) -> OperationRequest:
        resolved = roots.resolved()
        stage = (
            stage_dir
            if stage_dir is not None
            else self._staging_root(roots) / theme.id / ref.id
        )
        return OperationRequest(
            command=command,
            target_root=resolved.target_root,
            state_root=resolved.state_root,
            config_root=resolved.config_root,
            lib_root=resolved.lib_root,
            stage_dir=stage.resolve(),
            dry_run=dry_run,
            adopt_existing=adopt_existing,
            use_existing_stage=use_existing_stage,
            backup=backup,
            label=label,
            source_dir=ref.source_dir,
            inventory=ref.inventory,
            resource_dir=ref.resource_dir,
        )

    @staticmethod
    def _domain_status_summary(report) -> dict:
        details = report.details if isinstance(report.details, dict) else {}
        return {
            "status": report.status.value,
            "lifecycleState": details.get("lifecycleState"),
            "managed": bool(details.get("managed", False)),
            "pendingRecovery": bool(details.get("pendingRecovery", False)),
            "unmanagedFiles": list(details.get("unmanagedFiles") or []),
            "unmanagedSettings": list(details.get("unmanagedSettings") or []),
        }

    def _prepare_theme(
        self,
        theme: ThemeDefinition,
        roots: ThemeRoots,
        *,
        adopt_existing: bool,
        reuse_stages: bool,
    ) -> dict:
        roots = roots.resolved()
        validate_theme_composition(theme, self.registry)
        state = self._load_state(roots)
        pending = self._find_pending_transition(roots)
        public_plan: dict = {
            "command": "plan-theme",
            "themeId": theme.id,
            "themeName": theme.name,
            "order": [ref.id for ref in theme.domains],
            "activeTheme": state.get("activeTheme"),
            "previousActiveTheme": state.get("activeTheme"),
            "adoptExisting": adopt_existing,
            "domains": [],
            "conflicts": [],
            "unmanagedResources": [],
            "requiresAdoption": False,
            "canApply": False,
            "alreadyActive": False,
            "status": "blocked",
            "error": None,
        }
        if pending is not None:
            public_plan["status"] = "pending-recovery"
            public_plan["error"] = (
                "previous theme operation is incomplete; restore previous state before "
                "selecting another theme"
            )
            public_plan["pendingTransition"] = {
                "transitionId": pending.get("transitionId"),
                "themeId": pending.get("themeId"),
                "status": pending.get("status"),
            }
            public_plan["_context"] = {"theme": theme, "roots": roots, "pending": pending}
            return public_plan

        domain_plans: list[dict] = []
        conflicts: list[dict] = []
        unmanaged_resources: list[dict] = []
        errors: list[str] = []
        for ref in theme.domains:
            adapter = self.registry.require(ref.id)
            status_request = self._request_for_ref(
                theme, ref, roots, "status", use_existing_stage=True
            )
            try:
                report = adapter.status(status_request)
                before = self._domain_status_summary(report)
            except (DomainError, OSError) as exc:
                errors.append(f"{ref.id}: status failed: {exc}")
                domain_plans.append(
                    {"ref": ref, "error": str(exc), "before": None, "plan": None}
                )
                continue
            domain_summary = {
                "id": ref.id,
                "order": ref.order,
                "status": before["status"],
                "lifecycleState": before["lifecycleState"],
                "managed": before["managed"],
                "mode": "update" if before["managed"] else "install",
                "updateRequired": False,
                "changes": None,
                "conflicts": [],
                "unmanagedFiles": before["unmanagedFiles"],
                "unmanagedSettings": before["unmanagedSettings"],
            }
            if before["pendingRecovery"]:
                message = f"{ref.id}: interrupted domain operation requires recovery"
                errors.append(message)
                domain_summary["error"] = message
                public_plan["domains"].append(domain_summary)
                domain_plans.append(
                    {"ref": ref, "error": message, "before": before, "plan": None}
                )
                continue
            if before["status"] == DomainStatus.UNAVAILABLE.value:
                message = f"{ref.id}: prerequisite or domain unavailable"
                errors.append(message)
                domain_summary["error"] = message
                public_plan["domains"].append(domain_summary)
                domain_plans.append(
                    {"ref": ref, "error": message, "before": before, "plan": None}
                )
                continue
            if before["lifecycleState"] == "invalid-installation-metadata":
                message = f"{ref.id}: installation metadata is invalid"
                errors.append(message)
                domain_summary["error"] = message
                public_plan["domains"].append(domain_summary)
                domain_plans.append(
                    {"ref": ref, "error": message, "before": before, "plan": None}
                )
                continue
            mode = domain_summary["mode"]

            base_request = self._request_for_ref(
                theme, ref, roots, "build", use_existing_stage=True
            )
            try:
                adapter.preflight(base_request)
            except DomainError as exc:
                message = f"{ref.id}: preflight failed: {exc}"
                errors.append(message)
                domain_summary["error"] = message
                public_plan["domains"].append(domain_summary)
                domain_plans.append(
                    {"ref": ref, "error": message, "before": before, "plan": None}
                )
                continue

            try:
                if not reuse_stages:
                    adapter.execute(
                        "build",
                        self._request_for_ref(
                            theme,
                            ref,
                            roots,
                            "build",
                            use_existing_stage=False,
                        ),
                    )
                plan_request = self._request_for_ref(
                    theme,
                    ref,
                    roots,
                    mode,
                    dry_run=True,
                    adopt_existing=adopt_existing,
                    use_existing_stage=True,
                )
                plan_result, exit_code = adapter.execute(mode, plan_request)
            except (DomainError, OSError) as exc:
                message = f"{ref.id}: {exc}"
                errors.append(message)
                domain_summary["error"] = message
                public_plan["domains"].append(domain_summary)
                domain_plans.append(
                    {"ref": ref, "error": message, "before": before, "plan": None}
                )
                continue
            if exit_code != 0:
                message = f"{ref.id}: planning failed with exit code {exit_code}"
                errors.append(message)
                domain_summary["error"] = message
                public_plan["domains"].append(domain_summary)
                domain_plans.append(
                    {"ref": ref, "error": message, "before": before, "plan": plan_result}
                )
                continue

            domain_conflicts = list(plan_result.get("conflicts") or [])
            for conflict in domain_conflicts:
                item = {
                    "domain": ref.id,
                    "path": conflict.get("path"),
                    "reason": conflict.get("reason"),
                }
                conflicts.append(item)
            own_unmanaged = []
            for action in plan_result.get("actions") or []:
                if action.get("owner") in {"unmanaged", "adopted-existing"}:
                    item = {
                        "domain": ref.id,
                        "path": action.get("path") or action.get("id"),
                        "owner": action.get("owner"),
                        "action": action.get("action"),
                        "reason": action.get("reason"),
                    }
                    own_unmanaged.append(item)
                    unmanaged_resources.append(item)
            domain_summary.update(
                {
                    "mode": mode,
                    "updateRequired": bool(plan_result.get("updateRequired", False)),
                    "changes": plan_result.get("changes"),
                    "conflicts": domain_conflicts,
                    "unmanagedResources": own_unmanaged,
                }
            )
            public_plan["domains"].append(domain_summary)
            domain_plans.append(
                {
                    "ref": ref,
                    "error": None,
                    "before": before,
                    "plan": plan_result,
                    "mode": mode,
                    "stageDir": self._staging_root(roots) / theme.id / ref.id,
                }
            )

        public_plan["conflicts"] = conflicts
        public_plan["unmanagedResources"] = unmanaged_resources
        public_plan["requiresAdoption"] = bool(
            conflicts
            and any(item.get("owner") in {"unmanaged", "adopted-existing"} for item in unmanaged_resources)
        )
        if errors:
            public_plan["status"] = "blocked"
            public_plan["error"] = "; ".join(errors)
        elif conflicts:
            public_plan["status"] = "conflicts"
            public_plan["error"] = "deployment blocked by conflicts: " + "; ".join(
                f"{item['domain']}:{item['path']}: {item['reason']}"
                for item in conflicts
            )
        else:
            already_active = (
                state.get("activeTheme") == theme.id
                and all(
                    not item["plan"].get("updateRequired", False)
                    for item in domain_plans
                    if item.get("plan") is not None
                )
            )
            public_plan["alreadyActive"] = already_active
            public_plan["status"] = "already-active" if already_active else "ready"
            public_plan["canApply"] = not already_active
        public_plan["_context"] = {
            "theme": theme,
            "roots": roots,
            "state": state,
            "domainPlans": domain_plans,
        }
        return public_plan

    @staticmethod
    def _public_plan(plan: dict) -> dict:
        return {
            key: copy.deepcopy(value)
            for key, value in plan.items()
            if key != "_context"
        }

    def plan_theme(
        self,
        theme_id: str,
        roots: ThemeRoots,
        *,
        adopt_existing: bool = False,
        reuse_stages: bool = False,
    ) -> dict:
        try:
            theme = self.get_theme(theme_id)
            plan = self._prepare_theme(
                theme, roots, adopt_existing=adopt_existing, reuse_stages=reuse_stages
            )
            return self._public_plan(plan)
        except ThemeError as exc:
            return {
                "command": "plan-theme",
                "themeId": theme_id,
                "status": "blocked",
                "canApply": False,
                "error": str(exc),
                "conflicts": [],
                "domains": [],
            }

    # ------------------------------------------------------------------
    # Domain execution helpers
    # ------------------------------------------------------------------
    def _request_from_record(
        self,
        transition: dict,
        record: dict,
        roots: ThemeRoots,
        command: str,
        *,
        dry_run: bool = False,
        adopt_existing: bool = False,
        use_existing_stage: bool = True,
        backup: Path | None = None,
    ) -> OperationRequest:
        resolved = roots.resolved()
        stage = record.get("stageDir")
        return OperationRequest(
            command=command,
            target_root=resolved.target_root,
            state_root=resolved.state_root,
            config_root=resolved.config_root,
            lib_root=resolved.lib_root,
            stage_dir=Path(stage).resolve() if stage else None,
            dry_run=dry_run,
            adopt_existing=adopt_existing,
            use_existing_stage=use_existing_stage,
            backup=backup,
            source_dir=Path(record["sourceDir"]) if record.get("sourceDir") else None,
            inventory=Path(record["inventory"]) if record.get("inventory") else None,
            resource_dir=Path(record["resourceDir"]) if record.get("resourceDir") else None,
        )

    def _verify_domain_installation(
        self, transition: dict, record: dict, roots: ThemeRoots
    ) -> tuple[bool, str | None]:
        adapter = self.registry.require(record["id"])
        verify_request = self._request_from_record(
            transition, record, roots, "verify"
        )
        try:
            result, exit_code = adapter.execute("verify", verify_request)
        except (DomainError, OSError) as exc:
            return False, str(exc)
        if exit_code != 0 or not result.get("ok", False):
            return False, result.get("error") or "installation verification failed"
        return True, None

    def _verify_domain_backup(
        self, record: dict, roots: ThemeRoots
    ) -> tuple[bool, str | None]:
        adapter = self.registry.require(record["id"])
        backup_dir = Path(record["backup"]["backupDir"])
        request = OperationRequest(
            command="verify",
            target_root=roots.target_root,
            state_root=roots.state_root,
            config_root=roots.config_root,
            lib_root=roots.lib_root,
            stage_dir=Path(record["stageDir"]) if record.get("stageDir") else None,
            source_dir=Path(record["sourceDir"]) if record.get("sourceDir") else None,
            inventory=Path(record["inventory"]) if record.get("inventory") else None,
            resource_dir=Path(record["resourceDir"]) if record.get("resourceDir") else None,
            backup=backup_dir,
        )
        try:
            result, exit_code = adapter.execute("verify", request)
        except (DomainError, OSError) as exc:
            return False, str(exc)
        if exit_code != 0 or not result.get("ok", False):
            return False, result.get("error") or "backup verification failed"
        return True, None

    @staticmethod
    def _domain_pending(adapter, request: OperationRequest) -> bool:
        try:
            report = adapter.status(request)
        except (DomainError, OSError):
            return False
        details = report.details if isinstance(report.details, dict) else {}
        return bool(details.get("pendingRecovery")) or bool(
            details.get("pendingTransactions")
        )

    def _recover_domain_pending(
        self, transition: dict, record: dict, roots: ThemeRoots
    ) -> tuple[bool, str | None]:
        adapter = self.registry.require(record["id"])
        status_request = self._request_from_record(
            transition, record, roots, "status"
        )
        if not self._domain_pending(adapter, status_request):
            return True, None
        recover_request = self._request_from_record(
            transition, record, roots, "recover", use_existing_stage=True
        )
        try:
            result, exit_code = adapter.execute("recover", recover_request)
        except (DomainError, OSError) as exc:
            return False, f"domain pending recovery failed: {exc}"
        if exit_code != 0:
            return False, result.get("error") or "domain pending recovery failed"
        return True, None

    # ------------------------------------------------------------------
    # Applying a theme
    # ------------------------------------------------------------------
    def apply_theme(
        self,
        theme_id: str,
        roots: ThemeRoots,
        *,
        adopt_existing: bool = False,
        dry_run: bool = False,
        reuse_stages: bool = False,
    ) -> dict:
        roots = roots.resolved()
        try:
            theme = self.get_theme(theme_id)
        except ThemeError as exc:
            return {
                "command": "apply-theme",
                "ok": False,
                "status": "invalid-theme",
                "themeId": theme_id,
                "error": str(exc),
            }
        plan = self._prepare_theme(
            theme, roots, adopt_existing=adopt_existing, reuse_stages=reuse_stages
        )
        public_plan = self._public_plan(plan)
        if dry_run:
            result = dict(public_plan)
            result["command"] = "apply-theme"
            result["ok"] = bool(plan["status"] in {"ready", "already-active"})
            result["dryRun"] = True
            return result
        if plan["status"] == "already-active":
            return {
                "command": "apply-theme",
                "ok": True,
                "status": "already-active",
                "themeId": theme.id,
                "themeName": theme.name,
                "activeTheme": theme.id,
                "previousActiveTheme": plan["activeTheme"],
                "domains": public_plan["domains"],
                "changes": None,
                "recoveryPoint": None,
                "message": f"{theme.name} is already active and verified.",
            }
        if plan["status"] != "ready":
            status = "conflict" if plan["status"] == "conflicts" else plan["status"]
            return {
                "command": "apply-theme",
                "ok": False,
                "status": status,
                "themeId": theme.id,
                "themeName": theme.name,
                "activeTheme": plan["activeTheme"],
                "conflicts": public_plan.get("conflicts", []),
                "unmanagedResources": public_plan.get("unmanagedResources", []),
                "requiresAdoption": public_plan.get("requiresAdoption", False),
                "domains": public_plan.get("domains", []),
                "error": public_plan.get("error") or "theme planning failed",
            }

        context = plan["_context"]
        state = context["state"]
        domain_plans = context["domainPlans"]
        transition_id = f"{resources.timestamp_id()}-{uuid.uuid4().hex[:8]}"
        label = f"theme-pre-change-{transition_id}"
        snapshot_records: list[dict] = []
        for entry in domain_plans:
            ref: ThemeDomainRef = entry["ref"]
            adapter = self.registry.require(ref.id)
            snapshot_request = self._request_for_ref(
                theme,
                ref,
                roots,
                "install",
                use_existing_stage=True,
            )
            try:
                snapshot = adapter.snapshot_prechange(snapshot_request, label=label)
            except (DomainError, OSError) as exc:
                return {
                    "command": "apply-theme",
                    "ok": False,
                    "status": "snapshot-failed",
                    "themeId": theme.id,
                    "themeName": theme.name,
                    "activeTheme": state.get("activeTheme"),
                    "domains": public_plan["domains"],
                    "error": f"pre-change snapshot failed for {ref.id}: {exc}",
                }
            record_for_verify = {
                "id": ref.id,
                "backup": snapshot,
                "stageDir": str(entry["stageDir"]),
                "sourceDir": str(ref.source_dir) if ref.source_dir else None,
                "inventory": str(ref.inventory) if ref.inventory else None,
                "resourceDir": str(ref.resource_dir) if ref.resource_dir else None,
            }
            ok, error = self._verify_domain_backup(record_for_verify, roots)
            if not ok:
                return {
                    "command": "apply-theme",
                    "ok": False,
                    "status": "snapshot-failed",
                    "themeId": theme.id,
                    "themeName": theme.name,
                    "activeTheme": state.get("activeTheme"),
                    "domains": public_plan["domains"],
                    "error": f"pre-change snapshot verification failed for {ref.id}: {error}",
                }
            snapshot_records.append(
                {
                    "id": ref.id,
                    "order": ref.order,
                    "mode": entry["mode"],
                    "before": entry["before"],
                    "updateRequired": bool(entry["plan"].get("updateRequired", False)),
                    "backup": snapshot,
                    "backupDir": snapshot["backupDir"],
                    "backupContentDigest": snapshot["contentDigest"],
                    "backupFormat": snapshot["format"],
                    "backupEntryCount": snapshot["entryCount"],
                    "stageDir": str(entry["stageDir"]),
                    "stateDir": str(roots.state_root / ref.id),
                    "sourceDir": str(ref.source_dir) if ref.source_dir else None,
                    "inventory": str(ref.inventory) if ref.inventory else None,
                    "resourceDir": str(ref.resource_dir) if ref.resource_dir else None,
                    "applied": False,
                    "verified": False,
                    "status": "pending",
                    "error": None,
                }
            )

        transition = {
            "schemaVersion": SCHEMA_VERSION,
            "id": TRANSITION_ID,
            "format": TRANSITION_FORMAT,
            "transitionId": transition_id,
            "themeId": theme.id,
            "themeName": theme.name,
            "createdAt": resources.utc_now(),
            "status": "applying",
            "targetRoot": str(roots.target_root),
            "configRoot": str(roots.config_root),
            "libRoot": str(roots.lib_root),
            "stateRoot": str(roots.state_root),
            "stageRoot": str(self._staging_root(roots)),
            "previousActiveTheme": state.get("activeTheme"),
            "previousActiveSince": state.get("activeSince"),
            "order": [item["id"] for item in snapshot_records],
            "domains": snapshot_records,
            "recoveryPoint": str(
                self._transition_dir(roots, transition_id)
            ),
            "adoptExisting": bool(adopt_existing),
            "appliedAt": None,
            "restoredAt": None,
            "rollback": None,
        }
        try:
            self._write_transition(roots, transition)
            state["pendingTransitionId"] = transition_id
            self._write_state(roots, state)
        except OSError as exc:
            return {
                "command": "apply-theme",
                "ok": False,
                "status": "state-failed",
                "themeId": theme.id,
                "themeName": theme.name,
                "activeTheme": state.get("activeTheme"),
                "error": f"could not create recovery point: {exc}",
            }

        failure: str | None = None
        interrupted = False
        try:
            for record in transition["domains"]:
                adapter = self.registry.require(record["id"])
                if not record["updateRequired"]:
                    ok, error = self._verify_domain_installation(
                        transition, record, roots
                    )
                    if not ok:
                        raise ThemeError(
                            f"verification failed for unchanged domain {record['id']}: {error}"
                        )
                    record["applied"] = True
                    record["verified"] = True
                    record["status"] = "unchanged"
                    self._write_transition(roots, transition)
                    continue
                request = self._request_from_record(
                    transition,
                    record,
                    roots,
                    record["mode"],
                    adopt_existing=adopt_existing,
                    use_existing_stage=True,
                )
                result, exit_code = adapter.execute(record["mode"], request)
                if exit_code != 0:
                    raise ThemeError(
                        f"domain {record['id']} {record['mode']} failed with exit code {exit_code}"
                    )
                ok, error = self._verify_domain_installation(transition, record, roots)
                if not ok:
                    raise ThemeError(
                        f"verification failed for domain {record['id']}: {error}"
                    )
                record["applied"] = True
                record["verified"] = True
                record["status"] = "applied"
                record["result"] = {
                    "command": result.get("command", record["mode"]),
                    "changes": result.get("changes"),
                    "backup": {
                        "created": bool(result.get("backup", {}).get("created")),
                        "destination": result.get("backup", {}).get("destination"),
                    },
                    "verification": result.get("verification"),
                }
                self._write_transition(roots, transition)
        except KeyboardInterrupt:
            interrupted = True
            failure = "interrupted"
        except (DomainError, ThemeError, OSError) as exc:
            failure = str(exc)
        except Exception as exc:  # pragma: no cover - defensive boundary
            failure = f"unexpected theme application failure: {exc}"

        if failure is not None:
            for record in transition["domains"]:
                if record.get("status") == "pending":
                    record["status"] = "failed"
                    record["error"] = failure
            transition["status"] = "rolling-back"
            transition["rollback"] = {"reason": failure, "domains": []}
            self._write_transition(roots, transition)
            rollback_results = self._restore_domains(transition, roots)
            rollback_ok = all(item["ok"] for item in rollback_results)
            transition["rollback"]["domains"] = rollback_results
            transition["rollback"]["ok"] = rollback_ok
            if rollback_ok:
                transition["status"] = "rolled-back"
                transition["rollback"]["completedAt"] = resources.utc_now()
                state["pendingTransitionId"] = None
                state["restorableTransitionId"] = state.get("restorableTransitionId")
                self._write_state(roots, state)
                self._write_transition(roots, transition)
                status = "rolled-back"
                error = f"theme application failed and was rolled back: {failure}"
                exit_code = 130 if interrupted else 1
            else:
                transition["status"] = "recovery-required"
                transition["rollback"]["error"] = (
                    "automatic rollback was incomplete; restore previous state to recover"
                )
                state["pendingTransitionId"] = transition_id
                self._write_state(roots, state)
                self._write_transition(roots, transition)
                status = "recovery-required"
                error = (
                    f"theme application failed: {failure}; automatic rollback was "
                    "incomplete; recovery point preserved"
                )
                exit_code = 130 if interrupted else 1
            return {
                "command": "apply-theme",
                "ok": False,
                "status": status,
                "themeId": theme.id,
                "themeName": theme.name,
                "activeTheme": state.get("activeTheme"),
                "previousActiveTheme": transition.get("previousActiveTheme"),
                "transitionId": transition_id,
                "recoveryPoint": transition["recoveryPoint"],
                "domains": transition["domains"],
                "rollback": transition["rollback"],
                "error": error,
                "exitCode": exit_code,
            }

        # Success: record applied state, supersede older applied transitions.
        completed_at = resources.utc_now()
        transition["status"] = "applied"
        transition["appliedAt"] = completed_at
        for old in self._list_transitions(roots):
            if old.get("transitionId") == transition_id:
                continue
            if old.get("status") == "applied":
                old["status"] = "superseded"
                old["supersededAt"] = completed_at
                old["supersededBy"] = transition_id
                self._write_transition(roots, old)
        previous_active = state.get("activeTheme")
        state["activeTheme"] = theme.id
        if previous_active != theme.id or not state.get("activeSince"):
            state["activeSince"] = completed_at
        state["pendingTransitionId"] = None
        state["restorableTransitionId"] = transition_id
        state["lastTransitionId"] = transition_id
        self._write_transition(roots, transition)
        self._write_state(roots, state)
        return {
            "command": "apply-theme",
            "ok": True,
            "status": "applied",
            "themeId": theme.id,
            "themeName": theme.name,
            "activeTheme": theme.id,
            "activeThemeName": theme.name,
            "activeSince": state.get("activeSince"),
            "previousActiveTheme": transition.get("previousActiveTheme"),
            "transitionId": transition_id,
            "recoveryPoint": transition["recoveryPoint"],
            "domains": transition["domains"],
            "appliedAt": completed_at,
            "restoreAvailable": True,
        }

    # ------------------------------------------------------------------
    # Restoration
    # ------------------------------------------------------------------
    def _restore_domains(
        self, transition: dict, roots: ThemeRoots
    ) -> list[dict]:
        results: list[dict] = []
        for record in reversed(transition["domains"]):
            entry = {
                "id": record["id"],
                "backupDir": record.get("backupDir"),
                "ok": False,
                "status": "pending",
                "error": None,
                "beforeStatus": record.get("before", {}).get("status"),
                "afterStatus": None,
            }
            adapter = self.registry.require(record["id"])
            recover_ok, recover_error = self._recover_domain_pending(
                transition, record, roots
            )
            if not recover_ok:
                entry["status"] = "failed"
                entry["error"] = recover_error
                record["restoreStatus"] = "failed"
                record["restoreError"] = recover_error
                results.append(entry)
                self._write_transition(roots, transition)
                continue
            backup_dir = Path(record["backupDir"])
            request = self._request_from_record(
                transition,
                record,
                roots,
                "restore",
                backup=backup_dir,
                dry_run=False,
            )
            try:
                result, exit_code = adapter.execute("restore", request)
            except (DomainError, OSError) as exc:
                entry["status"] = "failed"
                entry["error"] = str(exc)
                record["restoreStatus"] = "failed"
                record["restoreError"] = str(exc)
                results.append(entry)
                self._write_transition(roots, transition)
                continue
            if exit_code != 0:
                error = result.get("error") or "domain restore failed"
                entry["status"] = "failed"
                entry["error"] = error
                record["restoreStatus"] = "failed"
                record["restoreError"] = error
                results.append(entry)
                self._write_transition(roots, transition)
                continue
            self_verification = result.get("selfVerification")
            if isinstance(self_verification, dict) and self_verification.get("ok") is False:
                error = "domain restore self-verification failed"
                entry["status"] = "failed"
                entry["error"] = error
                record["restoreStatus"] = "failed"
                record["restoreError"] = error
                results.append(entry)
                self._write_transition(roots, transition)
                continue
            status_request = self._request_from_record(
                transition, record, roots, "status"
            )
            try:
                report = adapter.status(status_request)
                after = self._domain_status_summary(report)
            except (DomainError, OSError) as exc:
                after = None
                entry["error"] = f"post-restore status failed: {exc}"
            if after is not None:
                expected_status = record.get("before", {}).get("status")
                expected_lifecycle = record.get("before", {}).get("lifecycleState")
                entry["afterStatus"] = after["status"]
                if (
                    after["status"] != expected_status
                    or after["lifecycleState"] != expected_lifecycle
                ):
                    entry["error"] = (
                        "restored domain status differs from pre-change state: "
                        f"expected {expected_status}/{expected_lifecycle}, "
                        f"got {after['status']}/{after['lifecycleState']}"
                    )
                else:
                    entry["ok"] = True
                    entry["status"] = "restored"
            else:
                entry["status"] = "failed"
            if entry["ok"]:
                entry["changes"] = result.get("changes")
                entry["verification"] = result.get("verification")
                record["restoreStatus"] = "restored"
                record["restoreError"] = None
            else:
                entry["status"] = "failed"
                record["restoreStatus"] = "failed"
                record["restoreError"] = entry["error"] or "verification failed"
            results.append(entry)
            self._write_transition(roots, transition)
        return results

    def _select_restore_target(
        self, roots: ThemeRoots
    ) -> tuple[dict | None, bool]:
        pending = self._find_pending_transition(roots)
        if pending is not None:
            return pending, pending.get("status") in APPLY_UNFINISHED_STATUSES
        state = self._load_state(roots)
        restorable_id = state.get("restorableTransitionId")
        if not restorable_id:
            return None, False
        path = self._transition_dir(roots, restorable_id) / TRANSITION_FILE
        if not path.is_file():
            return None, False
        transition = self._read_transition_file(path)
        if transition.get("status") not in RESTORABLE_STATUSES:
            return None, False
        return transition, False

    def restore_previous(
        self,
        roots: ThemeRoots,
        *,
        dry_run: bool = False,
    ) -> dict:
        roots = roots.resolved()
        try:
            transition, recovering_apply = self._select_restore_target(roots)
        except ThemeError as exc:
            return {
                "command": "restore-previous",
                "ok": False,
                "status": "restore-unavailable",
                "error": str(exc),
            }
        if transition is None:
            return {
                "command": "restore-previous",
                "ok": True,
                "status": "nothing-to-restore",
                "dryRun": dry_run,
                "message": "No previous theme state is available to restore.",
            }
        if (
            Path(transition.get("targetRoot", "")).resolve() != roots.target_root
            or Path(transition.get("configRoot", "")).resolve() != roots.config_root
            or Path(transition.get("libRoot", "")).resolve() != roots.lib_root
        ):
            return {
                "command": "restore-previous",
                "ok": False,
                "status": "restore-unavailable",
                "transitionId": transition.get("transitionId"),
                "recoveryPoint": transition.get("recoveryPoint"),
                "error": (
                    "recovery point roots do not match the requested roots; "
                    "refusing to modify targets"
                ),
            }
        backup_errors = []
        for record in transition["domains"]:
            ok, error = self._verify_domain_backup(record, roots)
            if not ok:
                backup_errors.append(f"{record['id']}: {error}")
        if backup_errors:
            return {
                "command": "restore-previous",
                "ok": False,
                "status": "restore-unavailable",
                "transitionId": transition.get("transitionId"),
                "themeId": transition.get("themeId"),
                "recoveryPoint": transition.get("recoveryPoint"),
                "error": "recovery point verification failed: " + "; ".join(backup_errors),
            }
        if dry_run:
            return {
                "command": "restore-previous",
                "ok": True,
                "status": "would-restore",
                "dryRun": True,
                "transitionId": transition.get("transitionId"),
                "themeId": transition.get("themeId"),
                "previousActiveTheme": transition.get("previousActiveTheme"),
                "recoveryPoint": transition.get("recoveryPoint"),
                "order": list(reversed(transition.get("order", []))),
                "domains": [
                    {
                        "id": item["id"],
                        "backupDir": item["backupDir"],
                        "backupContentDigest": item.get("backupContentDigest"),
                    }
                    for item in reversed(transition["domains"])
                ],
            }

        state = self._load_state(roots)
        prior_restorable = state.get("restorableTransitionId")
        transition["status"] = "restoring"
        transition["restoreStartedAt"] = resources.utc_now()
        transition["restoreError"] = None
        state["pendingTransitionId"] = transition["transitionId"]
        self._write_transition(roots, transition)
        self._write_state(roots, state)

        interrupted = False
        try:
            results = self._restore_domains(transition, roots)
        except KeyboardInterrupt:
            interrupted = True
            results = [
                {
                    "id": record["id"],
                    "ok": False,
                    "status": "interrupted",
                    "error": "restoration interrupted",
                }
                for record in reversed(transition["domains"])
            ]
        ok = (not interrupted) and all(item["ok"] for item in results)
        if ok:
            transition["status"] = "reverted" if recovering_apply else "restored"
            transition["restoredAt"] = resources.utc_now()
            transition["restoredFromTheme"] = transition.get("themeId")
            transition["restoredToTheme"] = transition.get("previousActiveTheme")
            transition["restoreResults"] = results
            transition["restoreVerified"] = True
            state = self._load_state(roots)
            state["activeTheme"] = transition.get("previousActiveTheme")
            state["activeSince"] = transition.get("previousActiveSince")
            state["pendingTransitionId"] = None
            if recovering_apply and transition.get("transitionId") == prior_restorable:
                state["restorableTransitionId"] = None
            elif recovering_apply:
                state["restorableTransitionId"] = prior_restorable
            else:
                state["restorableTransitionId"] = None
            state["lastRestore"] = {
                "transitionId": transition["transitionId"],
                "themeId": transition.get("themeId"),
                "restoredToTheme": transition.get("previousActiveTheme"),
                "restoredAt": transition["restoredAt"],
                "status": transition["status"],
            }
            self._write_transition(roots, transition)
            self._write_state(roots, state)
            return {
                "command": "restore-previous",
                "ok": True,
                "status": transition["status"],
                "transitionId": transition["transitionId"],
                "themeId": transition.get("themeId"),
                "themeName": transition.get("themeName"),
                "activeTheme": transition.get("previousActiveTheme"),
                "restoredAt": transition["restoredAt"],
                "recoveryPoint": transition.get("recoveryPoint"),
                "domains": results,
                "message": "Previous theme state restored and verified.",
            }

        errors = [item.get("error") for item in results if not item.get("ok")]
        transition["status"] = "restore-failed"
        transition["restoreError"] = "; ".join(str(item) for item in errors if item)
        transition["restoreResults"] = results
        state = self._load_state(roots)
        state["pendingTransitionId"] = transition["transitionId"]
        self._write_transition(roots, transition)
        self._write_state(roots, state)
        return {
            "command": "restore-previous",
            "ok": False,
            "status": "restore-failed",
            "transitionId": transition["transitionId"],
            "themeId": transition.get("themeId"),
            "themeName": transition.get("themeName"),
            "activeTheme": state.get("activeTheme"),
            "recoveryPoint": transition.get("recoveryPoint"),
            "domains": results,
            "error": (
                "restoration is incomplete; recovery point and evidence preserved: "
                + "; ".join(str(item) for item in errors if item)
            ),
            "exitCode": 130 if interrupted else 1,
        }
