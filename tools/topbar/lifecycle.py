#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Top Bar-specific lifecycle management built on top of build_stage.py.

The tool manages only DeskSetup-owned Top Bar files under a target root
(default ~/.local/share/plasma/...) and local lifecycle state/backups under a
state directory (default ~/.local/state/desksetup/topbar). It never rewrites
panel configuration or broad Plasma directories.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[2]
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import build_stage as staging

DEFAULT_TARGET_ROOT = Path.home() / ".local/share"
DEFAULT_STATE_DIR = Path.home() / ".local/state/desksetup/topbar"
DEFAULT_STAGE_DIR = REPO / "build/topbar-stage"
DEFAULT_SOURCE_DIR = REPO / "themes/dark-forest/plasma"
DEFAULT_INVENTORY = REPO / "docs/topbar-source-inventory.json"

INSTALLATION_FILE = "installation.json"
BACKUP_MANIFEST_FILE = "BACKUP_MANIFEST.json"
BACKUP_FORMAT = "desksetup-topbar-backup"
BACKUP_SCHEMA_VERSION = 1
INSTALLATION_FORMAT = "desksetup-topbar-installation"
INSTALLATION_SCHEMA_VERSION = 1
TRANSACTION_SCHEMA_VERSION = 1
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

PANEL_INTEGRATION = {
    "automaticPanelEditingSupported": False,
    "requiresExplicitUserAuthorization": True,
    "intendedComposition": {
        "left": [
            "Launcher (existing Kickoff/launcher)",
            "Workspaces (existing org.darkforest.topbar.workspaces)",
            "Active Window Indicator (org.darkforest.topbar.activewindow)",
        ],
        "center": [
            "MONOL",
            "MPRIS",
            "Clock / Date",
            "Weather",
            "rightVisualizer",
        ],
        "right": [
            "existing tray controls",
            "background applications",
            "Show Desktop",
        ],
    },
    "manualProcedure": [
        "Ensure the Top Bar lifecycle installation has completed and Plasma can discover the applet package.",
        "Open Plasma panel Edit Mode; do not edit appletsrc while Plasma is running and do not recreate existing panels.",
        "Add or enable the 'Top Bar Active Window' applet and move it immediately after the existing Workspaces applet on the left.",
        "Keep the center composition unchanged: MONOL -> MPRIS -> Clock/Date -> Weather -> right visualizer.",
        "Keep the right section and Show Desktop unchanged; preserve runtime panel IDs, activity UUIDs, screen mappings, and personal panel state.",
        "Apply changes and verify left-to-right order: Launcher -> Workspaces -> Active Window Indicator.",
        "Rollback: in Plasma Edit Mode remove only the Top Bar Active Window applet; do not recreate or overwrite the panel.",
    ],
    "privateStateExcluded": [
        "runtime panel IDs",
        "applet IDs",
        "activity UUIDs",
        "screen mappings",
        "weather coordinates and saved location labels",
        "personal paths and user-specific configuration",
    ],
    "documentedIn": "docs/topbar-lifecycle.md",
}


class LifecycleError(RuntimeError):
    """Actionable lifecycle failure."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_json(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def timestamp_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def is_allowed_managed_path(rel: str) -> bool:
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
        return False
    parts = rel.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return False
    if rel.startswith("plasma/topbar/"):
        return True
    return any(rel.startswith(f"plasma/plasmoids/{applet}/") for applet in staging.APPLET_IDS)


def target_kind(path: Path) -> str:
    if path.is_symlink():
        return "symlink"
    if path.is_dir():
        return "directory"
    if path.exists():
        return "file"
    return "absent"


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.tmp-", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2) + "\n").encode("utf-8")


def atomic_write_json(path: Path, value: object) -> None:
    atomic_write_bytes(path, json_bytes(value))


def read_json_file(path: Path, label: str) -> dict:
    if not path.is_file():
        raise LifecycleError(f"{label} not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LifecycleError(f"invalid {label} JSON {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise LifecycleError(f"{label} must be a JSON object: {path}")
    return data


def package_digest(manifest: dict) -> str:
    files = sorted(
        (
            {
                "path": entry["path"],
                "sha256": entry["sha256"],
                "size": entry["size"],
            }
            for entry in manifest.get("files", [])
        ),
        key=lambda item: item["path"],
    )
    payload = {
        "files": files,
        "applets": manifest.get("components", {}).get("applets", []),
        "sharedStyles": manifest.get("components", {}).get("sharedStyles", ""),
        "sourceInventory": manifest.get("sourceInventory", {}),
    }
    return sha256_json(payload)


def manifest_metadata(manifest: dict, manifest_path: Path) -> dict:
    return {
        "manifestSha256": staging.sha256_file(manifest_path),
        "manifestMilestone": manifest.get("milestone"),
        "sourceInventory": copy.deepcopy(manifest.get("sourceInventory", {})),
        "applets": list(manifest.get("components", {}).get("applets", [])),
        "sharedStyles": manifest.get("components", {}).get("sharedStyles", ""),
        "generatedFiles": [
            entry.get("path") for entry in manifest.get("generatedFiles", [])
        ],
    }


def validate_manifest_paths(manifest: dict) -> None:
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise LifecycleError("staging manifest has no files")
    seen = set()
    for entry in files:
        rel = entry.get("path")
        if not is_allowed_managed_path(rel):
            raise LifecycleError(f"manifest path outside Top Bar ownership: {rel!r}")
        if rel in seen:
            raise LifecycleError(f"duplicate manifest path: {rel}")
        seen.add(rel)


def validate_installation_data(data: dict, context: str = "installation") -> dict:
    if (
        data.get("schemaVersion") != INSTALLATION_SCHEMA_VERSION
        or data.get("id") != "dark-forest-topbar-installation"
        or data.get("format") != INSTALLATION_FORMAT
    ):
        raise LifecycleError(
            f"incompatible {context} format/version "
            f"(expected schema {INSTALLATION_SCHEMA_VERSION}/{INSTALLATION_FORMAT})"
        )
    digest = data.get("packageDigest")
    if not isinstance(digest, str) or not SHA256_RE.match(digest):
        raise LifecycleError(f"invalid {context} packageDigest")
    if not isinstance(data.get("sourceManifest"), dict):
        raise LifecycleError(f"invalid {context} sourceManifest metadata")
    applets = data.get("applets")
    if not isinstance(applets, list) or not applets:
        raise LifecycleError(f"invalid {context} applets metadata")
    files = data.get("files")
    if not isinstance(files, list) or not files:
        raise LifecycleError(f"invalid {context} files metadata")
    seen = set()
    for entry in files:
        rel = entry.get("path")
        if not is_allowed_managed_path(rel):
            raise LifecycleError(f"{context} path outside Top Bar ownership: {rel!r}")
        if rel in seen:
            raise LifecycleError(f"duplicate {context} path: {rel}")
        seen.add(rel)
        if not isinstance(entry.get("sha256"), str) or not SHA256_RE.match(entry["sha256"]):
            raise LifecycleError(f"invalid {context} checksum for {rel}")
        size = entry.get("size")
        if not isinstance(size, int) or size < 0:
            raise LifecycleError(f"invalid {context} size for {rel}")
    return data


def installation_path(state_dir: Path) -> Path:
    return state_dir / INSTALLATION_FILE


def load_installation(state_dir: Path) -> dict | None:
    path = installation_path(state_dir)
    if not path.exists():
        return None
    data = read_json_file(path, "installation metadata")
    return validate_installation_data(data)


def make_installation_metadata(manifest: dict, manifest_path: Path) -> dict:
    files = [
        {
            "path": entry["path"],
            "sha256": entry["sha256"],
            "size": entry["size"],
        }
        for entry in sorted(manifest["files"], key=lambda item: item["path"])
    ]
    data = {
        "schemaVersion": INSTALLATION_SCHEMA_VERSION,
        "id": "dark-forest-topbar-installation",
        "format": INSTALLATION_FORMAT,
        "installedAt": utc_now(),
        "packageDigest": package_digest(manifest),
        "sourceManifest": manifest_metadata(manifest, manifest_path),
        "applets": [f"plasma/plasmoids/{applet}" for applet in staging.APPLET_IDS],
        "files": files,
    }
    return validate_installation_data(data)


def validate_stage_for_lifecycle(stage_dir: Path, source_dir: Path, inventory_path: Path) -> tuple[dict, Path]:
    manifest = staging.validate_stage(stage_dir, source_dir, inventory_path)
    validate_manifest_paths(manifest)
    return manifest, stage_dir / staging.MANIFEST_NAME


def prepare_stage(
    stage_dir: Path,
    source_dir: Path,
    inventory_path: Path,
    use_existing: bool,
) -> tuple[dict, Path]:
    stage_dir = stage_dir.resolve()
    source_dir = source_dir.resolve()
    inventory_path = inventory_path.resolve()
    if use_existing:
        return validate_stage_for_lifecycle(stage_dir, source_dir, inventory_path)
    manifest = staging.stage(source_dir, inventory_path, stage_dir)
    manifest_path = stage_dir / staging.MANIFEST_NAME
    validate_manifest_paths(manifest)
    # Verify the manifest just written through the canonical staging validator.
    if manifest != staging.validate_stage(stage_dir, source_dir, inventory_path):
        raise LifecycleError("staging manifest changed after staging")
    return manifest, manifest_path


def find_unmanaged_files(target_root: Path, known_paths: set[str]) -> list[str]:
    roots = [target_root / "plasma/topbar"] + [
        target_root / "plasma/plasmoids" / applet for applet in staging.APPLET_IDS
    ]
    found: set[str] = set()
    for root in roots:
        if root.is_symlink() or not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            for name in filenames:
                path = Path(dirpath) / name
                rel = path.relative_to(target_root).as_posix()
                if rel not in known_paths:
                    found.add(rel)
            # Symlinked directories are not traversed or managed.
    return sorted(found)


def applet_state_info(target_root: Path, installation: dict | None) -> dict:
    managed_paths = {entry["path"] for entry in installation["files"]} if installation else set()
    applets = []
    for applet in staging.APPLET_IDS:
        root_rel = f"plasma/plasmoids/{applet}"
        root = target_root / root_rel
        managed = sorted(p for p in managed_paths if p.startswith(root_rel + "/"))
        metadata_rel = f"{root_rel}/metadata.json"
        metadata_exists = target_kind(target_root / metadata_rel) == "file"
        if installation is not None and managed:
            ok = 0
            for rel in managed:
                entry = next(e for e in installation["files"] if e["path"] == rel)
                path = target_root / rel
                if target_kind(path) == "file" and path.stat().st_size == entry["size"] and staging.sha256_file(path) == entry["sha256"]:
                    ok += 1
            if metadata_exists and ok == len(managed):
                state = "installed"
            elif metadata_exists or ok > 0:
                state = "degraded"
            else:
                state = "missing"
            managed_count = len(managed)
        elif metadata_exists or (root.is_dir() and any(root.rglob("*"))):
            state = "unmanaged-present"
            managed_count = 0
        else:
            state = "missing"
            managed_count = 0
        applets.append({
            "id": applet,
            "path": root_rel,
            "state": state,
            "metadataPresent": metadata_exists,
            "managedFileCount": managed_count,
        })

    shared_rel = "plasma/topbar"
    shared_managed = sorted(p for p in managed_paths if p.startswith(shared_rel + "/"))
    if installation is not None and shared_managed:
        ok = 0
        for rel in shared_managed:
            entry = next(e for e in installation["files"] if e["path"] == rel)
            path = target_root / rel
            if target_kind(path) == "file" and path.stat().st_size == entry["size"] and staging.sha256_file(path) == entry["sha256"]:
                ok += 1
        shared_state = "installed" if ok == len(shared_managed) else "degraded"
        shared_count = len(shared_managed)
    elif (target_root / shared_rel).is_dir() and any((target_root / shared_rel).rglob("*")):
        shared_state = "unmanaged-present"
        shared_count = 0
    else:
        shared_state = "missing"
        shared_count = 0
    return {
        "applets": applets,
        "sharedStyles": {
            "path": shared_rel,
            "state": shared_state,
            "managedFileCount": shared_count,
        },
    }


def verify_installation_report(target_root: Path, state_dir: Path) -> dict:
    installation = load_installation(state_dir)
    if installation is None:
        raise LifecycleError("no managed Top Bar installation found in state directory")
    missing = []
    modified = []
    ok_files = []
    for entry in installation["files"]:
        rel = entry["path"]
        path = target_root / rel
        kind = target_kind(path)
        if kind != "file":
            if kind == "absent":
                missing.append(rel)
            else:
                modified.append({"path": rel, "reason": f"target is {kind}"})
            continue
        if path.stat().st_size != entry["size"] or staging.sha256_file(path) != entry["sha256"]:
            modified.append({"path": rel, "reason": "checksum or size mismatch"})
        else:
            ok_files.append(rel)
    unmanaged = find_unmanaged_files(target_root, {entry["path"] for entry in installation["files"]})
    ok = not missing and not modified
    return {
        "ok": ok,
        "checkedFiles": len(installation["files"]),
        "okFiles": len(ok_files),
        "missing": missing,
        "modified": modified,
        "unmanagedPreserved": unmanaged,
        "packageDigest": installation["packageDigest"],
        "sourceManifest": installation["sourceManifest"],
    }


def verify_installation_or_raise(target_root: Path, state_dir: Path) -> dict:
    report = verify_installation_report(target_root, state_dir)
    if not report["ok"]:
        details = []
        if report["missing"]:
            details.append(f"missing={report['missing']}")
        if report["modified"]:
            details.append(f"modified={report['modified']}")
        raise LifecycleError("installed Top Bar verification failed: " + "; ".join(details))
    return report


def plan_install(
    target_root: Path,
    state_dir: Path,
    manifest: dict,
    manifest_path: Path,
    *,
    mode: str,
    adopt_existing: bool,
    dry_run: bool,
    stage_dir: Path,
) -> dict:
    target_root = target_root.resolve()
    state_dir = state_dir.resolve()
    installation = load_installation(state_dir)
    if mode == "update" and installation is None:
        raise LifecycleError("no managed Top Bar installation found; use install first")
    validate_manifest_paths(manifest)
    staged_by_path = {entry["path"]: entry for entry in manifest["files"]}
    previous_by_path = {entry["path"]: entry for entry in installation["files"]} if installation else {}
    actions = []
    conflicts = []
    changes = {"create": [], "replace": [], "remove": [], "unchanged": [], "conflict": []}
    for rel in sorted(staged_by_path):
        entry = staged_by_path[rel]
        path = target_root / rel
        kind = target_kind(path)
        previous = previous_by_path.get(rel)
        action_entry = {
            "path": rel,
            "owner": "managed" if previous else "new",
            "stagedSha256": entry["sha256"],
            "stagedSize": entry["size"],
        }
        if kind == "absent":
            action = "create"
            action_entry["reason"] = "target file absent; will create"
        elif kind == "file":
            current_sha = staging.sha256_file(path)
            current_size = path.stat().st_size
            action_entry["currentSha256"] = current_sha
            action_entry["currentSize"] = current_size
            if previous is not None:
                if current_sha == entry["sha256"] and current_size == entry["size"]:
                    action = "unchanged"
                    action_entry["reason"] = "managed file already matches staged version"
                else:
                    action = "replace"
                    action_entry["reason"] = "managed file differs from staged version"
            elif adopt_existing:
                action = "replace"
                action_entry["owner"] = "adopted-existing"
                action_entry["reason"] = "existing unmanaged file explicitly adopted for replacement"
            else:
                action = "conflict"
                action_entry["owner"] = "unmanaged"
                action_entry["reason"] = "unmanaged existing file at managed target path; explicit --adopt-existing authorization required"
        else:
            action = "conflict"
            action_entry["owner"] = "unmanaged"
            action_entry["reason"] = f"target path is a {kind}; refusing to replace"
        action_entry["action"] = action
        actions.append(action_entry)
        changes[action].append(rel)
        if action == "conflict":
            conflicts.append({"path": rel, "reason": action_entry["reason"]})

    for rel in sorted(previous_by_path):
        if rel in staged_by_path:
            continue
        path = target_root / rel
        kind = target_kind(path)
        if kind == "file":
            action = "remove"
            reason = "obsolete managed path no longer present in staged package"
            actions.append({
                "path": rel, "action": action, "owner": "managed",
                "reason": reason, "currentSha256": staging.sha256_file(path),
                "currentSize": path.stat().st_size,
            })
            changes[action].append(rel)
        elif kind == "absent":
            continue
        else:
            reason = f"obsolete managed path is a {kind}; refusing to remove"
            actions.append({"path": rel, "action": "conflict", "owner": "managed", "reason": reason})
            changes["conflict"].append(rel)
            conflicts.append({"path": rel, "reason": reason})

    preserved = find_unmanaged_files(
        target_root,
        set(staged_by_path) | set(previous_by_path) | {c["path"] for c in conflicts},
    )
    new_metadata = make_installation_metadata(manifest, manifest_path)
    metadata_update_needed = installation is None or installation["packageDigest"] != new_metadata["packageDigest"] or installation["sourceManifest"] != new_metadata["sourceManifest"]
    changes_required = bool(changes["create"] or changes["replace"] or changes["remove"])
    backup_required = bool(changes_required or metadata_update_needed) and installation is not None or bool(changes_required or installation is None)
    # A first install always needs a rollback snapshot even when all staged files are new.
    backup_required = bool(changes_required or metadata_update_needed)
    if conflicts:
        backup_required = False
    if installation is not None and not changes_required and not metadata_update_needed:
        backup_required = False
    backup_destination = None
    if backup_required:
        label = "pre-install" if installation is None else f"pre-{mode}"
        backup_destination = str(planned_backup_destination(state_dir, label))
    state_before = applet_state_info(target_root, installation)
    return {
        "command": "install" if mode == "install" else "update",
        "mode": mode,
        "dryRun": dry_run,
        "targetRoot": str(target_root),
        "stateDir": str(state_dir),
        "stageDir": str(stage_dir.resolve()),
        "packageDigest": new_metadata["packageDigest"],
        "installation": {
            "managed": installation is not None,
            "packageDigest": installation["packageDigest"] if installation else None,
            "sourceManifest": installation["sourceManifest"] if installation else None,
        },
        "stage": {
            "manifestPath": str(manifest_path),
            "manifestSha256": staging.sha256_file(manifest_path),
            "fileCount": len(manifest["files"]),
            "generatedCount": len(manifest.get("generatedFiles", [])),
            "applets": list(manifest.get("components", {}).get("applets", [])),
            "sourceInventory": manifest.get("sourceInventory", {}),
        },
        "changes": changes,
        "actions": actions,
        "conflicts": conflicts,
        "preserved": preserved,
        "currentAppletStates": state_before,
        "backup": {
            "required": backup_required,
            "destination": backup_destination,
            "created": False,
        },
        "updateRequired": bool(changes_required or metadata_update_needed),
        "panelIntegration": PANEL_INTEGRATION,
        "privateStateExcluded": PANEL_INTEGRATION["privateStateExcluded"],
    }


def planned_backup_destination(state_dir: Path, label: str) -> Path:
    safe_label = re.sub(r"[^A-Za-z0-9._-]+", "-", label).strip("-") or "backup"
    backups_dir = state_dir / "backups"
    base = f"{timestamp_id()}-{safe_label}"
    candidate = backups_dir / base
    counter = 2
    while candidate.exists():
        candidate = backups_dir / f"{base}-{counter}"
        counter += 1
    return candidate


def make_backup_entries(
    target_root: Path,
    backup_temp_dir: Path,
    paths: list[str],
    previous_managed_paths: set[str],
) -> list[dict]:
    entries = []
    for rel in sorted(set(paths)):
        if not is_allowed_managed_path(rel):
            raise LifecycleError(f"refusing to back up path outside Top Bar ownership: {rel}")
        target = target_root / rel
        kind = target_kind(target)
        if kind == "absent":
            entries.append({
                "path": rel, "existed": False, "origin": "absent",
                "sha256": None, "size": 0,
            })
        elif kind == "file":
            source = target
            data = source.read_bytes()
            digest = sha256_bytes(data)
            origin = "managed" if rel in previous_managed_paths else "adopted-existing"
            payload_path = backup_temp_dir / "payload" / rel
            payload_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, payload_path)
            if staging.sha256_file(payload_path) != digest:
                raise LifecycleError(f"backup copy checksum mismatch for {rel}")
            entries.append({
                "path": rel, "existed": True, "origin": origin,
                "sha256": digest, "size": len(data),
            })
        else:
            raise LifecycleError(f"cannot back up non-regular target path: {rel} ({kind})")
    return entries


def backup_content_digest(manifest_without_digest: dict) -> str:
    return sha256_json(manifest_without_digest)


def create_backup(
    target_root: Path,
    state_dir: Path,
    previous_installation: dict | None,
    paths: list[str],
    label: str,
) -> tuple[dict, Path]:
    target_root = target_root.resolve()
    state_dir = state_dir.resolve()
    backups_dir = state_dir / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    safe_label = re.sub(r"[^A-Za-z0-9._-]+", "-", label).strip("-") or "backup"
    base = f"{timestamp_id()}-{safe_label}"
    destination = backups_dir / base
    counter = 2
    while destination.exists():
        destination = backups_dir / f"{base}-{counter}"
        counter += 1
    temp_dir = Path(tempfile.mkdtemp(prefix=f".{base}.tmp-", dir=str(backups_dir)))
    try:
        previous_paths = {
            entry["path"] for entry in previous_installation["files"]
        } if previous_installation else set()
        entries = make_backup_entries(target_root, temp_dir, paths, previous_paths)
        metadata = copy.deepcopy(previous_installation) if previous_installation else None
        manifest = {
            "schemaVersion": BACKUP_SCHEMA_VERSION,
            "id": "dark-forest-topbar-backup",
            "format": BACKUP_FORMAT,
            "createdAt": utc_now(),
            "label": label,
            "packageDigest": metadata["packageDigest"] if metadata else None,
            "sourceManifest": copy.deepcopy(metadata["sourceManifest"]) if metadata else None,
            "applets": list(metadata["applets"]) if metadata else [],
            "installationMetadata": metadata,
            "entries": entries,
        }
        manifest["contentDigest"] = backup_content_digest(manifest)
        atomic_write_json(temp_dir / BACKUP_MANIFEST_FILE, manifest)
        verify_backup(temp_dir)
        os.rename(temp_dir, destination)
        return manifest, destination
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


def resolve_backup_dir(backup_path: Path) -> Path:
    path = backup_path.resolve()
    if path.is_file():
        if path.name != BACKUP_MANIFEST_FILE:
            raise LifecycleError(f"backup path is not a {BACKUP_MANIFEST_FILE}: {path}")
        return path.parent
    if not path.is_dir():
        raise LifecycleError(f"backup directory not found: {path}")
    return path


def verify_backup(backup_path: Path) -> tuple[dict, Path]:
    backup_dir = resolve_backup_dir(backup_path)
    manifest = read_json_file(backup_dir / BACKUP_MANIFEST_FILE, "backup manifest")
    if (
        manifest.get("schemaVersion") != BACKUP_SCHEMA_VERSION
        or manifest.get("id") != "dark-forest-topbar-backup"
        or manifest.get("format") != BACKUP_FORMAT
    ):
        raise LifecycleError(
            "incompatible backup format/version "
            f"(expected schema {BACKUP_SCHEMA_VERSION}/{BACKUP_FORMAT})"
        )
    digest = manifest.get("contentDigest")
    body = {key: value for key, value in manifest.items() if key != "contentDigest"}
    if not isinstance(digest, str) or digest != backup_content_digest(body):
        raise LifecycleError("backup manifest integrity checksum mismatch")
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        raise LifecycleError("backup manifest has no entries list")
    seen = set()
    expected_payload_files = set()
    for entry in entries:
        rel = entry.get("path")
        if not is_allowed_managed_path(rel):
            raise LifecycleError(f"backup entry outside Top Bar ownership: {rel!r}")
        if rel in seen:
            raise LifecycleError(f"duplicate backup entry path: {rel}")
        seen.add(rel)
        existed = entry.get("existed")
        if not isinstance(existed, bool):
            raise LifecycleError(f"invalid backup existed flag for {rel}")
        origin = entry.get("origin")
        if existed:
            if origin not in {"managed", "adopted-existing"}:
                raise LifecycleError(f"invalid backup origin for {rel}: {origin!r}")
            if not isinstance(entry.get("sha256"), str) or not SHA256_RE.match(entry["sha256"]):
                raise LifecycleError(f"invalid backup checksum for {rel}")
            size = entry.get("size")
            if not isinstance(size, int) or size < 0:
                raise LifecycleError(f"invalid backup size for {rel}")
            payload = backup_dir / "payload" / rel
            if target_kind(payload) != "file":
                raise LifecycleError(f"backup payload missing or not regular: {rel}")
            if payload.stat().st_size != size or staging.sha256_file(payload) != entry["sha256"]:
                raise LifecycleError(f"backup payload checksum/size mismatch: {rel}")
            expected_payload_files.add(rel)
        else:
            if origin != "absent" or entry.get("sha256") not in (None, "") or entry.get("size") not in (0, None):
                raise LifecycleError(f"invalid absent backup entry metadata for {rel}")
    if (backup_dir / "payload").is_dir():
        actual_payload = {
            p.relative_to(backup_dir / "payload").as_posix()
            for p in (backup_dir / "payload").rglob("*")
            if p.is_file() or p.is_symlink()
        }
        if actual_payload != expected_payload_files:
            extra = sorted(actual_payload - expected_payload_files)
            missing = sorted(expected_payload_files - actual_payload)
            raise LifecycleError(
                "backup payload does not match manifest"
                + (f"; extra={extra}" if extra else "")
                + (f"; missing={missing}" if missing else "")
            )
    elif expected_payload_files:
        raise LifecycleError("backup payload directory missing")

    metadata = manifest.get("installationMetadata")
    if metadata is not None:
        validate_installation_data(metadata, "backup installation metadata")
        if manifest.get("packageDigest") != metadata.get("packageDigest"):
            raise LifecycleError("backup packageDigest does not match installation metadata")
        if manifest.get("sourceManifest") != metadata.get("sourceManifest"):
            raise LifecycleError("backup sourceManifest does not match installation metadata")
        if manifest.get("applets") != metadata.get("applets"):
            raise LifecycleError("backup applets do not match installation metadata")
        entries_by_path = {entry["path"]: entry for entry in entries}
        for file_entry in metadata["files"]:
            rel = file_entry["path"]
            backup_entry = entries_by_path.get(rel)
            if backup_entry is None or not backup_entry["existed"]:
                raise LifecycleError(
                    f"backup entries do not cover previous installation file: {rel}"
                )
            if (
                backup_entry.get("sha256") != file_entry["sha256"]
                or backup_entry.get("size") != file_entry["size"]
            ):
                raise LifecycleError(
                    f"backup payload metadata differs from installation metadata for {rel}"
                )
    else:
        if manifest.get("packageDigest") is not None or manifest.get("sourceManifest") is not None or manifest.get("applets"):
            raise LifecycleError("backup without installation metadata must not declare installation state")
    return manifest, backup_dir


def _atomic_deploy_from_path(source: Path, target: Path, expected_sha256: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.desksetup-", dir=str(target.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        shutil.copy2(source, tmp_path)
        if staging.sha256_file(tmp_path) != expected_sha256:
            raise LifecycleError(f"staged verification failed while deploying {target.name}")
        if target.is_symlink() or target.is_dir():
            raise LifecycleError(f"refusing to replace non-regular target path: {target}")
        os.replace(tmp_path, target)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _prune_empty_parents(directory: Path, root: Path) -> None:
    root = root.resolve()
    current = directory.resolve() if directory.exists() else directory
    while current != root and current.is_dir():
        try:
            next(current.iterdir())
            return
        except StopIteration:
            current.rmdir()
            current = current.parent
        except OSError:
            return


def transaction_dir(state_dir: Path) -> Path:
    return state_dir / "transactions"


def read_transactions(state_dir: Path) -> list[dict]:
    dir_path = transaction_dir(state_dir)
    if not dir_path.is_dir():
        return []
    transactions = []
    for path in sorted(dir_path.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            data["_path"] = str(path)
            transactions.append(data)
    return transactions


def pending_transactions(state_dir: Path) -> list[dict]:
    return [
        item for item in read_transactions(state_dir)
        if item.get("status") in {"in-progress", "rollback-failed"}
    ]


def clear_transactions_for_backup(state_dir: Path, backup_dir: Path) -> None:
    target = backup_dir.resolve()
    for item in read_transactions(state_dir):
        backup = item.get("backupDir")
        if not backup:
            continue
        try:
            if Path(backup).resolve() == target:
                Path(item["_path"]).unlink(missing_ok=True)
        except OSError:
            pass


def apply_install_plan(
    plan: dict,
    manifest: dict,
    manifest_path: Path,
    stage_dir: Path,
) -> dict:
    target_root = Path(plan["targetRoot"]).resolve()
    state_dir = Path(plan["stateDir"]).resolve()
    stage_dir = stage_dir.resolve()
    if plan["conflicts"]:
        details = "; ".join(f"{item['path']}: {item['reason']}" for item in plan["conflicts"])
        raise LifecycleError("deployment blocked by conflicts: " + details)
    if not plan["updateRequired"]:
        report = verify_installation_report(target_root, state_dir) if load_installation(state_dir) else None
        result = copy.deepcopy(plan)
        result["dryRun"] = False
        result["alreadyUpToDate"] = True
        result["verification"] = report
        return result

    previous_installation = load_installation(state_dir)
    previous_paths = {
        entry["path"] for entry in previous_installation["files"]
    } if previous_installation else set()
    all_paths = sorted(previous_paths | {entry["path"] for entry in manifest["files"]})
    label = "pre-install" if previous_installation is None else f"pre-{plan['mode']}"
    backup_manifest, backup_dir = create_backup(
        target_root, state_dir, previous_installation, all_paths, label
    )
    transaction_id = f"{timestamp_id()}-{uuid.uuid4().hex[:8]}"
    journal = {
        "schemaVersion": TRANSACTION_SCHEMA_VERSION,
        "id": "dark-forest-topbar-transaction",
        "transactionId": transaction_id,
        "status": "in-progress",
        "startedAt": utc_now(),
        "mode": plan["mode"],
        "targetRoot": str(target_root),
        "stateDir": str(state_dir),
        "backupDir": str(backup_dir),
        "backupContentDigest": backup_manifest["contentDigest"],
        "packageDigest": plan["packageDigest"],
        "operations": [
            {"path": item["path"], "action": item["action"]}
            for item in plan["actions"]
            if item["action"] in {"create", "replace", "remove"}
        ],
    }
    journal_path = transaction_dir(state_dir) / f"{transaction_id}.json"
    atomic_write_json(journal_path, journal)
    new_metadata = make_installation_metadata(manifest, manifest_path)
    try:
        for item in plan["actions"]:
            action = item["action"]
            rel = item["path"]
            target = target_root / rel
            if action in {"create", "replace"}:
                source = stage_dir / rel
                if target_kind(source) != "file":
                    raise LifecycleError(f"missing staged source during deploy: {rel}")
                _atomic_deploy_from_path(source, target, item["stagedSha256"])
            elif action == "remove":
                kind = target_kind(target)
                if kind == "file":
                    target.unlink()
                    _prune_empty_parents(target.parent, target_root)
                elif kind == "symlink" or kind == "directory":
                    raise LifecycleError(f"refusing to remove non-regular obsolete path: {rel}")
        atomic_write_json(installation_path(state_dir), new_metadata)
        report = verify_installation_or_raise(target_root, state_dir)
        journal_path.unlink(missing_ok=True)
    except Exception as exc:
        rollback_status = "not-attempted"
        try:
            restore_backup(backup_dir, target_root, state_dir, dry_run=False)
            rollback_status = "success"
            journal_path.unlink(missing_ok=True)
        except Exception as rollback_exc:
            rollback_status = f"failed: {rollback_exc}"
            journal["status"] = "rollback-failed"
            journal["rollbackError"] = str(rollback_exc)
            try:
                atomic_write_json(journal_path, journal)
            except OSError:
                pass
        raise LifecycleError(
            f"deployment failed after backup {backup_dir}: {exc}; "
            f"rollback={rollback_status}"
            + ("" if rollback_status == "success" else f"; recover with backup {backup_dir}")
        ) from exc

    result = copy.deepcopy(plan)
    result["dryRun"] = False
    result["alreadyUpToDate"] = False
    result["backup"] = {
        "required": True,
        "destination": str(backup_dir),
        "created": True,
        "packageDigest": backup_manifest.get("packageDigest"),
        "contentDigest": backup_manifest.get("contentDigest"),
        "entryCount": len(backup_manifest.get("entries", [])),
    }
    result["verification"] = report
    result["journal"] = {"cleared": True, "transactionId": transaction_id}
    return result


def restore_backup(
    backup_path: Path,
    target_root: Path,
    state_dir: Path,
    *,
    dry_run: bool,
) -> dict:
    target_root = target_root.resolve()
    state_dir = state_dir.resolve()
    backup_manifest, backup_dir = verify_backup(backup_path)
    actions = []
    changes = {"create": [], "replace": [], "remove": [], "unchanged": [], "conflict": []}
    conflicts = []
    entries = sorted(backup_manifest["entries"], key=lambda item: item["path"])
    for entry in entries:
        rel = entry["path"]
        target = target_root / rel
        kind = target_kind(target)
        if entry["existed"]:
            if kind == "absent":
                action = "create"
                reason = "backup payload restores absent target file"
            elif kind == "file":
                if target.stat().st_size == entry["size"] and staging.sha256_file(target) == entry["sha256"]:
                    action = "unchanged"
                    reason = "target already matches backup payload"
                else:
                    action = "replace"
                    reason = "target differs from backup payload"
            else:
                action = "conflict"
                reason = f"target path is a {kind}; refusing to overwrite"
        else:
            if kind == "absent":
                action = "unchanged"
                reason = "target already absent as in backup previous state"
            elif kind == "file":
                action = "remove"
                reason = "target did not exist before backup; remove created file"
            else:
                action = "conflict"
                reason = f"target path is a {kind}; refusing to remove"
        item = {
            "path": rel,
            "action": action,
            "reason": reason,
            "existedInBackup": entry["existed"],
            "backupSha256": entry.get("sha256"),
            "backupSize": entry.get("size"),
        }
        actions.append(item)
        changes[action].append(rel)
        if action == "conflict":
            conflicts.append({"path": rel, "reason": reason})

    expected_installation = backup_manifest.get("installationMetadata")
    current_state_path = installation_path(state_dir)
    state_action = "unchanged"
    if expected_installation is not None:
        expected_bytes = json_bytes(expected_installation)
        current_bytes = current_state_path.read_bytes() if current_state_path.is_file() and target_kind(current_state_path) == "file" else None
        if current_bytes != expected_bytes:
            state_action = "write-state"
    else:
        if current_state_path.exists() or current_state_path.is_symlink():
            state_action = "remove-state"

    preserved = find_unmanaged_files(
        target_root,
        {entry["path"] for entry in entries},
    )
    result = {
        "command": "restore",
        "dryRun": dry_run,
        "targetRoot": str(target_root),
        "stateDir": str(state_dir),
        "backupDir": str(backup_dir),
        "backup": {
            "destination": str(backup_dir),
            "packageDigest": backup_manifest.get("packageDigest"),
            "contentDigest": backup_manifest.get("contentDigest"),
            "entryCount": len(entries),
            "previousInstallationPresent": expected_installation is not None,
        },
        "actions": actions,
        "changes": changes,
        "conflicts": conflicts,
        "preserved": preserved,
        "stateChange": state_action,
        "verification": None,
    }
    if dry_run:
        return result
    if conflicts:
        details = "; ".join(f"{item['path']}: {item['reason']}" for item in conflicts)
        raise LifecycleError("restore blocked by conflicts: " + details)

    # Safety snapshot for rollback if restore application fails midway.
    safety_targets: dict[Path, tuple[bytes, int] | None] = {}
    for action_item in actions:
        if action_item["action"] not in {"create", "replace", "remove", "unchanged"}:
            continue
        target = target_root / action_item["path"]
        kind = target_kind(target)
        if kind == "file":
            safety_targets[target] = (target.read_bytes(), target.stat().st_mode)
        elif kind == "absent":
            safety_targets[target] = None
    safety_state = None
    if current_state_path.is_file() and target_kind(current_state_path) == "file":
        safety_state = (current_state_path.read_bytes(), current_state_path.stat().st_mode)

    try:
        for item in actions:
            rel = item["path"]
            target = target_root / rel
            if item["action"] in {"create", "replace"}:
                entry = next(e for e in entries if e["path"] == rel)
                payload = backup_dir / "payload" / rel
                _atomic_deploy_from_path(payload, target, entry["sha256"])
            elif item["action"] == "remove":
                if target_kind(target) == "file":
                    target.unlink()
                    _prune_empty_parents(target.parent, target_root)
        if state_action == "write-state":
            atomic_write_bytes(current_state_path, json_bytes(expected_installation))
        elif state_action == "remove-state":
            current_state_path.unlink(missing_ok=True)
        # Verify restored files and state; copying alone is not proof of success.
        for entry in entries:
            rel = entry["path"]
            target = target_root / rel
            if entry["existed"]:
                if target_kind(target) != "file" or target.stat().st_size != entry["size"] or staging.sha256_file(target) != entry["sha256"]:
                    raise LifecycleError(f"restore verification failed for restored file: {rel}")
            else:
                if target_kind(target) != "absent":
                    raise LifecycleError(f"restore verification failed: path should be absent: {rel}")
        if expected_installation is not None:
            installed = load_installation(state_dir)
            if installed != expected_installation:
                raise LifecycleError("restore verification failed: installation metadata does not match backup")
            if not verify_installation_report(target_root, state_dir)["ok"]:
                raise LifecycleError("restore verification failed: installed files do not match restored metadata")
        elif current_state_path.exists():
            raise LifecycleError("restore verification failed: installation metadata should be absent")
    except Exception as exc:
        rollback_errors = []
        for target, snapshot in safety_targets.items():
            try:
                if snapshot is None:
                    if target_kind(target) == "file":
                        target.unlink()
                        _prune_empty_parents(target.parent, target_root)
                else:
                    data, mode = snapshot
                    atomic_write_bytes(target, data)
                    os.chmod(target, mode & 0o7777)
            except Exception as rollback_exc:
                rollback_errors.append(f"{target}: {rollback_exc}")
        try:
            if safety_state is None:
                current_state_path.unlink(missing_ok=True)
            else:
                data, mode = safety_state
                atomic_write_bytes(current_state_path, data)
                os.chmod(current_state_path, mode & 0o7777)
        except Exception as rollback_exc:
            rollback_errors.append(f"{current_state_path}: {rollback_exc}")
        raise LifecycleError(
            f"restore failed and safety rollback was attempted: {exc}; "
            + ("safety rollback succeeded" if not rollback_errors else "safety rollback errors: " + "; ".join(rollback_errors))
        ) from exc

    clear_transactions_for_backup(state_dir, backup_dir)
    result["verification"] = {
        "ok": True,
        "checkedFiles": len(entries),
        "restoredFiles": changes["create"] + changes["replace"],
        "removedFiles": changes["remove"],
        "stateChange": state_action,
    }
    result["selfVerification"] = verify_installation_report(target_root, state_dir) if expected_installation is not None else {
        "ok": not current_state_path.exists(),
        "trackedInstallationPresent": False,
    }
    return result


def status_report(target_root: Path, state_dir: Path, stage_dir: Path) -> dict:
    target_root = target_root.resolve()
    state_dir = state_dir.resolve()
    stage_dir = stage_dir.resolve()
    installation_error = None
    installation = None
    try:
        installation = load_installation(state_dir)
    except LifecycleError as exc:
        installation_error = str(exc)
    managed_files = {entry["path"] for entry in installation["files"]} if installation else set()
    applet_states = applet_state_info(target_root, installation)
    unmanaged = find_unmanaged_files(target_root, managed_files)
    verification = None
    if installation is not None:
        verification = verify_installation_report(target_root, state_dir)
    if installation_error:
        state = "invalid-installation-metadata"
    elif installation is not None:
        state = "managed-ok" if verification["ok"] else "managed-degraded"
    elif any(item["state"] != "missing" for item in applet_states["applets"]) or applet_states["sharedStyles"]["state"] != "missing":
        state = "unmanaged-existing"
    else:
        state = "not-installed"

    staged = None
    stage_manifest = stage_dir / staging.MANIFEST_NAME
    if stage_manifest.is_file():
        try:
            manifest = json.loads(stage_manifest.read_text(encoding="utf-8"))
            staged = {
                "manifestPath": str(stage_manifest),
                "manifestSha256": staging.sha256_file(stage_manifest),
                "packageDigest": package_digest(manifest),
                "fileCount": len(manifest.get("files", [])),
                "generatedCount": len(manifest.get("generatedFiles", [])),
            }
        except (OSError, json.JSONDecodeError, KeyError):
            staged = {"manifestPath": str(stage_manifest), "error": "invalid staged manifest"}
    pending = pending_transactions(state_dir)
    backups_dir = state_dir / "backups"
    backups = []
    if backups_dir.is_dir():
        for path in sorted(backups_dir.iterdir()):
            if path.is_dir() and not path.name.startswith("."):
                backups.append({"name": path.name, "path": str(path)})
    update_available = bool(
        installation and staged and not staged.get("error")
        and installation["packageDigest"] != staged.get("packageDigest")
    )
    return {
        "command": "status",
        "targetRoot": str(target_root),
        "stateDir": str(state_dir),
        "state": state,
        "installationError": installation_error,
        "installation": {
            "managed": installation is not None,
            "packageDigest": installation["packageDigest"] if installation else None,
            "sourceManifest": installation["sourceManifest"] if installation else None,
            "installedAt": installation.get("installedAt") if installation else None,
            "fileCount": len(installation["files"]) if installation else 0,
            "applets": list(installation["applets"]) if installation else [],
        } if installation else None,
        "verification": verification,
        "appletStates": applet_states,
        "unmanagedFiles": unmanaged,
        "staged": staged,
        "updateAvailable": update_available,
        "pendingTransactions": [
            {
                "transactionId": item.get("transactionId"),
                "status": item.get("status"),
                "mode": item.get("mode"),
                "startedAt": item.get("startedAt"),
                "backupDir": item.get("backupDir"),
                "operations": len(item.get("operations", [])),
            }
            for item in pending
        ],
        "interruptedDeployment": bool(pending),
        "backups": backups,
        "panelIntegration": PANEL_INTEGRATION,
        "privateStateExcluded": PANEL_INTEGRATION["privateStateExcluded"],
    }


def recover_pending(target_root: Path, state_dir: Path, *, dry_run: bool) -> dict:
    target_root = target_root.resolve()
    state_dir = state_dir.resolve()
    pending = pending_transactions(state_dir)
    if not pending:
        return {
            "command": "recover",
            "dryRun": dry_run,
            "recovered": False,
            "status": "nothing-to-recover",
        }
    pending.sort(key=lambda item: item.get("startedAt", ""), reverse=True)
    journal = pending[0]
    journal_target = journal.get("targetRoot")
    if journal_target and Path(journal_target).resolve() != target_root:
        raise LifecycleError(
            f"transaction target root {journal_target} does not match requested target root {target_root}"
        )
    backup_dir = journal.get("backupDir")
    if not backup_dir:
        raise LifecycleError("pending transaction has no backupDir; cannot recover")
    restore_result = restore_backup(Path(backup_dir), target_root, state_dir, dry_run=dry_run)
    if not dry_run:
        Path(journal["_path"]).unlink(missing_ok=True)
    restore_result["command"] = "recover"
    restore_result["recovered"] = not dry_run
    restore_result["transactionId"] = journal.get("transactionId")
    return restore_result


def print_result(result: dict, json_mode: bool) -> None:
    if json_mode:
        print(json.dumps(result, indent=2))
        return
    command = result.get("command", "result")
    print(f"COMMAND {command}")
    if command in {"build", "validate"}:
        stage = result.get("stage", {})
        print(f"STAGE path={stage.get('stageDir')} files={stage.get('fileCount')} generated={stage.get('generatedCount')} packageDigest={stage.get('packageDigest')}")
        print(f"MANIFEST {stage.get('manifestPath')}")
        return
    if command == "backup":
        backup = result.get("backup", {})
        print(f"BACKUP destination={backup.get('destination')} entries={backup.get('entryCount')} packageDigest={backup.get('packageDigest')} verified={result.get('verified')}")
        return
    if command == "verify":
        print(f"VERIFY ok={result.get('ok')} kind={result.get('kind')}")
        for key in ("checkedFiles", "okFiles", "missing", "modified", "backupDir", "entryCount"):
            if key in result:
                print(f"{key.upper()} {result[key]}")
        return
    target = result.get("targetRoot")
    state = result.get("state")
    if target:
        print(f"TARGET {target}")
    if state:
        print(f"STATE {state}")
    changes = result.get("changes")
    if changes:
        for key in ("create", "replace", "remove", "unchanged", "conflict"):
            paths = changes.get(key, [])
            print(f"{key.upper()} {len(paths)}")
            for rel in paths:
                print(f"  {rel}")
    if "preserved" in result and result["preserved"]:
        print(f"PRESERVE_UNMANAGED {len(result['preserved'])}")
        for rel in result["preserved"]:
            print(f"  {rel}")
    if result.get("backup"):
        backup = result["backup"]
        print(f"BACKUP destination={backup.get('destination')} created={backup.get('created')} required={backup.get('required')}")
    if result.get("stateChange"):
        print(f"STATE_CHANGE {result['stateChange']}")
    if result.get("panelIntegration"):
        pi = result["panelIntegration"]
        print(f"PANEL_INTEGRATION automatic={pi['automaticPanelEditingSupported']} requiresAuthorization={pi['requiresUserAuthorization'] if 'requiresUserAuthorization' in pi else pi['requiresExplicitUserAuthorization']}")
    if result.get("verification"):
        verification = result["verification"]
        print(f"VERIFICATION ok={verification.get('ok')} checked={verification.get('checkedFiles')}")
    if result.get("error"):
        print(f"ERROR {result['error']}")


def cmd_build_validate(args, command: str) -> tuple[dict, int]:
    manifest, manifest_path = prepare_stage(
        args.stage_dir, args.source_dir, args.inventory, use_existing=(command == "validate")
    )
    result = {
        "command": command,
        "dryRun": False,
        "stage": {
            "stageDir": str(args.stage_dir.resolve()),
            "manifestPath": str(manifest_path),
            "manifestSha256": staging.sha256_file(manifest_path),
            "packageDigest": package_digest(manifest),
            "fileCount": len(manifest["files"]),
            "generatedCount": len(manifest.get("generatedFiles", [])),
            "applets": list(manifest.get("components", {}).get("applets", [])),
            "sourceInventory": manifest.get("sourceInventory", {}),
        },
    }
    return result, 0


def cmd_install_update(args, mode: str) -> tuple[dict, int]:
    manifest, manifest_path = prepare_stage(
        args.stage_dir, args.source_dir, args.inventory, use_existing=args.use_existing_stage
    )
    plan = plan_install(
        args.target_root, args.state_dir, manifest, manifest_path,
        mode=mode, adopt_existing=args.adopt_existing,
        dry_run=args.dry_run, stage_dir=args.stage_dir,
    )
    if args.dry_run:
        return plan, 0
    if plan["conflicts"]:
        details = "; ".join(f"{item['path']}: {item['reason']}" for item in plan["conflicts"])
        raise LifecycleError("deployment blocked by conflicts: " + details)
    result = apply_install_plan(plan, manifest, manifest_path, args.stage_dir)
    return result, 0


def cmd_status(args) -> tuple[dict, int]:
    return status_report(args.target_root, args.state_dir, args.stage_dir), 0


def cmd_backup(args) -> tuple[dict, int]:
    target_root = args.target_root.resolve()
    state_dir = args.state_dir.resolve()
    installation = load_installation(state_dir)
    if installation is None:
        raise LifecycleError("no managed Top Bar installation found to back up")
    verify_installation_or_raise(target_root, state_dir)
    label = args.label or "backup"
    manifest, destination = create_backup(
        target_root, state_dir, installation,
        [entry["path"] for entry in installation["files"]], label,
    )
    verify_backup(destination)
    return {
        "command": "backup",
        "targetRoot": str(target_root),
        "stateDir": str(state_dir),
        "backup": {
            "destination": str(destination),
            "created": True,
            "entryCount": len(manifest.get("entries", [])),
            "packageDigest": manifest.get("packageDigest"),
            "contentDigest": manifest.get("contentDigest"),
            "label": manifest.get("label"),
            "createdAt": manifest.get("createdAt"),
        },
        "verified": True,
    }, 0


def cmd_restore(args) -> tuple[dict, int]:
    result = restore_backup(args.backup, args.target_root, args.state_dir, dry_run=args.dry_run)
    return result, 0


def cmd_verify(args) -> tuple[dict, int]:
    if args.backup is not None:
        manifest, backup_dir = verify_backup(args.backup)
        result = {
            "command": "verify",
            "kind": "backup",
            "ok": True,
            "backupDir": str(backup_dir),
            "entryCount": len(manifest.get("entries", [])),
            "packageDigest": manifest.get("packageDigest"),
            "contentDigest": manifest.get("contentDigest"),
        }
        return result, 0
    report = verify_installation_report(args.target_root.resolve(), args.state_dir.resolve())
    result = {"command": "verify", "kind": "installation", **report}
    return result, 0 if report["ok"] else 1


def cmd_recover(args) -> tuple[dict, int]:
    result = recover_pending(args.target_root, args.state_dir, dry_run=args.dry_run)
    return result, 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Top Bar-specific lifecycle: build, validate, install, update, backup, restore, verify, status, and dry-run planning."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_source_options(p):
        p.add_argument("--stage-dir", type=Path, default=DEFAULT_STAGE_DIR)
        p.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
        p.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
        p.add_argument("--json", action="store_true")

    def add_target_options(p):
        p.add_argument("--target-root", type=Path, default=DEFAULT_TARGET_ROOT)
        p.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR)
        p.add_argument("--json", action="store_true")

    p_build = sub.add_parser("build", help="build and validate a staging tree using build_stage.py")
    add_source_options(p_build)
    p_build.set_defaults(func=lambda a: cmd_build_validate(a, "build"))

    p_validate = sub.add_parser("validate", help="validate an existing staging tree using build_stage.py")
    add_source_options(p_validate)
    p_validate.set_defaults(func=lambda a: cmd_build_validate(a, "validate"))

    for name, mode in (("install", "install"), ("update", "update")):
        p = sub.add_parser(name, help=f"{name} the managed Top Bar installation")
        add_source_options(p)
        p.add_argument("--target-root", type=Path, default=DEFAULT_TARGET_ROOT)
        p.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR)
        p.add_argument("--adopt-existing", action="store_true", help="explicitly back up/adopt unmanaged existing Top Bar target files")
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--use-existing-stage", action="store_true", help="validate/use --stage-dir instead of rebuilding")
        p.set_defaults(func=lambda a, m=mode: cmd_install_update(a, m))

    p_status = sub.add_parser("status", help="inspect managed installation, staging, backups, and drift")
    add_target_options(p_status)
    p_status.add_argument("--stage-dir", type=Path, default=DEFAULT_STAGE_DIR)
    p_status.set_defaults(func=cmd_status)

    p_backup = sub.add_parser("backup", help="back up the currently managed installation")
    add_target_options(p_backup)
    p_backup.add_argument("--label", default=None)
    p_backup.set_defaults(func=cmd_backup)

    p_restore = sub.add_parser("restore", help="validate, preview, and restore a Top Bar backup")
    add_target_options(p_restore)
    p_restore.add_argument("--backup", type=Path, required=True)
    p_restore.add_argument("--dry-run", action="store_true")
    p_restore.set_defaults(func=cmd_restore)

    p_verify = sub.add_parser("verify", help="verify managed installation or a backup")
    add_target_options(p_verify)
    p_verify.add_argument("--backup", type=Path, default=None)
    p_verify.set_defaults(func=cmd_verify)

    p_recover = sub.add_parser("recover", help="recover an interrupted deployment from its transaction backup")
    add_target_options(p_recover)
    p_recover.add_argument("--dry-run", action="store_true")
    p_recover.set_defaults(func=cmd_recover)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    json_mode = bool(getattr(args, "json", False))
    try:
        result, code = args.func(args)
        print_result(result, json_mode)
        return code
    except LifecycleError as exc:
        if json_mode:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        if json_mode:
            print(json.dumps({"ok": False, "error": f"filesystem operation failed: {exc}"}, indent=2))
        else:
            print(f"error: filesystem operation failed: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("error: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
