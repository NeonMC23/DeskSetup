# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Portable Ghostty configuration domain (Milestone 10).

Manages exactly one static file, ``<config-root>/ghostty/config`` (mode 0644),
using the shared managed-resource lifecycle. The alternate
``ghostty/config.ghostty`` file is inspected read-only for active settings that
could override the managed file; it is never modified, adopted or deleted.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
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
SOURCE_DIR = REPO / "configurations/ghostty/resources"
MANIFEST_PATH = SOURCE_DIR / "manifest.json"
DEFAULT_STAGE_DIR = REPO / "build/ghostty-stage"
DOMAIN_ID = "ghostty"

GHOSTTY_CAPABILITIES = (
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
GHOSTTY_DESCRIPTOR = DomainDescriptor(
    id=DOMAIN_ID,
    name="Ghostty Configuration",
    description=(
        "Reviewed portable Ghostty terminal configuration with alternate "
        "config.ghostty override protection"
    ),
    capabilities=GHOSTTY_CAPABILITIES,
    expected_environment="Linux + KDE Plasma 6 + Ghostty 1.4+",
)

EXPECTED_FILE_SOURCE = "config"
EXPECTED_TARGET = "ghostty/config"
EXPECTED_ROOT = "config"
EXPECTED_MODE = "0644"
ALTERNATE_CONFIG_REL = "ghostty/config.ghostty"
BACKUP_CONFIG_REL = "ghostty/config.backup"
EXPECTED_PREREQUISITES = {
    "ghostty": "ghostty",
    "noto-fonts": "Noto Sans Mono",
    "noto-fonts-emoji": "Noto Color Emoji",
    "iosevka-nerd-font": "Iosevka NF",
    "kwin-blur": "KWin/Wayland background blur",
}
EXPECTED_EFFECTIVE = {
    "font-family": ["JetBrains Mono", "Iosevka NF"],
    "font-style": ["Medium"],
    "font-size": ["10"],
    "background": ["#282828"],
    "foreground": ["#d3c6aa"],
    "selection-background": ["#4b565c"],
    "selection-foreground": ["#d3c6aa"],
    "cursor-color": ["#a7c080"],
    "cursor-text": ["#282828"],
    "palette": [
        "0=#282828",
        "1=#e67e80",
        "2=#a7c080",
        "3=#dbbc7f",
        "4=#7fbbb3",
        "5=#d699b6",
        "6=#83c092",
        "7=#d3c6aa",
        "8=#4b565c",
        "9=#f08383",
        "10=#b7d18a",
        "11=#e7c987",
        "12=#8fc7be",
        "13=#dfabc5",
        "14=#91cfa0",
        "15=#f2efdf",
    ],
    "background-opacity": ["0.64"],
    "background-blur": ["true"],
    "window-padding-x": ["0"],
    "window-padding-y": ["0"],
    "window-padding-balance": ["true"],
    "window-theme": ["ghostty"],
    "window-height": ["30"],
    "window-width": ["124"],
    "gtk-toolbar-style": ["flat"],
    "gtk-wide-tabs": ["false"],
}
EXPECTED_EXPLICIT_DEFAULTS = {
    "cursor-style": "block",
    "window-decoration": "auto",
}
REQUIRED_VALIDATION_COMMANDS = {"+validate-config", "+show-config"}
VALIDATING_COMMANDS = {"build", "validate", "install", "update"}
_PALETTE_LOW_RE = re.compile(r"^(\d+)=")


class GhosttyError(RuntimeError):
    """Base error for Ghostty prerequisite/validation/conflict handling."""


class GhosttyPrerequisiteError(GhosttyError):
    """Ghostty is unavailable or unusable."""


class GhosttyValidationError(GhosttyError):
    """Ghostty rejected or did not produce the expected effective config."""


def validate_manifest(manifest: dict) -> None:
    if manifest.get("license") != "MIT":
        raise resources.ResourceLifecycleError(
            "Ghostty manifest must declare repository MIT licensing"
        )
    provenance = manifest.get("provenance")
    if not isinstance(provenance, dict) or not provenance.get("summary"):
        raise resources.ResourceLifecycleError("Ghostty manifest provenance summary is required")
    if resources.normalize_owned_directories(manifest.get("ownedDirectories")) != []:
        raise resources.ResourceLifecycleError("Ghostty manifest must not claim broad owned directories")
    if resources.normalize_settings(manifest.get("settings")) != []:
        raise resources.ResourceLifecycleError("Ghostty domain must not manage config keys")
    if manifest.get("sources"):
        raise resources.ResourceLifecycleError("Ghostty domain does not declare separate build-input sources")
    if manifest.get("generatedFiles"):
        raise resources.ResourceLifecycleError("Ghostty domain must not declare generated files")
    files = manifest.get("files", [])
    if not isinstance(files, list) or len(files) != 1:
        raise resources.ResourceLifecycleError(
            "Ghostty manifest must manage exactly one configuration file"
        )
    entry = files[0]
    if not isinstance(entry, dict):
        raise resources.ResourceLifecycleError("Ghostty manifest file entry must be an object")
    if entry.get("source") != EXPECTED_FILE_SOURCE:
        raise resources.ResourceLifecycleError("Ghostty manifest source must be 'config'")
    if entry.get("target") != EXPECTED_TARGET:
        raise resources.ResourceLifecycleError("Ghostty manifest target must be ghostty/config")
    if resources.file_root(entry) != EXPECTED_ROOT or entry.get("root") != "config":
        raise resources.ResourceLifecycleError("Ghostty manifest target must use the config root")
    if resources.validate_file_mode(entry.get("mode")) != EXPECTED_MODE:
        raise resources.ResourceLifecycleError("Ghostty manifest file mode must be 0644")
    if entry.get("origin") != "original-dark-forest-project-asset":
        raise resources.ResourceLifecycleError("Ghostty config must be classified as an original project asset")
    if entry.get("license") != "MIT":
        raise resources.ResourceLifecycleError("Ghostty config must declare MIT licensing")
    for key in ("role", "licenseEvidence"):
        if not isinstance(entry.get(key), str) or not entry[key]:
            raise resources.ResourceLifecycleError(f"missing Ghostty file metadata {key}")

    prerequisites = manifest.get("prerequisites", [])
    if not isinstance(prerequisites, list):
        raise resources.ResourceLifecycleError("Ghostty prerequisites must be a list")
    actual = {item.get("id"): item.get("identifier") for item in prerequisites if isinstance(item, dict)}
    if actual != EXPECTED_PREREQUISITES:
        raise resources.ResourceLifecycleError(
            "Ghostty prerequisites must match the reviewed runtime/font/compositor set"
        )
    for item in prerequisites:
        for key in ("kind", "package", "observedVersion", "upstream", "license", "purpose"):
            if not isinstance(item.get(key), str) or not item[key]:
                raise resources.ResourceLifecycleError(
                    f"missing Ghostty prerequisite metadata {key}: {item.get('id')}"
                )
        if item.get("bundled") is not False or item.get("managedAssets") is not False:
            raise resources.ResourceLifecycleError(
                f"Ghostty prerequisite must not be bundled or asset-managed: {item.get('id')}"
            )
        if not isinstance(item.get("required"), bool):
            raise resources.ResourceLifecycleError(
                f"Ghostty prerequisite required flag must be boolean: {item.get('id')}"
            )
        if item.get("license") == "MIT" and item.get("id") != "ghostty":
            raise resources.ResourceLifecycleError(
                f"external prerequisite must retain its own license metadata: {item.get('id')}"
            )
    by_id = {item["id"]: item for item in prerequisites}
    if by_id["ghostty"].get("license") != "MIT" or by_id["ghostty"].get("required") is not True:
        raise resources.ResourceLifecycleError("Ghostty must be a required MIT runtime prerequisite")
    if by_id["iosevka-nerd-font"].get("required") is not False:
        raise resources.ResourceLifecycleError("Iosevka NF must be an optional external font prerequisite")
    if "unresolved" not in by_id["iosevka-nerd-font"].get("license", ""):
        raise resources.ResourceLifecycleError("Iosevka NF licensing must remain documented as unresolved")
    if by_id["iosevka-nerd-font"].get("bundled") is not False:
        raise resources.ResourceLifecycleError("Iosevka NF must not be bundled")

    validation = manifest.get("validation")
    if not isinstance(validation, dict):
        raise resources.ResourceLifecycleError("Ghostty validation metadata is required")
    if validation.get("tool") != "ghostty":
        raise resources.ResourceLifecycleError("Ghostty validation tool must be ghostty")
    if not isinstance(validation.get("testedVersion"), str) or not validation["testedVersion"]:
        raise resources.ResourceLifecycleError("Ghostty testedVersion metadata is required")
    commands = validation.get("commands")
    if not isinstance(commands, list) or not REQUIRED_VALIDATION_COMMANDS.issubset(set(commands)):
        raise resources.ResourceLifecycleError(
            "Ghostty validation commands must include +validate-config and +show-config"
        )
    expected = validation.get("expectedEffective")
    if expected != EXPECTED_EFFECTIVE:
        raise resources.ResourceLifecycleError(
            "Ghostty accepted effective-configuration metadata differs from the reviewed values"
        )
    explicit_defaults = validation.get("explicitDefaultSettings")
    if explicit_defaults != EXPECTED_EXPLICIT_DEFAULTS:
        raise resources.ResourceLifecycleError(
            "Ghostty explicit default settings differ from the accepted configuration"
        )


def _expected_manifest_brief(source_dir: Path = SOURCE_DIR) -> dict:
    manifest, _ = resources.load_source_manifest(
        source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
    )
    files = []
    for entry in manifest["files"]:
        item = {"path": entry["target"]}
        item.update(resources.file_root_fields(entry))
        item.update(resources.file_mode_fields(entry))
        files.append(item)
    return {
        "files": files,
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
            "required": item.get("required", False),
        }
        for item in manifest.get("prerequisites", [])
    ]


def detect_ghostty(env: dict[str, str] | None = None) -> dict:
    """Locate Ghostty and inspect its version without installing anything."""
    environment = dict(os.environ if env is None else env)
    binary = shutil.which("ghostty", path=environment.get("PATH"))
    if not binary:
        raise GhosttyPrerequisiteError(
            "Ghostty executable was not found in PATH; install Ghostty manually "
            "or make it available before building, validating or deploying the "
            "Ghostty configuration"
        )
    try:
        proc = subprocess.run(
            [binary, "--version"],
            env=environment,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GhosttyPrerequisiteError(f"could not run Ghostty version check: {exc}") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip().splitlines()
        detail_text = detail[0] if detail else f"exit {proc.returncode}"
        raise GhosttyPrerequisiteError(f"Ghostty version check failed: {detail_text}")
    output = proc.stdout or proc.stderr or ""
    first_line = next((line.strip() for line in output.splitlines() if line.strip()), "")
    match = re.search(r"Ghostty\s+(\S+)", output)
    if not match:
        match = re.search(r"- version:\s*(\S+)", output)
    if not match:
        raise GhosttyPrerequisiteError(
            f"Ghostty version output could not be parsed: {first_line!r}"
        )
    version = match.group(1)
    return {
        "available": True,
        "path": binary,
        "version": version,
        "description": first_line,
    }


def detect_ghostty_status(env: dict[str, str] | None = None) -> dict:
    try:
        info = detect_ghostty(env)
        return {"available": True, "version": info["version"]}
    except GhosttyPrerequisiteError as exc:
        return {"available": False, "error": str(exc)}


def active_settings_lines(text: str) -> list[tuple[int, str]]:
    """Return active Ghostty config lines using conservative syntax rules.

    Ghostty comments are lines whose first non-whitespace character is ``#``;
    blank lines are ignored. Inline ``#`` characters inside values and quoted
    or escaped values remain active settings. Any other non-empty line is
    treated as active because it could affect the effective configuration.
    """
    active: list[tuple[int, str]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.lstrip(" \t")
        if not stripped or stripped.startswith("#"):
            continue
        active.append((lineno, raw.strip()))
    return active


def alternate_config_status(config_root: Path) -> dict:
    path = config_root / ALTERNATE_CONFIG_REL
    kind = resources.target_kind(path)
    base = {"path": ALTERNATE_CONFIG_REL, "conflict": False, "activeSettings": 0}
    if kind == "absent":
        base["state"] = "absent"
        return base
    if kind != "file":
        base.update(
            {
                "state": kind,
                "conflict": True,
                "activeSettings": None,
                "reason": (
                    f"alternate Ghostty config {ALTERNATE_CONFIG_REL} is a {kind}; "
                    "refusing deployment because it cannot be verified free of overriding settings"
                ),
            }
        )
        return base
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        base.update(
            {
                "state": "unreadable",
                "conflict": True,
                "activeSettings": None,
                "reason": (
                    f"alternate Ghostty config {ALTERNATE_CONFIG_REL} cannot be read as UTF-8; "
                    f"refusing deployment: {exc}"
                ),
            }
        )
        return base
    active = active_settings_lines(text)
    if active:
        line_numbers = [lineno for lineno, _ in active]
        base.update(
            {
                "state": "active-settings",
                "conflict": True,
                "activeSettings": len(active),
                "lineNumbers": line_numbers,
                "reason": (
                    f"alternate Ghostty config {ALTERNATE_CONFIG_REL} contains "
                    f"{len(active)} active setting line(s) that would override the managed "
                    "ghostty/config; remove or migrate those settings manually before deployment"
                ),
            }
        )
        return base
    base["state"] = "comments-only"
    return base


def alternate_config_conflicts(config_root: Path) -> list[dict]:
    status = alternate_config_status(config_root)
    if status.get("conflict"):
        return [{"path": ALTERNATE_CONFIG_REL, "reason": status["reason"]}]
    return []


def preserved_adjacent_files(config_root: Path) -> list[str]:
    preserved = []
    for rel in (ALTERNATE_CONFIG_REL, BACKUP_CONFIG_REL):
        path = config_root / rel
        if resources.target_kind(path) == "file":
            preserved.append(rel)
    return preserved


def _parse_show_config(text: str) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        values.setdefault(key, []).append(value)
    return values


def _palette_low_entries(values: list[str]) -> list[str]:
    low = []
    for item in values:
        match = _PALETTE_LOW_RE.match(item)
        if match and int(match.group(1)) <= 15:
            low.append(item)
    return sorted(low, key=lambda item: int(item.split("=", 1)[0]))


def validate_ghostty_config_file(
    config_path: Path,
    validation: dict,
    ghostty: dict,
    env: dict[str, str] | None = None,
) -> dict:
    """Validate a candidate config with Ghostty in an isolated XDG/HOME tree."""
    if resources.target_kind(config_path) != "file":
        raise GhosttyValidationError(f"Ghostty config to validate is missing: {config_path}")
    source_env = dict(os.environ if env is None else env)
    path_value = source_env.get("PATH", "/usr/bin:/bin")
    with tempfile.TemporaryDirectory(prefix="desksetup-ghostty-validate-") as tmp:
        temp_root = Path(tmp)
        config_dir = temp_root / "ghostty"
        config_dir.mkdir(parents=True)
        home = temp_root / "home"
        home.mkdir()
        for sub in ("cache", "data", "state"):
            (temp_root / sub).mkdir()
        shutil.copyfile(config_path, config_dir / "config")
        run_env = {
            "PATH": path_value,
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(temp_root),
            "XDG_CACHE_HOME": str(temp_root / "cache"),
            "XDG_DATA_HOME": str(temp_root / "data"),
            "XDG_STATE_HOME": str(temp_root / "state"),
            "LC_ALL": "C",
            "LANG": "C",
            "TMPDIR": str(temp_root),
        }
        try:
            validate_proc = subprocess.run(
                [ghostty["path"], "+validate-config"],
                env=run_env,
                capture_output=True,
                text=True,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise GhosttyValidationError(f"could not run Ghostty config validation: {exc}") from exc
        if validate_proc.returncode != 0:
            detail = (validate_proc.stdout or validate_proc.stderr or "").strip()
            detail = detail.replace(str(temp_root), "<isolated-xdg>")
            raise GhosttyValidationError(
                "Ghostty rejected the managed configuration"
                + (f": {detail}" if detail else "")
            )
        try:
            show_proc = subprocess.run(
                [ghostty["path"], "+show-config"],
                env=run_env,
                capture_output=True,
                text=True,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise GhosttyValidationError(f"could not inspect Ghostty effective configuration: {exc}") from exc
        if show_proc.returncode != 0:
            detail = (show_proc.stderr or show_proc.stdout or "").strip()
            detail = detail.replace(str(temp_root), "<isolated-xdg>")
            raise GhosttyValidationError(
                "Ghostty +show-config failed"
                + (f": {detail}" if detail else "")
            )
        actual = _parse_show_config(show_proc.stdout)
        expected = validation["expectedEffective"]
        for key, expected_values in expected.items():
            actual_values = actual.get(key, [])
            if key == "palette":
                actual_low = _palette_low_entries(actual_values)
                if actual_low != expected_values:
                    raise GhosttyValidationError(
                        f"effective Ghostty palette 0-15 differs from accepted values: "
                        f"expected {expected_values}, got {actual_low}"
                    )
            elif actual_values != expected_values:
                raise GhosttyValidationError(
                    f"effective Ghostty setting {key!r} differs from accepted values: "
                    f"expected {expected_values}, got {actual_values}"
                )
        return {
            "ok": True,
            "ghosttyVersion": ghostty["version"],
            "testedVersion": validation.get("testedVersion"),
            "commands": ["+validate-config", "+show-config"],
            "checkedKeys": sorted(expected),
            "validated": True,
        }


def _stage_validator(context: dict) -> None:
    source_manifest = context["sourceManifest"]
    payload = Path(context["payloadRoot"]) / EXPECTED_TARGET
    ghostty = context.get("ghostty")
    if not isinstance(ghostty, dict) or not ghostty.get("path"):
        raise GhosttyPrerequisiteError("Ghostty validation context is missing")
    validate_ghostty_config_file(
        payload,
        source_manifest["validation"],
        ghostty,
        env=context.get("env"),
    )


class GhosttyDomain(DomainAdapter):
    descriptor = GHOSTTY_DESCRIPTOR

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
            if request.command in VALIDATING_COMMANDS:
                ghostty = detect_ghostty()
                validate_ghostty_config_file(
                    source_dir / EXPECTED_FILE_SOURCE,
                    manifest["validation"],
                    ghostty,
                )
        except (resources.ResourceLifecycleError, GhosttyError) as exc:
            if isinstance(exc, GhosttyError):
                raise DomainUnavailableError(str(exc)) from exc
            raise DomainUnavailableError(
                f"Ghostty source manifest is unavailable or invalid: {exc}"
            ) from exc

    @staticmethod
    def _config_root(request: OperationRequest) -> Path:
        return request.config_root if request.config_root is not None else default_config_root()

    def _stage_dir(self, request: OperationRequest) -> Path:
        return request.stage_dir if request.stage_dir is not None else DEFAULT_STAGE_DIR

    def status(self, request: OperationRequest) -> DomainStatusReport:
        config_root = self._config_root(request)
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
            )
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(f"filesystem operation failed: {exc}") from exc

        ghostty_status = detect_ghostty_status()
        alt_status = alternate_config_status(config_root)
        lifecycle_state = raw["state"]
        pending = bool(raw.get("interruptedDeployment"))
        if pending:
            status = DomainStatus.INCOMPLETE
            summary = "Interrupted Ghostty operation requires recovery"
        elif not ghostty_status.get("available"):
            status = DomainStatus.UNAVAILABLE
            summary = "Ghostty prerequisite is unavailable"
        elif lifecycle_state == "managed-ok":
            if alt_status.get("conflict"):
                status = DomainStatus.INCOMPLETE
                summary = (
                    "Managed Ghostty config verified, but alternate config.ghostty has "
                    "active settings that would override it"
                )
            else:
                status = DomainStatus.INSTALLED
                summary = "Managed Ghostty configuration verified"
        elif lifecycle_state == "not-installed":
            status = DomainStatus.SUPPORTED
            summary = "Supported and ready to install; no managed Ghostty config detected"
            if alt_status.get("conflict"):
                summary = (
                    "Supported; alternate config.ghostty has active settings that will "
                    "block deployment"
                )
        elif lifecycle_state == "unmanaged-existing":
            status = DomainStatus.UNMANAGED
            summary = "Existing unmanaged Ghostty config detected"
            if alt_status.get("conflict"):
                summary = (
                    "Existing unmanaged Ghostty config detected; alternate config.ghostty "
                    "also has active settings"
                )
        elif lifecycle_state == "managed-degraded":
            status = DomainStatus.INCOMPLETE
            summary = "Managed Ghostty configuration is incomplete or degraded"
        elif lifecycle_state == "invalid-installation-metadata":
            status = DomainStatus.INCOMPLETE
            summary = "Ghostty installation metadata is invalid; inspection is incomplete"
        else:
            status = DomainStatus.INCOMPLETE
            summary = "Ghostty state is not fully recognized"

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
            "ghostty": ghostty_status,
            "alternateConfigConflict": alt_status,
        }
        return DomainStatusReport(
            descriptor=self.descriptor,
            status=status,
            summary=summary,
            details=details,
        )

    def execute(self, command: str, request: OperationRequest) -> tuple[dict, int]:
        if request.source_dir is not None or request.inventory is not None:
            raise DomainOperationError(
                "ghostty uses its canonical source manifest; --source-dir/--inventory overrides are Top Bar-only"
            )
        target_root = request.target_root
        config_root = self._config_root(request)
        state_dir = request.state_dir_for(DOMAIN_ID)
        stage_dir = self._stage_dir(request)
        source_dir = self._source_dir(request)
        manifest_path = source_dir / "manifest.json"
        try:
            manifest, _ = resources.load_source_manifest(
                manifest_path, DOMAIN_ID, validator=validate_manifest
            )
            if command in {"build", "validate"}:
                ghostty = detect_ghostty()
                stage_context = {"ghostty": ghostty}
                stage_manifest, manifest_file = resources.prepare_stage(
                    source_dir,
                    manifest_path,
                    stage_dir,
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=(command == "validate"),
                    validator=validate_manifest,
                    builder_context=stage_context,
                    stage_validator=_stage_validator,
                )
                validation_report = validate_ghostty_config_file(
                    stage_dir / "payload" / EXPECTED_TARGET,
                    manifest["validation"],
                    ghostty,
                )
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
                    },
                    "ghostty": {
                        "version": ghostty["version"],
                        "testedVersion": manifest["validation"]["testedVersion"],
                    },
                    "validation": validation_report,
                }, 0
            if command in {"install", "update"}:
                ghostty = detect_ghostty()
                stage_manifest, _ = resources.prepare_stage(
                    source_dir,
                    manifest_path,
                    stage_dir,
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=request.use_existing_stage,
                    validator=validate_manifest,
                    builder_context={"ghostty": ghostty},
                    stage_validator=_stage_validator,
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
                    extra_conflicts=lambda: alternate_config_conflicts(config_root.resolve()),
                    extra_preserved=lambda: preserved_adjacent_files(config_root.resolve()),
                )
                plan["ghostty"] = {
                    "version": ghostty["version"],
                    "testedVersion": manifest["validation"]["testedVersion"],
                }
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
                result["ghostty"] = plan["ghostty"]
                return result, 0
            if command == "backup":
                installation = resources.load_installation(state_dir, DOMAIN_ID)
                if installation is None:
                    raise DomainOperationError(
                        "no managed Ghostty installation found to back up"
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
                    backup_manifest, backup_dir = resources.verify_backup(
                        request.backup, domain_id=DOMAIN_ID
                    )
                    entries = backup_manifest.get("entries", [])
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
                        "packageDigest": backup_manifest.get("packageDigest"),
                        "contentDigest": backup_manifest.get("contentDigest"),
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
                f"Ghostty domain does not implement command: {command}"
            )
        except DomainOperationError:
            raise
        except (resources.ResourceLifecycleError, GhosttyError) as exc:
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
            ghostty = detect_ghostty()
            stage_manifest, _ = resources.prepare_stage(
                source_dir,
                manifest_path,
                stage_dir,
                DOMAIN_ID,
                repo_root=REPO,
                use_existing=True,
                validator=validate_manifest,
                builder_context={"ghostty": ghostty},
                stage_validator=_stage_validator,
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
        except (resources.ResourceLifecycleError, GhosttyError) as exc:
            raise DomainOperationError(str(exc)) from exc

    def format_result(self, command: str, result: dict) -> list[str]:
        if command in {"build", "validate"}:
            stage = result.get("stage", {})
            validation = result.get("validation") or {}
            ghostty = result.get("ghostty") or {}
            return [
                f"COMMAND {result.get('command', command)}",
                (
                    f"STAGE path={stage.get('stageDir')} "
                    f"files={stage.get('fileCount')} "
                    f"generated={stage.get('generatedCount')} "
                    f"settings={stage.get('settingCount')} "
                    f"packageDigest={stage.get('packageDigest')}"
                ),
                f"MANIFEST {stage.get('manifestPath')}",
                (
                    f"GHOSTTY version={ghostty.get('version')} "
                    f"tested={ghostty.get('testedVersion')} "
                    f"validation={'ok' if validation.get('ok') else 'failed'} "
                    f"checkedKeys={len(validation.get('checkedKeys', []))}"
                ),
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
        ghostty = result.get("ghostty") or {}
        if ghostty:
            lines.append(
                f"GHOSTTY version={ghostty.get('version')} tested={ghostty.get('testedVersion')}"
            )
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
            lines.append(f"RECOVERED {'yes' if result.get('recovered') else 'no'}")
        if result.get("conflicts"):
            lines.append(f"CONFLICTS {len(result['conflicts'])}")
        return lines
