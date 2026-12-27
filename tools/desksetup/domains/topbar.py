# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Top Bar management domain backed by the existing lifecycle tool."""

from __future__ import annotations

from types import SimpleNamespace

from .base import (
    DomainAdapter,
    DomainDescriptor,
    DomainOperationError,
    DomainStatus,
    DomainStatusReport,
    DomainUnavailableError,
    OperationRequest,
)

TOP_BAR_CAPABILITIES = (
    "status",
    "build",
    "validate",
    "install",
    "update",
    "backup",
    "verify",
    "restore",
    "recover",
)
TOP_BAR_DESCRIPTOR = DomainDescriptor(
    id="topbar",
    name="Dark Forest Top Bar",
    description="Dark Forest Plasma Top Bar applets and shared styles",
    capabilities=TOP_BAR_CAPABILITIES,
    expected_environment="Linux + KDE Plasma 6",
)


def _format_state(value: object) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


class TopBarDomain(DomainAdapter):
    """Thin adapter around tools/topbar/lifecycle.py without copying logic."""

    descriptor = TOP_BAR_DESCRIPTOR

    @staticmethod
    def _lifecycle():
        try:
            from tools.topbar import lifecycle
        except Exception as exc:  # pragma: no cover - defensive import guard
            raise DomainUnavailableError(
                f"Top Bar lifecycle module could not be loaded: {exc}"
            ) from exc
        return lifecycle

    def preflight(self, request: OperationRequest) -> None:
        self._lifecycle()

    def status(self, request: OperationRequest) -> DomainStatusReport:
        lifecycle = self._lifecycle()
        state_dir = request.state_dir_for(self.descriptor.id)
        stage_dir = (
            request.stage_dir
            if request.stage_dir is not None
            else lifecycle.DEFAULT_STAGE_DIR
        )
        try:
            raw = lifecycle.status_report(request.target_root, state_dir, stage_dir)
        except (lifecycle.LifecycleError, lifecycle.staging.PipelineError) as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(
                f"filesystem operation failed: {exc}"
            ) from exc

        lifecycle_state = raw.get("state", "unknown")
        pending = bool(raw.get("interruptedDeployment"))
        if pending:
            status = DomainStatus.INCOMPLETE
            summary = "Interrupted deployment requires recovery"
        elif lifecycle_state == "managed-ok":
            status = DomainStatus.INSTALLED
            summary = "Managed installation verified"
        elif lifecycle_state == "not-installed":
            status = DomainStatus.SUPPORTED
            summary = "Supported and ready to install; no managed installation detected"
        elif lifecycle_state == "unmanaged-existing":
            status = DomainStatus.UNMANAGED
            summary = "Existing unmanaged Top Bar files detected"
        elif lifecycle_state == "managed-degraded":
            status = DomainStatus.INCOMPLETE
            summary = "Managed installation is incomplete or degraded"
        elif lifecycle_state == "invalid-installation-metadata":
            status = DomainStatus.INCOMPLETE
            summary = "Installation metadata is invalid; inspection is incomplete"
        else:
            status = DomainStatus.INCOMPLETE
            summary = "Domain state is not fully recognized"

        installation = raw.get("installation") or {}
        verification = raw.get("verification")
        verification_summary = None
        if verification is not None:
            verification_summary = {
                key: verification.get(key)
                for key in ("ok", "checkedFiles", "okFiles", "missing", "modified")
            }
        staged = raw.get("staged")
        panel = raw.get("panelIntegration") or {}
        details = {
            "lifecycleState": lifecycle_state,
            "targetRoot": raw.get("targetRoot"),
            "stateDir": raw.get("stateDir"),
            "stageDir": str(stage_dir),
            "managed": bool(installation.get("managed")),
            "managedFiles": installation.get("fileCount", 0),
            "packageDigest": installation.get("packageDigest"),
            "verification": verification_summary,
            "unmanagedFiles": raw.get("unmanagedFiles", []),
            "updateAvailable": bool(raw.get("updateAvailable")),
            "pendingRecovery": pending,
            "pendingTransactions": len(raw.get("pendingTransactions", [])),
            "backupCount": len(raw.get("backups", [])),
            "staged": staged,
            "panelIntegration": {
                "automaticPanelEditingSupported": bool(
                    panel.get("automaticPanelEditingSupported", False)
                ),
                "requiresExplicitUserAuthorization": bool(
                    panel.get("requiresExplicitUserAuthorization", True)
                ),
                "documentedIn": panel.get("documentedIn"),
            },
        }
        return DomainStatusReport(
            descriptor=self.descriptor,
            status=status,
            summary=summary,
            details=details,
        )

    def execute(
        self, command: str, request: OperationRequest
    ) -> tuple[dict, int]:
        lifecycle = self._lifecycle()
        state_dir = request.state_dir_for(self.descriptor.id)
        stage_dir = (
            request.stage_dir
            if request.stage_dir is not None
            else lifecycle.DEFAULT_STAGE_DIR
        )
        source_dir = (
            request.source_dir
            if request.source_dir is not None
            else lifecycle.DEFAULT_SOURCE_DIR
        )
        inventory = (
            request.inventory
            if request.inventory is not None
            else lifecycle.DEFAULT_INVENTORY
        )
        try:
            if command in {"build", "validate"}:
                args = SimpleNamespace(
                    stage_dir=stage_dir,
                    source_dir=source_dir,
                    inventory=inventory,
                )
                return lifecycle.cmd_build_validate(args, command)
            if command in {"install", "update"}:
                args = SimpleNamespace(
                    stage_dir=stage_dir,
                    source_dir=source_dir,
                    inventory=inventory,
                    target_root=request.target_root,
                    state_dir=state_dir,
                    adopt_existing=request.adopt_existing,
                    dry_run=request.dry_run,
                    use_existing_stage=request.use_existing_stage,
                )
                return lifecycle.cmd_install_update(args, command)
            if command == "backup":
                args = SimpleNamespace(
                    target_root=request.target_root,
                    state_dir=state_dir,
                    label=request.label,
                )
                return lifecycle.cmd_backup(args)
            if command == "restore":
                if request.backup is None:
                    raise DomainOperationError(
                        "restore requires a backup directory (--backup PATH)"
                    )
                args = SimpleNamespace(
                    target_root=request.target_root,
                    state_dir=state_dir,
                    backup=request.backup,
                    dry_run=request.dry_run,
                )
                return lifecycle.cmd_restore(args)
            if command == "verify":
                args = SimpleNamespace(
                    target_root=request.target_root,
                    state_dir=state_dir,
                    backup=request.backup,
                )
                return lifecycle.cmd_verify(args)
            if command == "recover":
                args = SimpleNamespace(
                    target_root=request.target_root,
                    state_dir=state_dir,
                    dry_run=request.dry_run,
                )
                return lifecycle.cmd_recover(args)
            raise DomainOperationError(
                f"Top Bar domain does not implement command: {command}"
            )
        except DomainOperationError:
            raise
        except (lifecycle.LifecycleError, lifecycle.staging.PipelineError) as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(
                f"filesystem operation failed: {exc}"
            ) from exc

    def snapshot_prechange(self, request: OperationRequest, *, label: str) -> dict:
        lifecycle = self._lifecycle()
        state_dir = request.state_dir_for(self.descriptor.id)
        stage_dir = (
            request.stage_dir
            if request.stage_dir is not None
            else lifecycle.DEFAULT_STAGE_DIR
        )
        source_dir = (
            request.source_dir
            if request.source_dir is not None
            else lifecycle.DEFAULT_SOURCE_DIR
        )
        inventory = (
            request.inventory
            if request.inventory is not None
            else lifecycle.DEFAULT_INVENTORY
        )
        try:
            manifest, _ = lifecycle.prepare_stage(
                stage_dir, source_dir, inventory, use_existing=True
            )
            installation = lifecycle.load_installation(state_dir)
            previous_paths = (
                {entry["path"] for entry in installation["files"]}
                if installation is not None
                else set()
            )
            paths = sorted(previous_paths | {entry["path"] for entry in manifest["files"]})
            backup_manifest, destination = lifecycle.create_backup(
                request.target_root,
                state_dir,
                installation,
                paths,
                label,
            )
            lifecycle.verify_backup(destination)
            entries = backup_manifest.get("entries", [])
            return {
                "domain": self.descriptor.id,
                "backupDir": str(destination),
                "format": backup_manifest.get("format"),
                "contentDigest": backup_manifest.get("contentDigest"),
                "entryCount": len(entries),
                "fileCount": len(entries),
                "settingCount": 0,
                "createdAt": backup_manifest.get("createdAt"),
                "label": backup_manifest.get("label"),
                "packageDigest": backup_manifest.get("packageDigest"),
            }
        except (lifecycle.LifecycleError, lifecycle.staging.PipelineError) as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(
                f"filesystem operation failed: {exc}"
            ) from exc

    def format_result(self, command: str, result: dict) -> list[str]:
        if command in {"build", "validate"}:
            stage = result.get("stage", {})
            return [
                f"COMMAND {result.get('command', command)}",
                (
                    f"STAGE path={stage.get('stageDir')} files={stage.get('fileCount')} "
                    f"generated={stage.get('generatedCount')} "
                    f"packageDigest={stage.get('packageDigest')}"
                ),
                f"MANIFEST {stage.get('manifestPath')}",
            ]
        if command == "backup":
            backup = result.get("backup", {})
            return [
                (
                    f"BACKUP destination={backup.get('destination')} "
                    f"entries={backup.get('entryCount')} "
                    f"packageDigest={backup.get('packageDigest')} "
                    f"verified={result.get('verified')}"
                )
            ]
        if command == "verify":
            lines = [f"VERIFY ok={result.get('ok')} kind={result.get('kind')}"]
            for key in (
                "checkedFiles",
                "okFiles",
                "missing",
                "modified",
                "backupDir",
                "entryCount",
                "contentDigest",
            ):
                if key in result:
                    lines.append(f"{key.upper()} {result[key]}")
            return lines

        lines = [f"COMMAND {result.get('command', command)}"]
        if result.get("dryRun") is not None:
            lines.append(f"DRY_RUN {_format_state(result.get('dryRun'))}")
        if result.get("backupDir"):
            lines.append(f"BACKUP_DIR {result['backupDir']}")
        target = result.get("targetRoot")
        if target:
            lines.append(f"TARGET {target}")
        if result.get("state"):
            lines.append(f"STATE {result['state']}")
        changes = result.get("changes")
        if changes:
            for key in ("create", "replace", "remove", "unchanged", "conflict"):
                paths = changes.get(key, [])
                lines.append(f"{key.upper()} {len(paths)}")
                for rel in paths:
                    lines.append(f"  {rel}")
        if result.get("preserved"):
            lines.append(f"PRESERVE_UNMANAGED {len(result['preserved'])}")
            for rel in result["preserved"]:
                lines.append(f"  {rel}")
        if result.get("backup"):
            backup = result["backup"]
            lines.append(
                f"BACKUP destination={backup.get('destination')} "
                f"created={backup.get('created')} required={backup.get('required')}"
            )
        if result.get("stateChange"):
            lines.append(f"STATE_CHANGE {result['stateChange']}")
        if result.get("panelIntegration"):
            panel = result["panelIntegration"]
            requires = panel.get(
                "requiresExplicitUserAuthorization",
                panel.get("requiresUserAuthorization"),
            )
            lines.append(
                f"PANEL_INTEGRATION "
                f"automatic={_format_state(panel.get('automaticPanelEditingSupported'))} "
                f"requiresAuthorization={_format_state(requires)}"
            )
        if result.get("verification"):
            verification = result["verification"]
            lines.append(
                f"VERIFICATION ok={verification.get('ok')} "
                f"checked={verification.get('checkedFiles')}"
            )
        if result.get("recovered") is not None:
            lines.append(f"RECOVERED {_format_state(result.get('recovered'))}")
        if result.get("conflicts"):
            lines.append(f"CONFLICTS {len(result['conflicts'])}")
        return lines
