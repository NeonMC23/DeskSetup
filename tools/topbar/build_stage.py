#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Isolated build, staging, validation, and cleanup for the Dark Forest Top Bar.

This tool operates only on repository sources and a staging directory. It never
reads or modifies live Plasma configuration, installed applets, or panel state.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE_DIR = REPO / "themes/dark-forest/plasma"
DEFAULT_INVENTORY = REPO / "docs/topbar-source-inventory.json"
DEFAULT_STAGE_DIR = REPO / "build/topbar-stage"
MANIFEST_NAME = "STAGE_MANIFEST.json"
MANIFEST_ID = "dark-forest-topbar-stage-manifest"
MANIFEST_SCHEMA_VERSION = 1

APPLET_IDS = (
    "org.darkforest.topbar.center",
    "org.darkforest.topbar.tray",
    "org.darkforest.topbar.workspaces",
    "org.darkforest.topbar.showdesktop",
    "org.darkforest.topbar.activewindow",
)
CENTER_AUDIO_REL = "plasmoids/org.darkforest.topbar.center/contents/ui/audio"
BUILD_INPUT_NAMES = ("build.sh", "dfaudio_dsp.h", "dfaudio_plugin.cpp", "qmldir")
GENERATED_NAMES = ("dfaudio_plugin.moc", "libdfaudio.so")
WEATHER_README_REL = "plasmoids/org.darkforest.topbar.center/contents/ui/WeatherREADME.md"
XML_NS = "{http://www.kde.org/standards/kcfg/1.0}"


class PipelineError(RuntimeError):
    """Actionable build or validation failure."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_inventory(inventory_path: Path) -> dict:
    if not inventory_path.is_file():
        raise PipelineError(f"source inventory not found: {inventory_path}")
    try:
        inv = json.loads(inventory_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PipelineError(f"cannot read source inventory {inventory_path}: {exc}") from exc
    if inv.get("id") != "dark-forest-topbar-source-inventory":
        raise PipelineError("unexpected source inventory id")
    if inv.get("schemaVersion") != 1 or inv.get("hashAlgorithm") != "sha256":
        raise PipelineError("unsupported source inventory schema or hash algorithm")
    if not isinstance(inv.get("files"), list):
        raise PipelineError("source inventory has no files list")
    return inv


def validate_source(source_dir: Path, inventory_path: Path) -> dict:
    """Validate canonical repository sources against Milestone 0 inventory."""
    source_dir = source_dir.resolve()
    if not source_dir.is_dir():
        raise PipelineError(f"canonical source directory not found: {source_dir}")
    inv = load_inventory(inventory_path)
    candidates = [entry for entry in inv["files"] if entry.get("publicInclusion") == "candidate"]
    if not candidates:
        raise PipelineError("source inventory has no candidate entries")
    if inv.get("summary", {}).get("candidateFiles") != len(candidates):
        raise PipelineError("source inventory candidate count does not match summary")

    expected_hashes: dict[str, str] = {}
    for entry in candidates:
        rel = entry.get("path", "")
        if not rel.startswith("plasma/"):
            raise PipelineError(f"candidate inventory path is outside plasma/: {rel}")
        source_rel = rel[len("plasma/"):]
        if source_rel.endswith((".so", ".moc")):
            raise PipelineError(f"generated artifact listed as candidate source: {rel}")
        expected_hashes[source_rel] = entry.get("sha256", "")
    expected_hashes[WEATHER_README_REL] = ""

    actual = {
        p.relative_to(source_dir).as_posix()
        for p in source_dir.rglob("*")
        if p.is_file()
    }
    missing = sorted(set(expected_hashes) - actual)
    extra = sorted(actual - set(expected_hashes))
    if missing:
        raise PipelineError("source integrity failed: missing source file(s): " + ", ".join(missing))
    if extra:
        raise PipelineError("source integrity failed: unexpected source file(s): " + ", ".join(extra))

    drift = []
    for rel, expected_hash in sorted(expected_hashes.items()):
        if not expected_hash:
            continue
        path = source_dir / rel
        actual_hash = sha256_file(path)
        if actual_hash != expected_hash:
            drift.append(f"{rel} (expected {expected_hash}, got {actual_hash})")
    if drift:
        raise PipelineError("source integrity failed: checksum mismatch: " + "; ".join(drift))

    weather = source_dir / WEATHER_README_REL
    weather_text = weather.read_text(encoding="utf-8")
    if re.search(r"\[(?:Containments|Applets)\]\[\d+\]", weather_text):
        raise PipelineError("source integrity failed: WeatherREADME.md still contains live-style IDs")
    for required in ("Open-Meteo", "CC BY 4.0", "weatherLatitude=00.000"):
        if required not in weather_text:
            raise PipelineError(f"source integrity failed: WeatherREADME.md missing {required!r}")

    return {
        "inventoryPath": "docs/topbar-source-inventory.json",
        "inventorySha256": sha256_file(inventory_path),
        "candidateFiles": len(candidates),
        "expectedSourceFiles": sorted(expected_hashes),
    }


def validate_stage_path(stage_dir: Path, source_dir: Path, repo_root: Path) -> Path:
    resolved = stage_dir.resolve()
    source_root = source_dir.resolve()
    repo_resolved = repo_root.resolve()
    if resolved == Path(resolved.anchor) or resolved == Path.home().resolve():
        raise PipelineError(f"refusing unsafe staging path: {resolved}")
    if resolved == repo_resolved or resolved in repo_resolved.parents:
        raise PipelineError(f"refusing staging path that is the repository or its parent: {resolved}")
    if resolved == source_root or resolved.is_relative_to(source_root):
        raise PipelineError(f"refusing staging path inside canonical source tree: {resolved}")
    for protected in ("themes", "docs", "tests", "tools", "configurations", "palettes", ".git"):
        protected_path = repo_resolved / protected
        if resolved == protected_path or resolved.is_relative_to(protected_path):
            raise PipelineError(f"refusing staging path inside protected repository directory: {resolved}")
    return resolved


def remove_staging_dir(stage_dir: Path, source_dir: Path, repo_root: Path) -> bool:
    resolved = validate_stage_path(stage_dir, source_dir, repo_root)
    if not resolved.exists():
        return False
    if not resolved.is_dir() or resolved.is_symlink():
        raise PipelineError(f"staging path is not a directory: {resolved}")
    if any(resolved.iterdir()):
        if not ((resolved / "plasma").is_dir() or (resolved / MANIFEST_NAME).is_file()):
            raise PipelineError(
                f"refusing to remove non-staging directory: {resolved} "
                "(expected plasma/ or STAGE_MANIFEST.json)"
            )
    shutil.rmtree(resolved)
    default_build_parent = (repo_root.resolve() / "build")
    if resolved.parent == default_build_parent and default_build_parent.is_dir() and not any(default_build_parent.iterdir()):
        default_build_parent.rmdir()
    return True


def copy_sources_to_stage(source_dir: Path, stage_root: Path) -> None:
    for source in sorted(source_dir.rglob("*")):
        if not source.is_file():
            continue
        rel = source.relative_to(source_dir)
        target = stage_root / "plasma" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def run_build(stage_root: Path) -> None:
    audio_dir = stage_root / "plasma" / CENTER_AUDIO_REL
    build_script = audio_dir / "build.sh"
    if not build_script.is_file():
        raise PipelineError(f"DFAudio build recipe missing in staging: {build_script}")
    if not os.access(build_script, os.X_OK):
        raise PipelineError(f"DFAudio build recipe is not executable: {build_script}")
    env = os.environ.copy()
    env.setdefault("LC_ALL", "C")
    env.setdefault("TZ", "UTC")
    env.setdefault("SOURCE_DATE_EPOCH", "0")
    try:
        proc = subprocess.run(
            [str(build_script)],
            cwd=str(audio_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PipelineError(f"DFAudio build could not run: {exc}") from exc
    if proc.returncode != 0:
        detail = "\n".join(
            part.strip() for part in (proc.stdout, proc.stderr) if part and part.strip()
        )
        raise PipelineError(
            f"DFAudio build failed (exit {proc.returncode})"
            + (f":\n{detail}" if detail else "")
        )


def validate_plugin_outputs(stage_root: Path) -> None:
    audio_dir = stage_root / "plasma" / CENTER_AUDIO_REL
    for name in GENERATED_NAMES:
        if not (audio_dir / name).is_file():
            raise PipelineError(f"DFAudio build did not produce expected output: {name}")
    moc_path = audio_dir / "dfaudio_plugin.moc"
    so_path = audio_dir / "libdfaudio.so"
    moc_text = moc_path.read_text(encoding="utf-8")
    if len(moc_text) < 100 or "DFAudioPlugin" not in moc_text or "DFAudioMonitor" not in moc_text:
        raise PipelineError(f"invalid MOC output: {moc_path.name}")
    data = so_path.read_bytes()
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise PipelineError(f"invalid native plugin output (not ELF): {so_path.name}")
    e_type = struct.unpack_from("<H", data, 16)[0]
    if e_type != 3:
        raise PipelineError(f"native plugin is not an ELF shared object (e_type={e_type})")
    if b"DFAudioPlugin" not in data:
        raise PipelineError("native plugin does not contain DFAudioPlugin metadata")


def validate_package_content(plasma_root: Path) -> None:
    """Validate metadata, config schemas, package tree, imports, and attributions."""
    if not (plasma_root / "topbar").is_dir():
        raise PipelineError("staged shared topbar/ directory is missing")
    style_files = sorted(p.name for p in (plasma_root / "topbar").iterdir() if p.is_file())
    if style_files != ["TopBarStyle.qml", "TrayStyle.qml"]:
        raise PipelineError(f"unexpected staged shared styles: {style_files}")

    applet_dirs = sorted((plasma_root / "plasmoids").glob("org.darkforest.topbar.*"))
    if {p.name for p in applet_dirs} != set(APPLET_IDS):
        raise PipelineError(
            "staged applet packages differ from expected set: "
            + ", ".join(p.name for p in applet_dirs)
        )
    for applet_dir in applet_dirs:
        metadata_path = applet_dir / "metadata.json"
        config_path = applet_dir / "contents/config/main.xml"
        main_qml = applet_dir / "contents/ui/main.qml"
        for required in (metadata_path, config_path, main_qml):
            if not required.is_file():
                raise PipelineError(f"staged package missing required file: {required}")
        try:
            meta = json.loads(metadata_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise PipelineError(f"invalid metadata JSON in {applet_dir.name}: {exc}") from exc
        if meta.get("KPackageStructure") != "Plasma/Applet":
            raise PipelineError(f"unexpected KPackageStructure in {applet_dir.name}")
        if meta.get("KPlugin", {}).get("Id") != applet_dir.name:
            raise PipelineError(f"metadata KPlugin.Id mismatch in {applet_dir.name}")
        if meta.get("KPlugin", {}).get("License") != "MIT":
            raise PipelineError(f"unexpected metadata license in {applet_dir.name}")
        if meta.get("X-Plasma-API-Minimum-Version") != "6.0":
            raise PipelineError(f"unexpected Plasma API minimum in {applet_dir.name}")
        if applet_dir.name.endswith(".tray"):
            if meta.get("X-Plasma-ContainmentType") != "CustomEmbedded":
                raise PipelineError("tray metadata must declare CustomEmbedded containment")

        try:
            root = ET.parse(config_path).getroot()
        except ET.ParseError as exc:
            raise PipelineError(f"invalid config XML in {applet_dir.name}: {exc}") from exc
        if root.tag != f"{XML_NS}kcfg":
            raise PipelineError(f"unexpected KConfig root namespace in {applet_dir.name}")
        groups = root.findall(f"{XML_NS}group")
        if [g.attrib.get("name") for g in groups] != ["General"]:
            raise PipelineError(f"unexpected config group layout in {applet_dir.name}")
        entries = groups[0].findall(f"{XML_NS}entry")
        keys = [e.attrib.get("name", "") for e in entries]
        if not keys or len(keys) != len(set(keys)):
            raise PipelineError(f"missing or duplicate config keys in {applet_dir.name}")
        for entry in entries:
            if entry.find(f"{XML_NS}default") is None:
                raise PipelineError(f"config entry missing default in {applet_dir.name}: {entry.attrib}")

    # Relative and local QML/JS imports must resolve inside the staged plasma tree.
    plasma_resolved = plasma_root.resolve()
    import_re = re.compile(r'^\s*import\s+(".*?"|\S+)')
    shared_target = (plasma_root / "topbar").resolve()
    main_files = {
        plasma_root / "plasmoids" / applet_id / "contents/ui/main.qml"
        for applet_id in APPLET_IDS
    }
    for main in main_files:
        text = main.read_text(encoding="utf-8")
        if 'import "../../../../topbar" as TopBarShared' not in text:
            raise PipelineError(f"shared-style import missing in staged {main}")
    for path in sorted(plasma_root.rglob("*")):
        if path.suffix not in {".qml", ".js"}:
            continue
        text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            match = import_re.match(line)
            if not match:
                continue
            spec = match.group(1)
            if spec.startswith('"'):
                imported = spec.strip('"')
                candidate = (path.parent / imported).resolve()
                if not candidate.is_relative_to(plasma_resolved):
                    raise PipelineError(f"staged relative import escapes staging tree in {path}: {line}")
                if imported == ".":
                    if not candidate.is_dir():
                        raise PipelineError(f"invalid relative directory import in {path}: {line}")
                elif imported.endswith(".js"):
                    if not candidate.is_file():
                        raise PipelineError(f"missing JS import in staged {path}: {line}")
                else:
                    if not candidate.is_dir():
                        raise PipelineError(f"missing directory import in staged {path}: {line}")
                if imported == "../../../../topbar" and candidate != shared_target:
                    raise PipelineError(f"shared-style import resolves incorrectly in staged {path}")
            elif not spec.startswith(("Qt", "org.kde.")):
                raise PipelineError(f"unexpected staged QML import in {path}: {spec}")

    weather_readme = plasma_root / "plasmoids/org.darkforest.topbar.center/contents/ui/WeatherREADME.md"
    weather_text = weather_readme.read_text(encoding="utf-8")
    if re.search(r"\[(?:Containments|Applets)\]\[\d+\]", weather_text):
        raise PipelineError("staged WeatherREADME.md contains live-style identifiers")
    if "Weather data and place search by Open-Meteo.com" not in weather_text:
        raise PipelineError("staged WeatherREADME.md lost Open-Meteo attribution")

    audio_dir = plasma_root / CENTER_AUDIO_REL
    expected_audio = {
        "README.md", "build.sh", "dfaudio_dsp.h", "dfaudio_plugin.cpp",
        "qmldir", "dfaudio_plugin.moc", "libdfaudio.so",
    }
    actual_audio = {p.name for p in audio_dir.iterdir() if p.is_file()}
    if actual_audio != expected_audio:
        raise PipelineError(
            "staged DFAudio directory incomplete: expected "
            + ", ".join(sorted(expected_audio)) + "; got " + ", ".join(sorted(actual_audio))
        )
    qmldir = (audio_dir / "qmldir").read_text(encoding="utf-8")
    for required in ("module DFAudio", "plugin dfaudio", "classname DFAudioPlugin"):
        if required not in qmldir:
            raise PipelineError(f"staged audio qmldir missing: {required}")
    validate_plugin_outputs(plasma_root.parent)


def first_line(command: list[str]) -> str:
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"unavailable: {exc}"
    output = (proc.stdout or proc.stderr or "").strip().splitlines()
    return output[0].strip() if output else f"unavailable (exit {proc.returncode})"


def collect_toolchain() -> dict:
    moc_command = os.environ.get("MOC", "/usr/lib/qt6/moc")
    pkg_versions = {}
    for package in ("Qt6Qml", "Qt6Core", "libpipewire-0.3"):
        try:
            proc = subprocess.run(
                ["pkg-config", "--modversion", package],
                capture_output=True,
                text=True,
                timeout=15,
            )
            pkg_versions[package] = proc.stdout.strip() if proc.returncode == 0 else f"unavailable (exit {proc.returncode})"
        except (OSError, subprocess.TimeoutExpired) as exc:
            pkg_versions[package] = f"unavailable: {exc}"
    return {
        "python": platform.python_version(),
        "platform": f"{platform.system().lower()}-{platform.machine()}",
        "compiler": first_line(["g++", "--version"]),
        "moc": first_line([moc_command, "-v"]),
        "pkgConfig": pkg_versions,
    }


def build_manifest(
    stage_root: Path,
    source_info: dict,
    source_dir: Path,
) -> dict:
    expected_source = set(source_info["expectedSourceFiles"])
    generated_rel = [f"plasma/{CENTER_AUDIO_REL}/{name}" for name in GENERATED_NAMES]
    expected_files = {f"plasma/{rel}" for rel in expected_source} | set(generated_rel)
    actual_files = {
        p.relative_to(stage_root).as_posix()
        for p in stage_root.rglob("*")
        if p.is_file() and p.name != MANIFEST_NAME
    }
    if actual_files != expected_files:
        missing = sorted(expected_files - actual_files)
        extra = sorted(actual_files - expected_files)
        raise PipelineError(
            "staged tree completeness failed"
            + (f": missing {missing}" if missing else "")
            + (f": unexpected {extra}" if extra else "")
        )
    files = []
    for rel in sorted(actual_files):
        path = stage_root / rel
        files.append({
            "path": rel,
            "size": path.stat().st_size,
            "sha256": sha256_file(path),
        })

    build_inputs = []
    for name in BUILD_INPUT_NAMES:
        source_rel = f"{CENTER_AUDIO_REL}/{name}"
        staged_path = stage_root / "plasma" / source_rel
        build_inputs.append({
            "path": f"plasma/{source_rel}",
            "sourcePath": source_rel,
            "sha256": sha256_file(staged_path),
        })
    generated = []
    for rel in sorted(generated_rel):
        path = stage_root / rel
        generated.append({
            "path": rel,
            "size": path.stat().st_size,
            "sha256": sha256_file(path),
        })

    return {
        "schemaVersion": MANIFEST_SCHEMA_VERSION,
        "id": MANIFEST_ID,
        "milestone": "milestone-2",
        "hashAlgorithm": "sha256",
        "sourceRoot": "themes/dark-forest/plasma",
        "stageLayout": "plasma/",
        "sourceInventory": {
            "path": source_info["inventoryPath"],
            "sha256": source_info["inventorySha256"],
            "candidateFiles": source_info["candidateFiles"],
        },
        "components": {
            "sharedStyles": "plasma/topbar",
            "applets": [f"plasma/plasmoids/{applet_id}" for applet_id in APPLET_IDS],
        },
        "buildInputs": build_inputs,
        "generatedFiles": generated,
        "toolchain": collect_toolchain(),
        "files": files,
    }


def write_manifest(stage_root: Path, manifest: dict) -> None:
    path = stage_root / MANIFEST_NAME
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def validate_stage(stage_dir: Path, source_dir: Path, inventory_path: Path) -> dict:
    source_info = validate_source(source_dir, inventory_path)
    stage_root = validate_stage_path(stage_dir, source_dir, REPO)
    if not stage_root.is_dir():
        raise PipelineError(f"staging directory does not exist: {stage_root}")
    manifest_path = stage_root / MANIFEST_NAME
    if not manifest_path.is_file():
        raise PipelineError(f"staging manifest missing: {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PipelineError(f"invalid staging manifest JSON: {exc}") from exc
    if manifest.get("schemaVersion") != MANIFEST_SCHEMA_VERSION or manifest.get("id") != MANIFEST_ID:
        raise PipelineError("unexpected staging manifest schema or id")
    if manifest.get("hashAlgorithm") != "sha256":
        raise PipelineError("unexpected staging manifest hash algorithm")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise PipelineError("staging manifest has no files list")
    inv_sha = sha256_file(inventory_path)
    if manifest.get("sourceInventory", {}).get("sha256") != inv_sha:
        raise PipelineError("staging manifest source inventory checksum drift")
    if manifest.get("sourceInventory", {}).get("candidateFiles") != source_info["candidateFiles"]:
        raise PipelineError("staging manifest candidate count drift")

    seen = set()
    manifest_paths = set()
    for entry in files:
        rel = entry.get("path", "")
        if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in Path(rel).parts:
            raise PipelineError(f"unsafe path in staging manifest: {rel!r}")
        if rel in seen:
            raise PipelineError(f"duplicate path in staging manifest: {rel}")
        if not rel.startswith("plasma/"):
            raise PipelineError(f"staging manifest path outside plasma/: {rel}")
        seen.add(rel)
        manifest_paths.add(rel)
        path = stage_root / rel
        if path.is_symlink() or not path.is_file():
            raise PipelineError(f"staged file missing or not regular: {rel}")
        if path.stat().st_size != entry.get("size"):
            raise PipelineError(f"staged file size mismatch: {rel}")
        if sha256_file(path) != entry.get("sha256"):
            raise PipelineError(f"staged file checksum mismatch: {rel}")

    actual = {
        p.relative_to(stage_root).as_posix()
        for p in stage_root.rglob("*")
        if p.is_file() and p != manifest_path
    }
    if actual != manifest_paths:
        missing = sorted(manifest_paths - actual)
        extra = sorted(actual - manifest_paths)
        raise PipelineError(
            "staged tree does not match manifest"
            + (f": missing {missing}" if missing else "")
            + (f": unexpected {extra}" if extra else "")
        )

    generated_paths = {entry.get("path") for entry in manifest.get("generatedFiles", [])}
    expected_generated = {f"plasma/{CENTER_AUDIO_REL}/{name}" for name in GENERATED_NAMES}
    if generated_paths != expected_generated:
        raise PipelineError("staging manifest generatedFiles list is incomplete")
    for entry in manifest.get("generatedFiles", []):
        if entry.get("path") not in manifest_paths:
            raise PipelineError(f"generated file not in manifest files: {entry.get('path')}")

    build_inputs = manifest.get("buildInputs", [])
    if {entry.get("path") for entry in build_inputs} != {
        f"plasma/{CENTER_AUDIO_REL}/{name}" for name in BUILD_INPUT_NAMES
    }:
        raise PipelineError("staging manifest buildInputs list is incomplete")

    validate_package_content(stage_root / "plasma")
    return manifest


def stage(source_dir: Path, inventory_path: Path, stage_dir: Path) -> dict:
    source_info = validate_source(source_dir, inventory_path)
    stage_root = validate_stage_path(stage_dir, source_dir, REPO)
    if stage_root.exists():
        # Validate removability of the previous stage before starting a new build.
        validate_stage_path(stage_root, source_dir, REPO)
        if not stage_root.is_dir() or stage_root.is_symlink():
            raise PipelineError(f"staging path exists but is not a directory: {stage_root}")
        if any(stage_root.iterdir()):
            if not ((stage_root / "plasma").is_dir() or (stage_root / MANIFEST_NAME).is_file()):
                raise PipelineError(
                    f"refusing to replace non-staging directory: {stage_root}"
                )
    parent = stage_root.parent
    parent.mkdir(parents=True, exist_ok=True)
    temp_root = Path(tempfile.mkdtemp(prefix=f".{stage_root.name}.tmp-", dir=str(parent)))
    try:
        copy_sources_to_stage(source_dir, temp_root)
        run_build(temp_root)
        validate_plugin_outputs(temp_root)
        manifest = build_manifest(temp_root, source_info, source_dir)
        write_manifest(temp_root, manifest)
        validate_stage(temp_root, source_dir, inventory_path)
        if stage_root.exists():
            remove_staging_dir(stage_root, source_dir, REPO)
        os.replace(temp_root, stage_root)
        return manifest
    except Exception:
        shutil.rmtree(temp_root, ignore_errors=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and stage the Dark Forest Top Bar without touching live Plasma."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    common_source = argparse.ArgumentParser(add_help=False)
    common_source.add_argument(
        "--source-dir", type=Path, default=DEFAULT_SOURCE_DIR,
        help="canonical source tree (default: themes/dark-forest/plasma)",
    )
    common_source.add_argument(
        "--inventory", type=Path, default=DEFAULT_INVENTORY,
        help="Milestone 0 source inventory JSON",
    )
    common_stage = argparse.ArgumentParser(add_help=False)
    common_stage.add_argument(
        "--stage-dir", type=Path, default=DEFAULT_STAGE_DIR,
        help="isolated staging directory (default: build/topbar-stage)",
    )

    p_stage = sub.add_parser("stage", parents=[common_source, common_stage])
    p_stage.set_defaults(func="stage")
    p_validate = sub.add_parser("validate", parents=[common_source, common_stage])
    p_validate.set_defaults(func="validate")
    p_clean = sub.add_parser("clean", parents=[common_stage])
    p_clean.set_defaults(func="clean")

    args = parser.parse_args(argv)
    try:
        if args.func in {"stage", "validate"}:
            source_dir = args.source_dir.resolve()
            inventory_path = args.inventory.resolve()
            if args.func == "stage":
                manifest = stage(source_dir, inventory_path, args.stage_dir)
                print(
                    f"STAGED files={len(manifest['files'])} "
                    f"generated={len(manifest['generatedFiles'])} "
                    f"stage={args.stage_dir}"
                )
            else:
                manifest = validate_stage(args.stage_dir, source_dir, inventory_path)
                print(
                    f"VALIDATED files={len(manifest['files'])} "
                    f"generated={len(manifest['generatedFiles'])} "
                    f"stage={args.stage_dir}"
                )
        else:
            removed = remove_staging_dir(args.stage_dir, DEFAULT_SOURCE_DIR, REPO)
            print("CLEANED" if removed else "CLEAN_NOOP")
        return 0
    except PipelineError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: filesystem operation failed: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("error: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
