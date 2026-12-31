# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Portable KDE / Plasma settings domain (Milestone 8).

Manages a deliberately narrow subset of portable KWin and Plasma settings
(native KWin window motion/effect flags and supported effect options,
DarkForest-compatible decoration border/button keys, and the managed
DarkForest Plasma style selection) plus one original three-file KWin scripted
effect package for restrained window geometry and minimize/restore motion and a
minimal modified-upstream KWin Scale effect package for a close-only refinement
(GPL-2.0-or-later, opening path unchanged, license text bundled). No panels,
activities, hardware, wallpaper, fonts, or personal state are managed; the
Plasma Style assets are owned by kde-appearance.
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
SOURCE_DIR = REPO / "configurations/kde-plasma/resources"
MANIFEST_PATH = SOURCE_DIR / "manifest.json"
DEFAULT_STAGE_DIR = REPO / "build/kde-plasma-stage"
DOMAIN_ID = "kde-plasma"

KDE_PLASMA_CAPABILITIES = (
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
KDE_PLASMA_DESCRIPTOR = DomainDescriptor(
    id=DOMAIN_ID,
    name="KDE / Plasma Settings",
    description=(
        "Reviewed portable KWin/Plasma settings subset plus the original "
        "Dark Forest geometry/minimize effect and close-refined Scale override"
    ),
    capabilities=KDE_PLASMA_CAPABILITIES,
    expected_environment="Linux + KDE Plasma 6 (KWin 6.8+)",
)

EXPECTED_SETTINGS = {
    ('kwinrc', 'Plugins', 'scaleEnabled'): 'true',
    ('kwinrc', 'Plugins', 'glideEnabled'): 'false',
    ('kwinrc', 'Plugins', 'squashEnabled'): 'false',
    ('kwinrc', 'Plugins', 'magiclampEnabled'): 'false',
    ('kwinrc', 'Plugins', 'darkforestgeometryEnabled'): 'true',
    ('kwinrc', 'Plugins', 'maximizeEnabled'): 'true',
    ('kwinrc', 'Plugins', 'fullscreenEnabled'): 'true',
    ('kwinrc', 'Plugins', 'slideEnabled'): 'true',
    ('kwinrc', 'Plugins', 'slidingpopupsEnabled'): 'true',
    ('kwinrc', 'Plugins', 'fadingpopupsEnabled'): 'true',
    ('kwinrc', 'Plugins', 'wobblywindowsEnabled'): 'false',
    ('kwinrc', 'Effect-scale', 'Duration'): '200',
    ('kwinrc', 'Effect-scale', 'CloseDuration'): '180',
    ('kwinrc', 'Effect-scale', 'InScale'): '0.94',
    ('kwinrc', 'Effect-scale', 'OutScale'): '0.975',
    ('kwinrc', 'Effect-darkforestgeometry', 'Duration'): '220',
    ('kwinrc', 'Effect-slide', 'HorizontalGap'): '0',
    ('kwinrc', 'Effect-slide', 'VerticalGap'): '0',
    ('kwinrc', 'Effect-slide', 'SlideBackground'): 'true',
    ('kwinrc', 'org.kde.kdecoration2', 'BorderSize'): 'Tiny',
    ('kwinrc', 'org.kde.kdecoration2', 'BorderSizeAuto'): 'false',
    ('kwinrc', 'org.kde.kdecoration2', 'ButtonsOnLeft'): '',
    ('kwinrc', 'org.kde.kdecoration2', 'ButtonsOnRight'): 'IAX',
    ('plasmarc', 'Theme', 'name'): 'DarkForest',
}
ALLOWED_CONFIG_FILES = {"kwinrc", "plasmarc"}
EXPECTED_PREREQUISITES = {
    "kwin": "kwin",
    "plasma-workspace": "plasma-workspace",
    "libplasma": "libplasma",
}


def validate_manifest(manifest: dict) -> None:
    if manifest.get("license") != "MIT":
        raise resources.ResourceLifecycleError(
            "kde-plasma manifest must declare repository MIT licensing"
        )
    provenance = manifest.get("provenance")
    if not isinstance(provenance, dict) or not provenance.get("summary"):
        raise resources.ResourceLifecycleError(
            "kde-plasma manifest provenance summary is required"
        )
    if resources.normalize_owned_directories(manifest.get("ownedDirectories")) != []:
        raise resources.ResourceLifecycleError(
            "kde-plasma manifest must not claim owned directories"
        )
    if manifest.get("sources") or manifest.get("generatedFiles") or manifest.get("symlinks"):
        raise resources.ResourceLifecycleError(
            "kde-plasma manifest must not declare build sources, generated files or symlinks"
        )
    geometry_origin = "original-dark-forest-project-asset"
    scale_origin = "dark-forest-modified-upstream-kwin-6.8.4"
    license_origin = "upstream-kde-gpl-2.0-or-later-license-text"
    expected_files = {
        "effects/darkforestgeometry/metadata.json": (
            "kwin/effects/darkforestgeometry/metadata.json", geometry_origin, "MIT"
        ),
        "effects/darkforestgeometry/contents/config/main.xml": (
            "kwin/effects/darkforestgeometry/contents/config/main.xml", geometry_origin, "MIT"
        ),
        "effects/darkforestgeometry/contents/code/main.js": (
            "kwin/effects/darkforestgeometry/contents/code/main.js", geometry_origin, "MIT"
        ),
        "effects/scale/metadata.json": (
            "kwin/effects/scale/metadata.json", scale_origin, "GPL-2.0-or-later"
        ),
        "effects/scale/contents/config/main.xml": (
            "kwin/effects/scale/contents/config/main.xml", scale_origin, "GPL-2.0-or-later"
        ),
        "effects/scale/contents/ui/config.ui": (
            "kwin/effects/scale/contents/ui/config.ui", scale_origin, "GPL-2.0-or-later"
        ),
        "effects/scale/contents/code/main.js": (
            "kwin/effects/scale/contents/code/main.js", scale_origin, "GPL-2.0-or-later"
        ),
        "effects/scale/LICENSE": (
            "kwin/effects/scale/LICENSE", license_origin, "GPL-2.0-or-later"
        ),
    }
    files = manifest.get("files", [])
    if not isinstance(files, list) or len(files) != len(expected_files):
        raise resources.ResourceLifecycleError(
            "kde-plasma manifest must manage exactly the eight reviewed effect files"
        )
    seen_sources = set()
    for entry in files:
        if not isinstance(entry, dict):
            raise resources.ResourceLifecycleError("kde-plasma file entry must be an object")
        source = entry.get("source")
        expected = expected_files.get(source)
        if expected is None or expected[0] != entry.get("target"):
            raise resources.ResourceLifecycleError(
                f"unapproved kde-plasma managed effect file mapping: {source} -> {entry.get('target')}"
            )
        seen_sources.add(source)
        if entry.get("mode") != "0644":
            raise resources.ResourceLifecycleError(
                f"kde-plasma effect file must use mode 0644: {source}"
            )
        if entry.get("origin") != expected[1]:
            raise resources.ResourceLifecycleError(
                f"kde-plasma effect file has an unapproved origin: {source}"
            )
        if entry.get("license") != expected[2]:
            raise resources.ResourceLifecycleError(
                f"kde-plasma effect file has an unapproved license: {source}"
            )
        for key in ("role", "licenseEvidence"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise resources.ResourceLifecycleError(
                    f"missing kde-plasma effect file metadata {key}: {source}"
                )
    if seen_sources != set(expected_files):
        raise resources.ResourceLifecycleError(
            "kde-plasma manifest effect file set is incomplete"
        )
    settings = resources.normalize_settings(manifest.get("settings"))
    actual_settings = {
        (entry["configFile"], entry["group"], entry["key"]): entry["value"]
        for entry in settings
    }
    if actual_settings != EXPECTED_SETTINGS:
        raise resources.ResourceLifecycleError(
            "kde-plasma manifest settings differ from the approved portable key selection"
        )
    raw_by_id = {
        (item.get("configFile"), item.get("group"), item.get("key")): item
        for item in manifest.get("settings", [])
        if isinstance(item, dict)
    }
    for entry in settings:
        if entry["configFile"] not in ALLOWED_CONFIG_FILES:
            raise resources.ResourceLifecycleError(
                f"unapproved KDE config file in manifest: {entry['configFile']}"
            )
        raw = raw_by_id.get((entry["configFile"], entry["group"], entry["key"]))
        if raw is None:
            raise resources.ResourceLifecycleError("malformed setting metadata")
        for key in ("role", "origin", "license"):
            if not isinstance(raw.get(key), str) or not raw[key]:
                raise resources.ResourceLifecycleError(
                    f"missing setting metadata {key} for {entry['group']}/{entry['key']}"
                )
        if raw.get("origin") != "reviewed-portable-kde-plasma-preference":
            raise resources.ResourceLifecycleError(
                f"setting must be classified as reviewed portable preference: {entry['key']}"
            )
        if raw.get("license") != "MIT":
            raise resources.ResourceLifecycleError(
                f"manifest setting metadata must declare MIT: {entry['key']}"
            )
    prerequisites = manifest.get("prerequisites", [])
    actual_prerequisites = {
        item.get("id"): item.get("identifier")
        for item in prerequisites
        if isinstance(item, dict)
    }
    if actual_prerequisites != EXPECTED_PREREQUISITES:
        raise resources.ResourceLifecycleError(
            "kde-plasma prerequisites must match the reviewed KWin/Plasma components"
        )
    for item in prerequisites:
        for key in ("kind", "package", "observedVersion", "upstream", "license", "purpose"):
            if not isinstance(item.get(key), str) or not item[key]:
                raise resources.ResourceLifecycleError(
                    f"missing prerequisite metadata {key}: {item.get('id')}"
                )
        if item.get("package") != item.get("id"):
            raise resources.ResourceLifecycleError(
                f"prerequisite package/id mismatch: {item.get('id')}"
            )
        if item.get("bundled") is not False or item.get("managedAssets") is not False:
            raise resources.ResourceLifecycleError(
                f"external prerequisite must not be bundled or asset-managed: {item.get('id')}"
            )
        if item.get("license") != "LGPL-2.0-or-later":
            raise resources.ResourceLifecycleError(
                f"external prerequisite must retain LGPL-2.0-or-later metadata: {item.get('id')}"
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
        "ownedDirectories": [],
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


class KdePlasmaDomain(DomainAdapter):
    descriptor = KDE_PLASMA_DESCRIPTOR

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
                f"KDE/Plasma source manifest is unavailable or invalid: {exc}"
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
            summary = "Interrupted KDE/Plasma settings operation requires recovery"
        elif lifecycle_state == "managed-ok":
            status = DomainStatus.INSTALLED
            summary = "Managed KDE/Plasma settings verified"
        elif lifecycle_state == "not-installed":
            status = DomainStatus.SUPPORTED
            summary = "Supported and ready to install; no managed or unmanaged settings detected"
        elif lifecycle_state == "unmanaged-existing":
            status = DomainStatus.UNMANAGED
            summary = "Existing unmanaged KDE/Plasma settings detected"
        elif lifecycle_state == "managed-degraded":
            status = DomainStatus.INCOMPLETE
            summary = "Managed KDE/Plasma settings are incomplete or degraded"
        elif lifecycle_state == "invalid-installation-metadata":
            status = DomainStatus.INCOMPLETE
            summary = "Installation metadata is invalid; inspection is incomplete"
        else:
            status = DomainStatus.INCOMPLETE
            summary = "KDE/Plasma settings state is not fully recognized"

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
                "kde-plasma uses its canonical ownership manifest; "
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
                        "no managed KDE/Plasma settings installation found to back up"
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
                f"KDE/Plasma settings domain does not implement command: {command}"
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
