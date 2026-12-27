# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Dark Forest dock domain (Milestone 9).

Manages exactly two generated, explicitly owned resources: a user-local build
of the native Plasma Task Manager plugin with embedded Dark Forest QML, and a
scoped systemd drop-in for plasma-plasmashell.service. Panel layout, applet
configuration, launcher lists, and the built-in Task Manager plugin directory
remain outside domain ownership.
"""

from __future__ import annotations

import json
from pathlib import Path

from .. import managed_resources as resources
from ..platform_profile import default_config_root, default_lib_root
from . import dock_build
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
SOURCE_DIR = REPO / "configurations/dock/resources"
MANIFEST_PATH = SOURCE_DIR / "manifest.json"
DEFAULT_STAGE_DIR = REPO / "build/dock-stage"
DOMAIN_ID = "dock"

DOCK_CAPABILITIES = (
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
DOCK_DESCRIPTOR = DomainDescriptor(
    id=DOMAIN_ID,
    name="Dark Forest Dock",
    description=(
        "Dark Forest dock QML embedded in a user-local native Plasma Task "
        "Manager plugin with a scoped systemd activation drop-in"
    ),
    capabilities=DOCK_CAPABILITIES,
    expected_environment="Linux + KDE Plasma 6.8.4 + Qt 6.12.x + KF6 6.33.x",
)

EXPECTED_GENERATED = {
    dock_build.PLUGIN_RELATIVE_PATH: {
        "root": "lib",
        "mode": "0755",
        "generator": "plasma-taskmanager-plugin",
        "origin": "derived-from-upstream-kde-plasma-6.8.4-with-dark-forest-qml",
        "license": "GPL-2.0-or-later",
    },
    dock_build.DROPIN_RELATIVE_PATH: {
        "root": "config",
        "mode": "0644",
        "generator": "systemd-dropin",
        "origin": "original-dark-forest-project-asset",
        "license": "MIT",
    },
}
EXPECTED_PREREQUISITES = {
    "plasma-desktop": "plasma-desktop",
    "plasma-workspace": "plasma-workspace",
    "kwin": "kwin",
    "libplasma": "libplasma",
    "qt6-base": "Qt6Core",
    "qt6-declarative": "Qt6Qml",
    "kf6": "KF6CoreAddons",
}
REQUIRED_MODIFIED_SOURCES = {
    "qml/main.qml",
    "qml/Task.qml",
    "qml/ConfigAppearance.qml",
    "plugin/main.xml",
    "plugin/CMakeLists.txt",
}
REQUIRED_UPSTREAM_CPP = {
    "plugin/backend.cpp",
    "plugin/backend.h",
    "plugin/smartlauncherbackend.cpp",
    "plugin/smartlauncherbackend.h",
    "plugin/smartlauncheritem.cpp",
    "plugin/smartlauncheritem.h",
}
ALLOWED_ORIGINS = {
    "original-dark-forest-project-asset",
    "dark-forest-modified-upstream-kde-plasma-6.8.4",
    "upstream-kde-plasma-6.8.4",
    "upstream-kde-plasma-6.8.4-license-text",
    "upstream-extra-cmake-modules",
}
ALLOWED_LICENSES = {
    "MIT",
    "GPL-2.0-or-later",
    "LGPL-2.0-or-later",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "CC0-1.0",
}
DISALLOWED_SUFFIXES = (".so", ".moc", ".o", ".a", ".pyc", ".pyo", ".qmlc", ".jsc")
SYSTEM_UNIT_PATHS = (
    Path("/usr/lib/systemd/user/plasma-plasmashell.service"),
    Path("/etc/systemd/user/plasma-plasmashell.service"),
)
PACKAGE_NAME = "DeskSetup Dock"


def _source_map(manifest: dict) -> dict[str, dict]:
    return {
        entry.get("path"): entry
        for entry in manifest.get("sources", [])
        if isinstance(entry, dict)
    }


def validate_manifest(manifest: dict) -> None:
    if manifest.get("license") != "MIT":
        raise resources.ResourceLifecycleError(
            "dock manifest must declare repository MIT licensing for original content"
        )
    provenance = manifest.get("provenance")
    if not isinstance(provenance, dict) or not provenance.get("summary"):
        raise resources.ResourceLifecycleError("dock manifest provenance summary is required")
    if manifest.get("files") != []:
        raise resources.ResourceLifecycleError("dock domain manages generated files only")
    if resources.normalize_settings(manifest.get("settings")) != []:
        raise resources.ResourceLifecycleError("dock domain must not manage config keys")
    if resources.normalize_owned_directories(manifest.get("ownedDirectories")) != []:
        raise resources.ResourceLifecycleError("dock manifest must not claim owned directories")

    generated = manifest.get("generatedFiles", [])
    if not isinstance(generated, list) or len(generated) != len(EXPECTED_GENERATED):
        raise resources.ResourceLifecycleError(
            "dock generatedFiles must contain exactly the plugin and systemd drop-in"
        )
    seen_generated = set()
    for entry in generated:
        if not isinstance(entry, dict):
            raise resources.ResourceLifecycleError("dock generatedFiles entry must be an object")
        target = resources.require_safe_relative(entry.get("target"), "generated target")
        if target in seen_generated:
            raise resources.ResourceLifecycleError(f"duplicate dock generated target: {target}")
        seen_generated.add(target)
        expected = EXPECTED_GENERATED.get(target)
        if expected is None:
            raise resources.ResourceLifecycleError(f"unexpected dock generated target: {target}")
        if resources.file_root(entry) != expected["root"]:
            raise resources.ResourceLifecycleError(f"dock generated root mismatch: {target}")
        if resources.validate_file_mode(entry.get("mode")) != expected["mode"]:
            raise resources.ResourceLifecycleError(f"dock generated mode mismatch: {target}")
        if entry.get("generator") != expected["generator"]:
            raise resources.ResourceLifecycleError(f"dock generated generator mismatch: {target}")
        if entry.get("origin") != expected["origin"]:
            raise resources.ResourceLifecycleError(f"dock generated origin mismatch: {target}")
        if entry.get("license") != expected["license"]:
            raise resources.ResourceLifecycleError(f"dock generated license mismatch: {target}")
        for key in ("role", "licenseEvidence"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise resources.ResourceLifecycleError(
                    f"missing dock generated metadata {key}: {target}"
                )
    if seen_generated != set(EXPECTED_GENERATED):
        raise resources.ResourceLifecycleError("dock generated target set is incomplete")

    sources = manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        raise resources.ResourceLifecycleError("dock manifest sources must be a non-empty list")
    by_path = _source_map(manifest)
    for path, entry in by_path.items():
        if path is None:
            raise resources.ResourceLifecycleError("dock source entry missing path")
        if path.startswith("/") or ".." in path.split("/"):
            raise resources.ResourceLifecycleError(f"unsafe dock source path: {path!r}")
        if path.endswith(DISALLOWED_SUFFIXES) or path.startswith("build/"):
            raise resources.ResourceLifecycleError(
                f"generated artifact listed as canonical dock source: {path}"
            )
        origin = entry.get("origin")
        license_id = entry.get("license")
        if origin not in ALLOWED_ORIGINS:
            raise resources.ResourceLifecycleError(
                f"dock source has unapproved origin {origin!r}: {path}"
            )
        if license_id not in ALLOWED_LICENSES:
            raise resources.ResourceLifecycleError(
                f"dock source has unapproved license {license_id!r}: {path}"
            )
        for key in ("role", "licenseEvidence"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise resources.ResourceLifecycleError(
                    f"missing dock source metadata {key}: {path}"
                )
    missing_modified = sorted(REQUIRED_MODIFIED_SOURCES - set(by_path))
    if missing_modified:
        raise resources.ResourceLifecycleError(
            "dock manifest missing modified source(s): " + ", ".join(missing_modified)
        )
    for path in REQUIRED_MODIFIED_SOURCES:
        entry = by_path[path]
        if entry.get("origin") != "dark-forest-modified-upstream-kde-plasma-6.8.4":
            raise resources.ResourceLifecycleError(
                f"Dark Forest-modified source must be classified as modified upstream KDE: {path}"
            )
        if entry.get("license") != "GPL-2.0-or-later":
            raise resources.ResourceLifecycleError(
                f"modified Task Manager source must retain GPL-2.0-or-later: {path}"
            )
        if not entry.get("upstreamPath") or entry.get("upstreamTag") != "v6.8.4":
            raise resources.ResourceLifecycleError(
                f"modified source missing upstream v6.8.4 provenance: {path}"
            )
    for path in REQUIRED_UPSTREAM_CPP:
        entry = by_path.get(path)
        if entry is None:
            raise resources.ResourceLifecycleError(f"dock manifest missing native backend source: {path}")
        if entry.get("origin") != "upstream-kde-plasma-6.8.4":
            raise resources.ResourceLifecycleError(
                f"native backend source must be classified as unchanged upstream KDE: {path}"
            )
        if entry.get("license") not in {"GPL-2.0-or-later", "LGPL-2.0-or-later"}:
            raise resources.ResourceLifecycleError(
                f"native backend source must retain upstream license: {path}"
            )
    for path in ("compatibility.json", "plugin/metadata.json", "plugin/main.xml"):
        if path not in by_path:
            raise resources.ResourceLifecycleError(f"dock manifest missing required source: {path}")
    for path in (
        "licenses/GPL-2.0-or-later.txt",
        "licenses/LGPL-2.0-or-later.txt",
        "ecm/COPYING-CMAKE-SCRIPTS",
    ):
        if path not in by_path:
            raise resources.ResourceLifecycleError(f"dock manifest missing required license/support file: {path}")
    qml_sources = [path for path in by_path if path.startswith("qml/")]
    if len(qml_sources) < 20:
        raise resources.ResourceLifecycleError("dock manifest QML source inventory is incomplete")
    if not any(path.startswith("ecm/modules/") for path in by_path):
        raise resources.ResourceLifecycleError("dock manifest missing vendored ECM modules")
    if by_path["compatibility.json"].get("origin") != "original-dark-forest-project-asset":
        raise resources.ResourceLifecycleError("compatibility metadata must be original MIT content")
    if by_path["compatibility.json"].get("license") != "MIT":
        raise resources.ResourceLifecycleError("compatibility metadata must declare MIT")

    upstream_sources = provenance.get("upstreamSources")
    if not isinstance(upstream_sources, list) or len(upstream_sources) < 2:
        raise resources.ResourceLifecycleError("dock provenance must list KDE Plasma and ECM sources")
    try:
        compatibility = dock_build.load_compatibility()
    except dock_build.DockBuildError as exc:
        raise resources.ResourceLifecycleError(str(exc)) from exc
    kde = next(
        (item for item in upstream_sources if item.get("project") == "KDE/plasma-desktop"),
        None,
    )
    if not isinstance(kde, dict):
        raise resources.ResourceLifecycleError("dock provenance missing KDE plasma-desktop source")
    for key in ("tag", "commit", "url"):
        if kde.get(key) != compatibility["source"].get(
            {"tag": "upstreamTag", "commit": "upstreamCommit", "url": "upstreamUrl"}[key]
        ):
            raise resources.ResourceLifecycleError(
                f"dock provenance KDE {key} differs from compatibility metadata"
            )
    ecm_source = next(
        (item for item in upstream_sources if item.get("project") == "KDE/extra-cmake-modules"),
        None,
    )
    if not isinstance(ecm_source, dict) or not ecm_source.get("commit") or not ecm_source.get("url"):
        raise resources.ResourceLifecycleError("dock provenance missing ECM source metadata")
    if not any(path.startswith("ecm/") and entry.get("upstreamCommit") == ecm_source["commit"] for path, entry in by_path.items()):
        raise resources.ResourceLifecycleError("dock ECM sources do not match provenance commit")

    prerequisites = manifest.get("prerequisites", [])
    if not isinstance(prerequisites, list):
        raise resources.ResourceLifecycleError("dock prerequisites must be a list")
    actual = {item.get("id"): item.get("identifier") for item in prerequisites if isinstance(item, dict)}
    if actual != EXPECTED_PREREQUISITES:
        raise resources.ResourceLifecycleError(
            "dock prerequisites must match the reviewed Plasma/Qt/KF6 runtime/build set"
        )
    for item in prerequisites:
        for key in ("kind", "package", "observedVersion", "upstream", "license", "purpose"):
            if not isinstance(item.get(key), str) or not item[key]:
                raise resources.ResourceLifecycleError(
                    f"missing dock prerequisite metadata {key}: {item.get('id')}"
                )
        if item.get("bundled") is not False or item.get("managedAssets") is not False:
            raise resources.ResourceLifecycleError(
                f"dock prerequisite must not be bundled or asset-managed: {item.get('id')}"
            )
        if item.get("license") == "MIT":
            raise resources.ResourceLifecycleError(
                f"external prerequisite must retain its own license metadata: {item.get('id')}"
            )


def _expected_manifest_brief(source_dir: Path = SOURCE_DIR) -> dict:
    manifest, _ = resources.load_source_manifest(
        source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
    )
    files = []
    for entry in manifest.get("generatedFiles", []):
        item = {
            "path": entry["target"],
        }
        item.update(resources.file_root_fields(entry))
        item.update(resources.file_mode_fields(entry))
        files.append(item)
    return {
        "files": sorted(files, key=lambda item: item["path"]),
        "settings": [],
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


def _activation_info(config_root: Path, lib_root: Path) -> dict:
    return {
        "serviceUnit": "plasma-plasmashell.service",
        "requiresServiceRestart": True,
        "environmentVariable": "QT_PLUGIN_PATH",
        "pluginPath": str((lib_root / dock_build.PLUGIN_RELATIVE_PATH).resolve()),
        "pluginDirectory": str((lib_root / "plugins").resolve()),
        "dropinPath": str((config_root / dock_build.DROPIN_RELATIVE_PATH).resolve()),
    }


def _compatibility_status(source_dir: Path = SOURCE_DIR) -> dict:
    try:
        compatibility_path = source_dir / "compatibility.json"
        compatibility = dock_build.load_compatibility(compatibility_path)
        _, report = dock_build.environment_compatibility(
            require_build=False, compatibility_path=compatibility_path
        )
        return {
            "ok": True,
            "supported": compatibility["supported"],
            "detected": report["detected"],
            "source": compatibility["source"],
        }
    except dock_build.DockBuildError as exc:
        try:
            compatibility = dock_build.load_compatibility()
            supported = compatibility["supported"]
            source = compatibility["source"]
        except dock_build.DockBuildError:
            supported = None
            source = None
        return {"ok": False, "error": str(exc), "supported": supported, "source": source}


def _read_text(path: Path) -> str | None:
    if resources.target_kind(path) != "file":
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _environment_file_affects_qt_plugin_path(text: str, config_root: Path) -> bool:
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")) or line.startswith("["):
            continue
        if line.startswith("Environment="):
            if "QT_PLUGIN_PATH" in line:
                return True
        elif line.startswith("EnvironmentFile="):
            value = line.split("=", 1)[1].strip()
            for token in value.split():
                token = token.strip('"\'')
                optional = token.startswith("-")
                if optional:
                    token = token[1:]
                if not token:
                    continue
                candidate = Path(token)
                if not candidate.is_absolute():
                    candidate = config_root / candidate
                content = _read_text(candidate)
                if content is None:
                    return True
                if "QT_PLUGIN_PATH" in content:
                    return True
    return False


def _other_systemd_conflicts(
    config_root: Path,
    managed_dropin: Path,
    *,
    system_unit_paths: tuple[Path, ...] | None = None,
) -> list[dict]:
    conflicts: list[dict] = []
    service_dir = managed_dropin.parent
    if service_dir.is_dir():
        for path in sorted(service_dir.glob("*.conf")):
            if path.resolve() == managed_dropin.resolve():
                continue
            if not path.is_file() or path.is_symlink():
                continue
            text = _read_text(path)
            if text is None:
                conflicts.append(
                    {
                        "path": path.relative_to(config_root).as_posix(),
                        "reason": "unreadable unmanaged systemd drop-in; refusing to override or merge",
                    }
                )
                continue
            if _environment_file_affects_qt_plugin_path(text, config_root):
                conflicts.append(
                    {
                        "path": path.relative_to(config_root).as_posix(),
                        "reason": "unmanaged systemd drop-in sets or affects QT_PLUGIN_PATH; refusing to merge or override",
                    }
                )
    user_unit = config_root / "systemd/user/plasma-plasmashell.service"
    text = _read_text(user_unit)
    if text is not None and _environment_file_affects_qt_plugin_path(text, config_root):
        conflicts.append(
            {
                "path": user_unit.relative_to(config_root).as_posix(),
                "reason": "user systemd unit sets or affects QT_PLUGIN_PATH; refusing to override",
            }
        )
    units = (
        tuple(system_unit_paths)
        if system_unit_paths is not None
        else SYSTEM_UNIT_PATHS
    )
    for unit in units:
        text = _read_text(unit)
        if text is not None and _environment_file_affects_qt_plugin_path(text, config_root):
            conflicts.append(
                {
                    "path": str(unit),
                    "reason": "system systemd unit sets or affects QT_PLUGIN_PATH; refusing to override",
                }
            )
    return conflicts


def _preserved_systemd_entries(config_root: Path, managed_dropin: Path) -> list[str]:
    preserved = []
    service_dir = managed_dropin.parent
    if service_dir.is_dir():
        for path in sorted(service_dir.glob("*.conf")):
            if path.resolve() == managed_dropin.resolve():
                continue
            if path.is_file() and not path.is_symlink():
                preserved.append(path.relative_to(config_root).as_posix())
    user_unit = config_root / "systemd/user/plasma-plasmashell.service"
    if user_unit.is_file() and not user_unit.is_symlink():
        preserved.append(user_unit.relative_to(config_root).as_posix())
    return preserved


class DockDomain(DomainAdapter):
    descriptor = DOCK_DESCRIPTOR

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
            dock_build.load_compatibility(source_dir / "compatibility.json")
            dock_build.validate_plugin_metadata_file(source_dir / "plugin/metadata.json")
            dock_build.validate_config_schema(source_dir / "plugin/main.xml")
        except (resources.ResourceLifecycleError, dock_build.DockBuildError) as exc:
            raise DomainUnavailableError(
                f"Dock source manifest or provenance is unavailable or invalid: {exc}"
            ) from exc

    @staticmethod
    def _config_root(request: OperationRequest) -> Path:
        return request.config_root if request.config_root is not None else default_config_root()

    @staticmethod
    def _lib_root(request: OperationRequest) -> Path:
        return request.lib_root if request.lib_root is not None else default_lib_root()

    def _stage_dir(self, request: OperationRequest) -> Path:
        return request.stage_dir if request.stage_dir is not None else DEFAULT_STAGE_DIR

    def _stage_context(self, request: OperationRequest) -> dict:
        source_dir = self._source_dir(request)
        return {
            "libRoot": self._lib_root(request).resolve(),
            "targetRoot": request.target_root.resolve(),
            "configRoot": self._config_root(request).resolve(),
            "compatibility": dock_build.load_compatibility(
                source_dir / "compatibility.json"
            ),
        }

    def status(self, request: OperationRequest) -> DomainStatusReport:
        config_root = self._config_root(request)
        lib_root = self._lib_root(request)
        stage_dir = self._stage_dir(request)
        source_dir = self._source_dir(request)
        try:
            expected = _expected_manifest_brief(source_dir)
            raw = resources.status_report(
                request.target_root,
                config_root,
                request.state_dir_for(DOMAIN_ID),
                stage_dir,
                domain_id=DOMAIN_ID,
                expected_manifest=expected,
                lib_root=lib_root,
            )
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(f"filesystem operation failed: {exc}") from exc

        lifecycle_state = raw["state"]
        pending = bool(raw.get("interruptedDeployment"))
        if pending:
            status = DomainStatus.INCOMPLETE
            summary = "Interrupted dock operation requires recovery"
        elif lifecycle_state == "managed-ok":
            status = DomainStatus.INSTALLED
            summary = "Managed dock plugin and systemd activation verified"
        elif lifecycle_state == "not-installed":
            status = DomainStatus.SUPPORTED
            summary = "Supported and ready to install; no managed dock resources detected"
        elif lifecycle_state == "unmanaged-existing":
            status = DomainStatus.UNMANAGED
            summary = "Existing unmanaged dock plugin or systemd drop-in detected"
        elif lifecycle_state == "managed-degraded":
            status = DomainStatus.INCOMPLETE
            summary = "Managed dock resources are incomplete or degraded"
        elif lifecycle_state == "invalid-installation-metadata":
            status = DomainStatus.INCOMPLETE
            summary = "Dock installation metadata is invalid; inspection is incomplete"
        else:
            status = DomainStatus.INCOMPLETE
            summary = "Dock state is not fully recognized"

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
            "libRoot": raw.get("libRoot"),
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
            "activation": _activation_info(config_root, lib_root),
            "compatibility": _compatibility_status(source_dir),
            "build": installation.get("build"),
        }
        return DomainStatusReport(
            descriptor=self.descriptor,
            status=status,
            summary=summary,
            details=details,
        )

    def _decorate_result(
        self, result: dict, request: OperationRequest, compatibility: dict | None = None
    ) -> dict:
        decorated = dict(result)
        decorated["activation"] = _activation_info(
            self._config_root(request), self._lib_root(request)
        )
        if compatibility is not None:
            decorated["compatibility"] = {
                "ok": True,
                "detected": compatibility.get("detected", {}),
                "source": compatibility.get("source"),
            }
        return decorated

    def _stage_build(
        self,
        request: OperationRequest,
        command: str,
    ) -> tuple[dict, Path]:
        stage_dir = self._stage_dir(request)
        lib_root = self._lib_root(request)
        config_root = self._config_root(request)
        source_dir = self._source_dir(request)
        manifest_path = source_dir / "manifest.json"
        context = self._stage_context(request)
        if command == "validate":
            # Validate current runtime compatibility and the existing stage only.
            dock_build.environment_compatibility(
                require_build=False,
                compatibility_path=source_dir / "compatibility.json",
            )
            stage_manifest, manifest_file = resources.prepare_stage(
                source_dir,
                manifest_path,
                stage_dir,
                DOMAIN_ID,
                repo_root=REPO,
                use_existing=True,
                validator=validate_manifest,
                builder_context=context,
                stage_validator=dock_build.validate_stage_artifacts,
            )
        else:
            stage_manifest, manifest_file = resources.prepare_stage(
                source_dir,
                manifest_path,
                stage_dir,
                DOMAIN_ID,
                repo_root=REPO,
                use_existing=False,
                validator=validate_manifest,
                builder=dock_build.build_stage_artifacts,
                builder_context=context,
                stage_validator=dock_build.validate_stage_artifacts,
            )
        return stage_manifest, manifest_file

    def _make_dropin_file_validator(self, dropin_target: str):
        def validator(path: Path, item: dict, entry: dict, previous: dict | None, adopt_existing: bool):
            if entry.get("path") != dropin_target:
                return None
            if resources.target_kind(path) != "file":
                return None
            text = _read_text(path)
            if text is None:
                return "existing systemd drop-in is not readable UTF-8; refusing to replace"
            reason = dock_build.inspect_dropin_for_unrelated_environment(text)
            if reason:
                return "existing systemd drop-in contains unrelated settings; refusing to replace: " + reason
            return None
        return validator

    def execute(self, command: str, request: OperationRequest) -> tuple[dict, int]:
        if request.source_dir is not None or request.inventory is not None:
            raise DomainOperationError(
                "dock uses its canonical source manifest; --source-dir/--inventory overrides are Top Bar-only"
            )
        target_root = request.target_root
        config_root = self._config_root(request)
        lib_root = self._lib_root(request)
        state_dir = request.state_dir_for(DOMAIN_ID)
        stage_dir = self._stage_dir(request)
        source_dir = self._source_dir(request)
        manifest_path = source_dir / "manifest.json"
        try:
            if command in {"build", "validate"}:
                stage_manifest, manifest_file = self._stage_build(request, command)
                build_meta = stage_manifest.get("build") or {}
                return {
                    "command": command,
                    "dryRun": False,
                    "domain": DOMAIN_ID,
                    "stage": {
                        "stageDir": str(stage_dir.resolve()),
                        "manifestPath": str(manifest_file),
                        "manifestSha256": resources.sha256_file(manifest_file),
                        "packageDigest": stage_manifest["packageDigest"],
                        "fileCount": len(stage_manifest["files"]),
                        "generatedCount": len(stage_manifest.get("generatedFiles", [])),
                        "settingCount": len(stage_manifest["settings"]),
                        "sourceManifest": stage_manifest["sourceManifest"],
                        "toolchain": build_meta.get("toolchain"),
                        "compatibility": build_meta.get("compatibility"),
                        "artifacts": build_meta.get("artifacts"),
                    },
                    "activation": _activation_info(config_root, lib_root),
                }, 0
            if command in {"install", "update"}:
                _, compat_report = dock_build.environment_compatibility(
                    require_build=False,
                    compatibility_path=source_dir / "compatibility.json",
                )
                stage_manifest, _ = resources.prepare_stage(
                    source_dir,
                    manifest_path,
                    stage_dir,
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=request.use_existing_stage,
                    validator=validate_manifest,
                    builder=dock_build.build_stage_artifacts,
                    builder_context=self._stage_context(request),
                    stage_validator=dock_build.validate_stage_artifacts,
                )
                dropin_target = next(
                    entry["path"]
                    for entry in stage_manifest.get("files", [])
                    if entry["path"] == dock_build.DROPIN_RELATIVE_PATH
                )
                managed_dropin = config_root / dock_build.DROPIN_RELATIVE_PATH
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
                    lib_root=lib_root,
                    file_validator=self._make_dropin_file_validator(dropin_target),
                    extra_conflicts=lambda: _other_systemd_conflicts(
                        config_root.resolve(), managed_dropin.resolve()
                    ),
                    extra_preserved=lambda: _preserved_systemd_entries(
                        config_root.resolve(), managed_dropin.resolve()
                    ),
                )
                plan = self._decorate_result(plan, request, compat_report)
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
                result = resources.apply_install_plan(
                    plan, stage_manifest, domain_id=DOMAIN_ID
                )
                result = self._decorate_result(result, request, compat_report)
                return result, 0
            if command == "backup":
                installation = resources.load_installation(state_dir, DOMAIN_ID)
                if installation is None:
                    raise DomainOperationError(
                        "no managed dock installation found to back up"
                    )
                resources.verify_installation_or_raise(
                    target_root, config_root, state_dir, DOMAIN_ID, lib_root=lib_root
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
                    lib_root=lib_root,
                )
                resources.verify_backup(destination, domain_id=DOMAIN_ID)
                return {
                    "command": "backup",
                    "domain": DOMAIN_ID,
                    "targetRoot": str(target_root.resolve()),
                    "configRoot": str(config_root.resolve()),
                    "libRoot": str(lib_root.resolve()),
                    "stateDir": str(state_dir.resolve()),
                    "backup": {
                        "destination": str(destination),
                        "created": True,
                        "entryCount": len(backup_manifest.get("entries", [])),
                        "fileCount": len(installation["files"]),
                        "settingCount": 0,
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
                    lib_root=lib_root,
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
                    lib_root=lib_root.resolve(),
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
                    lib_root=lib_root,
                ), 0
            raise DomainOperationError(
                f"Dock domain does not implement command: {command}"
            )
        except DomainOperationError:
            raise
        except (resources.ResourceLifecycleError, dock_build.DockBuildError) as exc:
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
        config_root = self._config_root(request)
        lib_root = self._lib_root(request)
        try:
            stage_manifest, _ = resources.prepare_stage(
                source_dir,
                manifest_path,
                stage_dir,
                DOMAIN_ID,
                repo_root=REPO,
                use_existing=True,
                validator=validate_manifest,
                builder_context=self._stage_context(request),
                stage_validator=dock_build.validate_stage_artifacts,
            )
            return resources.create_prechange_snapshot(
                request.target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id=DOMAIN_ID,
                label=label,
                lib_root=lib_root,
            )
        except (resources.ResourceLifecycleError, dock_build.DockBuildError) as exc:
            raise DomainOperationError(str(exc)) from exc

    def format_result(self, command: str, result: dict) -> list[str]:
        if command in {"build", "validate"}:
            stage = result.get("stage", {})
            lines = [
                f"COMMAND {result.get('command', command)}",
                (
                    f"STAGE path={stage.get('stageDir')} "
                    f"files={stage.get('fileCount')} "
                    f"generated={stage.get('generatedCount')} "
                    f"settings={stage.get('settingCount')} "
                    f"packageDigest={stage.get('packageDigest')}"
                ),
                f"MANIFEST {stage.get('manifestPath')}",
            ]
            toolchain = stage.get("toolchain") or {}
            if toolchain:
                lines.append(
                    "TOOLCHAIN "
                    f"plasma={toolchain.get('plasma')} "
                    f"qt={toolchain.get('qt')} "
                    f"kf6={toolchain.get('kf6')} "
                    f"cmake={toolchain.get('cmake')}"
                )
            activation = result.get("activation") or {}
            if activation:
                lines.append(
                    "ACTIVATION "
                    f"service={activation.get('serviceUnit')} "
                    f"restart={'yes' if activation.get('requiresServiceRestart') else 'no'} "
                    f"plugin={activation.get('pluginPath')} "
                    f"dropin={activation.get('dropinPath')}"
                )
            return lines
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
        if result.get("libRoot"):
            lines.append(f"LIB_ROOT {result['libRoot']}")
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
        activation = result.get("activation") or {}
        if activation:
            lines.append(
                "ACTIVATION "
                f"service={activation.get('serviceUnit')} "
                f"restart={'yes' if activation.get('requiresServiceRestart') else 'no'} "
                f"plugin={activation.get('pluginPath')} "
                f"dropin={activation.get('dropinPath')}"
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
            lines.append(f"RECOVERED {'yes' if result.get('recovered') else 'no'}")
        if result.get("conflicts"):
            lines.append(f"CONFLICTS {len(result['conflicts'])}")
        return lines
