# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Portable build and compatibility checks for the Dark Forest dock plugin.

The native Plasma Task Manager plugin embeds its QML at build time. This module
compiles a user-local copy of that plugin from the canonical DeskSetup dock
sources, verifies the resulting artifact, and generates the scoped systemd
drop-in content. It never installs files or modifies the live environment.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SOURCE_DIR = REPO / "configurations/dock/resources"
COMPATIBILITY_PATH = SOURCE_DIR / "compatibility.json"
TOOLCHAIN_CONFIG_ENV = "DESKSETUP_TOOLCHAIN_CONFIG"
TOOLCHAIN_CONFIG_REL = Path("desksetup") / "toolchain.json"
TOOLCHAIN_CONFIG_SCHEMA_VERSION = 1

PLUGIN_ID = "org.kde.plasma.taskmanager"
ARTIFACT_NAME = "org.kde.plasma.taskmanager.so"
PLUGIN_RELATIVE_PATH = f"plugins/plasma/applets/{ARTIFACT_NAME}"
DROPIN_RELATIVE_PATH = (
    "systemd/user/plasma-plasmashell.service.d/10-darkforest-dock-plugin.conf"
)
PLUGIN_MODE = "0755"
DROPIN_MODE = "0644"
PLUGIN_ELF_STRINGS = (
    b"org.kde.plasma.taskmanager",
    b"plasma.applet.org.kde.plasma.taskmanager",
)

_VERSION_RE = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")
_MAX_CAPTURE = 6000


class DockBuildError(RuntimeError):
    """Actionable failure in the dock build, staging, or compatibility check."""


def sha256_file(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_version(value: str, label: str = "version") -> tuple[int, int, int]:
    match = _VERSION_RE.search(value or "")
    if not match:
        raise DockBuildError(f"cannot parse {label} from {value!r}")
    return (
        int(match.group(1)),
        int(match.group(2)),
        int(match.group(3) or 0),
    )


def _version_in_range(
    version: str, minimum: str, maximum: str, label: str
) -> tuple[bool, str]:
    try:
        current = parse_version(version, label)
        low = parse_version(minimum, f"{label} minimum")
        high = parse_version(maximum, f"{label} maximum")
    except DockBuildError:
        raise
    if low > high:
        raise DockBuildError(
            f"invalid compatibility range for {label}: {minimum} > {maximum}"
        )
    return low <= current <= high, f"{label} {version} (supported {minimum}..{maximum})"


def _run(
    command: list[str],
    *,
    env: dict[str, str] | None = None,
    cwd: Path | None = None,
    timeout: int = 300,
) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            command,
            cwd=str(cwd) if cwd is not None else None,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise DockBuildError(f"required command not found: {command[0]}") from exc
    except PermissionError as exc:
        raise DockBuildError(f"required command is not executable: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise DockBuildError(
            f"command timed out after {timeout}s: {' '.join(command)}"
        ) from exc
    except OSError as exc:
        raise DockBuildError(f"cannot run {command[0]}: {exc}") from exc


def _expand_user_path(value: str, env: dict[str, str]) -> Path:
    if value == "~":
        return Path(env.get("HOME") or str(Path.home()))
    if value.startswith("~/"):
        return Path(env.get("HOME") or str(Path.home())) / value[2:]
    return Path(value)


def _toolchain_config_path(env: dict[str, str]) -> Path:
    override = env.get(TOOLCHAIN_CONFIG_ENV)
    if override:
        return _expand_user_path(override, env)
    xdg_config = env.get("XDG_CONFIG_HOME")
    if xdg_config and Path(xdg_config).is_absolute():
        return Path(xdg_config) / TOOLCHAIN_CONFIG_REL
    home = env.get("HOME") or str(Path.home())
    return Path(home) / ".config" / TOOLCHAIN_CONFIG_REL


def _load_toolchain_config(env: dict[str, str]) -> dict:
    path = _toolchain_config_path(env)
    if not path.exists():
        return {}
    if not path.is_file():
        raise DockBuildError(f"toolchain configuration is not a regular file: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DockBuildError(f"cannot read toolchain configuration {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise DockBuildError(f"toolchain configuration must be an object: {path}")
    if data.get("schemaVersion") != TOOLCHAIN_CONFIG_SCHEMA_VERSION:
        raise DockBuildError(f"unsupported toolchain configuration schemaVersion: {path}")
    return data


def _configured_cmake(env: dict[str, str]) -> str | None:
    data = _load_toolchain_config(env)
    value = data.get("cmake")
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise DockBuildError("toolchain configuration field 'cmake' must be a non-empty path")
    path = _expand_user_path(value.strip(), env)
    if not path.is_absolute():
        raise DockBuildError(
            "toolchain configuration field 'cmake' must be an absolute path or start with ~/"
        )
    if not path.is_file() or not os.access(path, os.X_OK):
        raise DockBuildError(f"configured CMake is missing or not executable: {path}")
    return str(path)


def _find_tool(name: str, env: dict[str, str]) -> str | None:
    candidate = env.get(name.upper()) if name == "cmake" else None
    if name == "cmake":
        candidate = env.get("DESKSETUP_DOCK_CMAKE") or env.get("CMAKE_BIN")
    elif name == "c++":
        candidate = env.get("CXX") or env.get("DESKSETUP_DOCK_CXX")
    if candidate:
        path = Path(candidate)
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
        found = shutil.which(candidate, path=env.get("PATH"))
        if found:
            return found
        return None
    if name == "cmake":
        configured = _configured_cmake(env)
        if configured:
            return configured
    return shutil.which(name, path=env.get("PATH"))


def _first_line(text: str) -> str:
    for line in (text or "").splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def _tool_version(
    path: str, args: list[str], env: dict[str, str], *, fallback_name: str | None = None
) -> str:
    proc = _run([path, *args], env=env, timeout=30)
    if proc.returncode != 0:
        detail = _first_line(proc.stderr or proc.stdout) or f"exit {proc.returncode}"
        raise DockBuildError(f"{fallback_name or Path(path).name} is not usable: {detail}")
    return _first_line(proc.stdout or proc.stderr)


def _pkg_version(
    pkg_config: str, package: str, env: dict[str, str]
) -> str:
    proc = _run([pkg_config, "--modversion", package], env=env, timeout=30)
    if proc.returncode != 0:
        raise DockBuildError(
            f"required build dependency not found: {package} development package "
            f"(pkg-config --modversion {package} failed)"
        )
    version = _first_line(proc.stdout)
    if not version:
        raise DockBuildError(f"pkg-config returned no version for {package}")
    return version


def detect_toolchain(
    env: dict[str, str] | None = None, *, require_build: bool = True
) -> dict:
    """Detect the current Plasma/Qt/KF6 and optional build toolchain versions."""
    environment = dict(os.environ if env is None else env)
    path_value = environment.get("PATH")

    plasmashell = shutil.which("plasmashell", path=path_value)
    if not plasmashell:
        raise DockBuildError(
            "plasmashell not found; cannot verify Plasma compatibility before building"
        )
    plasma_line = _tool_version(plasmashell, ["--version"], environment, fallback_name="plasmashell")
    plasma_match = re.search(r"plasmashell\s+(\S+)", plasma_line)
    if not plasma_match:
        raise DockBuildError(f"cannot parse plasmashell version from {plasma_line!r}")
    plasma_version = plasma_match.group(1)

    pkg_config = shutil.which("pkg-config", path=path_value)
    if not pkg_config:
        raise DockBuildError(
            "pkg-config not found; cannot verify Qt6/KF6 development dependencies"
        )
    qt_version = _pkg_version(pkg_config, "Qt6Core", environment)
    kf6_version = _pkg_version(pkg_config, "KF6CoreAddons", environment)

    result = {
        "plasma": {"version": plasma_version},
        "qt": {"version": qt_version},
        "kf6": {"version": kf6_version},
    }
    if not require_build:
        return result

    cmake = _find_tool("cmake", environment)
    if not cmake:
        raise DockBuildError(
            "cmake not found; install CMake 3.16+, set CMAKE_BIN/"
            "DESKSETUP_DOCK_CMAKE, or configure desksetup/toolchain.json"
        )
    cmake_line = _tool_version(cmake, ["--version"], environment, fallback_name="cmake")
    cmake_match = re.search(r"cmake version\s+(\S+)", cmake_line)
    cmake_version = cmake_match.group(1) if cmake_match else ""
    if not cmake_version:
        raise DockBuildError(f"cannot parse cmake version from {cmake_line!r}")

    compiler = _find_tool("c++", environment)
    if not compiler:
        raise DockBuildError(
            "C++ compiler not found; install g++/clang++ or set CXX"
        )
    compiler_line = _tool_version(compiler, ["--version"], environment, fallback_name="C++ compiler")
    if not compiler_line:
        raise DockBuildError("C++ compiler returned no version information")

    make = shutil.which("make", path=path_value)
    if not make:
        raise DockBuildError("make not found; install make for the CMake Unix Makefiles generator")

    result["cmake"] = {"version": cmake_version}
    result["compiler"] = {"version": compiler_line}
    result["make"] = {"version": "present"}
    return result


def load_compatibility(path: Path = COMPATIBILITY_PATH) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DockBuildError(f"cannot read dock compatibility metadata: {exc}") from exc
    if not isinstance(data, dict) or data.get("schemaVersion") != 1:
        raise DockBuildError("unsupported dock compatibility metadata")
    if data.get("id") != "dark-forest-dock-compatibility":
        raise DockBuildError("unexpected dock compatibility metadata id")
    source = data.get("source")
    supported = data.get("supported")
    deployment = data.get("deployment")
    if not isinstance(source, dict) or not isinstance(supported, dict) or not isinstance(deployment, dict):
        raise DockBuildError("dock compatibility metadata is incomplete")
    for key in ("upstreamProject", "upstreamTag", "upstreamCommit", "upstreamUrl", "pluginId", "appletId", "artifactName"):
        if not isinstance(source.get(key), str) or not source[key]:
            raise DockBuildError(f"dock compatibility source metadata missing: {key}")
    if source["pluginId"] != PLUGIN_ID or source["artifactName"] != ARTIFACT_NAME:
        raise DockBuildError("dock compatibility plugin identity mismatch")
    for name in ("plasma", "qt", "kf6", "cmake"):
        entry = supported.get(name)
        if not isinstance(entry, dict):
            raise DockBuildError(f"dock compatibility range missing: {name}")
        for key in ("min", "max"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise DockBuildError(f"dock compatibility range incomplete: {name}.{key}")
        parse_version(entry["min"], f"{name} minimum")
        parse_version(entry["max"], f"{name} maximum")
    if deployment.get("serviceUnit") != "plasma-plasmashell.service":
        raise DockBuildError("dock deployment service unit mismatch")
    if deployment.get("environmentVariable") != "QT_PLUGIN_PATH":
        raise DockBuildError("dock deployment environment variable mismatch")
    if deployment.get("dropinRelativePath") != DROPIN_RELATIVE_PATH:
        raise DockBuildError("dock deployment drop-in path mismatch")
    if deployment.get("pluginRelativePath") != PLUGIN_RELATIVE_PATH:
        raise DockBuildError("dock deployment plugin path mismatch")
    return data


def validate_compatibility(toolchain: dict, compatibility: dict) -> dict:
    """Reject unsupported Plasma/Qt/KF6/CMake versions with actionable details."""
    supported = compatibility["supported"]
    checks = []
    for key, label in (
        ("plasma", "Plasma"),
        ("qt", "Qt"),
        ("kf6", "KF6"),
        ("cmake", "CMake"),
    ):
        if key not in toolchain:
            if key == "cmake":
                continue
            raise DockBuildError(f"toolchain version missing: {key}")
        version = toolchain[key]["version"]
        entry = supported[key]
        ok, detail = _version_in_range(version, entry["min"], entry["max"], label)
        if not ok:
            reason = entry.get("reason") or "unsupported version"
            raise DockBuildError(
                f"incompatible {detail}; refusing to build or deploy. {reason}"
            )
        checks.append({"name": key, "version": version, "min": entry["min"], "max": entry["max"]})
    return {
        "source": compatibility["source"],
        "supported": supported,
        "detected": {
            key: toolchain[key]["version"]
            for key in ("plasma", "qt", "kf6", "cmake")
            if key in toolchain
        },
        "checks": checks,
    }


def environment_compatibility(
    *, require_build: bool = False, compatibility_path: Path | None = None
) -> tuple[dict, dict]:
    compatibility = load_compatibility(
        COMPATIBILITY_PATH if compatibility_path is None else compatibility_path
    )
    toolchain = detect_toolchain(require_build=require_build)
    report = validate_compatibility(toolchain, compatibility)
    return toolchain, report


def _systemd_quote(value: str) -> str:
    escaped = (
        value.replace("%", "%%")
        .replace("\\", "\\\\")
        .replace('"', '\\"')
    )
    return f'"{escaped}"'


def render_dropin(plugin_directory: Path) -> str:
    assignment = _systemd_quote(
        f"QT_PLUGIN_PATH={plugin_directory.resolve()}"
    )
    return f"[Service]\nEnvironment={assignment}\n"


def _verify_plugin_binary(path: Path) -> None:
    if not path.is_file() or path.is_symlink():
        raise DockBuildError(f"expected plugin artifact is missing or not regular: {path}")
    data = path.read_bytes()
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise DockBuildError(f"plugin artifact is not an ELF shared object: {path.name}")
    e_type = struct.unpack_from("<H", data, 16)[0]
    if e_type != 3:
        raise DockBuildError(
            f"plugin artifact is not an ELF shared object (e_type={e_type}): {path.name}"
        )
    for needle in PLUGIN_ELF_STRINGS:
        if needle not in data:
            raise DockBuildError(
                f"plugin artifact lacks expected metadata {needle!r}: {path.name}"
            )


def _copy_build_sources(source_dir: Path, root: Path) -> Path:
    resources = root / "resources"
    shutil.copytree(source_dir, resources)
    # CMake lists qml/* relative to the plugin project directory. The canonical
    # tree keeps QML separate from native plugin sources.
    plugin_qml = resources / "plugin/qml"
    if plugin_qml.exists():
        shutil.rmtree(plugin_qml)
    shutil.copytree(resources / "qml", plugin_qml)
    return resources / "plugin"


def _tail(text: str) -> str:
    cleaned = "\n".join(line for line in (text or "").splitlines() if line.strip())
    return cleaned[-_MAX_CAPTURE:]


def build_stage_artifacts(context: dict) -> dict:
    """Builder callback for managed_resources.prepare_stage."""
    source_dir = Path(context["sourceDir"])
    payload_root = Path(context["payloadRoot"])
    lib_root = Path(context["libRoot"]).resolve()
    env_in = context.get("env") or os.environ
    if context.get("compatibility") is not None:
        compatibility = context["compatibility"]
    else:
        compatibility = load_compatibility()
    toolchain = context.get("toolchain") or detect_toolchain(env_in, require_build=True)
    compatibility_report = validate_compatibility(toolchain, compatibility)

    target_root = Path(context["targetRoot"]).resolve()
    config_root = Path(context["configRoot"]).resolve()
    del target_root, config_root

    plugin_directory = lib_root / "plugins"
    dropin_text = render_dropin(plugin_directory)
    generated_targets = context["generatedTargets"]
    plugin_target = next(
        (path for path, entry in generated_targets.items() if entry.get("root") == "lib"),
        None,
    )
    dropin_target = next(
        (path for path, entry in generated_targets.items() if entry.get("root") == "config"),
        None,
    )
    if plugin_target is None or dropin_target is None:
        raise DockBuildError("dock generated target set is incomplete")

    env = dict(env_in)
    env.setdefault("LC_ALL", "C")
    env.setdefault("TZ", "UTC")
    env.setdefault("SOURCE_DATE_EPOCH", "0")

    with tempfile.TemporaryDirectory(prefix="desksetup-dock-plugin-") as tmp:
        temp_root = Path(tmp)
        project_dir = _copy_build_sources(source_dir, temp_root)
        build_dir = temp_root / "build"
        output_dir = temp_root / "out"
        cmake_bin = _find_tool("cmake", env)
        if not cmake_bin:
            raise DockBuildError("cmake not found during staged build")
        configure = _run(
            [
                cmake_bin,
                "-S",
                str(project_dir),
                "-B",
                str(build_dir),
                "-DCMAKE_BUILD_TYPE=Release",
                "-DCMAKE_LIBRARY_OUTPUT_DIRECTORY=" + str(output_dir / "lib"),
            ],
            env=env,
            cwd=temp_root,
            timeout=300,
        )
        if configure.returncode != 0:
            detail = _tail(configure.stdout + "\n" + configure.stderr)
            raise DockBuildError(
                "dock plugin CMake configure failed; verify Qt 6.12/KF6 6.33/Plasma 6.8.4 development packages"
                + (f":\n{detail}" if detail else "")
            )
        build = _run(
            [
                cmake_bin,
                "--build",
                str(build_dir),
                "--parallel",
                str(max(1, os.cpu_count() or 1)),
            ],
            env=env,
            cwd=temp_root,
            timeout=300,
        )
        if build.returncode != 0:
            detail = _tail(build.stdout + "\n" + build.stderr)
            raise DockBuildError(
                "dock plugin build failed"
                + (f":\n{detail}" if detail else "")
            )
        built_plugin = output_dir / "lib/plasma/applets" / ARTIFACT_NAME
        _verify_plugin_binary(built_plugin)

        plugin_payload = payload_root / plugin_target
        plugin_payload.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(built_plugin, plugin_payload)
        os.chmod(plugin_payload, int(PLUGIN_MODE, 8))
        plugin_sha = sha256_file(plugin_payload)
        plugin_size = plugin_payload.stat().st_size

        dropin_payload = payload_root / dropin_target
        dropin_payload.parent.mkdir(parents=True, exist_ok=True)
        dropin_payload.write_text(dropin_text, encoding="utf-8")
        os.chmod(dropin_payload, int(DROPIN_MODE, 8))
        dropin_sha = sha256_file(dropin_payload)
        dropin_size = dropin_payload.stat().st_size

    return {
        "schemaVersion": 1,
        "id": "desksetup-dock-plugin-build",
        "generator": "desksetup.dock.plugin",
        "source": compatibility["source"],
        "compatibility": compatibility_report,
        "toolchain": {
            "cmake": toolchain["cmake"]["version"],
            "compiler": toolchain["compiler"]["version"],
            "qt": toolchain["qt"]["version"],
            "kf6": toolchain["kf6"]["version"],
            "plasma": toolchain["plasma"]["version"],
            "make": toolchain.get("make", {}).get("version", "present"),
        },
        "pluginDirectory": str(plugin_directory),
        "artifacts": [
            {
                "path": plugin_target,
                "root": "lib",
                "generator": "plasma-taskmanager-plugin",
                "sha256": plugin_sha,
                "size": plugin_size,
                "mode": PLUGIN_MODE,
            },
            {
                "path": dropin_target,
                "root": "config",
                "generator": "systemd-dropin",
                "sha256": dropin_sha,
                "size": dropin_size,
                "mode": DROPIN_MODE,
            },
        ],
    }


def validate_stage_artifacts(context: dict) -> None:
    """Stage validator callback for dock generated artifacts."""
    stage = context["stageManifest"]
    source_manifest = context["sourceManifest"]
    payload_root = Path(context["payloadRoot"])
    lib_root = Path(context["libRoot"]).resolve()
    compatibility = context.get("compatibility") or load_compatibility()
    build = stage.get("build")
    if not isinstance(build, dict):
        raise DockBuildError("dock stage build metadata is missing")
    if build.get("id") != "desksetup-dock-plugin-build" or build.get("generator") != "desksetup.dock.plugin":
        raise DockBuildError("dock stage build generator metadata mismatch")
    if build.get("source") != compatibility["source"]:
        raise DockBuildError("dock stage upstream source metadata differs from compatibility metadata")
    build_compat = build.get("compatibility")
    if not isinstance(build_compat, dict) or build_compat.get("source") != compatibility["source"]:
        raise DockBuildError("dock stage compatibility source metadata mismatch")
    if build_compat.get("supported") != compatibility["supported"]:
        raise DockBuildError("dock stage compatibility ranges differ from canonical metadata")
    toolchain = build.get("toolchain")
    if not isinstance(toolchain, dict):
        raise DockBuildError("dock stage toolchain metadata is missing")
    parse_toolchain = {
        key: {"version": str(toolchain.get(key, ""))}
        for key in ("plasma", "qt", "kf6", "cmake")
        if key in toolchain
    }
    validate_compatibility(parse_toolchain, compatibility)
    expected_plugin_directory = str(lib_root / "plugins")
    if build.get("pluginDirectory") != expected_plugin_directory:
        raise DockBuildError(
            "dock stage was built for a different plugin directory: "
            f"{build.get('pluginDirectory')!r} != {expected_plugin_directory!r}"
        )
    generated = {entry["target"]: entry for entry in source_manifest.get("generatedFiles", [])}
    artifacts = build.get("artifacts")
    if not isinstance(artifacts, list):
        raise DockBuildError("dock stage build artifacts metadata is missing")
    artifact_by_path = {
        entry.get("path"): entry for entry in artifacts if isinstance(entry, dict)
    }
    if set(artifact_by_path) != set(generated):
        raise DockBuildError("dock stage build artifact metadata does not match generated targets")
    stage_files = {entry["path"]: entry for entry in stage.get("files", [])}
    for target, generated_entry in generated.items():
        artifact = artifact_by_path[target]
        stage_entry = stage_files.get(target)
        if stage_entry is None:
            raise DockBuildError(f"generated target missing from stage files: {target}")
        if artifact.get("sha256") != stage_entry.get("sha256") or artifact.get("size") != stage_entry.get("size"):
            raise DockBuildError(f"build artifact metadata differs from stage payload: {target}")
        if artifact.get("root") != generated_entry.get("root"):
            raise DockBuildError(f"build artifact root mismatch: {target}")
        if artifact.get("mode") != generated_entry.get("mode"):
            raise DockBuildError(f"build artifact mode mismatch: {target}")
        payload = payload_root / target
        if generated_entry.get("root") == "lib":
            _verify_plugin_binary(payload)
            if (payload.stat().st_mode & 0o777) != int(PLUGIN_MODE, 8):
                raise DockBuildError(f"plugin artifact mode is not {PLUGIN_MODE}: {target}")
        elif generated_entry.get("root") == "config":
            expected_text = render_dropin(lib_root / "plugins")
            actual_text = payload.read_text(encoding="utf-8")
            if actual_text != expected_text:
                raise DockBuildError("staged systemd drop-in content does not match target plugin directory")
            if (payload.stat().st_mode & 0o777) != int(DROPIN_MODE, 8):
                raise DockBuildError(f"drop-in artifact mode is not {DROPIN_MODE}: {target}")
            _validate_dropin_text(actual_text)
        else:
            raise DockBuildError(f"unsupported generated root: {generated_entry.get('root')!r}")


def _validate_dropin_text(text: str) -> None:
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith(("#", ";"))]
    if not lines or lines[0] != "[Service]":
        raise DockBuildError("systemd drop-in must start with [Service]")
    environment_lines = [line for line in lines[1:] if line.startswith("Environment=")]
    if len(environment_lines) != 1:
        raise DockBuildError("systemd drop-in must contain exactly one Environment= assignment")
    assignments = environment_lines[0][len("Environment=") :].strip()
    if assignments.startswith('"') and assignments.endswith('"'):
        assignments = assignments[1:-1]
    if not assignments.startswith("QT_PLUGIN_PATH=") or assignments.count("=") != 1:
        raise DockBuildError(
            "systemd drop-in must contain exactly one QT_PLUGIN_PATH assignment"
        )
    other = [
        line
        for line in lines[1:]
        if not line.startswith("Environment=")
    ]
    if other:
        raise DockBuildError("systemd drop-in contains unexpected directives")


def inspect_dropin_for_unrelated_environment(text: str) -> str | None:
    """Return a reason if an existing drop-in contains unrelated settings."""
    try:
        lines = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith(("#", ";"))]
    except AttributeError:
        return "unreadable drop-in content"
    if not lines or lines[0] != "[Service]":
        return "existing drop-in is not a simple [Service] drop-in"
    for line in lines[1:]:
        if not line.startswith("Environment="):
            return f"existing drop-in contains unrelated directive: {line}"
        assignment = line[len("Environment=") :].strip()
        if assignment.startswith('"') and assignment.endswith('"'):
            assignment = assignment[1:-1]
        if not assignment.startswith("QT_PLUGIN_PATH=") or assignment.count("=") != 1:
            return f"existing drop-in contains unrelated environment variable: {assignment}"
        if "\n" in assignment:
            return "existing drop-in contains multiple environment assignments"
    env_lines = [line for line in lines[1:] if line.startswith("Environment=")]
    if len(env_lines) > 1:
        return "existing drop-in contains multiple Environment= assignments"
    return None


def dropin_sets_qt_plugin_path(text: str) -> bool:
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")) or line.startswith("["):
            continue
        if line.startswith("Environment=") and "QT_PLUGIN_PATH" in line:
            return True
        if line.startswith("EnvironmentFile=") and "QT_PLUGIN_PATH" in line:
            return True
    return False


def validate_plugin_metadata_file(path: Path) -> None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DockBuildError(f"invalid plugin metadata JSON: {exc}") from exc
    plugin_id = data.get("KPlugin", {}).get("Id")
    if plugin_id not in (None, PLUGIN_ID):
        raise DockBuildError("plugin metadata Id mismatch")
    if data.get("KPlugin", {}).get("License") != "GPL-2.0+":
        raise DockBuildError("plugin metadata license mismatch")
    if data.get("X-Plasma-API-Minimum-Version") != "6.0":
        raise DockBuildError("plugin metadata Plasma API minimum version mismatch")


def validate_config_schema(path: Path) -> None:
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise DockBuildError(f"invalid dock config schema: {exc}") from exc
    ns = "{http://www.kde.org/standards/kcfg/1.0}"
    entries = {
        entry.get("name")
        for entry in root.findall(f".//{ns}entry")
    }
    required = {
        "dockIconSize",
        "dockHoverScalePercent",
        "dockHoverLift",
        "dockNeighborShift",
        "dockOuterPadding",
        "dockHoverDuration",
        "dockSurfaceIntensity",
    }
    missing = sorted(required - entries)
    if missing:
        raise DockBuildError("dock config schema missing tokens: " + ", ".join(missing))
