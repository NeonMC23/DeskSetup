# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Dolphin configuration management domain (Milestone 6).

Manages a deliberately narrow, reviewed set of portable Dolphin resources:
the original Dark Forest QSS/icon assets and 24 explicit dolphinrc keys.
Bookmarks, sessions, per-directory metadata, launcher overrides, preview
plugins, MIME associations, and full live config copies are excluded.
"""

from __future__ import annotations

from pathlib import Path

from .. import managed_resources as resources
from ..platform_profile import default_config_root
from .base import (
    DomainAdapter,
    DomainDescriptor,
    DomainOperationError,
    DomainStatus,
    DomainStatusReport,
    DomainUnavailableError,
    OperationRequest,
)

REPO = Path(__file__).resolve().parents[3]
SOURCE_DIR = REPO / "configurations/dolphin/resources"
MANIFEST_PATH = SOURCE_DIR / "manifest.json"
DEFAULT_STAGE_DIR = REPO / "build/dolphin-stage"
DOMAIN_ID = "dolphin"

DOLPHIN_CAPABILITIES = (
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
DOLPHIN_DESCRIPTOR = DomainDescriptor(
    id=DOMAIN_ID,
    name="Dolphin Configuration",
    description=(
        "Reviewed portable Dolphin subset: Dark Forest QSS/icon assets and "
        "explicit dolphinrc display/view keys"
    ),
    capabilities=DOLPHIN_CAPABILITIES,
    expected_environment="Linux + KDE Plasma 6 + Dolphin",
)

EXPECTED_FILES = {
    "dolphin/forest.qss": {
        "source": "forest.qss",
        "root": "config",
        "mode": "0644",
    },
    "icons/hicolor/scalable/apps/dark-forest-dolphin.svg": {
        "source": "assets/dark-forest-dolphin.svg",
        "root": "data",
        "mode": "0644",
    },
    "desksetup/dolphin/dark-forest-dolphin": {
        "source": "bin/dark-forest-dolphin",
        "root": "data",
        "mode": "0755",
    },
    "applications/org.kde.dolphin.desktop": {
        "source": "applications/org.kde.dolphin.desktop",
        "root": "data",
        "mode": "0644",
    },
}
EXPECTED_SETTINGS = {
    ("General", "AlwaysShowTabBar"): "true",
    ("General", "LockPanels"): "false",
    ("General", "ShowCloseButtonOnTabs"): "true",
    ("General", "ShowFullPath"): "false",
    ("General", "ShowFullPathInTitlebar"): "false",
    ("General", "ShowToolTips"): "true",
    ("General", "TabStyle"): "AutoSize",
    ("ColumnsMode", "DynamicColumnWidth"): "true",
    ("ColumnsMode", "IconSize"): "22",
    ("ColumnsMode", "MaxVisibleColumns"): "4",
    ("ColumnsMode", "MinColumnWidth"): "300",
    ("ColumnsMode", "PreviewSize"): "48",
    ("CompactMode", "IconSize"): "22",
    ("CompactMode", "MaximumTextWidthIndex"): "2",
    ("CompactMode", "PreviewSize"): "48",
    ("DetailsMode", "IconSize"): "32",
    ("DetailsMode", "PreviewSize"): "32",
    ("DetailsMode", "RightPadding"): "0",
    ("IconsMode", "CompactSpacing"): "false",
    ("IconsMode", "IconSize"): "48",
    ("IconsMode", "MaximumTextLines"): "2",
    ("IconsMode", "PreviewSize"): "64",
    ("IconsMode", "TextWidthIndex"): "1",
    ("PlacesPanel", "IconSize"): "24",
}
EXPECTED_PREREQUISITES = {"dolphin-application": "dolphin"}


def validate_manifest(manifest: dict) -> None:
    if manifest.get("license") != "MIT":
        raise resources.ResourceLifecycleError(
            "Dolphin manifest must declare repository MIT licensing"
        )
    provenance = manifest.get("provenance")
    if not isinstance(provenance, dict) or not provenance.get("summary"):
        raise resources.ResourceLifecycleError(
            "Dolphin manifest provenance summary is required"
        )
    if resources.normalize_owned_directories(manifest.get("ownedDirectories")) != []:
        raise resources.ResourceLifecycleError(
            "Dolphin manifest must not claim broad owned directories"
        )
    files = manifest.get("files", [])
    targets = [entry.get("target") for entry in files if isinstance(entry, dict)]
    if len(files) != len(EXPECTED_FILES) or set(targets) != set(EXPECTED_FILES):
        raise resources.ResourceLifecycleError(
            "Dolphin manifest file targets differ from the approved activation scope"
        )
    for entry in files:
        target = entry.get("target")
        expected = EXPECTED_FILES[target]
        if entry.get("source") != expected["source"]:
            raise resources.ResourceLifecycleError(
                f"source/target mapping mismatch for {target}: {entry.get('source')}"
            )
        if resources.file_root(entry) != expected["root"]:
            raise resources.ResourceLifecycleError(
                f"target root mismatch for {target}: {resources.file_root(entry)}"
            )
        if expected["root"] == "config" and entry.get("root") != "config":
            raise resources.ResourceLifecycleError(
                "config-root Dolphin file must explicitly declare root=config"
            )
        if resources.validate_file_mode(entry.get("mode")) != expected.get("mode"):
            raise resources.ResourceLifecycleError(
                f"file mode mismatch for {target}: "
                f"expected {expected.get('mode')!r}, got {entry.get('mode')!r}"
            )
        for key in ("role", "origin", "license", "licenseEvidence"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise resources.ResourceLifecycleError(
                    f"missing ownership metadata {key} for {target}"
                )
        if entry.get("license") != "MIT":
            raise resources.ResourceLifecycleError(
                f"repository asset must declare MIT licensing: {target}"
            )
        if entry.get("origin") != "original-dark-forest-project-asset":
            raise resources.ResourceLifecycleError(
                f"Dolphin asset must be classified as original project asset: {target}"
            )
    settings = resources.normalize_settings(manifest.get("settings"))
    actual_settings = {
        (entry["group"], entry["key"]): entry["value"] for entry in settings
    }
    if actual_settings != EXPECTED_SETTINGS:
        raise resources.ResourceLifecycleError(
            "Dolphin manifest settings differ from the approved 24-key selection"
        )
    for entry in settings:
        if entry["configFile"] != "dolphinrc":
            raise resources.ResourceLifecycleError(
                f"unapproved Dolphin config file in manifest: {entry['configFile']}"
            )
        for key in ("role", "origin", "license"):
            raw = next(
                item
                for item in manifest["settings"]
                if item.get("group") == entry["group"]
                and item.get("key") == entry["key"]
            )
            if not isinstance(raw.get(key), str) or not raw[key]:
                raise resources.ResourceLifecycleError(
                    f"missing setting metadata {key} for {entry['group']}/{entry['key']}"
                )
    prerequisites = manifest.get("prerequisites", [])
    actual_prerequisites = {
        item.get("id"): item.get("identifier")
        for item in prerequisites
        if isinstance(item, dict)
    }
    if actual_prerequisites != EXPECTED_PREREQUISITES:
        raise resources.ResourceLifecycleError(
            "Dolphin prerequisites must match the reviewed external Dolphin application"
        )
    for item in prerequisites:
        for key in ("kind", "package", "upstream", "license", "purpose"):
            if not isinstance(item.get(key), str) or not item[key]:
                raise resources.ResourceLifecycleError(
                    f"missing prerequisite metadata {key}: {item.get('id')}"
                )
        if item.get("kind") != "external-application" or item.get("package") != "dolphin":
            raise resources.ResourceLifecycleError(
                "Dolphin prerequisite must describe the external Dolphin application"
            )
        if item.get("bundled") is not False or item.get("managedAssets") is not False:
            raise resources.ResourceLifecycleError(
                "external Dolphin application must not be bundled or asset-managed"
            )
        if item.get("license") == "MIT":
            raise resources.ResourceLifecycleError(
                "external Dolphin application must retain its own license metadata"
            )


def _expected_manifest_brief(source_dir: Path = SOURCE_DIR) -> dict:
    manifest, _ = resources.load_source_manifest(
        source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
    )
    files = []
    for entry in sorted(manifest["files"], key=lambda item: item["target"]):
        item = {
            "path": entry["target"],
            "sha256": entry["sha256"],
            "size": entry["size"],
        }
        item.update(resources.file_root_fields(entry))
        item.update(resources.file_mode_fields(entry))
        files.append(item)
    return {
        "files": files,
        "settings": resources.normalize_settings(manifest.get("settings")),
        "ownedDirectories": resources.normalize_owned_directories(
            manifest.get("ownedDirectories")
        ),
        "prerequisites": manifest.get("prerequisites", []),
    }


def _prerequisites_summary(source_dir: Path = SOURCE_DIR) -> list[dict]:
    manifest, _ = resources.load_source_manifest(
        source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
    )
    return [
        {
            "id": item["id"],
            "identifier": item["identifier"],
            "package": item["package"],
            "license": item["license"],
            "bundled": item["bundled"],
            "managedAssets": item["managedAssets"],
        }
        for item in manifest.get("prerequisites", [])
    ]


class DolphinDomain(DomainAdapter):
    descriptor = DOLPHIN_DESCRIPTOR

    @staticmethod
    def _source_dir(request: OperationRequest) -> Path:
        return request.resource_dir if request.resource_dir is not None else SOURCE_DIR

    def preflight(self, request: OperationRequest) -> None:
        source_dir = self._source_dir(request)
        try:
            manifest, manifest_path = resources.load_source_manifest(
                source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
            )
            resources.validate_source_tree(source_dir, manifest, manifest_path)
        except resources.ResourceLifecycleError as exc:
            raise DomainUnavailableError(
                f"Dolphin source manifest is unavailable or invalid: {exc}"
            ) from exc

    @staticmethod
    def _config_root(request: OperationRequest) -> Path:
        return (
            request.config_root
            if request.config_root is not None
            else default_config_root()
        )

    def _stage_dir(self, request: OperationRequest) -> Path:
        return (
            request.stage_dir
            if request.stage_dir is not None
            else DEFAULT_STAGE_DIR
        )

    def status(self, request: OperationRequest) -> DomainStatusReport:
        source_dir = self._source_dir(request)
        try:
            expected = _expected_manifest_brief(source_dir)
            raw = resources.status_report(
                request.target_root,
                self._config_root(request),
                request.state_dir_for(DOMAIN_ID),
                self._stage_dir(request),
                domain_id=DOMAIN_ID,
                expected_manifest=expected,
            )
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(f"filesystem operation failed: {exc}") from exc

        lifecycle_state = raw["state"]
        pending = bool(raw.get("interruptedDeployment"))
        if pending:
            status = DomainStatus.INCOMPLETE
            summary = "Interrupted Dolphin operation requires recovery"
        elif lifecycle_state == "managed-ok":
            status = DomainStatus.INSTALLED
            summary = "Managed Dolphin resources verified"
        elif lifecycle_state == "not-installed":
            status = DomainStatus.SUPPORTED
            summary = "Supported and ready to install; no managed or unmanaged resources detected"
        elif lifecycle_state == "unmanaged-existing":
            status = DomainStatus.UNMANAGED
            summary = "Existing unmanaged Dolphin files or selection keys detected"
        elif lifecycle_state == "managed-degraded":
            status = DomainStatus.INCOMPLETE
            summary = "Managed Dolphin state is incomplete or degraded"
        elif lifecycle_state == "invalid-installation-metadata":
            status = DomainStatus.INCOMPLETE
            summary = "Installation metadata is invalid; inspection is incomplete"
        else:
            status = DomainStatus.INCOMPLETE
            summary = "Dolphin state is not fully recognized"

        installation = raw.get("installation") or {}
        verification = raw.get("verification")
        verification_summary = None
        if verification is not None:
            verification_summary = {
                key: verification.get(key)
                for key in (
                    "ok",
                    "checkedFiles",
                    "okFiles",
                    "missing",
                    "modified",
                    "checkedSettings",
                    "okSettings",
                    "missingSettings",
                    "modifiedSettings",
                )
            }
        details = {
            "lifecycleState": lifecycle_state,
            "targetRoot": raw.get("targetRoot"),
            "configRoot": raw.get("configRoot"),
            "stateDir": raw.get("stateDir"),
            "stageDir": raw.get("stageDir"),
            "managed": bool(installation.get("managed")),
            "managedFiles": installation.get("fileCount", 0),
            "managedSettings": installation.get("settingCount", 0),
            "packageDigest": installation.get("packageDigest"),
            "verification": verification_summary,
            "unmanagedFiles": raw.get("unmanagedFiles", []),
            "unmanagedSettings": raw.get("unmanagedSettings", []),
            "updateAvailable": bool(raw.get("updateAvailable")),
            "pendingRecovery": pending,
            "pendingTransactions": len(raw.get("pendingTransactions", [])),
            "backupCount": len(raw.get("backups", [])),
            "staged": raw.get("staged"),
            "externalPrerequisites": _prerequisites_summary(source_dir),
            "runtimeActivationSupported": False,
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
        if request.source_dir is not None or request.inventory is not None:
            raise DomainOperationError(
                "dolphin uses its canonical ownership manifest; "
                "--source-dir/--inventory overrides are Top Bar-only"
            )
        target_root = request.target_root
        config_root = self._config_root(request)
        state_dir = request.state_dir_for(DOMAIN_ID)
        stage_dir = self._stage_dir(request)
        source_dir = self._source_dir(request)
        manifest_path = source_dir / "manifest.json"
        try:
            if command in {"build", "validate"}:
                stage_manifest, manifest_file = resources.prepare_stage(
                    source_dir,
                    manifest_path,
                    stage_dir,
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=(command == "validate"),
                    validator=validate_manifest,
                )
                result = {
                    "command": command,
                    "dryRun": False,
                    "domain": DOMAIN_ID,
                    "stage": {
                        "stageDir": str(stage_dir.resolve()),
                        "manifestPath": str(manifest_file),
                        "manifestSha256": resources.sha256_file(manifest_file),
                        "packageDigest": stage_manifest["packageDigest"],
                        "fileCount": len(stage_manifest["files"]),
                        "settingCount": len(stage_manifest["settings"]),
                        "sourceManifest": stage_manifest["sourceManifest"],
                    },
                }
                return result, 0
            if command in {"install", "update"}:
                stage_manifest, _ = resources.prepare_stage(
                    source_dir,
                    manifest_path,
                    stage_dir,
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=request.use_existing_stage,
                    validator=validate_manifest,
                )
                plan = resources.plan_install(
                    target_root,
                    config_root,
                    state_dir,
                    stage_dir,
                    stage_manifest,
                    domain_id=DOMAIN_ID,
                    mode=command,
                    adopt_existing=request.adopt_existing,
                    dry_run=request.dry_run,
                )
                if request.dry_run:
                    return plan, 0
                if plan["conflicts"]:
                    details = "; ".join(
                        f"{item['path']}: {item['reason']}"
                        for item in plan["conflicts"]
                    )
                    raise DomainOperationError(
                        "deployment blocked by conflicts: " + details
                    )
                return resources.apply_install_plan(
                    plan, stage_manifest, domain_id=DOMAIN_ID
                ), 0
            if command == "backup":
                installation = resources.load_installation(state_dir, DOMAIN_ID)
                if installation is None:
                    raise DomainOperationError(
                        "no managed Dolphin installation found to back up"
                    )
                resources.verify_installation_or_raise(
                    target_root, config_root, state_dir, DOMAIN_ID
                )
                label = request.label or "backup"
                backup_manifest, destination = resources.create_backup(
                    target_root,
                    config_root,
                    state_dir,
                    domain_id=DOMAIN_ID,
                    previous_installation=installation,
                    files=installation["files"],
                    settings=installation["settings"],
                    owned_directories=installation.get("ownedDirectories", []),
                    label=label,
                )
                resources.verify_backup(destination, domain_id=DOMAIN_ID)
                return {
                    "command": "backup",
                    "domain": DOMAIN_ID,
                    "targetRoot": str(target_root.resolve()),
                    "configRoot": str(config_root.resolve()),
                    "stateDir": str(state_dir.resolve()),
                    "backup": {
                        "destination": str(destination),
                        "created": True,
                        "entryCount": len(backup_manifest.get("entries", [])),
                        "fileCount": len(installation["files"]),
                        "settingCount": len(installation["settings"]),
                        "packageDigest": backup_manifest.get("packageDigest"),
                        "contentDigest": backup_manifest.get("contentDigest"),
                        "label": backup_manifest.get("label"),
                        "createdAt": backup_manifest.get("createdAt"),
                    },
                    "verified": True,
                }, 0
            if command == "restore":
                if request.backup is None:
                    raise DomainOperationError(
                        "restore requires a backup directory (--backup PATH)"
                    )
                return resources.restore_backup(
                    request.backup,
                    target_root,
                    config_root,
                    state_dir,
                    dry_run=request.dry_run,
                    domain_id=DOMAIN_ID,
                ), 0
            if command == "verify":
                if request.backup is not None:
                    manifest, backup_dir = resources.verify_backup(
                        request.backup, domain_id=DOMAIN_ID
                    )
                    entries = manifest.get("entries", [])
                    return {
                        "command": "verify",
                        "domain": DOMAIN_ID,
                        "kind": "backup",
                        "ok": True,
                        "backupDir": str(backup_dir),
                        "entryCount": len(entries),
                        "fileCount": sum(
                            1 for item in entries if item.get("kind") == "file"
                        ),
                        "settingCount": sum(
                            1 for item in entries if item.get("kind") == "setting"
                        ),
                        "packageDigest": manifest.get("packageDigest"),
                        "contentDigest": manifest.get("contentDigest"),
                    }, 0
                report = resources.verify_installation_report(
                    target_root.resolve(),
                    config_root.resolve(),
                    state_dir.resolve(),
                    DOMAIN_ID,
                )
                result = {
                    "command": "verify",
                    "domain": DOMAIN_ID,
                    "kind": "installation",
                    **report,
                }
                return result, 0 if report["ok"] else 1
            if command == "recover":
                return resources.recover_pending(
                    target_root,
                    config_root,
                    state_dir,
                    dry_run=request.dry_run,
                    domain_id=DOMAIN_ID,
                ), 0
            raise DomainOperationError(
                f"Dolphin domain does not implement command: {command}"
            )
        except DomainOperationError:
            raise
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(
                f"filesystem operation failed: {exc}"
            ) from exc

    def snapshot_prechange(self, request: OperationRequest, *, label: str) -> dict:
        source_dir = self._source_dir(request)
        manifest_path = source_dir / "manifest.json"
        state_dir = request.state_dir_for(DOMAIN_ID)
        stage_dir = self._stage_dir(request)
        try:
            stage_manifest, _ = resources.prepare_stage(
                source_dir,
                manifest_path,
                stage_dir,
                DOMAIN_ID,
                repo_root=REPO,
                use_existing=True,
                validator=validate_manifest,
            )
            return resources.create_prechange_snapshot(
                request.target_root,
                self._config_root(request),
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id=DOMAIN_ID,
                label=label,
            )
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc

    def format_result(self, command: str, result: dict) -> list[str]:
        if command in {"build", "validate"}:
            stage = result.get("stage", {})
            return [
                f"COMMAND {result.get('command', command)}",
                (
                    f"STAGE path={stage.get('stageDir')} "
                    f"files={stage.get('fileCount')} "
                    f"settings={stage.get('settingCount')} "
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
                    f"files={backup.get('fileCount')} "
                    f"settings={backup.get('settingCount')} "
                    f"packageDigest={backup.get('packageDigest')} "
                    f"verified={result.get('verified')}"
                )
            ]
        if command == "verify":
            lines = [
                f"VERIFY ok={result.get('ok')} kind={result.get('kind')} "
                f"domain={result.get('domain')}"
            ]
            for key in (
                "checkedFiles",
                "okFiles",
                "missing",
                "modified",
                "checkedSettings",
                "okSettings",
                "missingSettings",
                "modifiedSettings",
                "backupDir",
                "entryCount",
                "contentDigest",
            ):
                if key in result:
                    lines.append(f"{key.upper()} {result[key]}")
            return lines

        lines = [f"COMMAND {result.get('command', command)}"]
        if result.get("dryRun") is not None:
            lines.append(f"DRY_RUN {'yes' if result.get('dryRun') else 'no'}")
        if result.get("targetRoot"):
            lines.append(f"TARGET {result['targetRoot']}")
        if result.get("configRoot"):
            lines.append(f"CONFIG_ROOT {result['configRoot']}")
        if result.get("state"):
            lines.append(f"STATE {result['state']}")
        changes = result.get("changes")
        if changes:
            for key in ("create", "replace", "remove", "unchanged", "conflict"):
                items = changes.get(key, [])
                lines.append(f"{key.upper()} {len(items)}")
                for item_id in items:
                    lines.append(f"  {item_id}")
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
        if result.get("verification"):
            verification = result["verification"]
            lines.append(
                f"VERIFICATION ok={verification.get('ok')} "
                f"checkedFiles={verification.get('checkedFiles')} "
                f"checkedSettings={verification.get('checkedSettings')}"
            )
        if result.get("recovered") is not None:
            lines.append(
                f"RECOVERED {'yes' if result.get('recovered') else 'no'}"
            )
        if result.get("conflicts"):
            lines.append(f"CONFLICTS {len(result['conflicts'])}")
        return lines
