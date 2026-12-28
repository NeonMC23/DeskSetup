#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the Dark Forest dock domain (Milestone 9)."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.desksetup import __version__  # noqa: E402
from tools.desksetup import managed_resources as resources  # noqa: E402
from tools.desksetup.builtin_domains import builtin_registry  # noqa: E402
from tools.desksetup.domains import dock_build  # noqa: E402
from tools.desksetup.domains.base import DomainOperationError, OperationRequest  # noqa: E402
from tools.desksetup.domains.dock import (  # noqa: E402
    DEFAULT_STAGE_DIR,
    DOMAIN_ID,
    EXPECTED_GENERATED,
    EXPECTED_PREREQUISITES,
    MANIFEST_PATH,
    SOURCE_DIR,
    DockDomain,
    validate_manifest,
)

CLI = REPO / "desksetup-maintenance"
PLUGIN_REL = dock_build.PLUGIN_RELATIVE_PATH
DROPIN_REL = dock_build.DROPIN_RELATIVE_PATH

UPSTREAM_BACKEND_HASHES = {
    "plugin/backend.cpp": "34a3ab10f3adb185877d67cbf7e9e3f2e7b85e8ef5a343c11b79b788db3a5f64",
    "plugin/backend.h": "aa99c439863f505e4f59b6665f1e5739afa5289fdd49ed307e9a1ecdb3853cb6",
    "plugin/smartlauncherbackend.cpp": "2d630e4d772ff0abe43e6e7847c1de32f843aa2507dadb45a26c2848a6f9891b",
    "plugin/smartlauncherbackend.h": "5369d6264c7da0000b49013b8f3e359795931ab4dc895ffdf820f1842ca5cad7",
    "plugin/smartlauncheritem.cpp": "2e2a2ce9b6186b8d006f7b02f1fdb119a0ed0e6f1caf68ca54a6a230d0406e78",
    "plugin/smartlauncheritem.h": "ffc54e4a4a917a81246bbac09dc92a049460c262d5eb173316194ff16b52baa5",
    "plugin/metadata.json": "e904ac2b06b47503cb65d145f497e44e9217e8c018474377e70270b3943214ea",
}
ACCEPTED_QML_HASHES = {
    "qml/main.qml": "95f3a31af0b9c65a33b2818dfdf4a97bc9579f97a19366c20fb19d60f6f8e79e",
    "qml/Task.qml": "e804416bfacf48065af68915c75473214fcd96dc55caf5957fbcd0595aef6387",
    "qml/ConfigAppearance.qml": "3c41f4711e4890fc024e09e8e3c501b7bc484ca533e9385d946d3c2381bd8ccb",
    "plugin/main.xml": "889472278347e0f44e36c31860299b1911448d6b0179081067ef610f3e27dc69",
}
UPSTREAM_QML_HASHES = {
    "qml/AudioStream.qml": "6861fd8372c6bc53545265a5751b6396bf820101d90d40cfd283c6001e2f1d9e",
    "qml/ConfigBehavior.qml": "26978c53a9732596704b1d567c5099d5d68f6d96e7a84fb5845952d4842f5add",
    "qml/config.qml": "30942496c8c482725f0f9fe172388fcea25a51289ca62e2a5d7a25990640ba53",
    "qml/ContextMenu.qml": "0e93deefd274159c57c2fedfb079abd402534d49c318959e12de9d7e542843e1",
    "qml/GroupDialog.qml": "ce8d450df6c413128ca44e3993fd8cd123140b25ab00226068b57e4d74fa5e0e",
    "qml/GroupExpanderOverlay.qml": "3952b93347507327fdcde6b31b29f963bb0be3ea6e8ddd59ef4a919b29ac075f",
    "qml/MouseHandler.qml": "442b3559544a1eb4c9073fd98689ff7d19f4a7882e29d7daa1679edda38ef6ca",
    "qml/PipeWireThumbnail.qml": "b76fc7105bb69bf00a1cad94533fc0292a6ca7171409ec89bee75d2f68077e6b",
    "qml/PlayerController.qml": "0e5b699efaf8b4b7b0b6ff3c5532043b38cb2df275e440ee232aec7cc827779f",
    "qml/PulseAudio.qml": "c0ea1c1375ecc829a0578f9721722ffd0816cead8a86c4167ee6d297c0282e39",
    "qml/ScrollableTextWrapper.qml": "4584629b45e2ff5d0b78d0531a782dc9dae8c4a86f60b16062567bbf2bccb3ee",
    "qml/TaskBadgeOverlay.qml": "a604a9d571115b7a10ac4315764a9ea695fde9373b3f10ac8fb4093c5c5c8405",
    "qml/TaskList.qml": "eae58b3f9baf311accf07842e8780e7de8a6d962ef40bab7f0fea87ffad7ae39",
    "qml/TaskProgressOverlay.qml": "e70981e86cc1b33766526997f503e4891f713d4774e8be843beb10837165c2c0",
    "qml/ToolTipDelegate.qml": "b5bd71107581acbebb34771cdf8cb7361ef72059b0662da85d48cf89a85c16e5",
    "qml/ToolTipInstance.qml": "dc0db17bd6e39c0d5b8fbd8872e90a258a431d941e56505fc9de4926c2676467",
    "qml/ToolTipWindowMouseArea.qml": "d11004379772e6c8ac94a12875afee18f8263767347266715fe9cd9172f832dc",
    "qml/code/LayoutMetrics.js": "544a6f72bf7cd05ea8006d9a99e67910a93adf357c885a4f2c958e48ddefc180",
    "qml/code/TaskTools.js": "74e0b23971ef8f4c53d5693bf4a03f985500ae21ce4e84975244f718bfc57a77",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def error_text(payload: dict) -> str:
    if payload.get("error"):
        return str(payload["error"])
    domains = payload.get("domains") or []
    if domains and isinstance(domains[0], dict):
        return str(domains[0].get("error") or "")
    return ""


def _find_cmake() -> str | None:
    try:
        return dock_build._find_tool("cmake", dict(os.environ))
    except dock_build.DockBuildError:
        return None


def _clone_stage_for_lib(source_stage: Path, destination: Path, lib_root: Path) -> None:
    """Copy a compiled stage and retarget only the generated drop-in path.

    This keeps lifecycle tests isolated per case without recompiling the native
    plugin for every temporary root. The cloned stage is re-validated by the
    same production validator before use.
    """
    shutil.copytree(source_stage, destination)
    dropin = destination / "payload" / DROPIN_REL
    dropin.write_text(
        dock_build.render_dropin(lib_root.resolve() / "plugins"),
        encoding="utf-8",
    )
    os.chmod(dropin, int(dock_build.DROPIN_MODE, 8))
    manifest_path = destination / "STAGE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        if entry["path"] == DROPIN_REL:
            entry["sha256"] = sha256_file(dropin)
            entry["size"] = dropin.stat().st_size
    build = manifest["build"]
    build["pluginDirectory"] = str((lib_root.resolve() / "plugins"))
    for artifact in build["artifacts"]:
        if artifact["path"] == DROPIN_REL:
            artifact["sha256"] = sha256_file(dropin)
            artifact["size"] = dropin.stat().st_size
    manifest["files"] = sorted(manifest["files"], key=lambda item: item["path"])
    manifest["packageDigest"] = resources.package_digest(manifest)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


class DockDomainTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-dock-tests-")
        cls.base = Path(cls._tmp.name) / "dock base root with spaces"
        cls.home = cls.base / "home root with spaces"
        cls.xdg_config = cls.base / "xdg config root with spaces"
        cls.target_root = cls.base / "data root with spaces"
        cls.state_root = cls.base / "state root with spaces"
        cls.lib_root = cls.home / ".local/lib/qt6"
        cls.class_stage = cls.base / "class stage with spaces"
        cls.cmake = _find_cmake()
        cls.build_available = cls.cmake is not None
        cls.build_payload = None
        cls.stage_manifest = None
        cls.build_error = None
        if cls.build_available:
            env = cls._env()
            env["HOME"] = str(cls.home)
            env["XDG_CONFIG_HOME"] = str(cls.xdg_config)
            env["CMAKE_BIN"] = cls.cmake
            proc = cls._run_cli_static(
                [
                    "build",
                    "--domain", DOMAIN_ID,
                    "--target-root", str(cls.target_root),
                    "--state-root", str(cls.state_root),
                    "--stage-dir", str(cls.class_stage),
                    "--json",
                ],
                env=env,
                timeout=300,
            )
            cls.build_payload = json.loads(proc.stdout)
            cls.stage_manifest = json.loads(
                (cls.class_stage / "STAGE_MANIFEST.json").read_text(encoding="utf-8")
            )
        else:
            cls.build_error = "cmake not available; set CMAKE_BIN to run dock build tests"
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @staticmethod
    def _env(extra: dict[str, str] | None = None) -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        if extra:
            env.update(extra)
        return env

    @classmethod
    def _run_cli_static(
        cls,
        args: list[str],
        *,
        expect: int = 0,
        timeout: int = 300,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            [sys.executable, str(CLI), *args],
            cwd=str(REPO),
            env=cls._env() if env is None else env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if proc.returncode != expect:
            raise AssertionError(
                f"unexpected CLI exit for {args}: got {proc.returncode}, expected {expect}\n"
                f"stdout={proc.stdout}\nstderr={proc.stderr}"
            )
        return proc

    def run_cli(self, args: list[str], *, expect: int = 0, env=None) -> subprocess.CompletedProcess:
        return self._run_cli_static(args, expect=expect, env=env)

    def run_json(self, args: list[str], expect: int = 0, env=None) -> tuple[dict, subprocess.CompletedProcess]:
        command = list(args)
        if "--json" not in command:
            command.append("--json")
        proc = self.run_cli(command, expect=expect, env=env)
        try:
            return json.loads(proc.stdout), proc
        except json.JSONDecodeError as exc:
            self.fail(f"invalid JSON for {command}: {exc}\nstdout={proc.stdout}\nstderr={proc.stderr}")

    def require_build(self) -> None:
        if not self.build_available:
            self.skipTest(self.build_error or "cmake unavailable")

    def make_case(self, name: str) -> dict:
        self.require_build()
        root = Path(tempfile.mkdtemp(prefix=f"{name} ", dir=self.base))
        lib_root = root / "lib root with spaces"
        stage = root / "stage with spaces"
        _clone_stage_for_lib(self.class_stage, stage, lib_root)
        return {
            "root": root,
            "share": root / "share",
            "state": root / "state",
            "config": root / "config root with spaces",
            "lib": lib_root,
            "stage": stage,
        }

    def case_args(self, case: dict, *, stage: bool = True) -> list[str]:
        args = [
            "--domain", DOMAIN_ID,
            "--target-root", str(case["share"]),
            "--state-root", str(case["state"]),
            "--config-root", str(case["config"]),
            "--lib-root", str(case["lib"]),
        ]
        if stage:
            args += ["--stage-dir", str(case["stage"])]
        return args

    def case_json(self, command: str, case: dict, extra: list[str] | None = None, expect: int = 0) -> dict:
        stage = command in {"status", "build", "validate", "install", "update"}
        args = [command, *self.case_args(case, stage=stage), *(extra or []), "--json"]
        payload, _ = self.run_json(args, expect=expect)
        return payload

    def test_01_manifest_inventory_licensing_and_provenance(self):
        validate_manifest(self.manifest)
        self.assertEqual(self.manifest["domain"], DOMAIN_ID)
        self.assertEqual(self.manifest["license"], "MIT")
        self.assertEqual(self.manifest["files"], [])
        self.assertEqual(self.manifest["settings"], [])
        self.assertEqual(self.manifest["ownedDirectories"], [])
        self.assertEqual(
            {entry["target"] for entry in self.manifest["generatedFiles"]},
            set(EXPECTED_GENERATED),
        )
        self.assertEqual(len(self.manifest["sources"]), 128)
        self.assertEqual(len(self.manifest["generatedFiles"]), 2)
        self.assertEqual(
            {item["id"]: item["identifier"] for item in self.manifest["prerequisites"]},
            EXPECTED_PREREQUISITES,
        )
        self.assertEqual(self.manifest["provenance"]["upstreamSources"][0]["tag"], "v6.8.4")
        self.assertEqual(
            self.manifest["provenance"]["upstreamSources"][0]["commit"],
            "01c1dbab35ac4c89d0235ef0420924f2c8b0f6ad",
        )
        actual_sources = {
            path.relative_to(SOURCE_DIR).as_posix()
            for path in SOURCE_DIR.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        listed = {"manifest.json"} | {entry["path"] for entry in self.manifest["sources"]}
        self.assertEqual(actual_sources, listed)
        for entry in self.manifest["sources"]:
            self.assertIn(entry["origin"], {
                "original-dark-forest-project-asset",
                "dark-forest-modified-upstream-kde-plasma-6.8.4",
                "upstream-kde-plasma-6.8.4",
                "upstream-kde-plasma-6.8.4-license-text",
                "upstream-extra-cmake-modules",
            })
            self.assertIn(entry["license"], {
                "MIT", "GPL-2.0-or-later", "LGPL-2.0-or-later",
                "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0",
            })
        # No prebuilt artifacts or machine-specific paths may be canonical sources.
        for rel in actual_sources:
            self.assertFalse(rel.endswith((".so", ".moc", ".o", ".a", ".pyc", ".qmlc", ".jsc")))
            self.assertFalse(rel.startswith("build/"))
        for path in SOURCE_DIR.rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            self.assertNotIn("/home/" + "neon", text)
            self.assertNotIn("/tmp/" + "opencode", text)
            self.assertNotIn("plasma-org.kde.plasma.desktop-appletsrc", text)
        # License texts are present and match the recorded upstream license families.
        for rel in (
            "licenses/GPL-2.0-or-later.txt",
            "licenses/LGPL-2.0-or-later.txt",
            "ecm/COPYING-CMAKE-SCRIPTS",
            "ecm/LICENSES/BSD-3-Clause.txt",
            "ecm/LICENSES/BSD-2-Clause.txt",
            "ecm/LICENSES/CC0-1.0.txt",
            "ecm/LICENSES/MIT.txt",
        ):
            path = SOURCE_DIR / rel
            self.assertTrue(path.is_file(), rel)
            self.assertGreater(path.stat().st_size, 500, rel)
        # SPDX headers retained on the imported KDE sources.
        for path in list((SOURCE_DIR / "qml").rglob("*.qml")) + list((SOURCE_DIR / "qml").rglob("*.js")) + list((SOURCE_DIR / "plugin").glob("*.cpp")) + list((SOURCE_DIR / "plugin").glob("*.h")):
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:12])
            self.assertIn("SPDX-License-Identifier", head, str(path))
        for path in (
            REPO / "tools/desksetup/domains/dock.py",
            REPO / "tools/desksetup/domains/dock_build.py",
            REPO / "tests/dock/test_dock.py",
        ):
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:6])
            self.assertIn("SPDX-License-Identifier: MIT", head, str(path))
            self.assertIn("Copyright (c) 2026 NeonMC23", head, str(path))
        # Upstream C++ backend and metadata remain byte-identical to Plasma 6.8.4.
        for rel, expected in UPSTREAM_BACKEND_HASHES.items():
            self.assertEqual(sha256_file(SOURCE_DIR / rel), expected, rel)
        # Unchanged upstream QML remains byte-identical; accepted modified files match the accepted live source.
        for rel, expected in ACCEPTED_QML_HASHES.items():
            self.assertEqual(sha256_file(SOURCE_DIR / rel), expected, rel)
        for rel, expected in UPSTREAM_QML_HASHES.items():
            self.assertEqual(sha256_file(SOURCE_DIR / rel), expected, rel)
        # The plugin source QML differs from upstream only for the accepted modified files.
        manifest_by_path = {entry["path"]: entry for entry in self.manifest["sources"]}
        for rel in ("qml/main.qml", "qml/Task.qml", "qml/ConfigAppearance.qml"):
            self.assertEqual(
                manifest_by_path[rel]["origin"],
                "dark-forest-modified-upstream-kde-plasma-6.8.4",
            )
            self.assertEqual(manifest_by_path[rel]["license"], "GPL-2.0-or-later")
        self.assertEqual(manifest_by_path["plugin/main.xml"]["origin"], "dark-forest-modified-upstream-kde-plasma-6.8.4")
        self.assertEqual(manifest_by_path["compatibility.json"]["origin"], "original-dark-forest-project-asset")
        self.assertEqual(manifest_by_path["compatibility.json"]["license"], "MIT")

    def test_02_accepted_qml_behavior_regression_tokens(self):
        main_qml = (SOURCE_DIR / "qml/main.qml").read_text(encoding="utf-8")
        task_qml = (SOURCE_DIR / "qml/Task.qml").read_text(encoding="utf-8")
        expected_main = [
            "readonly property bool iconsOnly: Plasmoid.pluginName === \"org.kde.plasma.icontasks\"",
            "readonly property int dockSlotPadding: 7 + Math.max(0, Math.min(3, Plasmoid.configuration.iconSpacing)) * 3",
            "readonly property int dockDotSize: 5",
            "readonly property int dockBarWidth: 18",
            "readonly property int dockBarHeight: 3",
            "readonly property color dockHaloTopColor: withAlpha(Kirigami.Theme.textColor, 0.16 * dockSurfaceFactor)",
            "readonly property color dockHaloMidColor: withAlpha(Kirigami.Theme.textColor, 0.06 * dockSurfaceFactor)",
            "readonly property color dockHaloBottomColor: withAlpha(Kirigami.Theme.backgroundColor, 0.18 * dockSurfaceFactor)",
            "readonly property color dockHaloBorderIdleColor: withAlpha(Kirigami.Theme.textColor, 0.12 * dockSurfaceFactor)",
            "readonly property color dockHaloBorderHoverColor: withAlpha(Kirigami.Theme.highlightColor, 0.42 * dockSurfaceFactor)",
            "readonly property color dockHaloBorderAttentionColor: withAlpha(Kirigami.Theme.negativeTextColor, 0.58 * dockSurfaceFactor)",
            "readonly property color dockPinnedRingColor: withAlpha(Kirigami.Theme.textColor, 0.55)",
            "readonly property color dockMarkerBackgroundColor: withAlpha(Kirigami.Theme.textColor, 0.82)",
            "readonly property color dockMarkerActiveColor: Kirigami.Theme.highlightColor",
            "readonly property color dockShadowColor: Qt.rgba(0, 0, 0, 0.28)",
            "readonly property color dockAmbientTopColor: withAlpha(Kirigami.Theme.textColor, 0.045 * dockSurfaceFactor)",
            "readonly property color dockAmbientBottomColor: withAlpha(Kirigami.Theme.backgroundColor, 0.22 * dockSurfaceFactor)",
            "readonly property color dockRimColor: withAlpha(Kirigami.Theme.textColor, 0.12 * dockSurfaceFactor)",
        ]
        for needle in expected_main:
            self.assertIn(needle, main_qml)
        expected_task = [
            "readonly property bool dockStyle: tasksRoot.iconsOnly && !inPopup && !tasksRoot.vertical",
            "readonly property bool dockAttention: dockStyle && (model.IsDemandingAttention || (smartLauncherItem?.urgent ?? false))",
            "!Plasmoid.configuration.taskHoverEffect",
            "radius: 10",
            "border.color: task.dockHovered",
            "? tasksRoot.dockHaloBorderHoverColor",
            ": (task.dockAttention ? tasksRoot.dockHaloBorderAttentionColor : tasksRoot.dockHaloBorderIdleColor)",
            "return 0.72;",
            "return 0.55;",
            "color: tasksRoot.dockShadowColor",
            "opacity: task.dockHovered ? 1.0 : 0.85",
            "color: task.dockActive ? tasksRoot.dockMarkerActiveColor : tasksRoot.dockMarkerBackgroundColor",
        ]
        for needle in expected_task:
            self.assertIn(needle, task_qml)
        for color in ("#141514", "#181a18", "#1f221f", "#2b2f2b", "#89957e", "#ae7069", "#c5c6ba"):
            self.assertNotIn(color, main_qml)
            self.assertNotIn(color, task_qml)
        schema = (SOURCE_DIR / "plugin/main.xml").read_text(encoding="utf-8")
        defaults = {
            "dockIconSize": "26",
            "dockHoverScalePercent": "112",
            "dockHoverLift": "1",
            "dockNeighborShift": "4",
            "dockOuterPadding": "6",
            "dockHoverDuration": "160",
            "dockSurfaceIntensity": "100",
        }
        for name, default in defaults.items():
            pattern = rf'<entry name="{name}" type="Int">.*?<default>{default}</default>\s*</entry>'
            self.assertRegex(schema, re.compile(pattern, re.S), name)
        self.assertEqual(self.manifest["generatedFiles"][0 if self.manifest["generatedFiles"][0]["root"] == "lib" else 1]["target"], PLUGIN_REL)
        self.assertEqual(self.manifest["generatedFiles"][0 if self.manifest["generatedFiles"][0]["root"] == "config" else 1]["target"], DROPIN_REL)

    def test_03_build_validate_stage_and_paths_with_spaces(self):
        self.require_build()
        self.assertTrue(self.build_payload["ok"])
        result = self.build_payload["domains"][0]["result"]
        stage = result["stage"]
        self.assertEqual(stage["fileCount"], 2)
        self.assertEqual(stage["generatedCount"], 2)
        self.assertEqual(stage["settingCount"], 0)
        self.assertTrue(result["activation"]["requiresServiceRestart"])
        self.assertIn("home root with spaces", result["activation"]["pluginPath"])
        self.assertEqual(stage["toolchain"]["plasma"], "6.8.4")
        self.assertEqual(stage["toolchain"]["qt"], "6.12.1")
        self.assertEqual(stage["toolchain"]["kf6"], "6.33.0")
        dropin = self.class_stage / "payload" / DROPIN_REL
        expected_dropin = f'[Service]\nEnvironment="QT_PLUGIN_PATH={self.lib_root.resolve()}/plugins"\n'
        self.assertEqual(dropin.read_text(encoding="utf-8"), expected_dropin)
        self.assertEqual(dropin.stat().st_mode & 0o777, 0o644)
        plugin = self.class_stage / "payload" / PLUGIN_REL
        self.assertEqual(plugin.stat().st_mode & 0o777, 0o755)
        self.assertTrue(plugin.read_bytes().startswith(b"\x7fELF"))
        self.assertEqual(self.stage_manifest["generatedFiles"], sorted([PLUGIN_REL, DROPIN_REL]))
        self.assertEqual(self.stage_manifest["build"]["pluginDirectory"], str((self.lib_root.resolve() / "plugins")))
        self.assertEqual(self.stage_manifest["build"]["compatibility"]["source"]["upstreamTag"], "v6.8.4")
        # Validate existing stage using the same arbitrary HOME/XDG roots.
        env = self._env({"HOME": str(self.home), "XDG_CONFIG_HOME": str(self.xdg_config), "CMAKE_BIN": self.cmake})
        validated, _ = self.run_json(
            [
                "validate",
                "--domain", DOMAIN_ID,
                "--target-root", str(self.target_root),
                "--state-root", str(self.state_root),
                "--stage-dir", str(self.class_stage),
                "--lib-root", str(self.lib_root),
                "--config-root", str(self.xdg_config),
            ],
            env=env,
        )
        self.assertTrue(validated["ok"])
        self.assertEqual(validated["domains"][0]["result"]["stage"]["packageDigest"], stage["packageDigest"])
        # A stage built for one lib root must not validate for another.
        other_lib = self.base / "other lib root"
        mismatch, _ = self.run_json(
            [
                "validate",
                "--domain", DOMAIN_ID,
                "--stage-dir", str(self.class_stage),
                "--lib-root", str(other_lib),
                "--target-root", str(self.target_root),
                "--state-root", str(self.state_root),
                "--config-root", str(self.xdg_config),
            ],
            expect=1,
            env=env,
        )
        self.assertFalse(mismatch["ok"])
        self.assertIn("different plugin directory", error_text(mismatch))
        # Tampering stage payload is detected.
        tampered = self.base / "tampered stage"
        shutil.copytree(self.class_stage, tampered)
        target = tampered / "payload" / DROPIN_REL
        target.write_text("[Service]\nEnvironment=FOO=bar\n", encoding="utf-8")
        bad, _ = self.run_json(
            [
                "validate",
                "--domain", DOMAIN_ID,
                "--stage-dir", str(tampered),
                "--lib-root", str(self.lib_root),
                "--target-root", str(self.target_root),
                "--state-root", str(self.state_root),
                "--config-root", str(self.xdg_config),
            ],
            expect=1,
            env=env,
        )
        self.assertFalse(bad["ok"])
        self.assertIn("checksum", error_text(bad).lower())

    def test_04_reproducible_staging_behavior_and_stage_path_safety(self):
        self.require_build()
        self.assertNotEqual(self.class_stage.resolve(), DEFAULT_STAGE_DIR.resolve())
        second = self.base / "second stage with spaces"
        env = self._env({"HOME": str(self.home), "XDG_CONFIG_HOME": str(self.xdg_config), "CMAKE_BIN": self.cmake})
        payload, _ = self.run_json(
            [
                "build",
                "--domain", DOMAIN_ID,
                "--target-root", str(self.target_root),
                "--state-root", str(self.state_root),
                "--stage-dir", str(second),
                "--json",
            ],
            env=env,
        )
        second_manifest = json.loads((second / "STAGE_MANIFEST.json").read_text(encoding="utf-8"))
        first_meta = self.stage_manifest["build"]
        second_meta = second_manifest["build"]
        self.assertEqual(self.stage_manifest["sourceManifest"], second_manifest["sourceManifest"])
        self.assertEqual(first_meta["source"], second_meta["source"])
        self.assertEqual(first_meta["compatibility"], second_meta["compatibility"])
        self.assertEqual(first_meta["toolchain"], second_meta["toolchain"])
        self.assertEqual(first_meta["pluginDirectory"], second_meta["pluginDirectory"])
        self.assertEqual(
            [(e["path"], e.get("root", "data"), e.get("mode")) for e in self.stage_manifest["files"]],
            [(e["path"], e.get("root", "data"), e.get("mode")) for e in second_manifest["files"]],
        )
        self.assertEqual(self.stage_manifest["generatedFiles"], second_manifest["generatedFiles"])
        for manifest in (self.stage_manifest, second_manifest):
            self.assertEqual(manifest["packageDigest"], resources.package_digest(manifest))
        # Each build records its own exact plugin artifact hash; binary bytes may vary by build path/toolchain.
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["domains"][0]["result"]["stage"]["generatedCount"], 2)
        # Stage directory safety: refuses the repository, protected trees, and canonical sources.
        with self.assertRaises(resources.ResourceLifecycleError):
            resources.validate_stage_path(REPO, SOURCE_DIR, REPO)
        with self.assertRaises(resources.ResourceLifecycleError):
            resources.validate_stage_path(SOURCE_DIR / "stage", SOURCE_DIR, REPO)
        with self.assertRaises(resources.ResourceLifecycleError):
            resources.validate_stage_path(REPO / "configurations" / "dock-stage", SOURCE_DIR, REPO)

    def test_05_compatibility_rejection_and_missing_toolchain(self):
        compatibility = dock_build.load_compatibility()
        valid = {
            "plasma": {"version": "6.8.4"},
            "qt": {"version": "6.12.1"},
            "kf6": {"version": "6.33.0"},
            "cmake": {"version": "3.31.6"},
        }
        self.assertTrue(dock_build.validate_compatibility(valid, compatibility)["checks"])
        for key, value, text in (
            ("plasma", "6.9.0", "incompatible Plasma"),
            ("plasma", "6.8.3", "incompatible Plasma"),
            ("qt", "6.13.0", "incompatible Qt"),
            ("kf6", "6.32.0", "incompatible KF6"),
            ("cmake", "3.10.0", "incompatible CMake"),
        ):
            bad = copy.deepcopy(valid)
            bad[key]["version"] = value
            with self.assertRaises(dock_build.DockBuildError) as ctx:
                dock_build.validate_compatibility(bad, compatibility)
            self.assertIn(text, str(ctx.exception))

        def write_fake(bin_dir: Path, name: str, body: str) -> None:
            path = bin_dir / name
            path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
            os.chmod(path, 0o755)

        with tempfile.TemporaryDirectory(prefix="desksetup-dock-fake-tools-") as tmp:
            root = Path(tmp)
            fake = root / "bin"
            fake.mkdir()
            log = root / "cmake.log"
            write_fake(fake, "plasmashell", 'echo "plasmashell 6.9.0"\n')
            write_fake(
                fake,
                "pkg-config",
                'case "$2" in Qt6Core) echo 6.12.1;; KF6CoreAddons) echo 6.33.0;; *) exit 1;; esac\n',
            )
            write_fake(
                fake,
                "cmake",
                f'echo "$@" >> "{log}"\nif [ "$1" = "--version" ]; then echo "cmake version 3.31.6"; exit 0; fi\nexit 42\n',
            )
            write_fake(fake, "c++", 'echo "c++ (fake) 1.0"\n')
            write_fake(fake, "make", "exit 0\n")
            env = self._env({"PATH": str(fake), "HOME": str(root), "CMAKE_BIN": ""})
            env.pop("CXX", None)
            env.pop("DESKSETUP_DOCK_CXX", None)
            stage = root / "stage"
            args = [
                "build", "--domain", DOMAIN_ID,
                "--stage-dir", str(stage),
                "--target-root", str(root / "share"),
                "--state-root", str(root / "state"),
                "--config-root", str(root / "config"),
                "--lib-root", str(root / "lib"),
            ]
            rejected, _ = self.run_json([*args, "--json"], expect=1, env=env)
            self.assertFalse(rejected["ok"])
            self.assertIn("incompatible Plasma", error_text(rejected))
            self.assertFalse(stage.exists())
            if log.exists():
                calls = log.read_text(encoding="utf-8").splitlines()
                self.assertTrue(all(call.strip() == "--version" for call in calls))

            # Incompatible Qt is rejected before compiling.
            write_fake(fake, "plasmashell", 'echo "plasmashell 6.8.4"\n')
            write_fake(
                fake,
                "pkg-config",
                'case "$2" in Qt6Core) echo 6.13.0;; KF6CoreAddons) echo 6.33.0;; *) exit 1;; esac\n',
            )
            rejected_qt, _ = self.run_json([*args, "--json"], expect=1, env=env)
            self.assertIn("incompatible Qt", error_text(rejected_qt))
            self.assertFalse(stage.exists())

            # Missing compiler is rejected clearly.
            script = (
                '#!/bin/sh\n'
                'case "$2" in Qt6Core) echo 6.12.1;; KF6CoreAddons) echo 6.33.0;; *) exit 1;; esac\n'
            )
            write_fake(fake, "pkg-config", script.split("\n", 1)[1])
            (fake / "c++").unlink()
            missing_compiler = self._run_cli_static([*args, "--json"], expect=1, env=env)
            self.assertIn("C++ compiler not found", error_text(json.loads(missing_compiler.stdout)))

            # Missing development dependency is rejected clearly before CMake runs.
            write_fake(fake, "c++", 'echo "c++ (fake) 1.0"\n')
            write_fake(fake, "pkg-config", 'exit 1\n')
            missing_dep = self._run_cli_static([*args, "--json"], expect=1, env=env)
            self.assertIn("required build dependency not found: Qt6Core", error_text(json.loads(missing_dep.stdout)))

            # Failed configure/build cleanup: previous stage remains intact and no temp stage remains.
            self.require_build()
            case = self.make_case("build failure")
            stage_before = (case["stage"] / "STAGE_MANIFEST.json").read_bytes()
            bad_cxx = root / "bad-cxx"
            bad_cxx.write_text(
                "#!/bin/sh\n"
                'if [ "$1" = "--version" ]; then echo "c++ (fake) 1.0"; exit 0; fi\n'
                "exit 1\n",
                encoding="utf-8",
            )
            os.chmod(bad_cxx, 0o755)
            env2 = self._env({"CXX": str(bad_cxx), "CMAKE_BIN": self.cmake})
            failed = self._run_cli_static(
                ["build", *self.case_args(case), "--json"],
                expect=1,
                env=env2,
            )
            self.assertFalse(json.loads(failed.stdout)["ok"])
            self.assertEqual((case["stage"] / "STAGE_MANIFEST.json").read_bytes(), stage_before)
            leftovers = list(case["stage"].parent.glob(".stage with spaces.tmp-*"))
            self.assertEqual(leftovers, [])
            # Validate the previous stage still passes after the failed rebuild.
            still_ok, _ = self.run_json(["validate", *self.case_args(case), "--json"])
            self.assertTrue(still_ok["ok"])

    def test_06_registration_status_and_empty_install_dry_run(self):
        registry = builtin_registry()
        self.assertEqual(
            registry.ids(),
            ("topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"),
        )
        domain = registry.require(DOMAIN_ID)
        self.assertEqual(list(domain.descriptor.capabilities), [
            "status", "build", "validate", "install", "update",
            "backup", "verify", "restore", "recover",
        ])
        case = self.make_case("empty dryrun")
        status = self.case_json("status", case)
        self.assertTrue(status["ok"])
        report = status["domains"][0]
        self.assertEqual(report["status"], "supported")
        self.assertEqual(report["details"]["managedFiles"], 0)
        self.assertEqual(report["details"]["unmanagedFiles"], [])
        self.assertTrue(report["details"]["compatibility"]["ok"])
        self.assertEqual(
            [item["id"] for item in report["details"]["externalPrerequisites"]],
            list(EXPECTED_PREREQUISITES),
        )
        self.assertEqual(
            report["details"]["activation"]["pluginPath"],
            str((case["lib"] / PLUGIN_REL).resolve()),
        )
        for leaf in ("share", "state", "config", "lib"):
            self.assertFalse(case[leaf].exists())
        dry = self.case_json("install", case, ["--use-existing-stage", "--dry-run"])
        result = dry["domains"][0]["result"]
        self.assertTrue(dry["dryRun"])
        self.assertEqual(len(result["changes"]["create"]), 2)
        self.assertEqual(result["conflicts"], [])
        self.assertTrue(result["backup"]["required"])
        self.assertFalse(result["backup"]["created"])
        self.assertTrue(result["activation"]["requiresServiceRestart"])
        for leaf in ("share", "state", "config", "lib"):
            self.assertFalse(case[leaf].exists())

    def test_07_install_verify_modes_idempotence_update_and_backup_restore(self):
        case = self.make_case("lifecycle")
        installed = self.case_json("install", case, ["--use-existing-stage"])
        result = installed["domains"][0]["result"]
        self.assertTrue(installed["ok"])
        self.assertEqual(len(result["changes"]["create"]), 2)
        self.assertTrue(result["backup"]["created"])
        pre_backup = Path(result["backup"]["destination"])
        self.assertTrue(pre_backup.is_dir())
        plugin = case["lib"] / PLUGIN_REL
        dropin = case["config"] / DROPIN_REL
        self.assertEqual(plugin.stat().st_mode & 0o777, 0o755)
        self.assertEqual(dropin.stat().st_mode & 0o777, 0o644)
        self.assertEqual(
            dropin.read_text(encoding="utf-8"),
            dock_build.render_dropin(case["lib"].resolve() / "plugins"),
        )
        self.assertTrue((case["state"] / "dock/installation.json").is_file())
        self.assertIn(
            "generatedFiles",
            json.loads((case["state"] / "dock/installation.json").read_text(encoding="utf-8")),
        )
        status = self.case_json("status", case)
        self.assertEqual(status["domains"][0]["status"], "installed")
        self.assertTrue(status["domains"][0]["details"]["verification"]["ok"])
        verify, _ = self.run_json(["verify", *self.case_args(case, stage=False), "--json"])
        self.assertTrue(verify["ok"])
        self.assertEqual(verify["domains"][0]["result"]["okFiles"], 2)
        backup_verify, _ = self.run_json(
            ["verify", "--domain", DOMAIN_ID, "--backup", str(pre_backup), "--json"]
        )
        self.assertTrue(backup_verify["domains"][0]["result"]["ok"])
        # Idempotent install/update: same stage is already up to date and creates no new backup.
        noop = self.case_json("update", case, ["--use-existing-stage", "--dry-run"])
        noop_result = noop["domains"][0]["result"]
        self.assertFalse(noop_result["updateRequired"])
        self.assertEqual(len(noop_result["changes"]["unchanged"]), 2)
        actual_noop = self.case_json("update", case, ["--use-existing-stage"])
        self.assertTrue(actual_noop["domains"][0]["result"]["alreadyUpToDate"])
        backups_before = len(list((case["state"] / "dock/backups").iterdir()))
        self.assertEqual(backups_before, 1)
        # Manual backup and restore to the same installed state.
        manual = self.case_json("backup", case, ["--label", "manual"])
        manual_dir = Path(manual["domains"][0]["result"]["backup"]["destination"])
        self.assertTrue(manual_dir.is_dir())
        self.assertTrue(manual["domains"][0]["result"]["verified"])
        dropin.write_text("[Service]\nEnvironment=\"QT_PLUGIN_PATH=%s\"\n" % (case["lib"] / "wrong"), encoding="utf-8")
        os.chmod(dropin, 0o600)
        bad_status = self.case_json("status", case)
        self.assertEqual(bad_status["domains"][0]["status"], "incomplete")
        verify_bad, _ = self.run_json(["verify", *self.case_args(case, stage=False), "--json"], expect=1)
        self.assertFalse(verify_bad["domains"][0]["result"]["ok"])
        update_dry = self.case_json("update", case, ["--use-existing-stage", "--dry-run"])
        self.assertIn(DROPIN_REL, update_dry["domains"][0]["result"]["changes"]["replace"])
        updated = self.case_json("update", case, ["--use-existing-stage"])
        self.assertTrue(updated["domains"][0]["result"]["verification"]["ok"])
        self.assertEqual(dropin.stat().st_mode & 0o777, 0o644)
        self.assertEqual(len(list((case["state"] / "dock/backups").iterdir())), 3)
        restore_dry = self.case_json("restore", case, ["--backup", str(manual_dir), "--dry-run"])
        self.assertEqual(restore_dry["domains"][0]["result"]["conflicts"], [])
        restored = self.case_json("restore", case, ["--backup", str(manual_dir)])
        self.assertTrue(restored["domains"][0]["result"]["verification"]["ok"])
        self.assertEqual(dropin.read_text(encoding="utf-8"), dock_build.render_dropin(case["lib"].resolve() / "plugins"))
        # Restoring the pre-install backup returns both resources to absence.
        pre_restore = self.case_json("restore", case, ["--backup", str(pre_backup)])
        self.assertFalse(plugin.exists())
        self.assertFalse(dropin.exists())
        self.assertFalse((case["state"] / "dock/installation.json").exists())
        post_status = self.case_json("status", case)
        self.assertEqual(post_status["domains"][0]["status"], "supported")
        self.assertEqual(pre_restore["domains"][0]["result"]["changes"]["remove"], sorted([
            PLUGIN_REL, DROPIN_REL,
        ]))

    def test_08_unmanaged_adoption_conflicts_and_unrelated_preservation(self):
        case = self.make_case("adoption")
        plugin = case["lib"] / PLUGIN_REL
        dropin = case["config"] / DROPIN_REL
        plugin.parent.mkdir(parents=True)
        dropin.parent.mkdir(parents=True)
        plugin.write_bytes(b"legacy-plugin-bytes")
        os.chmod(plugin, 0o700)
        dropin.write_text(
            "[Service]\nEnvironment=QT_PLUGIN_PATH=/opt/legacy/plugins\n",
            encoding="utf-8",
        )
        os.chmod(dropin, 0o600)
        other_dropin = dropin.parent / "20-unrelated.conf"
        other_dropin.write_text("[Service]\nEnvironment=FOO=bar\n", encoding="utf-8")
        base_unit = case["config"] / "systemd/user/plasma-plasmashell.service"
        base_unit.parent.mkdir(parents=True, exist_ok=True)
        base_unit.write_text("[Service]\nExecStart=/usr/bin/plasmashell --no-respawn\n", encoding="utf-8")
        status = self.case_json("status", case)
        self.assertEqual(status["domains"][0]["status"], "unmanaged")
        self.assertEqual(
            set(status["domains"][0]["details"]["unmanagedFiles"]),
            {PLUGIN_REL, DROPIN_REL},
        )
        dry_conflict = self.case_json("install", case, ["--use-existing-stage", "--dry-run"])
        conflict_result = dry_conflict["domains"][0]["result"]
        self.assertEqual(len(conflict_result["conflicts"]), 2)
        self.assertFalse(conflict_result["backup"]["required"])
        self.assertIn(
            "systemd/user/plasma-plasmashell.service.d/20-unrelated.conf",
            conflict_result["preserved"],
        )
        # Unrelated environment variable in the managed drop-in path is a hard conflict even with adoption.
        dropin.write_text(
            "[Service]\nEnvironment=FOO=bar\nEnvironment=QT_PLUGIN_PATH=/old/plugins\n",
            encoding="utf-8",
        )
        bad = self.case_json("install", case, ["--use-existing-stage", "--dry-run", "--adopt-existing"])
        bad_conflicts = bad["domains"][0]["result"]["conflicts"]
        self.assertTrue(any("unrelated settings" in item["reason"] for item in bad_conflicts))
        # Another drop-in that sets QT_PLUGIN_PATH is also a hard conflict.
        dropin.write_text(
            "[Service]\nEnvironment=QT_PLUGIN_PATH=/opt/legacy/plugins\n",
            encoding="utf-8",
        )
        other_dropin.write_text(
            "[Service]\nEnvironment=QT_PLUGIN_PATH=/opt/other/plugins\n",
            encoding="utf-8",
        )
        other_conflict = self.case_json("install", case, ["--use-existing-stage", "--dry-run", "--adopt-existing"])
        self.assertTrue(
            any(
                item["path"].endswith("20-unrelated.conf")
                for item in other_conflict["domains"][0]["result"]["conflicts"]
            )
        )
        # Base user unit setting QT_PLUGIN_PATH is a conflict too.
        other_dropin.write_text("[Service]\nEnvironment=FOO=bar\n", encoding="utf-8")
        base_unit.write_text(
            "[Service]\nEnvironment=QT_PLUGIN_PATH=/base/plugins\n"
            "ExecStart=/usr/bin/plasmashell --no-respawn\n",
            encoding="utf-8",
        )
        base_conflict = self.case_json("install", case, ["--use-existing-stage", "--dry-run", "--adopt-existing"])
        self.assertTrue(
            any(
                item["path"].endswith("plasma-plasmashell.service")
                for item in base_conflict["domains"][0]["result"]["conflicts"]
            )
        )
        base_unit.write_text("[Service]\nExecStart=/usr/bin/plasmashell --no-respawn\n", encoding="utf-8")
        # Simple adoption is allowed, backed up, and preserves unrelated drop-ins/unit.
        adopted_dry = self.case_json("install", case, ["--use-existing-stage", "--dry-run", "--adopt-existing"])
        adopted_result = adopted_dry["domains"][0]["result"]
        self.assertEqual(adopted_result["conflicts"], [])
        self.assertEqual(sorted(adopted_result["changes"]["replace"]), sorted([PLUGIN_REL, DROPIN_REL]))
        self.assertIn(
            "systemd/user/plasma-plasmashell.service.d/20-unrelated.conf",
            adopted_result["preserved"],
        )
        adopted = self.case_json("install", case, ["--use-existing-stage", "--adopt-existing"])
        self.assertTrue(adopted["ok"])
        backup_dir = Path(adopted["domains"][0]["result"]["backup"]["destination"])
        backup_manifest = json.loads((backup_dir / "BACKUP_MANIFEST.json").read_text(encoding="utf-8"))
        entries = {entry["id"]: entry for entry in backup_manifest["entries"]}
        self.assertEqual(entries[PLUGIN_REL]["origin"], "adopted-existing")
        self.assertEqual(entries[PLUGIN_REL]["mode"], "0700")
        self.assertEqual(entries[DROPIN_REL]["mode"], "0600")
        self.assertEqual((backup_dir / "payload" / PLUGIN_REL).read_bytes(), b"legacy-plugin-bytes")
        self.assertEqual(other_dropin.read_text(encoding="utf-8"), "[Service]\nEnvironment=FOO=bar\n")
        self.assertIn("ExecStart=/usr/bin/plasmashell", base_unit.read_text(encoding="utf-8"))
        self.assertEqual(dropin.stat().st_mode & 0o777, 0o644)
        self.assertEqual(plugin.stat().st_mode & 0o777, 0o755)
        # Restore adoption backup: original bytes and modes return, installation state is removed.
        restored = self.case_json("restore", case, ["--backup", str(backup_dir)])
        self.assertTrue(restored["ok"])
        self.assertEqual(plugin.read_bytes(), b"legacy-plugin-bytes")
        self.assertEqual(plugin.stat().st_mode & 0o777, 0o700)
        self.assertEqual(dropin.stat().st_mode & 0o777, 0o600)
        self.assertIn("/opt/legacy/plugins", dropin.read_text(encoding="utf-8"))
        self.assertEqual(other_dropin.read_text(encoding="utf-8"), "[Service]\nEnvironment=FOO=bar\n")
        self.assertFalse((case["state"] / "dock/installation.json").exists())

    def test_09_restore_preserves_unrelated_files_and_removes_only_owned(self):
        case = self.make_case("removal scope")
        installed = self.case_json("install", case, ["--use-existing-stage"])
        pre_backup = Path(installed["domains"][0]["result"]["backup"]["destination"])
        plugin = case["lib"] / PLUGIN_REL
        dropin = case["config"] / DROPIN_REL
        unrelated_lib = case["lib"] / "plugins/other/keep.so"
        unrelated_lib.parent.mkdir(parents=True)
        unrelated_lib.write_bytes(b"keep")
        unrelated_dropin = dropin.parent / "20-keep.conf"
        unrelated_dropin.write_text("[Service]\nEnvironment=KEEP=1\n", encoding="utf-8")
        restored = self.case_json("restore", case, ["--backup", str(pre_backup)])
        self.assertTrue(restored["ok"])
        self.assertFalse(plugin.exists())
        self.assertFalse(dropin.exists())
        self.assertTrue(unrelated_lib.is_file())
        self.assertTrue(unrelated_dropin.is_file())
        # Removing only our drop-in still preserves the directory containing the unrelated drop-in.
        self.assertTrue(dropin.parent.is_dir())

    def test_10_rollback_on_failed_deployment_and_interrupted_recovery(self):
        case = self.make_case("rollback")
        req = OperationRequest(
            command="install",
            target_root=case["share"],
            state_root=case["state"],
            config_root=case["config"],
            lib_root=case["lib"],
            stage_dir=case["stage"],
            use_existing_stage=True,
        )
        real_deploy = resources._atomic_deploy_file
        calls = {"count": 0}

        def failing_deploy(source, target, expected_sha256, expected_size, *, mode=None):
            calls["count"] += 1
            if calls["count"] == 2:
                raise resources.ResourceLifecycleError("injected deployment failure")
            return real_deploy(source, target, expected_sha256, expected_size, mode=mode)

        with mock.patch.object(resources, "_atomic_deploy_file", side_effect=failing_deploy):
            with self.assertRaises(DomainOperationError) as ctx:
                DockDomain().execute("install", req)
        self.assertIn("injected deployment failure", str(ctx.exception))
        self.assertFalse((case["lib"] / PLUGIN_REL).exists())
        self.assertFalse((case["config"] / DROPIN_REL).exists())
        self.assertFalse((case["state"] / "dock/installation.json").exists())
        self.assertEqual(resources.pending_transactions(case["state"] / "dock"), [])
        self.assertEqual(self.case_json("status", case)["domains"][0]["status"], "supported")

        # Create a valid installation and backup, then simulate a partial deployment journal.
        installed = self.case_json("install", case, ["--use-existing-stage"])
        backup_dir = Path(installed["domains"][0]["result"]["backup"]["destination"])
        backup_manifest, _ = resources.verify_backup(backup_dir, domain_id=DOMAIN_ID)
        dropin = case["config"] / DROPIN_REL
        plugin = case["lib"] / PLUGIN_REL
        dropin.write_text("[Service]\nEnvironment=\"QT_PLUGIN_PATH=/partial\"\n", encoding="utf-8")
        plugin.write_bytes(b"partial-plugin")
        tx_dir = case["state"] / "dock/transactions"
        tx_dir.mkdir(parents=True, exist_ok=True)
        journal = {
            "schemaVersion": 1,
            "id": "desksetup-managed-resources-transaction",
            "domain": DOMAIN_ID,
            "transactionId": "20261226T000000Z-test",
            "status": "in-progress",
            "startedAt": resources.utc_now(),
            "mode": "install",
            "targetRoot": str(case["share"].resolve()),
            "configRoot": str(case["config"].resolve()),
            "stateDir": str((case["state"] / "dock").resolve()),
            "libRoot": str(case["lib"].resolve()),
            "backupDir": str(backup_dir.resolve()),
            "backupContentDigest": backup_manifest["contentDigest"],
            "packageDigest": backup_manifest.get("packageDigest"),
            "operations": [],
        }
        (tx_dir / "20261226T000000Z-test.json").write_text(json.dumps(journal), encoding="utf-8")
        interrupted = self.case_json("status", case)
        self.assertEqual(interrupted["domains"][0]["status"], "incomplete")
        recovery_dry = self.case_json("recover", case, ["--dry-run"])
        self.assertFalse(recovery_dry["domains"][0]["result"]["recovered"])
        recovered = self.case_json("recover", case)
        self.assertTrue(recovered["domains"][0]["result"]["recovered"])
        self.assertEqual(resources.pending_transactions(case["state"] / "dock"), [])
        self.assertEqual(self.case_json("status", case)["domains"][0]["status"], "supported")
        self.assertFalse(plugin.exists())
        self.assertFalse(dropin.exists())


    def test_12_manifest_and_source_tamper_rejection(self):
        manifest, manifest_path = resources.load_source_manifest(
            MANIFEST_PATH, DOMAIN_ID, validator=validate_manifest
        )
        resources.validate_source_tree(SOURCE_DIR, manifest, manifest_path)
        bad = copy.deepcopy(self.manifest)
        bad["files"] = [{"source": "compatibility.json", "target": "x", "sha256": "0" * 64, "size": 1}]
        with self.assertRaises(resources.ResourceLifecycleError):
            validate_manifest(bad)
        bad = copy.deepcopy(self.manifest)
        bad["generatedFiles"][0]["target"] = "plugins/evil.so"
        with self.assertRaises(resources.ResourceLifecycleError):
            validate_manifest(bad)
        bad = copy.deepcopy(self.manifest)
        for entry in bad["sources"]:
            if entry["path"] == "qml/main.qml":
                entry["origin"] = "upstream-kde-plasma-6.8.4"
        with self.assertRaises(resources.ResourceLifecycleError):
            validate_manifest(bad)
        bad = copy.deepcopy(self.manifest)
        bad["sources"].append(
            {
                "path": "build/plugin.so",
                "sha256": "0" * 64,
                "size": 1,
                "mode": "0755",
                "role": "prebuilt binary",
                "origin": "original-dark-forest-project-asset",
                "license": "MIT",
                "licenseEvidence": "should be rejected",
            }
        )
        with self.assertRaises(resources.ResourceLifecycleError):
            validate_manifest(bad)
        with tempfile.TemporaryDirectory(prefix="desksetup-dock-tamper-") as tmp:
            copy_root = Path(tmp) / "resources"
            shutil.copytree(SOURCE_DIR, copy_root)
            copy_manifest_path = copy_root / "manifest.json"
            copy_manifest, _ = resources.load_source_manifest(
                copy_manifest_path, DOMAIN_ID, validator=validate_manifest
            )
            (copy_root / "qml/main.qml").write_text(
                (copy_root / "qml/main.qml").read_text(encoding="utf-8") + "\n// tamper\n",
                encoding="utf-8",
            )
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.validate_source_tree(copy_root, copy_manifest, copy_manifest_path)
            shutil.rmtree(copy_root)
            shutil.copytree(SOURCE_DIR, copy_root)
            (copy_root / "qml/unexpected.qml").write_text("// extra\n", encoding="utf-8")
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.validate_source_tree(copy_root, copy_manifest, copy_manifest_path)

    def test_11_status_arbitrary_home_xdg_and_cli_documentation_contract(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-dock-home-xdg-") as tmp:
            root = Path(tmp) / "home root with spaces"
            xdg = Path(tmp) / "xdg config with spaces"
            env = self._env({"HOME": str(root), "XDG_CONFIG_HOME": str(xdg)})
            payload, _ = self.run_json(
                [
                    "status", "--domain", DOMAIN_ID,
                    "--target-root", str(root / "data root"),
                    "--state-root", str(root / "state root"),
                    "--stage-dir", str(root / "stage root"),
                    "--json",
                ],
                env=env,
            )
            details = payload["domains"][0]["details"]
            self.assertEqual(details["libRoot"], str(root / ".local/lib/qt6"))
            self.assertEqual(details["configRoot"], str(xdg))
            self.assertEqual(details["stageDir"], str(root / "stage root"))
            self.assertIn(str(root / ".local/lib/qt6/plugins"), details["activation"]["pluginDirectory"])
            self.assertIn(str(xdg / "systemd/user/plasma-plasmashell.service.d"), details["activation"]["dropinPath"])
            self.assertFalse((root / ".local").exists())
            self.assertFalse(xdg.exists())
        # Preflight rejects Top Bar-only overrides.
        case = self.make_case("override reject")
        rejected, _ = self.run_json(
            ["build", *self.case_args(case), "--source-dir", str(SOURCE_DIR), "--json"],
            expect=1,
        )
        self.assertFalse(rejected["ok"])
        self.assertIn("Top Bar-only", error_text(rejected))
        # CLI help exposes the new lib-root option.
        help_proc = self.run_cli(["--help"])
        self.assertIn("--lib-root", help_proc.stdout)


    def test_14_toolchain_configuration_discovery(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-dock-toolchain-") as tmp:
            root = Path(tmp)
            home = root / "home root"
            xdg = root / "xdg config root"
            config_dir = xdg / "desksetup"
            config_dir.mkdir(parents=True)
            config_path = config_dir / "toolchain.json"
            fake_cmake = root / "fake cmake"
            fake_cmake.write_text("#!/bin/sh\necho 'cmake version 3.31.6'\n", encoding="utf-8")
            os.chmod(fake_cmake, 0o755)
            env = {
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(xdg),
                "PATH": "/usr/bin:/bin",
            }
            # No config: PATH lookup remains the fallback (and missing by default here).
            self.assertIsNone(dock_build._find_tool("cmake", env))

            config_path.write_text(
                json.dumps({"schemaVersion": 1, "cmake": str(fake_cmake)}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(dock_build._find_tool("cmake", env), str(fake_cmake))

            # Explicit environment variables take precedence over the config file.
            other = root / "other cmake"
            other.write_text("#!/bin/sh\necho 'cmake version 3.31.6'\n", encoding="utf-8")
            os.chmod(other, 0o755)
            self.assertEqual(
                dock_build._find_tool(
                    "cmake", {**env, "CMAKE_BIN": str(other)}
                ),
                str(other),
            )
            self.assertEqual(
                dock_build._find_tool(
                    "cmake",
                    {
                        **env,
                        "CMAKE_BIN": str(other),
                        "DESKSETUP_DOCK_CMAKE": str(fake_cmake),
                    },
                ),
                str(fake_cmake),
            )

            # home-config fallback and ~/ expansion when XDG_CONFIG_HOME is absent.
            home_config = home / ".config/desksetup/toolchain.json"
            home_config.parent.mkdir(parents=True)
            home_config.write_text(
                json.dumps({"schemaVersion": 1, "cmake": "~/fake cmake tool"}) + "\n",
                encoding="utf-8",
            )
            tilde_cmake = home / "fake cmake tool"
            tilde_cmake.write_text("#!/bin/sh\necho 'cmake version 3.31.6'\n", encoding="utf-8")
            os.chmod(tilde_cmake, 0o755)
            home_env = {"HOME": str(home), "PATH": "/usr/bin:/bin"}
            self.assertEqual(dock_build._find_tool("cmake", home_env), str(tilde_cmake))

            # Explicit config-file override and malformed/invalid configs fail clearly.
            override_config = root / "custom-toolchain.json"
            override_config.write_text(
                json.dumps({"schemaVersion": 1, "cmake": str(fake_cmake)}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(
                dock_build._find_tool(
                    "cmake", {**home_env, "DESKSETUP_TOOLCHAIN_CONFIG": str(override_config)}
                ),
                str(fake_cmake),
            )
            config_path.write_text(
                json.dumps({"schemaVersion": 99, "cmake": str(fake_cmake)}) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(dock_build.DockBuildError):
                dock_build._find_tool("cmake", env)
            config_path.write_text(
                json.dumps({"schemaVersion": 1, "cmake": str(root / "missing-cmake")}) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(dock_build.DockBuildError) as ctx:
                dock_build._find_tool("cmake", env)
            self.assertIn("configured CMake", str(ctx.exception))


    def test_13_documentation_and_version_invariants(self):
        self.assertEqual(__version__, "0.13.0-milestone13")
        doc = (REPO / "docs/dock.md").read_text(encoding="utf-8")
        cli_doc = (REPO / "docs/cli.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        config_doc = (REPO / "configurations/dock/README.md").read_text(encoding="utf-8")
        for term in (
            "Milestone 9", "KDE plasma-desktop", "v6.8.4",
            "01c1dbab35ac4c89d0235ef0420924f2c8b0f6ad",
            "extra-cmake-modules", "f24e14bfb085d85decec1f142f3c93d1464b53a4",
            "GPL-2.0-or-later", "LGPL-2.0-or-later", "BSD",
            "Compatibility matrix", "6.8.4", "6.12", "6.33",
            "QT_PLUGIN_PATH", "plasma-plasmashell.service",
            "systemctl --user restart", "backup", "restore", "recover",
            "Known limitations", "Clean-machine restoration prerequisites",
        ):
            self.assertIn(term, doc, term)
        self.assertNotRegex(doc, r"/home/[A-Za-z0-9._-]+")
        self.assertNotIn("/tmp/" + "opencode", doc)
        self.assertNotIn("Containments][299", doc)
        self.assertNotIn("Containments][300", doc)
        self.assertNotIn("299", doc)
        self.assertNotIn("300", doc)
        self.assertIn("0.13.0-milestone13", cli_doc)
        self.assertIn("six fully integrated", cli_doc)
        self.assertIn("Dock integration", cli_doc)
        self.assertIn("--lib-root", cli_doc)
        self.assertIn("domains/dock.py", cli_doc)
        self.assertIn("tests/dock/test_dock.py", cli_doc)
        self.assertIn("0.13.0-milestone13", readme)
        self.assertIn("Six domains are genuinely supported today", readme)
        self.assertIn("docs/dock.md", readme)
        self.assertIn("configurations/dock/resources/", readme)
        self.assertIn("GPL-2.0-or-later", readme)
        self.assertIn("BSD", readme)
        self.assertIn("resources/manifest.json", config_doc)
        self.assertIn("docs/dock.md", config_doc)
        self.assertIn("Deployment and manual acceptance (2026-12-26)", doc)
        self.assertIn("managed-ok", doc)
        self.assertIn("2/2", doc)
        self.assertIn("pre-install backup", doc)
        self.assertIn("user explicitly confirmed", doc)
        for stale in (
            "pending explicit user approval",
            "pending approval",
            "not performed yet",
        ):
            self.assertNotIn(stale, doc)


if __name__ == "__main__":
    unittest.main()
