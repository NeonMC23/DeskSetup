# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Reusable lifecycle engine for simple managed file and config-key domains.

Top Bar keeps its specialized lifecycle in tools/topbar/lifecycle.py. This
module provides a smaller, explicit ownership engine for domains that manage
static files plus a reviewed set of single-line KDE-style config keys.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import posixpath
import re
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

STAGE_MANIFEST_FILE = "STAGE_MANIFEST.json"
INSTALLATION_FILE = "installation.json"
BACKUP_MANIFEST_FILE = "BACKUP_MANIFEST.json"
BACKUP_SCHEMA_VERSION = 1
INSTALLATION_SCHEMA_VERSION = 1
TRANSACTION_SCHEMA_VERSION = 1
STAGE_SCHEMA_VERSION = 1
SOURCE_SCHEMA_VERSION = 1
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
FILE_MODE_RE = re.compile(r"^0[0-7]{3}$")
SETTING_TOKEN_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
ALLOWED_ORIGINS = {"managed", "adopted-existing", "absent"}


class ResourceLifecycleError(RuntimeError):
    """Actionable failure in the generic managed-resource lifecycle."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def sha256_json(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def timestamp_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def is_safe_relative(rel: object) -> bool:
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
        return False
    return all(part not in ("", ".", "..") for part in rel.split("/"))


def require_safe_relative(rel: object, label: str = "path") -> str:
    if not is_safe_relative(rel):
        raise ResourceLifecycleError(f"unsafe relative {label}: {rel!r}")
    return str(rel)


FILE_ROOTS = {"data", "config", "lib"}


def file_root(entry: dict) -> str:
    root = entry.get("root", "data")
    if root not in FILE_ROOTS:
        raise ResourceLifecycleError(f"unsupported managed file root: {root!r}")
    return root


def resolve_file_path(
    target_root: Path,
    config_root: Path,
    entry: dict,
    lib_root: Path | None = None,
) -> Path:
    root_name = file_root(entry)
    if root_name == "config":
        root = config_root
    elif root_name == "lib":
        if lib_root is None:
            raise ResourceLifecycleError(
                "managed file uses the lib root but no lib root was provided"
            )
        root = lib_root
    else:
        root = target_root
    return root / entry["path"]


def file_root_fields(entry: dict) -> dict:
    root_name = file_root(entry)
    return {"root": root_name} if root_name != "data" else {}


def validate_file_mode(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not FILE_MODE_RE.fullmatch(value):
        raise ResourceLifecycleError(f"invalid managed file mode: {value!r}")
    return value


def file_mode_fields(entry: dict) -> dict:
    mode = validate_file_mode(entry.get("mode"))
    return {"mode": mode} if mode is not None else {}


def _mode_int(entry: dict) -> int | None:
    mode = validate_file_mode(entry.get("mode"))
    return int(mode, 8) if mode is not None else None


def resolve_symlink_target_path(entry_path: str, link_target: str) -> str:
    """Resolve a relative managed symlink target to a safe managed path."""
    entry_path = require_safe_relative(entry_path, "symlink path")
    link_target = require_safe_relative(link_target, "symlink link target")
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(entry_path), link_target))
    return require_safe_relative(resolved, "resolved symlink target")


def target_kind(path: Path) -> str:
    if path.is_symlink():
        return "symlink"
    if path.is_dir():
        return "directory"
    if path.exists():
        return "file"
    return "absent"


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2) + "\n").encode("utf-8")


def atomic_write_bytes(path: Path, data: bytes, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.tmp-", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, mode & 0o7777)
        os.replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)


def atomic_write_json(path: Path, value: object, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(path, json_bytes(value), mode)


def read_json_file(path: Path, label: str) -> dict:
    if not path.is_file() or path.is_symlink():
        raise ResourceLifecycleError(f"{label} is missing or not a regular file: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ResourceLifecycleError(f"cannot read {label}: {exc}") from exc
    if not isinstance(data, dict):
        raise ResourceLifecycleError(f"{label} must be a JSON object")
    return data


def setting_id(config_file: str, group: str, key: str) -> str:
    return f"{config_file} [{group}] {key}"


def validate_setting_entry(entry: object) -> dict:
    if not isinstance(entry, dict):
        raise ResourceLifecycleError("setting entry must be an object")
    config_file = require_safe_relative(entry.get("configFile"), "config file")
    group = entry.get("group")
    key = entry.get("key")
    value = entry.get("value")
    if not isinstance(group, str) or not SETTING_TOKEN_RE.fullmatch(group):
        raise ResourceLifecycleError(f"invalid config group: {group!r}")
    if not isinstance(key, str) or not SETTING_TOKEN_RE.fullmatch(key):
        raise ResourceLifecycleError(f"invalid config key: {key!r}")
    if not isinstance(value, str) or "\n" in value or "\r" in value:
        raise ResourceLifecycleError(f"invalid config value for {setting_id(config_file, group, key)}")
    return {
        "configFile": config_file,
        "group": group,
        "key": key,
        "value": value,
    }


def normalize_settings(settings: object) -> list[dict]:
    if not isinstance(settings, list):
        raise ResourceLifecycleError("settings must be a list")
    normalized = [validate_setting_entry(item) for item in settings]
    ids = [setting_id(item["configFile"], item["group"], item["key"]) for item in normalized]
    if len(ids) != len(set(ids)):
        raise ResourceLifecycleError("duplicate setting entries")
    return sorted(normalized, key=lambda item: (item["configFile"], item["group"], item["key"]))


def normalize_owned_directories(value: object) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ResourceLifecycleError("ownedDirectories must be a list")
    dirs = sorted({require_safe_relative(item, "owned directory") for item in value})
    return dirs


def validate_source_manifest(
    manifest: object,
    domain_id: str,
    validator=None,
) -> dict:
    if not isinstance(manifest, dict):
        raise ResourceLifecycleError("source manifest must be an object")
    if manifest.get("schemaVersion") != SOURCE_SCHEMA_VERSION:
        raise ResourceLifecycleError("unsupported source manifest schemaVersion")
    if not isinstance(manifest.get("id"), str) or not manifest["id"]:
        raise ResourceLifecycleError("source manifest id is required")
    if manifest.get("domain") != domain_id:
        raise ResourceLifecycleError(
            f"source manifest domain {manifest.get('domain')!r} does not match {domain_id!r}"
        )
    if manifest.get("hashAlgorithm") != "sha256":
        raise ResourceLifecycleError("source manifest hashAlgorithm must be sha256")
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ResourceLifecycleError("source manifest files must be a list")
    sources = set()
    targets = set()
    for entry in files:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("source file entry must be an object")
        source = require_safe_relative(entry.get("source"), "source path")
        target = require_safe_relative(entry.get("target"), "target path")
        file_root(entry)
        validate_file_mode(entry.get("mode"))
        if source == "manifest.json":
            raise ResourceLifecycleError("manifest.json cannot be a managed source entry")
        if source in sources:
            raise ResourceLifecycleError(f"duplicate source path: {source}")
        if target in targets:
            raise ResourceLifecycleError(f"duplicate target path: {target}")
        if not isinstance(entry.get("sha256"), str) or not SHA256_RE.fullmatch(entry["sha256"]):
            raise ResourceLifecycleError(f"invalid sha256 for source file: {source}")
        size = entry.get("size")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise ResourceLifecycleError(f"invalid size for source file: {source}")
        sources.add(source)
        targets.add(target)
    raw_symlinks = manifest.get("symlinks", [])
    if not isinstance(raw_symlinks, list):
        raise ResourceLifecycleError("source manifest symlinks must be a list")
    for entry in raw_symlinks:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("source symlink entry must be an object")
        source = require_safe_relative(entry.get("source"), "symlink source path")
        target = require_safe_relative(entry.get("target"), "symlink target path")
        require_safe_relative(entry.get("linkTarget"), "symlink link target")
        file_root(entry)
        if entry.get("mode") is not None:
            raise ResourceLifecycleError(f"symlink entry must not declare a file mode: {source}")
        if source == "manifest.json":
            raise ResourceLifecycleError("manifest.json cannot be a managed source entry")
        if source in sources:
            raise ResourceLifecycleError(f"duplicate source path: {source}")
        if target in targets:
            raise ResourceLifecycleError(f"duplicate target path: {target}")
        sources.add(source)
        targets.add(target)
    build_sources = manifest.get("sources", [])
    if not isinstance(build_sources, list):
        raise ResourceLifecycleError("source manifest sources must be a list")
    for entry in build_sources:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("source input entry must be an object")
        source = require_safe_relative(entry.get("path"), "source input path")
        if source == "manifest.json":
            raise ResourceLifecycleError("manifest.json cannot be a source input entry")
        if source in sources:
            raise ResourceLifecycleError(f"duplicate source path: {source}")
        validate_file_mode(entry.get("mode"))
        if not isinstance(entry.get("sha256"), str) or not SHA256_RE.fullmatch(entry["sha256"]):
            raise ResourceLifecycleError(f"invalid sha256 for source input: {source}")
        size = entry.get("size")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise ResourceLifecycleError(f"invalid size for source input: {source}")
        sources.add(source)
    generated_files = manifest.get("generatedFiles", [])
    if not isinstance(generated_files, list):
        raise ResourceLifecycleError("source manifest generatedFiles must be a list")
    for entry in generated_files:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("generated file entry must be an object")
        target = require_safe_relative(entry.get("target"), "generated target path")
        file_root(entry)
        validate_file_mode(entry.get("mode"))
        if target in targets:
            raise ResourceLifecycleError(f"duplicate managed target path: {target}")
        targets.add(target)
    for entry in raw_symlinks:
        resolved = resolve_symlink_target_path(entry["target"], entry["linkTarget"])
        if resolved == entry["target"]:
            raise ResourceLifecycleError(f"symlink cannot target itself: {entry['source']}")
        if resolved not in targets:
            raise ResourceLifecycleError(
                f"symlink target is not a managed file or symlink: {entry['source']} -> {entry['linkTarget']}"
            )
    normalize_settings(manifest.get("settings"))
    normalize_owned_directories(manifest.get("ownedDirectories"))
    prerequisites = manifest.get("prerequisites", [])
    if not isinstance(prerequisites, list) or any(not isinstance(item, dict) for item in prerequisites):
        raise ResourceLifecycleError("prerequisites must be a list of objects")
    if validator is not None:
        validator(manifest)
    return manifest


def load_source_manifest(
    manifest_path: Path,
    domain_id: str,
    validator=None,
) -> tuple[dict, Path]:
    manifest_path = manifest_path.resolve()
    manifest = read_json_file(manifest_path, "source ownership manifest")
    validate_source_manifest(manifest, domain_id, validator)
    return manifest, manifest_path


def validate_source_tree(
    source_dir: Path,
    manifest: dict,
    manifest_path: Path,
) -> None:
    source_root = source_dir.resolve()
    manifest_path = manifest_path.resolve()
    if not source_root.is_dir():
        raise ResourceLifecycleError(f"canonical source directory not found: {source_root}")
    try:
        manifest_rel = manifest_path.relative_to(source_root).as_posix()
    except ValueError as exc:
        raise ResourceLifecycleError("source manifest must live inside the source directory") from exc
    expected_files = {manifest_rel}
    for entry in manifest["files"]:
        path = source_root / entry["source"]
        if target_kind(path) != "file":
            raise ResourceLifecycleError(f"source file missing or not regular: {entry['source']}")
        if path.stat().st_size != entry["size"] or sha256_file(path) != entry["sha256"]:
            raise ResourceLifecycleError(f"source checksum or size mismatch: {entry['source']}")
        expected_mode = validate_file_mode(entry.get("mode"))
        if expected_mode is not None and (path.stat().st_mode & 0o777) != int(expected_mode, 8):
            raise ResourceLifecycleError(
                f"source file mode mismatch for {entry['source']}: "
                f"expected {expected_mode}, got {path.stat().st_mode & 0o777:04o}"
            )
        expected_files.add(entry["source"])
    for entry in manifest.get("symlinks", []):
        source = entry["source"]
        path = source_root / source
        if target_kind(path) != "symlink":
            raise ResourceLifecycleError(f"source symlink missing or not a symlink: {source}")
        try:
            actual_target = os.readlink(path)
        except OSError as exc:
            raise ResourceLifecycleError(f"cannot read source symlink {source}: {exc}") from exc
        if actual_target != entry["linkTarget"]:
            raise ResourceLifecycleError(
                f"source symlink target mismatch for {source}: "
                f"expected {entry['linkTarget']!r}, got {actual_target!r}"
            )
        expected_files.add(source)
    for entry in manifest.get("sources", []):
        path = source_root / entry["path"]
        if target_kind(path) != "file":
            raise ResourceLifecycleError(f"source input missing or not regular: {entry['path']}")
        if path.stat().st_size != entry["size"] or sha256_file(path) != entry["sha256"]:
            raise ResourceLifecycleError(f"source input checksum or size mismatch: {entry['path']}")
        expected_mode = validate_file_mode(entry.get("mode"))
        if expected_mode is not None and (path.stat().st_mode & 0o777) != int(expected_mode, 8):
            raise ResourceLifecycleError(
                f"source input mode mismatch for {entry['path']}: "
                f"expected {expected_mode}, got {path.stat().st_mode & 0o777:04o}"
            )
        expected_files.add(entry["path"])
    actual_files = {
        path.relative_to(source_root).as_posix()
        for path in source_root.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    missing = sorted(expected_files - actual_files)
    extra = sorted(actual_files - expected_files)
    if missing:
        raise ResourceLifecycleError("source tree missing file(s): " + ", ".join(missing))
    if extra:
        raise ResourceLifecycleError("source tree contains unexpected file(s): " + ", ".join(extra))


def _static_stage_entries(manifest: dict) -> list[dict]:
    entries = []
    for entry in manifest["files"]:
        item = {
            "path": entry["target"],
            "sha256": entry["sha256"],
            "size": entry["size"],
        }
        item.update(file_root_fields(entry))
        item.update(file_mode_fields(entry))
        entries.append(item)
    return sorted(entries, key=lambda item: item["path"])


def _static_symlink_entries(manifest: dict) -> list[dict]:
    entries = []
    for entry in manifest.get("symlinks", []):
        item = {
            "path": entry["target"],
            "linkTarget": entry["linkTarget"],
        }
        item.update(file_root_fields(entry))
        entries.append(item)
    return sorted(entries, key=lambda item: item["path"])


def _generated_target_map(manifest: dict) -> dict[str, dict]:
    return {
        entry["target"]: entry
        for entry in manifest.get("generatedFiles", [])
    }


def _stage_generated_entry(entry: dict, staged: dict) -> dict:
    path = entry["target"]
    if not isinstance(staged, dict):
        raise ResourceLifecycleError(f"generated file entry malformed: {path}")
    for key in ("path", "sha256", "size"):
        if key not in staged:
            raise ResourceLifecycleError(f"generated file entry missing {key}: {path}")
    if staged.get("path") != path:
        raise ResourceLifecycleError(f"generated file path mismatch: {path}")
    expected_meta = {"path": path}
    expected_meta.update(file_root_fields(entry))
    expected_meta.update(file_mode_fields(entry))
    for key in set(staged) - {"sha256", "size"}:
        if key not in expected_meta or staged.get(key) != expected_meta[key]:
            raise ResourceLifecycleError(
                f"generated file metadata mismatch for {path}: {key}"
            )
    for key, value in expected_meta.items():
        if staged.get(key) != value:
            raise ResourceLifecycleError(
                f"generated file metadata mismatch for {path}: {key}"
            )
    return {
        "path": path,
        "sha256": staged["sha256"],
        "size": staged["size"],
        **file_root_fields(entry),
        **file_mode_fields(entry),
    }


def package_digest(stage_manifest: dict) -> str:
    payload = {
        "domain": stage_manifest["domain"],
        "sourceManifest": stage_manifest["sourceManifest"],
        "files": stage_manifest["files"],
        "settings": stage_manifest["settings"],
    }
    if stage_manifest.get("generatedFiles"):
        payload["generatedFiles"] = stage_manifest["generatedFiles"]
    if stage_manifest.get("symlinks"):
        payload["symlinks"] = stage_manifest["symlinks"]
    if stage_manifest.get("build") is not None:
        payload["build"] = stage_manifest["build"]
    return sha256_json(payload)


def validate_stage_path(stage_dir: Path, source_dir: Path, repo_root: Path) -> Path:
    stage_root = stage_dir.resolve()
    source_root = source_dir.resolve()
    resolved_repo = repo_root.resolve()
    if stage_root == Path(stage_root.anchor) or stage_root == Path.home().resolve():
        raise ResourceLifecycleError(f"refusing unsafe staging path: {stage_root}")
    if stage_root == resolved_repo or stage_root in resolved_repo.parents:
        raise ResourceLifecycleError(
            f"refusing staging path that is the repository or its parent: {stage_root}"
        )
    if stage_root == source_root or stage_root.is_relative_to(source_root):
        raise ResourceLifecycleError(
            f"refusing staging path inside canonical source tree: {stage_root}"
        )
    for name in ("themes", "docs", "tests", "tools", "configurations", "palettes", ".git"):
        protected = resolved_repo / name
        if stage_root == protected or stage_root.is_relative_to(protected):
            raise ResourceLifecycleError(
                f"refusing staging path inside protected repository directory: {stage_root}"
            )
    return stage_root


def validate_stage(
    stage_dir: Path,
    source_dir: Path,
    manifest_path: Path,
    domain_id: str,
    *,
    repo_root: Path,
    validator=None,
    stage_validator=None,
    stage_context: dict | None = None,
) -> dict:
    stage_root = validate_stage_path(stage_dir, source_dir, repo_root)
    source_manifest, source_manifest_path = load_source_manifest(
        manifest_path, domain_id, validator
    )
    validate_source_tree(source_dir, source_manifest, source_manifest_path)
    if not stage_root.is_dir():
        raise ResourceLifecycleError(f"staging directory does not exist: {stage_root}")
    stage_manifest = read_json_file(
        stage_root / STAGE_MANIFEST_FILE, "stage manifest"
    )
    if stage_manifest.get("schemaVersion") != STAGE_SCHEMA_VERSION:
        raise ResourceLifecycleError("unsupported stage manifest schemaVersion")
    if stage_manifest.get("id") != "desksetup-managed-resources-stage":
        raise ResourceLifecycleError("unexpected stage manifest id")
    if stage_manifest.get("format") != "desksetup-managed-resources-stage":
        raise ResourceLifecycleError("unexpected stage manifest format")
    if stage_manifest.get("domain") != domain_id:
        raise ResourceLifecycleError("stage manifest domain mismatch")
    if stage_manifest.get("hashAlgorithm") != "sha256":
        raise ResourceLifecycleError("stage manifest hashAlgorithm mismatch")
    expected_source = {
        "id": source_manifest["id"],
        "sha256": sha256_file(source_manifest_path),
    }
    if stage_manifest.get("sourceManifest") != expected_source:
        raise ResourceLifecycleError("stage manifest source inventory checksum drift")
    static_entries = _static_stage_entries(source_manifest)
    static_symlink_entries = _static_symlink_entries(source_manifest)
    generated_targets = _generated_target_map(source_manifest)
    staged_symlinks = stage_manifest.get("symlinks", [])
    if not isinstance(staged_symlinks, list):
        raise ResourceLifecycleError("stage manifest symlinks must be a list")
    if staged_symlinks != static_symlink_entries:
        raise ResourceLifecycleError("stage manifest symlink resources differ from source manifest")
    staged_files = stage_manifest.get("files")
    if not isinstance(staged_files, list):
        raise ResourceLifecycleError("stage manifest files must be a list")
    if generated_targets:
        by_path = {
            entry.get("path"): entry
            for entry in staged_files
            if isinstance(entry, dict)
        }
        expected_paths_set = {entry["path"] for entry in static_entries} | set(
            generated_targets
        )
        if set(by_path) != expected_paths_set or len(by_path) != len(staged_files):
            raise ResourceLifecycleError(
                "stage manifest file resources differ from source manifest"
            )
        for static_entry in static_entries:
            if by_path.get(static_entry["path"]) != static_entry:
                raise ResourceLifecycleError(
                    "stage manifest file resources differ from source manifest"
                )
        for path, generated_entry in generated_targets.items():
            _stage_generated_entry(generated_entry, by_path.get(path))
        expected_generated = sorted(generated_targets)
        if stage_manifest.get("generatedFiles") != expected_generated:
            raise ResourceLifecycleError(
                "stage manifest generatedFiles differ from source manifest"
            )
        if not isinstance(stage_manifest.get("build"), dict):
            raise ResourceLifecycleError("stage manifest build metadata is missing")
    else:
        if stage_manifest.get("files") != static_entries:
            raise ResourceLifecycleError("stage manifest file resources differ from source manifest")
        if stage_manifest.get("generatedFiles"):
            raise ResourceLifecycleError("unexpected generatedFiles in static stage manifest")
        if stage_manifest.get("build") is not None:
            raise ResourceLifecycleError("unexpected build metadata in static stage manifest")
    if stage_manifest.get("settings") != normalize_settings(source_manifest.get("settings")):
        raise ResourceLifecycleError("stage manifest settings differ from source manifest")
    if stage_manifest.get("ownedDirectories") != normalize_owned_directories(
        source_manifest.get("ownedDirectories")
    ):
        raise ResourceLifecycleError("stage manifest ownedDirectories differ from source manifest")
    if stage_manifest.get("prerequisites") != source_manifest.get("prerequisites", []):
        raise ResourceLifecycleError("stage manifest prerequisites differ from source manifest")
    if stage_manifest.get("packageDigest") != package_digest(stage_manifest):
        raise ResourceLifecycleError("stage manifest packageDigest mismatch")
    payload_root = stage_root / "payload"
    expected_paths = {entry["path"] for entry in stage_manifest["files"]} | {
        entry["path"] for entry in staged_symlinks
    }
    expected_roots = {
        entry["target"]: file_root(entry)
        for entry in source_manifest["files"]
    }
    expected_roots.update(
        {
            entry["target"]: file_root(entry)
            for entry in source_manifest.get("generatedFiles", [])
        }
    )
    expected_roots.update(
        {
            entry["target"]: file_root(entry)
            for entry in source_manifest.get("symlinks", [])
        }
    )
    for entry in stage_manifest["files"]:
        path = payload_root / entry["path"]
        if target_kind(path) != "file":
            raise ResourceLifecycleError(f"staged payload missing or not regular: {entry['path']}")
        if path.stat().st_size != entry["size"] or sha256_file(path) != entry["sha256"]:
            raise ResourceLifecycleError(f"staged payload checksum or size mismatch: {entry['path']}")
        expected_mode = _mode_int(entry)
        if expected_mode is not None and (path.stat().st_mode & 0o777) != expected_mode:
            raise ResourceLifecycleError(f"staged payload mode mismatch: {entry['path']}")
    for entry in staged_symlinks:
        path = payload_root / entry["path"]
        if target_kind(path) != "symlink":
            raise ResourceLifecycleError(f"staged symlink missing or not a symlink: {entry['path']}")
        if os.readlink(path) != entry["linkTarget"]:
            raise ResourceLifecycleError(f"staged symlink target mismatch: {entry['path']}")
        resolved = resolve_symlink_target_path(entry["path"], entry["linkTarget"])
        if resolved not in expected_roots or expected_roots[resolved] != file_root(entry):
            raise ResourceLifecycleError(
                f"staged symlink target is not a staged resource: {entry['path']}"
            )
    actual_paths = (
        {
            path.relative_to(payload_root).as_posix()
            for path in payload_root.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        if payload_root.is_dir()
        else set()
    )
    if actual_paths != expected_paths:
        raise ResourceLifecycleError("staged payload tree does not match stage manifest")
    if stage_validator is not None:
        context = {
            "stageRoot": stage_root,
            "payloadRoot": payload_root,
            "stageManifest": stage_manifest,
            "sourceManifest": source_manifest,
            "manifestPath": source_manifest_path,
        }
        if stage_context:
            context.update(stage_context)
        stage_validator(context)
    return stage_manifest


def prepare_stage(
    source_dir: Path,
    manifest_path: Path,
    stage_dir: Path,
    domain_id: str,
    *,
    repo_root: Path,
    use_existing: bool,
    validator=None,
    builder=None,
    builder_context: dict | None = None,
    stage_validator=None,
) -> tuple[dict, Path]:
    stage_root = validate_stage_path(stage_dir, source_dir, repo_root)
    if use_existing:
        stage_manifest = validate_stage(
            stage_root,
            source_dir,
            manifest_path,
            domain_id,
            repo_root=repo_root,
            validator=validator,
            stage_validator=stage_validator,
            stage_context=builder_context,
        )
        return stage_manifest, stage_root / STAGE_MANIFEST_FILE

    source_manifest, source_manifest_path = load_source_manifest(
        manifest_path, domain_id, validator
    )
    validate_source_tree(source_dir, source_manifest, source_manifest_path)
    generated_targets = _generated_target_map(source_manifest)
    if generated_targets and builder is None:
        raise ResourceLifecycleError(
            "source manifest declares generated files but no builder was provided"
        )
    if not generated_targets and builder is not None:
        raise ResourceLifecycleError(
            "builder provided for source manifest without generated files"
        )
    if stage_root.exists():
        if target_kind(stage_root) != "directory":
            raise ResourceLifecycleError(f"staging path exists but is not a directory: {stage_root}")
        if any(stage_root.iterdir()) and not (stage_root / STAGE_MANIFEST_FILE).is_file():
            raise ResourceLifecycleError(f"refusing to replace non-staging directory: {stage_root}")
    parent = stage_root.parent
    parent.mkdir(parents=True, exist_ok=True)
    temp_root = Path(tempfile.mkdtemp(prefix=f".{stage_root.name}.tmp-", dir=str(parent)))
    try:
        payload_root = temp_root / "payload"
        for entry in source_manifest["files"]:
            source = source_dir.resolve() / entry["source"]
            destination = payload_root / entry["target"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
            os.chmod(destination, source.stat().st_mode & 0o777)
        for entry in source_manifest.get("symlinks", []):
            source = source_dir.resolve() / entry["source"]
            if target_kind(source) != "symlink" or os.readlink(source) != entry["linkTarget"]:
                raise ResourceLifecycleError(
                    f"source symlink changed before staging: {entry['source']}"
                )
            destination = payload_root / entry["target"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists() or destination.is_symlink():
                raise ResourceLifecycleError(
                    f"duplicate staging payload path: {entry['target']}"
                )
            os.symlink(entry["linkTarget"], destination)
        stage_files = _static_stage_entries(source_manifest)
        stage_symlinks = _static_symlink_entries(source_manifest)
        build_metadata = None
        if generated_targets:
            context = {
                "sourceDir": source_dir.resolve(),
                "manifestPath": source_manifest_path,
                "sourceManifest": source_manifest,
                "tempRoot": temp_root,
                "payloadRoot": payload_root,
                "generatedTargets": generated_targets,
            }
            if builder_context:
                context.update(builder_context)
            build_metadata = builder(context)
            if not isinstance(build_metadata, dict):
                raise ResourceLifecycleError(
                    "generated-file builder must return build metadata as an object"
                )
            for target, generated_entry in sorted(generated_targets.items()):
                payload = payload_root / target
                if target_kind(payload) != "file":
                    raise ResourceLifecycleError(
                        f"builder did not produce generated file: {target}"
                    )
                expected_mode = _mode_int(generated_entry)
                if expected_mode is not None:
                    os.chmod(payload, expected_mode)
                item = {
                    "path": target,
                    "sha256": sha256_file(payload),
                    "size": payload.stat().st_size,
                }
                item.update(file_root_fields(generated_entry))
                item.update(file_mode_fields(generated_entry))
                stage_files.append(item)
            stage_files.sort(key=lambda item: item["path"])
        stage_manifest = {
            "schemaVersion": STAGE_SCHEMA_VERSION,
            "id": "desksetup-managed-resources-stage",
            "format": "desksetup-managed-resources-stage",
            "domain": domain_id,
            "hashAlgorithm": "sha256",
            "sourceManifest": {
                "id": source_manifest["id"],
                "sha256": sha256_file(source_manifest_path),
            },
            "files": stage_files,
            "settings": normalize_settings(source_manifest.get("settings")),
            "ownedDirectories": normalize_owned_directories(
                source_manifest.get("ownedDirectories")
            ),
            "prerequisites": source_manifest.get("prerequisites", []),
        }
        if generated_targets:
            stage_manifest["generatedFiles"] = sorted(generated_targets)
            stage_manifest["build"] = build_metadata
        if stage_symlinks:
            stage_manifest["symlinks"] = stage_symlinks
        stage_manifest["packageDigest"] = package_digest(stage_manifest)
        atomic_write_json(temp_root / STAGE_MANIFEST_FILE, stage_manifest, mode=0o644)
        validate_stage(
            temp_root,
            source_dir,
            manifest_path,
            domain_id,
            repo_root=repo_root,
            validator=validator,
            stage_validator=stage_validator,
            stage_context=builder_context,
        )
        if stage_root.exists():
            shutil.rmtree(stage_root)
        os.replace(temp_root, stage_root)
        return stage_manifest, stage_root / STAGE_MANIFEST_FILE
    except Exception:
        shutil.rmtree(temp_root, ignore_errors=True)
        raise


def validate_stage_manifest_paths(stage_manifest: dict) -> None:
    files = stage_manifest.get("files")
    settings = stage_manifest.get("settings")
    if not isinstance(files, list) or not isinstance(settings, list):
        raise ResourceLifecycleError("stage manifest lacks files/settings")
    paths = set()
    path_roots: dict[str, str] = {}
    for entry in files:
        path = require_safe_relative(entry.get("path"), "managed file path")
        root_name = file_root(entry)
        validate_file_mode(entry.get("mode"))
        if path in paths:
            raise ResourceLifecycleError(f"duplicate managed file path: {path}")
        if not isinstance(entry.get("sha256"), str) or not SHA256_RE.fullmatch(entry["sha256"]):
            raise ResourceLifecycleError(f"invalid sha256 for managed file: {path}")
        size = entry.get("size")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise ResourceLifecycleError(f"invalid size for managed file: {path}")
        paths.add(path)
        path_roots[path] = root_name
    raw_symlinks = stage_manifest.get("symlinks", [])
    if not isinstance(raw_symlinks, list):
        raise ResourceLifecycleError("stage manifest symlinks must be a list")
    for entry in raw_symlinks:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("managed symlink entry must be an object")
        path = require_safe_relative(entry.get("path"), "managed symlink path")
        require_safe_relative(entry.get("linkTarget"), "managed symlink target")
        root_name = file_root(entry)
        if entry.get("mode") is not None:
            raise ResourceLifecycleError(f"managed symlink must not declare a file mode: {path}")
        if path in paths:
            raise ResourceLifecycleError(f"duplicate managed path: {path}")
        paths.add(path)
        path_roots[path] = root_name
    for entry in raw_symlinks:
        if not isinstance(entry, dict):
            continue
        path = entry.get("path")
        resolved = resolve_symlink_target_path(path, entry.get("linkTarget"))
        if resolved == path:
            raise ResourceLifecycleError(f"managed symlink cannot target itself: {path}")
        if resolved not in path_roots or path_roots[resolved] != file_root(entry):
            raise ResourceLifecycleError(f"managed symlink target is not managed: {path}")
    normalize_settings(settings)
    normalize_owned_directories(stage_manifest.get("ownedDirectories"))
    if not isinstance(stage_manifest.get("packageDigest"), str) or not SHA256_RE.fullmatch(
        stage_manifest["packageDigest"]
    ):
        raise ResourceLifecycleError("invalid packageDigest")


def installation_path(state_dir: Path) -> Path:
    return state_dir / INSTALLATION_FILE


def validate_installation_data(data: object, domain_id: str) -> dict:
    if not isinstance(data, dict):
        raise ResourceLifecycleError("installation metadata must be an object")
    if data.get("schemaVersion") != INSTALLATION_SCHEMA_VERSION:
        raise ResourceLifecycleError("unsupported installation metadata schemaVersion")
    if data.get("id") != "desksetup-managed-resources-installation":
        raise ResourceLifecycleError("unexpected installation metadata id")
    if data.get("format") != "desksetup-managed-resources-installation":
        raise ResourceLifecycleError("unexpected installation metadata format")
    if data.get("domain") != domain_id:
        raise ResourceLifecycleError("installation metadata domain mismatch")
    if not isinstance(data.get("packageDigest"), str) or not SHA256_RE.fullmatch(
        data["packageDigest"]
    ):
        raise ResourceLifecycleError("invalid installation packageDigest")
    if not isinstance(data.get("sourceManifest"), dict):
        raise ResourceLifecycleError("installation sourceManifest is missing")
    if not isinstance(data.get("installedAt"), str) or not data["installedAt"]:
        raise ResourceLifecycleError("installation installedAt is missing")
    files = data.get("files")
    if not isinstance(files, list):
        raise ResourceLifecycleError("installation files must be a list")
    seen_paths = set()
    normalized_files = []
    for entry in files:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("installation file entry must be an object")
        rel = require_safe_relative(entry.get("path"), "installed file path")
        if rel in seen_paths:
            raise ResourceLifecycleError(f"duplicate installed file path: {rel}")
        if not isinstance(entry.get("sha256"), str) or not SHA256_RE.fullmatch(entry["sha256"]):
            raise ResourceLifecycleError(f"invalid installed file sha256: {rel}")
        if not isinstance(entry.get("size"), int) or isinstance(entry["size"], bool) or entry["size"] < 0:
            raise ResourceLifecycleError(f"invalid installed file size: {rel}")
        seen_paths.add(rel)
        normalized_entry = {"path": rel, "sha256": entry["sha256"], "size": entry["size"]}
        normalized_entry.update(file_root_fields(entry))
        normalized_entry.update(file_mode_fields(entry))
        normalized_files.append(normalized_entry)
    raw_symlinks = data.get("symlinks", [])
    if not isinstance(raw_symlinks, list):
        raise ResourceLifecycleError("installation symlinks must be a list")
    normalized_symlinks = []
    path_roots = {entry["path"]: file_root(entry) for entry in normalized_files}
    for entry in raw_symlinks:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("installation symlink entry must be an object")
        rel = require_safe_relative(entry.get("path"), "installed symlink path")
        require_safe_relative(entry.get("linkTarget"), "installed symlink target")
        if entry.get("mode") is not None:
            raise ResourceLifecycleError(f"installed symlink must not declare a file mode: {rel}")
        if rel in seen_paths:
            raise ResourceLifecycleError(f"duplicate installed path: {rel}")
        seen_paths.add(rel)
        path_roots[rel] = file_root(entry)
        normalized_entry = {"path": rel, "linkTarget": entry["linkTarget"]}
        normalized_entry.update(file_root_fields(entry))
        normalized_symlinks.append(normalized_entry)
    for entry in normalized_symlinks:
        resolved = resolve_symlink_target_path(entry["path"], entry["linkTarget"])
        if resolved == entry["path"]:
            raise ResourceLifecycleError(f"installed symlink cannot target itself: {entry['path']}")
        if resolved not in path_roots or path_roots[resolved] != file_root(entry):
            raise ResourceLifecycleError(f"installed symlink target is not managed: {entry['path']}")
    normalized = copy.deepcopy(data)
    normalized["files"] = sorted(normalized_files, key=lambda item: item["path"])
    if normalized_symlinks:
        normalized["symlinks"] = sorted(normalized_symlinks, key=lambda item: item["path"])
    else:
        normalized.pop("symlinks", None)
    normalized["settings"] = normalize_settings(data.get("settings"))
    normalized["ownedDirectories"] = normalize_owned_directories(
        data.get("ownedDirectories")
    )
    if "generatedFiles" in data:
        generated = data.get("generatedFiles")
        if not isinstance(generated, list) or any(
            not is_safe_relative(item) for item in generated
        ):
            raise ResourceLifecycleError("installation generatedFiles must be a list of safe paths")
        if len(generated) != len(set(generated)):
            raise ResourceLifecycleError("duplicate installation generatedFiles path")
        normalized["generatedFiles"] = sorted(generated)
    if "build" in data and data.get("build") is not None:
        if not isinstance(data["build"], dict):
            raise ResourceLifecycleError("installation build metadata must be an object")
        normalized["build"] = copy.deepcopy(data["build"])
    return normalized


def load_installation(state_dir: Path, domain_id: str) -> dict | None:
    path = installation_path(state_dir)
    if not path.exists() and not path.is_symlink():
        return None
    data = read_json_file(path, "installation metadata")
    return validate_installation_data(data, domain_id)


def make_installation_metadata(stage_manifest: dict) -> dict:
    metadata = {
        "schemaVersion": INSTALLATION_SCHEMA_VERSION,
        "id": "desksetup-managed-resources-installation",
        "format": "desksetup-managed-resources-installation",
        "domain": stage_manifest["domain"],
        "installedAt": utc_now(),
        "packageDigest": stage_manifest["packageDigest"],
        "sourceManifest": copy.deepcopy(stage_manifest["sourceManifest"]),
        "files": copy.deepcopy(stage_manifest["files"]),
        "settings": copy.deepcopy(stage_manifest["settings"]),
        "ownedDirectories": list(stage_manifest.get("ownedDirectories", [])),
    }
    if stage_manifest.get("generatedFiles"):
        metadata["generatedFiles"] = list(stage_manifest["generatedFiles"])
    if stage_manifest.get("symlinks"):
        metadata["symlinks"] = copy.deepcopy(stage_manifest["symlinks"])
    if stage_manifest.get("build") is not None:
        metadata["build"] = copy.deepcopy(stage_manifest["build"])
    return metadata


def find_unmanaged_files(target_root: Path, owned_dirs: list[str], known_paths: set[str]) -> list[str]:
    found = set()
    for rel_dir in owned_dirs:
        root = target_root / rel_dir
        if target_kind(root) != "directory":
            continue
        for path in root.rglob("*"):
            if path.is_dir() and not path.is_symlink():
                continue
            rel = path.relative_to(target_root).as_posix()
            if rel not in known_paths:
                found.add(rel)
    return sorted(found)


def _scan_config_lines(lines: list[str], group: str, key: str) -> tuple[list[int], list[tuple[int, str]]]:
    group_indexes: list[int] = []
    key_matches: list[tuple[int, str]] = []
    current = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1]
            if current == group:
                group_indexes.append(index)
            continue
        if current == group and "=" in line:
            key_part, value_part = line.split("=", 1)
            if key_part.strip() == key:
                key_matches.append((index, value_part.strip()))
    return group_indexes, key_matches


def config_key_state(config_root: Path, config_file: str, group: str, key: str) -> dict:
    path = config_root / config_file
    kind = target_kind(path)
    if kind == "absent":
        return {"state": "absent", "pathKind": "absent"}
    if kind != "file":
        return {"state": "unusable", "pathKind": kind}
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return {"state": "unusable", "pathKind": "file", "error": str(exc)}
    lines = text.splitlines()
    _, matches = _scan_config_lines(lines, group, key)
    if len(matches) > 1:
        return {"state": "ambiguous", "pathKind": "file", "count": len(matches)}
    if not matches:
        return {"state": "absent", "pathKind": "file"}
    return {"state": "present", "pathKind": "file", "value": matches[0][1]}


def edit_config_text(text: str, group: str, key: str, value: str | None) -> tuple[str, bool]:
    newline = "\r\n" if "\r\n" in text else "\n"
    original_lines = text.splitlines()
    lines = list(original_lines)
    group_indexes, matches = _scan_config_lines(lines, group, key)
    if len(matches) > 1:
        raise ResourceLifecycleError(
            f"multiple definitions for {setting_id('<config>', group, key)}"
        )
    if value is None:
        if not matches:
            return text, False
        del lines[matches[0][0]]
        if group_indexes:
            group_index = group_indexes[0]
            if group_index < len(lines) and lines[group_index].strip() == f"[{group}]":
                end = group_index + 1
                while end < len(lines):
                    stripped = lines[end].strip()
                    if stripped.startswith("[") and stripped.endswith("]"):
                        break
                    end += 1
                if all(lines[idx].strip() == "" for idx in range(group_index + 1, end)):
                    del lines[group_index:end]
                    if group_index > 0 and group_index <= len(lines) and lines[group_index - 1].strip() == "":
                        del lines[group_index - 1]
    elif matches:
        lines[matches[0][0]] = f"{key}={value}"
    elif group_indexes:
        group_index = group_indexes[0]
        end = group_index + 1
        while end < len(lines):
            stripped = lines[end].strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                break
            end += 1
        insert_at = end
        while insert_at > group_index + 1 and lines[insert_at - 1].strip() == "":
            insert_at -= 1
        lines.insert(insert_at, f"{key}={value}")
    else:
        if lines and lines[-1].strip() != "":
            lines.append("")
        lines.extend([f"[{group}]", f"{key}={value}"])
    if lines == original_lines:
        return text, False
    return newline.join(lines) + newline, True


def apply_setting_actions(config_root: Path, actions: list[dict]) -> None:
    grouped: dict[str, list[dict]] = {}
    for action in actions:
        if action.get("action") not in {"create", "replace", "remove"}:
            continue
        grouped.setdefault(action["configFile"], []).append(action)
    for config_file in sorted(grouped):
        path = config_root / config_file
        kind = target_kind(path)
        if kind not in {"absent", "file"}:
            raise ResourceLifecycleError(
                f"cannot update config file {config_file}: target is a {kind}"
            )
        if kind == "file":
            original_bytes = path.read_bytes()
            try:
                text = original_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ResourceLifecycleError(
                    f"config file is not valid UTF-8: {config_file}: {exc}"
                ) from exc
            mode = path.stat().st_mode & 0o7777
        else:
            text = ""
            mode = 0o600
        updated = text
        for action in grouped[config_file]:
            value = action["value"] if action["action"] in {"create", "replace"} else None
            updated, _ = edit_config_text(updated, action["group"], action["key"], value)
        if updated != text:
            atomic_write_bytes(path, updated.encode("utf-8"), mode)


def verify_installation_report(
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    domain_id: str,
    *,
    lib_root: Path | None = None,
) -> dict:
    installation = load_installation(state_dir, domain_id)
    if installation is None:
        raise ResourceLifecycleError("no managed installation found in state directory")
    missing: list[str] = []
    modified: list[dict] = []
    ok_files = []
    for entry in installation["files"]:
        rel = entry["path"]
        path = resolve_file_path(target_root, config_root, entry, lib_root)
        kind = target_kind(path)
        if kind != "file":
            if kind == "absent":
                missing.append(rel)
            else:
                modified.append({"path": rel, "reason": f"target is {kind}"})
            continue
        if path.stat().st_size != entry["size"] or sha256_file(path) != entry["sha256"]:
            modified.append({"path": rel, "reason": "checksum or size mismatch"})
        elif _mode_int(entry) is not None and (path.stat().st_mode & 0o777) != _mode_int(entry):
            modified.append({"path": rel, "reason": "file mode mismatch"})
        else:
            ok_files.append(rel)
    missing_symlinks: list[str] = []
    modified_symlinks: list[dict] = []
    ok_symlinks = []
    for entry in installation.get("symlinks", []):
        rel = entry["path"]
        path = resolve_file_path(target_root, config_root, entry, lib_root)
        kind = target_kind(path)
        if kind != "symlink":
            if kind == "absent":
                missing_symlinks.append(rel)
            else:
                modified_symlinks.append({"path": rel, "reason": f"target is {kind}"})
            continue
        try:
            actual_target = os.readlink(path)
        except OSError as exc:
            modified_symlinks.append({"path": rel, "reason": f"cannot read symlink: {exc}"})
            continue
        if actual_target != entry["linkTarget"]:
            modified_symlinks.append({"path": rel, "reason": "symlink target differs"})
        else:
            ok_symlinks.append(rel)
    missing_settings: list[str] = []
    modified_settings: list[dict] = []
    ok_settings = []
    for entry in installation["settings"]:
        sid = setting_id(entry["configFile"], entry["group"], entry["key"])
        state = config_key_state(
            config_root, entry["configFile"], entry["group"], entry["key"]
        )
        if state["state"] == "absent":
            missing_settings.append(sid)
        elif state["state"] != "present":
            modified_settings.append(
                {"setting": sid, "reason": f"config key state is {state['state']}"}
            )
        elif state["value"] != entry["value"]:
            modified_settings.append(
                {"setting": sid, "reason": "configured value differs"}
            )
        else:
            ok_settings.append(sid)
    has_symlinks = bool(installation.get("symlinks"))
    known_paths = {entry["path"] for entry in installation["files"]}
    known_paths |= {entry["path"] for entry in installation.get("symlinks", [])}
    unmanaged = find_unmanaged_files(
        target_root,
        installation.get("ownedDirectories", []),
        known_paths,
    )
    ok = (
        not missing
        and not modified
        and not missing_symlinks
        and not modified_symlinks
        and not missing_settings
        and not modified_settings
    )
    report = {
        "ok": ok,
        "checkedFiles": len(installation["files"]),
        "okFiles": len(ok_files),
        "missing": missing,
        "modified": modified,
        "checkedSettings": len(installation["settings"]),
        "okSettings": len(ok_settings),
        "missingSettings": missing_settings,
        "modifiedSettings": modified_settings,
        "unmanagedPreserved": unmanaged,
        "packageDigest": installation["packageDigest"],
        "sourceManifest": installation["sourceManifest"],
        **(
            {"generatedFiles": installation["generatedFiles"]}
            if installation.get("generatedFiles")
            else {}
        ),
        **(
            {
                "checkedSymlinks": len(installation.get("symlinks", [])),
                "okSymlinks": len(ok_symlinks),
                "missingSymlinks": missing_symlinks,
                "modifiedSymlinks": modified_symlinks,
            }
            if has_symlinks
            else {}
        ),
        **(
            {"build": installation["build"]}
            if installation.get("build") is not None
            else {}
        ),
    }
    return report


def verify_installation_or_raise(
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    domain_id: str,
    *,
    lib_root: Path | None = None,
) -> dict:
    report = verify_installation_report(
        target_root, config_root, state_dir, domain_id, lib_root=lib_root
    )
    if not report["ok"]:
        details = []
        if report["missing"]:
            details.append(f"missing={report['missing']}")
        if report["modified"]:
            details.append(f"modified={report['modified']}")
        if report.get("missingSymlinks"):
            details.append(f"missingSymlinks={report['missingSymlinks']}")
        if report.get("modifiedSymlinks"):
            details.append(f"modifiedSymlinks={report['modifiedSymlinks']}")
        if report["missingSettings"]:
            details.append(f"missingSettings={report['missingSettings']}")
        if report["modifiedSettings"]:
            details.append(f"modifiedSettings={report['modifiedSettings']}")
        raise ResourceLifecycleError(
            "installed resource verification failed: " + "; ".join(details)
        )
    return report


def _setting_spec(entry: dict) -> dict:
    return {
        "configFile": entry["configFile"],
        "group": entry["group"],
        "key": entry["key"],
        "value": entry["value"],
    }


def _config_file_states(config_root: Path, settings: list[dict]) -> list[dict]:
    states = []
    for config_file in sorted({entry["configFile"] for entry in settings}):
        path = config_root / config_file
        kind = target_kind(path)
        if kind == "file":
            states.append(
                {
                    "configFile": config_file,
                    "existed": True,
                    "mode": f"{path.stat().st_mode & 0o777:04o}",
                }
            )
        elif kind == "absent":
            states.append(
                {
                    "configFile": config_file,
                    "existed": False,
                    "mode": None,
                }
            )
        else:
            raise ResourceLifecycleError(
                f"cannot back up config file {config_file}: target is a {kind}"
            )
    return states


def _config_has_only_structure(text: str) -> bool:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith(";"):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            continue
        return False
    return True


def _plan_setting_actions(
    config_root: Path,
    staged_settings: list[dict],
    previous_settings: list[dict],
    *,
    adopt_existing: bool,
    actions: list[dict],
    changes: dict[str, list[str]],
    conflicts: list[dict],
) -> None:
    staged_by_id = {
        setting_id(e["configFile"], e["group"], e["key"]): e for e in staged_settings
    }
    previous_by_id = {
        setting_id(e["configFile"], e["group"], e["key"]): e for e in previous_settings
    }
    for sid in sorted(staged_by_id):
        entry = staged_by_id[sid]
        previous = previous_by_id.get(sid)
        state = config_key_state(
            config_root, entry["configFile"], entry["group"], entry["key"]
        )
        item = {
            "kind": "setting",
            "id": sid,
            "configFile": entry["configFile"],
            "group": entry["group"],
            "key": entry["key"],
            "value": entry["value"],
            "owner": "managed" if previous is not None else "new",
        }
        if state["state"] in {"unusable", "ambiguous"}:
            action = "conflict"
            item["reason"] = (
                f"config key is {state['state']} in {entry['configFile']}; refusing to edit"
            )
        elif previous is not None:
            if state["state"] == "absent":
                action = "create"
                item["reason"] = "managed setting absent; will create"
            elif state["value"] == entry["value"]:
                action = "unchanged"
                item["reason"] = "managed setting already matches desired value"
            else:
                action = "replace"
                item["reason"] = "managed setting differs from desired value"
        elif state["state"] == "present":
            if adopt_existing:
                action = "replace"
                item["owner"] = "adopted-existing"
                item["reason"] = "existing unmanaged setting explicitly adopted"
            else:
                action = "conflict"
                item["owner"] = "unmanaged"
                item["reason"] = (
                    "unmanaged existing config key; explicit --adopt-existing "
                    "authorization required"
                )
        else:
            action = "create"
            item["reason"] = "config key absent; will create"
        item["action"] = action
        actions.append(item)
        changes[action].append(sid)
        if action == "conflict":
            conflicts.append({"path": sid, "reason": item["reason"]})

    for sid in sorted(previous_by_id):
        if sid in staged_by_id:
            continue
        entry = previous_by_id[sid]
        state = config_key_state(
            config_root, entry["configFile"], entry["group"], entry["key"]
        )
        if state["state"] == "absent":
            continue
        item = {
            "kind": "setting",
            "id": sid,
            "configFile": entry["configFile"],
            "group": entry["group"],
            "key": entry["key"],
            "owner": "managed",
        }
        if state["state"] == "present":
            item["action"] = "remove"
            item["reason"] = "obsolete managed setting no longer present in staged package"
        else:
            item["action"] = "conflict"
            item["reason"] = (
                f"obsolete managed setting is {state['state']}; refusing to remove"
            )
            conflicts.append({"path": sid, "reason": item["reason"]})
        actions.append(item)
        changes[item["action"]].append(sid)


def plan_install(
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    stage_dir: Path,
    stage_manifest: dict,
    *,
    domain_id: str,
    mode: str,
    adopt_existing: bool,
    dry_run: bool,
    lib_root: Path | None = None,
    file_validator=None,
    extra_conflicts=None,
    extra_preserved=None,
) -> dict:
    target_root = target_root.resolve()
    config_root = config_root.resolve()
    state_dir = state_dir.resolve()
    stage_dir = stage_dir.resolve()
    if lib_root is not None:
        lib_root = lib_root.resolve()
    validate_stage_manifest_paths(stage_manifest)
    if stage_manifest.get("domain") != domain_id:
        raise ResourceLifecycleError("stage manifest domain mismatch")
    installation = load_installation(state_dir, domain_id)
    if mode == "update" and installation is None:
        raise ResourceLifecycleError("no managed installation found; use install first")
    staged_by_path = {entry["path"]: entry for entry in stage_manifest["files"]}
    previous_by_path = (
        {entry["path"]: entry for entry in installation["files"]}
        if installation is not None
        else {}
    )
    staged_symlinks = {
        entry["path"]: entry for entry in stage_manifest.get("symlinks", [])
    }
    previous_symlinks = (
        {entry["path"]: entry for entry in installation.get("symlinks", [])}
        if installation is not None
        else {}
    )
    actions: list[dict] = []
    conflicts: list[dict] = []
    changes = {"create": [], "replace": [], "remove": [], "unchanged": [], "conflict": []}

    for rel in sorted(staged_by_path):
        entry = staged_by_path[rel]
        path = resolve_file_path(target_root, config_root, entry, lib_root)
        kind = target_kind(path)
        previous = previous_by_path.get(rel)
        item = {
            "kind": "file",
            "id": rel,
            "path": rel,
            "owner": "managed" if previous is not None else "new",
            "stagedSha256": entry["sha256"],
            "stagedSize": entry["size"],
        }
        item.update(file_root_fields(entry))
        item.update(file_mode_fields(entry))
        if previous is not None and file_root(previous) != file_root(entry):
            action = "conflict"
            item["owner"] = "managed"
            item["reason"] = "managed file target root changed; refusing ambiguous migration"
        elif kind == "absent":
            action = "create"
            item["reason"] = "target file absent; will create"
        elif kind == "file":
            current_sha = sha256_file(path)
            current_size = path.stat().st_size
            item["currentSha256"] = current_sha
            item["currentSize"] = current_size
            if previous is not None:
                expected_mode = _mode_int(entry)
                mode_matches = expected_mode is None or (path.stat().st_mode & 0o777) == expected_mode
                if (
                    current_sha == entry["sha256"]
                    and current_size == entry["size"]
                    and mode_matches
                ):
                    action = "unchanged"
                    item["reason"] = "managed file already matches staged version"
                else:
                    action = "replace"
                    item["reason"] = (
                        "managed file mode differs from staged version"
                        if current_sha == entry["sha256"]
                        and current_size == entry["size"]
                        and not mode_matches
                        else "managed file differs from staged version"
                    )
            elif adopt_existing:
                action = "replace"
                item["owner"] = "adopted-existing"
                item["reason"] = "existing unmanaged file explicitly adopted for replacement"
            else:
                action = "conflict"
                item["owner"] = "unmanaged"
                item["reason"] = (
                    "unmanaged existing file at managed target path; explicit "
                    "--adopt-existing authorization required"
                )
        else:
            action = "conflict"
            item["owner"] = "unmanaged"
            item["reason"] = f"target path is a {kind}; refusing to overwrite"
        if file_validator is not None and action in {"create", "replace", "unchanged"}:
            validation_reason = file_validator(
                path, item, entry, previous, adopt_existing
            )
            if validation_reason:
                action = "conflict"
                item["owner"] = "unmanaged" if previous is None else "managed"
                item["reason"] = validation_reason
        item["action"] = action
        actions.append(item)
        changes[action].append(rel)
        if action == "conflict":
            conflicts.append({"path": rel, "reason": item["reason"]})

    for rel in sorted(staged_symlinks):
        entry = staged_symlinks[rel]
        path = resolve_file_path(target_root, config_root, entry, lib_root)
        kind = target_kind(path)
        previous = previous_symlinks.get(rel)
        item = {
            "kind": "symlink",
            "id": rel,
            "path": rel,
            "owner": "managed" if previous is not None else "new",
            "linkTarget": entry["linkTarget"],
        }
        item.update(file_root_fields(entry))
        if previous is not None and file_root(previous) != file_root(entry):
            action = "conflict"
            item["owner"] = "managed"
            item["reason"] = "managed symlink target root changed; refusing ambiguous migration"
        elif kind == "absent":
            action = "create"
            item["reason"] = "target symlink absent; will create"
        elif kind == "symlink":
            try:
                actual_target = os.readlink(path)
            except OSError as exc:
                action = "conflict"
                item["owner"] = "managed" if previous is not None else "unmanaged"
                item["reason"] = f"cannot inspect existing symlink: {exc}"
            else:
                item["currentLinkTarget"] = actual_target
                if previous is not None:
                    if actual_target == entry["linkTarget"]:
                        action = "unchanged"
                        item["reason"] = "managed symlink already matches staged target"
                    else:
                        action = "replace"
                        item["reason"] = "managed symlink target differs from staged version"
                elif adopt_existing:
                    action = "replace"
                    item["owner"] = "adopted-existing"
                    item["reason"] = "existing unmanaged symlink explicitly adopted for replacement"
                else:
                    action = "conflict"
                    item["owner"] = "unmanaged"
                    item["reason"] = (
                        "unmanaged existing symlink at managed target path; explicit "
                        "--adopt-existing authorization required"
                    )
        elif kind == "file":
            if previous is not None:
                action = "replace"
                item["reason"] = "managed symlink path is now a regular file; will replace"
            elif adopt_existing:
                action = "replace"
                item["owner"] = "adopted-existing"
                item["reason"] = "existing unmanaged file explicitly adopted for replacement"
            else:
                action = "conflict"
                item["owner"] = "unmanaged"
                item["reason"] = (
                    "unmanaged existing file at managed symlink path; explicit "
                    "--adopt-existing authorization required"
                )
        else:
            action = "conflict"
            item["owner"] = "unmanaged" if previous is None else "managed"
            item["reason"] = f"target path is a {kind}; refusing to overwrite"
        item["action"] = action
        actions.append(item)
        changes[action].append(rel)
        if action == "conflict":
            conflicts.append({"path": rel, "reason": item["reason"]})

    for rel in sorted(previous_by_path):
        if rel in staged_by_path or rel in staged_symlinks:
            continue
        previous_entry = previous_by_path[rel]
        path = resolve_file_path(target_root, config_root, previous_entry, lib_root)
        kind = target_kind(path)
        root_fields = file_root_fields(previous_entry)
        if kind == "file":
            item = {
                "kind": "file",
                "id": rel,
                "path": rel,
                "action": "remove",
                "owner": "managed",
                "reason": "obsolete managed path no longer present in staged package",
                "currentSha256": sha256_file(path),
                "currentSize": path.stat().st_size,
            }
            item.update(root_fields)
            actions.append(item)
            changes["remove"].append(rel)
        elif kind == "absent":
            continue
        else:
            reason = f"obsolete managed path is a {kind}; refusing to remove"
            item = {
                "kind": "file",
                "id": rel,
                "path": rel,
                "action": "conflict",
                "owner": "managed",
                "reason": reason,
            }
            item.update(root_fields)
            actions.append(item)
            changes["conflict"].append(rel)
            conflicts.append({"path": rel, "reason": reason})

    for rel in sorted(previous_symlinks):
        if rel in staged_symlinks or rel in staged_by_path:
            continue
        previous_entry = previous_symlinks[rel]
        path = resolve_file_path(target_root, config_root, previous_entry, lib_root)
        kind = target_kind(path)
        root_fields = file_root_fields(previous_entry)
        if kind == "symlink":
            item = {
                "kind": "symlink",
                "id": rel,
                "path": rel,
                "action": "remove",
                "owner": "managed",
                "reason": "obsolete managed symlink no longer present in staged package",
                "currentLinkTarget": os.readlink(path),
            }
            item.update(root_fields)
            actions.append(item)
            changes["remove"].append(rel)
        elif kind == "absent":
            continue
        else:
            reason = f"obsolete managed path is a {kind}; refusing to remove"
            item = {
                "kind": "symlink",
                "id": rel,
                "path": rel,
                "action": "conflict",
                "owner": "managed",
                "reason": reason,
            }
            item.update(root_fields)
            actions.append(item)
            changes["conflict"].append(rel)
            conflicts.append({"path": rel, "reason": reason})

    previous_settings = installation["settings"] if installation is not None else []
    _plan_setting_actions(
        config_root,
        stage_manifest["settings"],
        previous_settings,
        adopt_existing=adopt_existing,
        actions=actions,
        changes=changes,
        conflicts=conflicts,
    )

    if extra_conflicts is not None:
        for conflict in extra_conflicts() or []:
            conflicts.append(conflict)
            changes["conflict"].append(conflict["path"])
    known_paths = (
        set(staged_by_path)
        | set(previous_by_path)
        | set(staged_symlinks)
        | set(previous_symlinks)
    )
    preserved = find_unmanaged_files(
        target_root,
        stage_manifest.get("ownedDirectories", []),
        known_paths,
    )
    if extra_preserved is not None:
        for path in extra_preserved() or []:
            if path not in preserved:
                preserved.append(path)
        preserved.sort()
    metadata_update_needed = (
        installation is None
        or installation["packageDigest"] != stage_manifest["packageDigest"]
        or installation["sourceManifest"] != stage_manifest["sourceManifest"]
        or installation["files"] != stage_manifest["files"]
        or installation.get("symlinks", []) != stage_manifest.get("symlinks", [])
        or installation["settings"] != stage_manifest["settings"]
        or installation.get("ownedDirectories", [])
        != stage_manifest.get("ownedDirectories", [])
        or installation.get("generatedFiles", []) != stage_manifest.get("generatedFiles", [])
        or installation.get("build") != stage_manifest.get("build")
    )
    changes_required = bool(
        changes["create"] or changes["replace"] or changes["remove"]
    )
    backup_required = bool(changes_required or metadata_update_needed)
    if conflicts:
        backup_required = False
    backup_destination = None
    if backup_required:
        label = "pre-install" if installation is None else f"pre-{mode}"
        backup_destination = str(
            _planned_backup_destination(state_dir, domain_id, label)
        )
    return {
        "command": "install" if mode == "install" else "update",
        "mode": mode,
        "dryRun": dry_run,
        "domain": domain_id,
        "targetRoot": str(target_root),
        "configRoot": str(config_root),
        "stateDir": str(state_dir),
        "stageDir": str(stage_dir),
        "libRoot": str(lib_root) if lib_root is not None else None,
        "packageDigest": stage_manifest["packageDigest"],
        "sourceManifest": stage_manifest["sourceManifest"],
        "installation": {
            "managed": installation is not None,
            "packageDigest": installation["packageDigest"] if installation else None,
            "sourceManifest": installation["sourceManifest"] if installation else None,
        },
        "stage": stage_summary(stage_manifest),
        "changes": changes,
        "actions": actions,
        "conflicts": conflicts,
        "preserved": preserved,
        "backup": {
            "required": backup_required,
            "destination": backup_destination,
            "created": False,
        },
        "updateRequired": bool(changes_required or metadata_update_needed),
    }


def _safe_label(label: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", label).strip("-")
    return cleaned or "backup"


def _planned_backup_destination(state_dir: Path, domain_id: str, label: str) -> Path:
    backups_dir = state_dir / "backups"
    base = f"{timestamp_id()}-{_safe_label(label)}"
    candidate = backups_dir / base
    counter = 2
    while candidate.exists():
        candidate = backups_dir / f"{base}-{counter}"
        counter += 1
    return candidate


def _unique_backup_destination(state_dir: Path, label: str) -> Path:
    backups_dir = state_dir / "backups"
    base = f"{timestamp_id()}-{_safe_label(label)}"
    candidate = backups_dir / base
    counter = 2
    while candidate.exists():
        candidate = backups_dir / f"{base}-{counter}"
        counter += 1
    return candidate


def _backup_content_digest(manifest_without_digest: dict) -> str:
    body = {key: value for key, value in manifest_without_digest.items() if key != "contentDigest"}
    return sha256_json(body)


def create_backup(
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    *,
    domain_id: str,
    previous_installation: dict | None,
    files: list[dict],
    settings: list[dict],
    owned_directories: list[str],
    label: str,
    lib_root: Path | None = None,
    symlinks: list[dict] | None = None,
) -> tuple[dict, Path]:
    target_root = target_root.resolve()
    config_root = config_root.resolve()
    state_dir = state_dir.resolve()
    if lib_root is not None:
        lib_root = lib_root.resolve()
    previous_files = (
        {entry["path"] for entry in previous_installation["files"]}
        if previous_installation is not None
        else set()
    )
    previous_symlinks = (
        {entry["path"] for entry in previous_installation.get("symlinks", [])}
        if previous_installation is not None
        else set()
    )
    previous_settings = (
        {
            setting_id(e["configFile"], e["group"], e["key"])
            for e in previous_installation["settings"]
        }
        if previous_installation is not None
        else set()
    )
    backups_dir = state_dir / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    destination = _unique_backup_destination(state_dir, label)
    temp_dir = Path(
        tempfile.mkdtemp(prefix=f".{destination.name}.tmp-", dir=str(backups_dir))
    )
    try:
        entries: list[dict] = []
        payload_root = temp_dir / "payload"
        backed_up_paths: set[str] = set()
        for file_entry in sorted(files, key=lambda item: item["path"]):
            rel = file_entry["path"]
            path = resolve_file_path(target_root, config_root, file_entry, lib_root)
            kind = target_kind(path)
            origin = "managed" if rel in previous_files else "adopted-existing"
            root_fields = file_root_fields(file_entry)
            if kind == "file":
                data = path.read_bytes()
                payload = payload_root / rel
                payload.parent.mkdir(parents=True, exist_ok=True)
                payload.write_bytes(data)
                entry = {
                    "kind": "file",
                    "id": rel,
                    "path": rel,
                    "existed": True,
                    "origin": origin,
                    "sha256": sha256_bytes(data),
                    "size": len(data),
                    "mode": f"{path.stat().st_mode & 0o777:04o}",
                }
                entry.update(root_fields)
                entries.append(entry)
                backed_up_paths.add(rel)
            elif kind == "absent":
                entry = {
                    "kind": "file",
                    "id": rel,
                    "path": rel,
                    "existed": False,
                    "origin": "absent",
                    "sha256": None,
                    "size": 0,
                }
                entry.update(root_fields)
                entries.append(entry)
                backed_up_paths.add(rel)
            else:
                raise ResourceLifecycleError(
                    f"cannot back up {rel}: target is a {kind}"
                )
        for symlink_entry in sorted(symlinks or [], key=lambda item: item["path"]):
            rel = symlink_entry["path"]
            if rel in backed_up_paths:
                continue
            path = resolve_file_path(target_root, config_root, symlink_entry, lib_root)
            kind = target_kind(path)
            origin = (
                "managed"
                if rel in previous_files or rel in previous_symlinks
                else "adopted-existing"
            )
            root_fields = file_root_fields(symlink_entry)
            if kind == "symlink":
                try:
                    actual_target = os.readlink(path)
                except OSError as exc:
                    raise ResourceLifecycleError(
                        f"cannot read symlink to back up {rel}: {exc}"
                    ) from exc
                entry = {
                    "kind": "symlink",
                    "id": rel,
                    "path": rel,
                    "existed": True,
                    "origin": origin,
                    "linkTarget": actual_target,
                }
                entry.update(root_fields)
                entries.append(entry)
                backed_up_paths.add(rel)
            elif kind == "absent":
                entry = {
                    "kind": "symlink",
                    "id": rel,
                    "path": rel,
                    "existed": False,
                    "origin": "absent",
                    "linkTarget": None,
                }
                entry.update(root_fields)
                entries.append(entry)
                backed_up_paths.add(rel)
            elif kind == "file":
                data = path.read_bytes()
                payload = payload_root / rel
                payload.parent.mkdir(parents=True, exist_ok=True)
                payload.write_bytes(data)
                entry = {
                    "kind": "file",
                    "id": rel,
                    "path": rel,
                    "existed": True,
                    "origin": origin,
                    "sha256": sha256_bytes(data),
                    "size": len(data),
                    "mode": f"{path.stat().st_mode & 0o777:04o}",
                }
                entry.update(root_fields)
                entries.append(entry)
                backed_up_paths.add(rel)
            else:
                raise ResourceLifecycleError(
                    f"cannot back up symlink path {rel}: target is a {kind}"
                )
        for entry in sorted(
            settings, key=lambda item: (item["configFile"], item["group"], item["key"])
        ):
            sid = setting_id(entry["configFile"], entry["group"], entry["key"])
            state = config_key_state(
                config_root, entry["configFile"], entry["group"], entry["key"]
            )
            if state["state"] in {"unusable", "ambiguous"}:
                raise ResourceLifecycleError(
                    f"cannot back up setting {sid}: state is {state['state']}"
                )
            if state["state"] == "present":
                entries.append(
                    {
                        "kind": "setting",
                        "id": sid,
                        "configFile": entry["configFile"],
                        "group": entry["group"],
                        "key": entry["key"],
                        "existed": True,
                        "origin": (
                            "managed" if sid in previous_settings else "adopted-existing"
                        ),
                        "value": state["value"],
                    }
                )
            else:
                entries.append(
                    {
                        "kind": "setting",
                        "id": sid,
                        "configFile": entry["configFile"],
                        "group": entry["group"],
                        "key": entry["key"],
                        "existed": False,
                        "origin": "absent",
                        "value": None,
                    }
                )
        manifest = {
            "schemaVersion": BACKUP_SCHEMA_VERSION,
            "id": "desksetup-managed-resources-backup",
            "format": "desksetup-managed-resources-backup",
            "domain": domain_id,
            "createdAt": utc_now(),
            "label": label,
            "packageDigest": (
                previous_installation["packageDigest"]
                if previous_installation is not None
                else None
            ),
            "sourceManifest": (
                copy.deepcopy(previous_installation["sourceManifest"])
                if previous_installation is not None
                else None
            ),
            "installationMetadata": copy.deepcopy(previous_installation),
            "ownedDirectories": list(owned_directories),
            "configFiles": _config_file_states(config_root, settings),
            "entries": entries,
        }
        manifest["contentDigest"] = _backup_content_digest(manifest)
        atomic_write_json(temp_dir / BACKUP_MANIFEST_FILE, manifest, mode=0o600)
        verify_backup(temp_dir, domain_id=domain_id)
        os.replace(temp_dir, destination)
        return manifest, destination
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


def verify_backup(backup_path: Path, *, domain_id: str | None = None) -> tuple[dict, Path]:
    backup_dir = backup_path.resolve()
    manifest = read_json_file(
        backup_dir / BACKUP_MANIFEST_FILE, "backup manifest"
    )
    if manifest.get("schemaVersion") != BACKUP_SCHEMA_VERSION:
        raise ResourceLifecycleError("unsupported backup schemaVersion")
    if manifest.get("id") != "desksetup-managed-resources-backup":
        raise ResourceLifecycleError("unexpected backup id")
    if manifest.get("format") != "desksetup-managed-resources-backup":
        raise ResourceLifecycleError("unexpected backup format")
    if domain_id is not None and manifest.get("domain") != domain_id:
        raise ResourceLifecycleError("backup domain mismatch")
    if not isinstance(manifest.get("contentDigest"), str) or not SHA256_RE.fullmatch(
        manifest["contentDigest"]
    ):
        raise ResourceLifecycleError("invalid backup contentDigest")
    if manifest["contentDigest"] != _backup_content_digest(manifest):
        raise ResourceLifecycleError("backup manifest contentDigest mismatch")
    installation_metadata = manifest.get("installationMetadata")
    if installation_metadata is not None:
        expected_domain = manifest.get("domain") if domain_id is None else domain_id
        validated_installation = validate_installation_data(
            installation_metadata, expected_domain
        )
        if manifest.get("packageDigest") != validated_installation["packageDigest"]:
            raise ResourceLifecycleError("backup packageDigest does not match installation metadata")
        if manifest.get("sourceManifest") != validated_installation["sourceManifest"]:
            raise ResourceLifecycleError("backup sourceManifest does not match installation metadata")
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        raise ResourceLifecycleError("backup entries must be a list")
    normalize_owned_directories(manifest.get("ownedDirectories"))
    config_files = manifest.get("configFiles")
    config_file_names: set[str] = set()
    if config_files is not None:
        if not isinstance(config_files, list):
            raise ResourceLifecycleError("backup configFiles must be a list")
        for item in config_files:
            if not isinstance(item, dict):
                raise ResourceLifecycleError("backup config file state must be an object")
            config_file = require_safe_relative(item.get("configFile"), "backup config file")
            if config_file in config_file_names:
                raise ResourceLifecycleError(f"duplicate backup config file state: {config_file}")
            existed = item.get("existed")
            if not isinstance(existed, bool):
                raise ResourceLifecycleError("backup config file existed must be boolean")
            mode = validate_file_mode(item.get("mode"))
            if existed:
                if mode is None:
                    raise ResourceLifecycleError(f"backup config file mode missing: {config_file}")
            elif item.get("mode") is not None:
                raise ResourceLifecycleError(f"absent backup config file has mode: {config_file}")
            config_file_names.add(config_file)
    expected_payload: set[str] = set()
    seen_ids = set()
    file_count = 0
    symlink_count = 0
    setting_count = 0
    for entry in entries:
        if not isinstance(entry, dict):
            raise ResourceLifecycleError("backup entry must be an object")
        kind = entry.get("kind")
        origin = entry.get("origin")
        if origin not in ALLOWED_ORIGINS:
            raise ResourceLifecycleError(f"invalid backup entry origin: {origin!r}")
        existed = entry.get("existed")
        if not isinstance(existed, bool):
            raise ResourceLifecycleError("backup entry existed must be boolean")
        if kind == "file":
            file_count += 1
            rel = require_safe_relative(entry.get("path"), "backup file path")
            file_root(entry)
            if entry.get("id") != rel:
                raise ResourceLifecycleError(f"backup file entry id mismatch: {rel}")
            if rel in seen_ids:
                raise ResourceLifecycleError(f"duplicate backup entry: {rel}")
            seen_ids.add(rel)
            validate_file_mode(entry.get("mode"))
            if existed:
                if not isinstance(entry.get("sha256"), str) or not SHA256_RE.fullmatch(entry["sha256"]):
                    raise ResourceLifecycleError(f"invalid backup file sha256: {rel}")
                size = entry.get("size")
                if not isinstance(size, int) or isinstance(size, bool) or size < 0:
                    raise ResourceLifecycleError(f"invalid backup file size: {rel}")
                payload = backup_dir / "payload" / rel
                if target_kind(payload) != "file":
                    raise ResourceLifecycleError(f"backup payload missing: {rel}")
                if payload.stat().st_size != size or sha256_file(payload) != entry["sha256"]:
                    raise ResourceLifecycleError(f"backup payload checksum mismatch: {rel}")
                expected_payload.add(rel)
            else:
                if entry.get("sha256") is not None or entry.get("size") != 0 or entry.get("mode") is not None:
                    raise ResourceLifecycleError(f"absent backup entry has payload metadata: {rel}")
        elif kind == "symlink":
            symlink_count += 1
            rel = require_safe_relative(entry.get("path"), "backup symlink path")
            file_root(entry)
            if entry.get("id") != rel:
                raise ResourceLifecycleError(f"backup symlink entry id mismatch: {rel}")
            if rel in seen_ids:
                raise ResourceLifecycleError(f"duplicate backup entry: {rel}")
            seen_ids.add(rel)
            if any(key in entry for key in ("sha256", "size", "mode")):
                raise ResourceLifecycleError(f"backup symlink entry has payload metadata: {rel}")
            if existed:
                if not isinstance(entry.get("linkTarget"), str) or not entry["linkTarget"]:
                    raise ResourceLifecycleError(f"backup symlink target missing: {rel}")
                require_safe_relative(entry["linkTarget"], "backup symlink target")
            elif entry.get("linkTarget") is not None:
                raise ResourceLifecycleError(f"absent backup symlink has target: {rel}")
        elif kind == "setting":
            setting_count += 1
            config_file = require_safe_relative(entry.get("configFile"), "backup config file")
            group = entry.get("group")
            key = entry.get("key")
            sid = setting_id(config_file, group, key)
            if entry.get("id") != sid:
                raise ResourceLifecycleError(f"backup setting entry id mismatch: {sid}")
            if sid in seen_ids:
                raise ResourceLifecycleError(f"duplicate backup entry: {sid}")
            seen_ids.add(sid)
            validate_setting_entry(
                {
                    "configFile": config_file,
                    "group": group,
                    "key": key,
                    "value": entry.get("value") if existed else "",
                }
            )
            if existed and not isinstance(entry.get("value"), str):
                raise ResourceLifecycleError(f"backup setting value missing: {sid}")
            if not existed and entry.get("value") is not None:
                raise ResourceLifecycleError(f"absent backup setting has value: {sid}")
        else:
            raise ResourceLifecycleError(f"unknown backup entry kind: {kind!r}")
    if config_files is not None:
        settings_config_files = {
            entry["configFile"] for entry in entries if entry["kind"] == "setting"
        }
        if config_file_names != settings_config_files:
            raise ResourceLifecycleError(
                "backup config file states do not match managed setting config files"
            )
    payload_root = backup_dir / "payload"
    actual_payload = (
        {
            path.relative_to(payload_root).as_posix()
            for path in payload_root.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        if payload_root.is_dir()
        else set()
    )
    if actual_payload != expected_payload:
        missing = sorted(expected_payload - actual_payload)
        extra = sorted(actual_payload - expected_payload)
        raise ResourceLifecycleError(
            "backup payload tree does not match manifest"
            + (f"; missing={missing}" if missing else "")
            + (f"; extra={extra}" if extra else "")
        )
    return manifest, backup_dir


def _atomic_deploy_file(
    source: Path,
    target: Path,
    expected_sha256: str,
    expected_size: int,
    *,
    mode: int | None = None,
) -> None:
    data = source.read_bytes()
    if len(data) != expected_size or sha256_bytes(data) != expected_sha256:
        raise ResourceLifecycleError(f"staged file verification failed: {source.name}")
    if mode is None:
        mode = target.stat().st_mode & 0o7777 if target.is_file() else 0o644
    atomic_write_bytes(target, data, mode)


def _atomic_deploy_symlink(link_target: str, target: Path) -> None:
    link_target = require_safe_relative(link_target, "managed symlink target")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{target.name}.link-", dir=str(target.parent)
    )
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        temp_path.unlink()
        os.symlink(link_target, temp_path)
        os.replace(temp_path, target)
    finally:
        if temp_path.is_symlink() or temp_path.exists():
            temp_path.unlink(missing_ok=True)


def _resource_target_snapshot(path: Path):
    kind = target_kind(path)
    if kind == "file":
        return ("file", path.read_bytes(), path.stat().st_mode & 0o7777)
    if kind == "symlink":
        return ("symlink", os.readlink(path))
    return None


def _restore_resource_target(path: Path, snapshot) -> None:
    if snapshot is None:
        kind = target_kind(path)
        if kind in {"file", "symlink"}:
            path.unlink()
            _prune_empty_parents(path.parent, path.parent)
    elif snapshot[0] == "file":
        atomic_write_bytes(path, snapshot[1], snapshot[2])
    elif snapshot[0] == "symlink":
        _atomic_deploy_symlink(snapshot[1], path)


def _prune_empty_parents(directory: Path, root: Path) -> None:
    root = root.resolve()
    current = directory.resolve()
    while current != root and root in current.parents:
        try:
            current.rmdir()
        except OSError:
            return
        current = current.parent


def transaction_dir(state_dir: Path) -> Path:
    return state_dir / "transactions"


def read_transactions(state_dir: Path) -> list[dict]:
    directory = transaction_dir(state_dir)
    if not directory.is_dir():
        return []
    items = []
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            data["_path"] = str(path)
            items.append(data)
    return items


def pending_transactions(state_dir: Path) -> list[dict]:
    return [
        item
        for item in read_transactions(state_dir)
        if item.get("status") in {"in-progress", "rollback-failed"}
    ]


def _clear_transactions_for_backup(state_dir: Path, backup_dir: Path) -> None:
    target = backup_dir.resolve()
    for item in read_transactions(state_dir):
        backup = item.get("backupDir")
        if backup and Path(backup).resolve() == target:
            Path(item["_path"]).unlink(missing_ok=True)


def _existing_setting_specs(installation: dict | None) -> list[dict]:
    if installation is None:
        return []
    return [_setting_spec(entry) for entry in installation["settings"]]


def _file_entries_for_backup(
    installation: dict | None, stage_manifest: dict
) -> list[dict]:
    combined: dict[str, dict] = {}
    if installation is not None:
        for entry in installation["files"]:
            combined[entry["path"]] = {
                "path": entry["path"],
                **file_root_fields(entry),
            }
    for entry in stage_manifest["files"]:
        combined[entry["path"]] = {
            "path": entry["path"],
            **file_root_fields(entry),
        }
    return [combined[path] for path in sorted(combined)]


def _symlink_entries_for_backup(
    installation: dict | None, stage_manifest: dict
) -> list[dict]:
    combined: dict[str, dict] = {}
    if installation is not None:
        for entry in installation.get("symlinks", []):
            combined[entry["path"]] = {
                "path": entry["path"],
                **file_root_fields(entry),
            }
    for entry in stage_manifest.get("symlinks", []):
        combined[entry["path"]] = {
            "path": entry["path"],
            **file_root_fields(entry),
        }
    return [combined[path] for path in sorted(combined)]


def _setting_specs_for_backup(
    installation: dict | None, stage_manifest: dict
) -> list[dict]:
    combined: dict[str, dict] = {}
    for entry in _existing_setting_specs(installation):
        sid = setting_id(entry["configFile"], entry["group"], entry["key"])
        combined[sid] = entry
    for entry in stage_manifest["settings"]:
        sid = setting_id(entry["configFile"], entry["group"], entry["key"])
        combined[sid] = _setting_spec(entry)
    return sorted(
        combined.values(),
        key=lambda item: (item["configFile"], item["group"], item["key"]),
    )


def create_prechange_snapshot(
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    stage_dir: Path,
    stage_manifest: dict,
    *,
    domain_id: str,
    label: str,
    lib_root: Path | None = None,
) -> dict:
    """Capture current state for all resources in a stage without changing targets."""
    target_root = target_root.resolve()
    config_root = config_root.resolve()
    state_dir = state_dir.resolve()
    stage_dir = Path(stage_dir).resolve()
    if lib_root is not None:
        lib_root = lib_root.resolve()
    validate_stage_manifest_paths(stage_manifest)
    if stage_manifest.get("domain") != domain_id:
        raise ResourceLifecycleError("stage manifest domain mismatch for pre-change snapshot")
    installation = load_installation(state_dir, domain_id)
    file_entries = _file_entries_for_backup(installation, stage_manifest)
    symlink_entries = _symlink_entries_for_backup(installation, stage_manifest)
    settings = _setting_specs_for_backup(installation, stage_manifest)
    owned_dirs = sorted(
        set(stage_manifest.get("ownedDirectories", []))
        | set(installation.get("ownedDirectories", []) if installation is not None else [])
    )
    backup_manifest, destination = create_backup(
        target_root,
        config_root,
        state_dir,
        domain_id=domain_id,
        previous_installation=installation,
        files=file_entries,
        symlinks=symlink_entries,
        settings=settings,
        owned_directories=owned_dirs,
        label=label,
        lib_root=lib_root,
    )
    verify_backup(destination, domain_id=domain_id)
    entries = backup_manifest.get("entries", [])
    return {
        "domain": domain_id,
        "backupDir": str(destination),
        "format": backup_manifest.get("format"),
        "contentDigest": backup_manifest.get("contentDigest"),
        "entryCount": len(entries),
        "fileCount": sum(1 for item in entries if item.get("kind") == "file"),
        "symlinkCount": sum(1 for item in entries if item.get("kind") == "symlink"),
        "settingCount": sum(1 for item in entries if item.get("kind") == "setting"),
        "createdAt": backup_manifest.get("createdAt"),
        "label": backup_manifest.get("label"),
        "packageDigest": backup_manifest.get("packageDigest"),
    }


def apply_install_plan(
    plan: dict,
    stage_manifest: dict,
    *,
    domain_id: str,
) -> dict:
    target_root = Path(plan["targetRoot"]).resolve()
    config_root = Path(plan["configRoot"]).resolve()
    state_dir = Path(plan["stateDir"]).resolve()
    stage_dir = Path(plan["stageDir"]).resolve()
    lib_root = Path(plan["libRoot"]).resolve() if plan.get("libRoot") else None
    if plan["conflicts"]:
        details = "; ".join(f"{item['path']}: {item['reason']}" for item in plan["conflicts"])
        raise ResourceLifecycleError("deployment blocked by conflicts: " + details)
    installation = load_installation(state_dir, domain_id)
    if not plan["updateRequired"]:
        result = copy.deepcopy(plan)
        result["dryRun"] = False
        result["alreadyUpToDate"] = True
        result["verification"] = (
            verify_installation_report(
                target_root, config_root, state_dir, domain_id, lib_root=lib_root
            )
            if installation is not None
            else None
        )
        return result

    file_entries = _file_entries_for_backup(installation, stage_manifest)
    symlink_entries = _symlink_entries_for_backup(installation, stage_manifest)
    settings = _setting_specs_for_backup(installation, stage_manifest)
    owned_dirs = sorted(
        set(stage_manifest.get("ownedDirectories", []))
        | set(installation.get("ownedDirectories", []) if installation else [])
    )
    label = "pre-install" if installation is None else f"pre-{plan['mode']}"
    backup_manifest, backup_dir = create_backup(
        target_root,
        config_root,
        state_dir,
        domain_id=domain_id,
        previous_installation=installation,
        files=file_entries,
        symlinks=symlink_entries,
        settings=settings,
        owned_directories=owned_dirs,
        label=label,
        lib_root=lib_root,
    )
    transaction_id = f"{timestamp_id()}-{uuid.uuid4().hex[:8]}"
    journal = {
        "schemaVersion": TRANSACTION_SCHEMA_VERSION,
        "id": "desksetup-managed-resources-transaction",
        "domain": domain_id,
        "transactionId": transaction_id,
        "status": "in-progress",
        "startedAt": utc_now(),
        "mode": plan["mode"],
        "targetRoot": str(target_root),
        "configRoot": str(config_root),
        "stateDir": str(state_dir),
        "libRoot": str(lib_root) if lib_root is not None else None,
        "backupDir": str(backup_dir),
        "backupContentDigest": backup_manifest["contentDigest"],
        "packageDigest": plan["packageDigest"],
        "operations": [
            {"kind": item["kind"], "id": item["id"], "action": item["action"]}
            for item in plan["actions"]
            if item["action"] in {"create", "replace", "remove"}
        ],
    }
    journal_path = transaction_dir(state_dir) / f"{transaction_id}.json"
    atomic_write_json(journal_path, journal)
    try:
        new_metadata = make_installation_metadata(stage_manifest)
        for item in plan["actions"]:
            if item["kind"] == "file":
                target = resolve_file_path(target_root, config_root, item, lib_root)
                root_path = config_root if file_root(item) == "config" else (lib_root if file_root(item) == "lib" else target_root)
                if item["action"] in {"create", "replace"}:
                    source = stage_dir / "payload" / item["path"]
                    _atomic_deploy_file(
                        source,
                        target,
                        item["stagedSha256"],
                        item["stagedSize"],
                        mode=_mode_int(item),
                    )
                elif item["action"] == "remove" and target_kind(target) in {"file", "symlink"}:
                    target.unlink()
                    _prune_empty_parents(target.parent, root_path)
            elif item["kind"] == "symlink":
                target = resolve_file_path(target_root, config_root, item, lib_root)
                root_path = config_root if file_root(item) == "config" else (lib_root if file_root(item) == "lib" else target_root)
                if item["action"] in {"create", "replace"}:
                    _atomic_deploy_symlink(item["linkTarget"], target)
                elif item["action"] == "remove" and target_kind(target) in {"file", "symlink"}:
                    target.unlink()
                    _prune_empty_parents(target.parent, root_path)
            elif item["kind"] == "setting":
                if item["action"] in {"create", "replace", "remove"}:
                    apply_setting_actions(config_root, [item])
        atomic_write_json(installation_path(state_dir), new_metadata)
        report = verify_installation_or_raise(
            target_root, config_root, state_dir, domain_id, lib_root=lib_root
        )
        journal_path.unlink(missing_ok=True)
    except Exception as exc:
        rollback_status = "not-attempted"
        try:
            restore_backup(
                backup_dir,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id=domain_id,
                lib_root=lib_root,
            )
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
        raise ResourceLifecycleError(
            f"deployment failed after backup {backup_dir}: {exc}; "
            f"rollback={rollback_status}"
            + (
                ""
                if rollback_status == "success"
                else f"; recover with backup {backup_dir}"
            )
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
        "symlinkCount": sum(
            1
            for item in backup_manifest.get("entries", [])
            if item.get("kind") == "symlink"
        ),
    }
    result["verification"] = report
    result["journal"] = {"cleared": True, "transactionId": transaction_id}
    return result


def _restore_safety_bytes(path: Path, snapshot: tuple[bytes, int] | None) -> None:
    if snapshot is None:
        if target_kind(path) == "file":
            path.unlink()
            _prune_empty_parents(path.parent, path.parent)
    else:
        data, mode = snapshot
        atomic_write_bytes(path, data, mode)


def _unexpected_restore_mismatches(
    report: dict,
    expected_installation: dict,
    entries: list[dict],
) -> list[str]:
    """Return canonical-metadata mismatches not explained by restored backup entries.

    A pre-change snapshot can intentionally capture drift inside a managed path
    (for example an externally rewritten desktop entry). Restoring that snapshot
    must reproduce the captured bytes and leave the original installation
    metadata intact, even though the restored state no longer verifies as
    canonical. Mismatches explained by a restored backup entry are accepted;
    unexpected drift still fails.
    """
    backup_entries = {entry["id"]: entry for entry in entries}
    metadata_files = {
        entry["path"]: entry for entry in expected_installation.get("files", [])
    }
    metadata_symlinks = {
        entry["path"]: entry for entry in expected_installation.get("symlinks", [])
    }
    metadata_settings = {
        setting_id(entry["configFile"], entry["group"], entry["key"]): entry
        for entry in expected_installation.get("settings", [])
    }

    def file_mismatch_allowed(rel: str) -> bool:
        entry = backup_entries.get(rel)
        metadata = metadata_files.get(rel)
        if entry is None or metadata is None or entry.get("kind") != "file":
            return False
        if not entry.get("existed"):
            return True
        return any(
            entry.get(key) != metadata.get(key)
            for key in ("sha256", "size", "mode", "root")
        )

    def symlink_mismatch_allowed(rel: str) -> bool:
        entry = backup_entries.get(rel)
        metadata = metadata_symlinks.get(rel)
        if entry is None or metadata is None:
            return False
        if entry.get("kind") == "file":
            return True
        if entry.get("kind") != "symlink":
            return False
        if not entry.get("existed"):
            return True
        return entry.get("linkTarget") != metadata.get("linkTarget")

    def setting_mismatch_allowed(sid: str) -> bool:
        entry = backup_entries.get(sid)
        metadata = metadata_settings.get(sid)
        if entry is None or metadata is None or entry.get("kind") != "setting":
            return False
        if not entry.get("existed"):
            return True
        return entry.get("value") != metadata.get("value")

    unexpected: list[str] = []
    unexpected.extend(
        f"missing:{rel}" for rel in report["missing"] if not file_mismatch_allowed(rel)
    )
    unexpected.extend(
        f"modified:{item['path']}"
        for item in report["modified"]
        if not file_mismatch_allowed(item["path"])
    )
    unexpected.extend(
        f"missingSymlink:{rel}"
        for rel in report.get("missingSymlinks", [])
        if not symlink_mismatch_allowed(rel)
    )
    unexpected.extend(
        f"modifiedSymlink:{item['path']}"
        for item in report.get("modifiedSymlinks", [])
        if not symlink_mismatch_allowed(item["path"])
    )
    unexpected.extend(
        f"missingSetting:{sid}"
        for sid in report["missingSettings"]
        if not setting_mismatch_allowed(sid)
    )
    unexpected.extend(
        f"modifiedSetting:{item['setting']}"
        for item in report["modifiedSettings"]
        if not setting_mismatch_allowed(item["setting"])
    )
    return unexpected


def restore_backup(
    backup_path: Path,
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    *,
    dry_run: bool,
    domain_id: str,
    lib_root: Path | None = None,
) -> dict:
    target_root = target_root.resolve()
    config_root = config_root.resolve()
    state_dir = state_dir.resolve()
    if lib_root is not None:
        lib_root = lib_root.resolve()
    backup_manifest, backup_dir = verify_backup(backup_path, domain_id=domain_id)
    actions: list[dict] = []
    changes = {"create": [], "replace": [], "remove": [], "unchanged": [], "conflict": []}
    conflicts: list[dict] = []
    entries = sorted(backup_manifest["entries"], key=lambda item: item["id"])
    for entry in entries:
        if entry["kind"] in {"file", "symlink"}:
            rel = entry["path"]
            target = resolve_file_path(target_root, config_root, entry, lib_root)
            kind = target_kind(target)
            item = {"kind": entry["kind"], "id": rel, "path": rel}
            item.update(file_root_fields(entry))
            if entry["kind"] == "file":
                if entry["existed"]:
                    if kind == "absent":
                        action = "create"
                        reason = "backup payload restores absent target file"
                    elif kind == "file":
                        expected_mode = _mode_int(entry)
                        mode_matches = expected_mode is None or (target.stat().st_mode & 0o777) == expected_mode
                        if (
                            target.stat().st_size == entry["size"]
                            and sha256_file(target) == entry["sha256"]
                            and mode_matches
                        ):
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
                    elif kind in {"file", "symlink"}:
                        action = "remove"
                        reason = "target did not exist before backup; remove created file"
                    else:
                        action = "conflict"
                        reason = f"target path is a {kind}; refusing to remove"
            else:
                if entry["existed"]:
                    if kind == "absent":
                        action = "create"
                        reason = "backup manifest restores absent target symlink"
                    elif kind == "symlink":
                        try:
                            actual_target = os.readlink(target)
                        except OSError as exc:
                            action = "conflict"
                            reason = f"cannot inspect target symlink: {exc}"
                        else:
                            if actual_target == entry["linkTarget"]:
                                action = "unchanged"
                                reason = "target already matches backup symlink"
                            else:
                                action = "replace"
                                reason = "target symlink differs from backup"
                    elif kind == "file":
                        action = "replace"
                        reason = "target differs from backup symlink"
                    else:
                        action = "conflict"
                        reason = f"target path is a {kind}; refusing to overwrite"
                else:
                    if kind == "absent":
                        action = "unchanged"
                        reason = "target already absent as in backup previous state"
                    elif kind in {"file", "symlink"}:
                        action = "remove"
                        reason = "target did not exist before backup; remove created symlink"
                    else:
                        action = "conflict"
                        reason = f"target path is a {kind}; refusing to remove"
        else:
            sid = entry["id"]
            item = {
                "kind": "setting",
                "id": sid,
                "configFile": entry["configFile"],
                "group": entry["group"],
                "key": entry["key"],
            }
            state = config_key_state(
                config_root, entry["configFile"], entry["group"], entry["key"]
            )
            if state["state"] in {"unusable", "ambiguous"}:
                action = "conflict"
                reason = (
                    f"config key state is {state['state']} in "
                    f"{entry['configFile']}; refusing to edit"
                )
            elif entry["existed"]:
                item["value"] = entry["value"]
                if state["state"] == "absent":
                    action = "create"
                    reason = "backup value restores absent setting"
                elif state["value"] == entry["value"]:
                    action = "unchanged"
                    reason = "configured value already matches backup"
                else:
                    action = "replace"
                    reason = "configured value differs from backup"
            else:
                if state["state"] == "absent":
                    action = "unchanged"
                    reason = "setting already absent as in backup previous state"
                else:
                    action = "remove"
                    reason = "setting did not exist before backup; remove created key"
        item["action"] = action
        item["reason"] = reason
        actions.append(item)
        changes[action].append(item["id"])
        if action == "conflict":
            conflicts.append({"path": item["id"], "reason": reason})

    expected_installation = backup_manifest.get("installationMetadata")
    current_state_path = installation_path(state_dir)
    state_action = "unchanged"
    if expected_installation is not None:
        expected_bytes = json_bytes(expected_installation)
        current_bytes = (
            current_state_path.read_bytes()
            if current_state_path.is_file() and target_kind(current_state_path) == "file"
            else None
        )
        if current_bytes != expected_bytes:
            state_action = "write-state"
    else:
        if current_state_path.exists() or current_state_path.is_symlink():
            state_action = "remove-state"
    preserved = find_unmanaged_files(
        target_root,
        backup_manifest.get("ownedDirectories", []),
        {entry["path"] for entry in entries if entry["kind"] in {"file", "symlink"}},
    )
    result = {
        "command": "restore",
        "dryRun": dry_run,
        "domain": domain_id,
        "targetRoot": str(target_root),
        "configRoot": str(config_root),
        "stateDir": str(state_dir),
        "libRoot": str(lib_root) if lib_root is not None else None,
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
        raise ResourceLifecycleError("restore blocked by conflicts: " + details)

    safety_resources: dict[Path, object] = {}
    for item in actions:
        if item["kind"] in {"file", "symlink"} and item["action"] in {"create", "replace", "remove"}:
            target = resolve_file_path(target_root, config_root, item, lib_root)
            safety_resources[target] = _resource_target_snapshot(target)
    touched_configs = {
        item["configFile"]
        for item in actions
        if item["kind"] == "setting" and item["action"] in {"create", "replace", "remove"}
    }
    safety_configs: dict[Path, tuple[bytes, int] | None] = {}
    for config_file in touched_configs:
        path = config_root / config_file
        if target_kind(path) == "file":
            safety_configs[path] = (path.read_bytes(), path.stat().st_mode & 0o7777)
        else:
            safety_configs[path] = None
    safety_state = None
    if current_state_path.is_file() and target_kind(current_state_path) == "file":
        safety_state = (current_state_path.read_bytes(), current_state_path.stat().st_mode & 0o7777)

    try:
        for item in actions:
            if item["kind"] not in {"file", "symlink"}:
                continue
            rel = item["path"]
            target = resolve_file_path(target_root, config_root, item, lib_root)
            root_path = config_root if file_root(item) == "config" else (lib_root if file_root(item) == "lib" else target_root)
            if item["kind"] == "file":
                if item["action"] in {"create", "replace"}:
                    entry = next(
                        e for e in entries if e["kind"] == "file" and e["path"] == rel
                    )
                    payload = backup_dir / "payload" / rel
                    _atomic_deploy_file(
                        payload,
                        target,
                        entry["sha256"],
                        entry["size"],
                        mode=_mode_int(entry),
                    )
                elif item["action"] == "remove" and target_kind(target) in {"file", "symlink"}:
                    target.unlink()
                    _prune_empty_parents(target.parent, root_path)
            else:
                if item["action"] in {"create", "replace"}:
                    entry = next(
                        e for e in entries if e["kind"] == "symlink" and e["path"] == rel
                    )
                    _atomic_deploy_symlink(entry["linkTarget"], target)
                elif item["action"] == "remove" and target_kind(target) in {"file", "symlink"}:
                    target.unlink()
                    _prune_empty_parents(target.parent, root_path)
        setting_actions = [item for item in actions if item["kind"] == "setting"]
        apply_setting_actions(config_root, setting_actions)
        for config_state in backup_manifest.get("configFiles", []):
            config_file = config_state["configFile"]
            path = config_root / config_file
            if config_state["existed"]:
                if target_kind(path) == "file":
                    os.chmod(path, int(config_state["mode"], 8))
            else:
                if target_kind(path) == "file":
                    try:
                        text = path.read_text(encoding="utf-8")
                    except (OSError, UnicodeDecodeError):
                        text = None
                    if text is not None and _config_has_only_structure(text):
                        path.unlink()
                        _prune_empty_parents(path.parent, config_root)
        if state_action == "write-state":
            atomic_write_json(current_state_path, expected_installation)
        elif state_action == "remove-state":
            current_state_path.unlink(missing_ok=True)
        for entry in entries:
            if entry["kind"] == "file":
                rel = entry["path"]
                target = resolve_file_path(target_root, config_root, entry, lib_root)
                if entry["existed"]:
                    expected_mode = _mode_int(entry)
                    if (
                        target_kind(target) != "file"
                        or target.stat().st_size != entry["size"]
                        or sha256_file(target) != entry["sha256"]
                        or (expected_mode is not None and (target.stat().st_mode & 0o777) != expected_mode)
                    ):
                        raise ResourceLifecycleError(
                            f"restore verification failed for restored file: {rel}"
                        )
                elif target_kind(target) != "absent":
                    raise ResourceLifecycleError(
                        f"restore verification failed: path should be absent: {rel}"
                    )
            elif entry["kind"] == "symlink":
                rel = entry["path"]
                target = resolve_file_path(target_root, config_root, entry, lib_root)
                if entry["existed"]:
                    if target_kind(target) != "symlink":
                        raise ResourceLifecycleError(
                            f"restore verification failed for restored symlink: {rel}"
                        )
                    try:
                        actual_target = os.readlink(target)
                    except OSError as exc:
                        raise ResourceLifecycleError(
                            f"restore verification failed for restored symlink: {rel}: {exc}"
                        ) from exc
                    if actual_target != entry["linkTarget"]:
                        raise ResourceLifecycleError(
                            f"restore verification failed for restored symlink: {rel}"
                        )
                elif target_kind(target) != "absent":
                    raise ResourceLifecycleError(
                        f"restore verification failed: path should be absent: {rel}"
                    )
            else:
                state = config_key_state(
                    config_root, entry["configFile"], entry["group"], entry["key"]
                )
                sid = entry["id"]
                if entry["existed"]:
                    if state["state"] != "present" or state["value"] != entry["value"]:
                        raise ResourceLifecycleError(
                            f"restore verification failed for setting: {sid}"
                        )
                elif state["state"] != "absent":
                    raise ResourceLifecycleError(
                        f"restore verification failed: setting should be absent: {sid}"
                    )
        if expected_installation is not None:
            installed = load_installation(state_dir, domain_id)
            if installed != expected_installation:
                raise ResourceLifecycleError(
                    "restore verification failed: installation metadata does not match backup"
                )
            report = verify_installation_report(
                target_root, config_root, state_dir, domain_id, lib_root=lib_root
            )
            if not report["ok"]:
                unexpected = _unexpected_restore_mismatches(
                    report, expected_installation, entries
                )
                if unexpected:
                    raise ResourceLifecycleError(
                        "restore verification failed: installed resources do not match "
                        "restored metadata: " + ", ".join(unexpected)
                    )
        elif current_state_path.exists():
            raise ResourceLifecycleError(
                "restore verification failed: installation metadata should be absent"
            )
    except Exception as exc:
        rollback_errors = []
        for target, snapshot in safety_resources.items():
            try:
                _restore_resource_target(target, snapshot)
            except Exception as rollback_exc:
                rollback_errors.append(f"{target}: {rollback_exc}")
        for path, snapshot in safety_configs.items():
            try:
                _restore_safety_bytes(path, snapshot)
            except Exception as rollback_exc:
                rollback_errors.append(f"{path}: {rollback_exc}")
        try:
            _restore_safety_bytes(current_state_path, safety_state)
        except Exception as rollback_exc:
            rollback_errors.append(f"{current_state_path}: {rollback_exc}")
        raise ResourceLifecycleError(
            f"restore failed and safety rollback was attempted: {exc}; "
            + (
                "safety rollback succeeded"
                if not rollback_errors
                else "safety rollback errors: " + "; ".join(rollback_errors)
            )
        ) from exc

    _clear_transactions_for_backup(state_dir, backup_dir)
    symlink_entries = [entry for entry in entries if entry["kind"] == "symlink"]
    result["verification"] = {
        "ok": True,
        "checkedFiles": sum(1 for e in entries if e["kind"] == "file"),
        "restoredFiles": changes["create"] + changes["replace"],
        "removedFiles": changes["remove"],
        "checkedSettings": sum(1 for e in entries if e["kind"] == "setting"),
        "stateChange": state_action,
        **(
            {
                "checkedSymlinks": len(symlink_entries),
                "restoredSymlinks": [
                    item["id"]
                    for item in actions
                    if item["kind"] == "symlink"
                    and item["action"] in {"create", "replace"}
                ],
                "removedSymlinks": [
                    item["id"]
                    for item in actions
                    if item["kind"] == "symlink" and item["action"] == "remove"
                ],
            }
            if symlink_entries
            else {}
        ),
    }
    if expected_installation is not None:
        self_verification = verify_installation_report(
            target_root, config_root, state_dir, domain_id, lib_root=lib_root
        )
        if not self_verification["ok"]:
            unexpected = _unexpected_restore_mismatches(
                self_verification, expected_installation, entries
            )
            if not unexpected:
                self_verification["ok"] = True
                self_verification["restoredSnapshotMatches"] = True
        result["selfVerification"] = self_verification
    else:
        result["selfVerification"] = {
            "ok": not current_state_path.exists(),
            "trackedInstallationPresent": False,
        }
    return result


def recover_pending(
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    *,
    dry_run: bool,
    domain_id: str,
    lib_root: Path | None = None,
) -> dict:
    target_root = target_root.resolve()
    config_root = config_root.resolve()
    state_dir = state_dir.resolve()
    if lib_root is not None:
        lib_root = lib_root.resolve()
    pending = pending_transactions(state_dir)
    if not pending:
        return {
            "command": "recover",
            "dryRun": dry_run,
            "domain": domain_id,
            "recovered": False,
            "status": "nothing-to-recover",
        }
    pending.sort(key=lambda item: item.get("startedAt", ""), reverse=True)
    journal = pending[0]
    if journal.get("targetRoot") and Path(journal["targetRoot"]).resolve() != target_root:
        raise ResourceLifecycleError(
            f"transaction target root does not match requested target root: {target_root}"
        )
    if journal.get("configRoot") and Path(journal["configRoot"]).resolve() != config_root:
        raise ResourceLifecycleError(
            f"transaction config root does not match requested config root: {config_root}"
        )
    if journal.get("libRoot") and lib_root is not None:
        if Path(journal["libRoot"]).resolve() != lib_root:
            raise ResourceLifecycleError(
                f"transaction lib root does not match requested lib root: {lib_root}"
            )
    journal_lib_root = (
        Path(journal["libRoot"]).resolve()
        if journal.get("libRoot")
        else lib_root
    )
    backup_dir = journal.get("backupDir")
    if not backup_dir:
        raise ResourceLifecycleError("pending transaction has no backupDir; cannot recover")
    restore_result = restore_backup(
        Path(backup_dir),
        target_root,
        config_root,
        state_dir,
        dry_run=dry_run,
        domain_id=domain_id,
        lib_root=journal_lib_root,
    )
    if not dry_run:
        Path(journal["_path"]).unlink(missing_ok=True)
    restore_result["command"] = "recover"
    restore_result["recovered"] = not dry_run
    restore_result["transactionId"] = journal.get("transactionId")
    return restore_result


def stage_summary(stage_manifest: dict) -> dict:
    summary = {
        "fileCount": len(stage_manifest.get("files", [])),
        "generatedCount": len(stage_manifest.get("generatedFiles", [])),
        "settingCount": len(stage_manifest.get("settings", [])),
        "packageDigest": stage_manifest.get("packageDigest"),
        "sourceManifest": stage_manifest.get("sourceManifest"),
    }
    if stage_manifest.get("symlinks"):
        summary["symlinkCount"] = len(stage_manifest["symlinks"])
    return summary


def status_report(
    target_root: Path,
    config_root: Path,
    state_dir: Path,
    stage_dir: Path,
    *,
    domain_id: str,
    expected_manifest: dict | None = None,
    lib_root: Path | None = None,
) -> dict:
    target_root = target_root.resolve()
    config_root = config_root.resolve()
    state_dir = state_dir.resolve()
    stage_dir = stage_dir.resolve()
    if lib_root is not None:
        lib_root = lib_root.resolve()
    installation_error = None
    installation = None
    try:
        installation = load_installation(state_dir, domain_id)
    except ResourceLifecycleError as exc:
        installation_error = str(exc)
    verification = None
    if installation is not None:
        verification = verify_installation_report(
            target_root, config_root, state_dir, domain_id, lib_root=lib_root
        )
    pending = pending_transactions(state_dir)

    stage_manifest_path = stage_dir / STAGE_MANIFEST_FILE
    staged = None
    stage_candidate = None
    if stage_manifest_path.is_file():
        try:
            candidate = json.loads(stage_manifest_path.read_text(encoding="utf-8"))
            if isinstance(candidate, dict):
                stage_candidate = candidate
                staged = {
                    "manifestPath": str(stage_manifest_path),
                    "manifestSha256": sha256_file(stage_manifest_path),
                    "packageDigest": candidate.get("packageDigest"),
                    "fileCount": len(candidate.get("files", [])),
                    "generatedCount": len(candidate.get("generatedFiles", [])),
                    "settingCount": len(candidate.get("settings", [])),
                    **(
                        {"symlinkCount": len(candidate["symlinks"])}
                        if candidate.get("symlinks")
                        else {}
                    ),
                }
            else:
                staged = {
                    "manifestPath": str(stage_manifest_path),
                    "error": "invalid staged manifest",
                }
        except (OSError, json.JSONDecodeError, KeyError, TypeError):
            staged = {
                "manifestPath": str(stage_manifest_path),
                "error": "invalid staged manifest",
            }

    expected_files = (
        expected_manifest.get("files", [])
        if expected_manifest is not None
        else (stage_candidate.get("files", []) if stage_candidate else [])
    )
    expected_symlinks = (
        expected_manifest.get("symlinks", [])
        if expected_manifest is not None
        else (stage_candidate.get("symlinks", []) if stage_candidate else [])
    )
    expected_settings = (
        expected_manifest.get("settings", [])
        if expected_manifest is not None
        else (stage_candidate.get("settings", []) if stage_candidate else [])
    )
    expected_owned = (
        normalize_owned_directories(expected_manifest.get("ownedDirectories"))
        if expected_manifest is not None
        else normalize_owned_directories(
            stage_candidate.get("ownedDirectories") if stage_candidate else []
        )
    )

    existing_resource_files: list[str] = []
    for entry in list(expected_files) + list(expected_symlinks):
        if not isinstance(entry, dict):
            continue
        rel = entry.get("path")
        if is_safe_relative(rel):
            try:
                existing_path = resolve_file_path(target_root, config_root, entry, lib_root)
            except ResourceLifecycleError:
                continue
            if target_kind(existing_path) != "absent":
                existing_resource_files.append(rel)
    existing_resource_settings: list[str] = []
    for entry in expected_settings:
        try:
            normalized = validate_setting_entry(entry)
        except ResourceLifecycleError:
            continue
        sid = setting_id(
            normalized["configFile"], normalized["group"], normalized["key"]
        )
        if config_key_state(
            config_root,
            normalized["configFile"],
            normalized["group"],
            normalized["key"],
        )["state"] == "present":
            existing_resource_settings.append(sid)

    if installation_error:
        state = "invalid-installation-metadata"
    elif pending:
        state = "managed-degraded"
    elif installation is not None:
        state = "managed-ok" if verification["ok"] else "managed-degraded"
    elif existing_resource_files or existing_resource_settings:
        state = "unmanaged-existing"
    else:
        state = "not-installed"

    managed_files = (
        {entry["path"] for entry in installation["files"]}
        | {entry["path"] for entry in installation.get("symlinks", [])}
        if installation is not None
        else set()
    )
    scan_owned = (
        installation.get("ownedDirectories", []) if installation is not None else expected_owned
    )
    unmanaged_files = find_unmanaged_files(
        target_root, scan_owned, managed_files
    )
    unmanaged_settings: list[str] = []
    if installation is None:
        unmanaged_files = sorted(
            set(unmanaged_files) | set(existing_resource_files)
        )
        unmanaged_settings = sorted(set(existing_resource_settings))

    update_available = bool(
        installation
        and staged
        and not staged.get("error")
        and installation["packageDigest"] != staged.get("packageDigest")
    )
    backups_dir = state_dir / "backups"
    backups = []
    if backups_dir.is_dir():
        for path in sorted(backups_dir.iterdir()):
            if path.is_dir() and not path.name.startswith("."):
                backups.append({"name": path.name, "path": str(path)})
    return {
        "command": "status",
        "domain": domain_id,
        "targetRoot": str(target_root),
        "configRoot": str(config_root),
        "stateDir": str(state_dir),
        "libRoot": str(lib_root) if lib_root is not None else None,
        "stageDir": str(stage_dir),
        "state": state,
        "installationError": installation_error,
        "installation": (
            {
                "managed": True,
                "packageDigest": installation["packageDigest"],
                "sourceManifest": installation["sourceManifest"],
                "installedAt": installation.get("installedAt"),
                "fileCount": len(installation["files"]),
                "generatedCount": len(installation.get("generatedFiles", [])),
                "symlinkCount": len(installation.get("symlinks", [])),
                "settingCount": len(installation["settings"]),
                "build": installation.get("build"),
            }
            if installation is not None
            else None
        ),
        "verification": verification,
        "unmanagedFiles": unmanaged_files,
        "unmanagedSettings": unmanaged_settings,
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
    }
