#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the portable KDE / Plasma settings domain."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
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

from tools.desksetup import maintenance as cli_module  # noqa: E402
from tools.desksetup import managed_resources as resources  # noqa: E402
from tools.desksetup.builtin_domains import builtin_registry  # noqa: E402
from tools.desksetup.domains.base import (  # noqa: E402
    DomainOperationError,
    OperationRequest,
)
from tools.desksetup.domains.kde_plasma import (  # noqa: E402
    DOMAIN_ID,
    EXPECTED_SETTINGS,
    KdePlasmaDomain,
    MANIFEST_PATH,
    SOURCE_DIR,
    validate_manifest,
)

CLI = REPO / "desksetup-maintenance"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_tree(root: Path) -> dict[str, str]:
    if not root.exists():
        return {}
    return {
        path.relative_to(root).as_posix(): sha256_file(path)
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def setting_id(group: str, key: str, config_file: str = "kwinrc") -> str:
    return f"{config_file} [{group}] {key}"


class KdePlasmaDomainTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-tests-")
        cls.base = Path(cls._tmp.name)
        cls.class_stage = cls.base / "class-stage"
        proc = cls._run_cli_static([
            "build",
            "--domain", DOMAIN_ID,
            "--stage-dir", str(cls.class_stage),
            "--target-root", str(cls.base / "unused-share"),
            "--state-root", str(cls.base / "unused-state"),
            "--config-root", str(cls.base / "unused-config"),
            "--json",
        ])
        cls.build_payload = json.loads(proc.stdout)
        cls.stage_manifest = json.loads(
            (cls.class_stage / "STAGE_MANIFEST.json").read_text(encoding="utf-8")
        )
        cls.stage_digest = cls.build_payload["domains"][0]["result"]["stage"][
            "packageDigest"
        ]
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @staticmethod
    def _env() -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return env

    @classmethod
    def _run_cli_static(
        cls, args: list[str], expect: int = 0, timeout: int = 120, env=None
    ) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            [str(CLI), *args],
            cwd=str(REPO),
            env=cls._env() if env is None else env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if proc.returncode != expect:
            raise AssertionError(
                f"unexpected CLI exit for {args}: got {proc.returncode}, "
                f"expected {expect}\nstdout={proc.stdout}\nstderr={proc.stderr}"
            )
        return proc

    def run_cli(
        self, args: list[str], expect: int = 0, env=None
    ) -> subprocess.CompletedProcess:
        return self._run_cli_static(args, expect=expect, env=env)

    def run_json(
        self, args: list[str], expect: int = 0, env=None
    ) -> tuple[dict, subprocess.CompletedProcess]:
        command = list(args)
        if "--json" not in command:
            command.append("--json")
        proc = self.run_cli(command, expect=expect, env=env)
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            self.fail(
                f"invalid JSON output for {command}: {exc}\n"
                f"stdout={proc.stdout}\nstderr={proc.stderr}"
            )
        return payload, proc

    @staticmethod
    def isolated_args(root: Path, *, stage: Path | None = None) -> list[str]:
        args = [
            "--domain", DOMAIN_ID,
            "--target-root", str(root / "share"),
            "--state-root", str(root / "state"),
            "--config-root", str(root / "config"),
            "--lib-root", str(root / "lib"),
        ]
        if stage is not None:
            args += ["--stage-dir", str(stage)]
        return args

    def test_01_manifest_inventory_ownership_and_licensing(self):
        manifest = self.manifest
        validate_manifest(manifest)
        self.assertEqual(manifest["license"], "MIT")
        self.assertEqual(manifest["domain"], DOMAIN_ID)
        geometry = "original-dark-forest-project-asset"
        scale = "dark-forest-modified-upstream-kwin-6.8.4"
        license_origin = "upstream-kde-gpl-2.0-or-later-license-text"
        expected_files = {
            "effects/darkforestgeometry/metadata.json": ("kwin/effects/darkforestgeometry/metadata.json", geometry, "MIT"),
            "effects/darkforestgeometry/contents/config/main.xml": ("kwin/effects/darkforestgeometry/contents/config/main.xml", geometry, "MIT"),
            "effects/darkforestgeometry/contents/code/main.js": ("kwin/effects/darkforestgeometry/contents/code/main.js", geometry, "MIT"),
            "effects/scale/metadata.json": ("kwin/effects/scale/metadata.json", scale, "GPL-2.0-or-later"),
            "effects/scale/contents/config/main.xml": ("kwin/effects/scale/contents/config/main.xml", scale, "GPL-2.0-or-later"),
            "effects/scale/contents/ui/config.ui": ("kwin/effects/scale/contents/ui/config.ui", scale, "GPL-2.0-or-later"),
            "effects/scale/contents/code/main.js": ("kwin/effects/scale/contents/code/main.js", scale, "GPL-2.0-or-later"),
            "effects/scale/LICENSE": ("kwin/effects/scale/LICENSE", license_origin, "GPL-2.0-or-later"),
        }
        self.assertEqual(len(manifest["files"]), 8)
        self.assertEqual(
            {
                entry["source"]: (entry["target"], entry["origin"], entry["license"])
                for entry in manifest["files"]
            },
            expected_files,
        )
        for entry in manifest["files"]:
            self.assertEqual(entry["mode"], "0644")
            self.assertTrue(entry["role"])
            self.assertTrue(entry["licenseEvidence"])
            source_path = SOURCE_DIR / entry["source"]
            self.assertEqual(sha256_file(source_path), entry["sha256"])
            self.assertEqual(source_path.stat().st_size, entry["size"])
        self.assertEqual(manifest["ownedDirectories"], [])
        self.assertEqual(len(manifest["settings"]), 24)
        self.assertEqual(
            {
                (e["configFile"], e["group"], e["key"]): e["value"]
                for e in manifest["settings"]
            },
            EXPECTED_SETTINGS,
        )
        actual_sources = {
            path.relative_to(SOURCE_DIR).as_posix()
            for path in SOURCE_DIR.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        self.assertEqual(
            actual_sources,
            {"manifest.json", *expected_files},
        )
        for entry in manifest["settings"]:
            self.assertEqual(entry["origin"], "reviewed-portable-kde-plasma-preference")
            self.assertEqual(entry["license"], "MIT")
            self.assertTrue(entry["role"])

        prereqs = {item["id"]: item for item in manifest["prerequisites"]}
        self.assertEqual(set(prereqs), {"kwin", "plasma-workspace", "libplasma"})
        for item in prereqs.values():
            self.assertFalse(item["bundled"])
            self.assertFalse(item["managedAssets"])
            self.assertEqual(item["license"], "LGPL-2.0-or-later")
            self.assertTrue(item["observedVersion"])
            self.assertTrue(item["upstream"])

        for path in (
            REPO / "tools/desksetup/domains/kde_plasma.py",
            REPO / "tests/kde_plasma/test_kde_plasma.py",
            SOURCE_DIR / "effects/darkforestgeometry/contents/config/main.xml",
            SOURCE_DIR / "effects/darkforestgeometry/contents/code/main.js",
        ):
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:8])
            self.assertIn("SPDX-License-Identifier: MIT", head)
            self.assertIn("Copyright (c) 2026 NeonMC23", head)
        metadata = json.loads(
            (SOURCE_DIR / "effects/darkforestgeometry/metadata.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(metadata["KPlugin"]["License"], "MIT")
        self.assertEqual(metadata["KPlugin"]["Id"], "darkforestgeometry")
        self.assertFalse(metadata["KPlugin"]["EnabledByDefault"])
        scale_js = (SOURCE_DIR / "effects/scale/contents/code/main.js").read_text(
            encoding="utf-8"
        )
        self.assertIn("SPDX-License-Identifier: GPL-2.0-or-later", scale_js)
        self.assertIn("Vlad Zahorodnii", scale_js)
        scale_meta = json.loads(
            (SOURCE_DIR / "effects/scale/metadata.json").read_text(encoding="utf-8")
        )
        self.assertEqual(scale_meta["KPlugin"]["License"], "GPL")
        self.assertEqual(scale_meta["KPlugin"]["Id"], "scale")
        scale_xml = (SOURCE_DIR / "effects/scale/contents/config/main.xml").read_text(
            encoding="utf-8"
        )
        self.assertIn('name="CloseDuration"', scale_xml)
        scale_ui = (SOURCE_DIR / "effects/scale/contents/ui/config.ui").read_text(
            encoding="utf-8"
        )
        self.assertIn('name="kcfg_CloseDuration"', scale_ui)
        license_text = (SOURCE_DIR / "effects/scale/LICENSE").read_text(encoding="utf-8")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", license_text)
        self.assertIn("Version 2, June 1991", license_text)

    def test_02_global_cli_five_domain_status_and_registration(self):
        registry = builtin_registry()
        self.assertEqual(
            registry.ids(),
            ("topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"),
        )
        domain = registry.require("kde-plasma")
        self.assertEqual(
            list(domain.descriptor.capabilities),
            [
                "status", "build", "validate", "install", "update",
                "backup", "verify", "restore", "recover",
            ],
        )
        self.assertEqual(
            domain.descriptor.expected_environment,
            "Linux + KDE Plasma 6 (KWin 6.8+)",
        )
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-multi-") as tmp:
            root = Path(tmp)
            out, err = io.StringIO(), io.StringIO()
            exit_code = cli_module.main(
                [
                    "status",
                    "--target-root", str(root / "share"),
                    "--state-root", str(root / "state"),
                    "--config-root", str(root / "config"),
                    "--lib-root", str(root / "lib"),
                    "--json",
                ],
                registry=registry,
                stdout=out,
                stderr=err,
            )
            self.assertEqual(exit_code, 0)
            payload = json.loads(out.getvalue())
            self.assertEqual(
                [item["id"] for item in payload["domains"]],
                ["topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"],
            )
            self.assertEqual(
                [item["status"] for item in payload["domains"]],
                ["supported", "supported", "supported", "supported", "supported", "supported"],
            )
            kp = payload["domains"][3]
            self.assertEqual(kp["id"], "kde-plasma")
            self.assertEqual(
                [item["id"] for item in kp["details"]["externalPrerequisites"]],
                ["kwin", "plasma-workspace", "libplasma"],
            )
            self.assertFalse(kp["details"]["runtimeActivationSupported"])
            for leaf in ("share", "state", "config", "lib"):
                self.assertFalse((root / leaf).exists())

            isolated = self.isolated_args(root, stage=root / "missing-stage")
            status, _ = self.run_json(["status", *isolated])
            self.assertEqual(status["domains"][0]["status"], "supported")

            human = self.run_cli([
                "status",
                "--target-root", str(root / "share"),
                "--state-root", str(root / "state"),
                "--config-root", str(root / "config"),
            ])
            self.assertIn("DOMAIN kde-plasma status=supported", human.stdout)
            self.assertIn("external_prerequisites: 3", human.stdout)

            rejected, _ = self.run_json(
                [
                    "build", "--domain", DOMAIN_ID,
                    "--stage-dir", str(root / "stage"),
                    "--source-dir", str(SOURCE_DIR),
                ],
                expect=1,
            )
            self.assertIn("Top Bar-only", rejected["domains"][0]["error"])

    def test_03_build_validate_and_stage_tamper_detection(self):
        build = self.build_payload
        self.assertTrue(build["ok"])
        stage = build["domains"][0]["result"]["stage"]
        self.assertEqual(stage["fileCount"], 8)
        self.assertEqual(stage["settingCount"], 24)
        self.assertEqual(stage["packageDigest"], self.stage_digest)
        self.assertEqual(len(self.stage_manifest["files"]), 8)
        self.assertEqual(len(self.stage_manifest["settings"]), 24)
        self.assertEqual(
            self.stage_manifest["sourceManifest"]["sha256"], sha256_file(MANIFEST_PATH)
        )
        validate, _ = self.run_json([
            "validate",
            "--domain", DOMAIN_ID,
            "--stage-dir", str(self.class_stage),
        ])
        self.assertTrue(validate["ok"])
        self.assertEqual(
            validate["domains"][0]["result"]["stage"]["packageDigest"],
            self.stage_digest,
        )

        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-tamper-") as tmp:
            tampered = Path(tmp) / "stage"
            shutil.copytree(self.class_stage, tampered)
            manifest_file = tampered / "STAGE_MANIFEST.json"
            data = json.loads(manifest_file.read_text(encoding="utf-8"))
            data["settings"][0]["value"] = "false"
            manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            invalid, _ = self.run_json(
                [
                    "validate",
                    "--domain", DOMAIN_ID,
                    "--stage-dir", str(tampered),
                ],
                expect=1,
            )
            self.assertFalse(invalid["ok"])
            self.assertIn("differ", invalid["domains"][0]["error"].lower())

    def test_04_status_unmanaged_detection_and_no_side_effects(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-status-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=root / "missing-stage")
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "supported")
            for leaf in ("share", "state", "config", "missing-stage"):
                self.assertFalse((root / leaf).exists())

            config = root / "config"
            config.mkdir(parents=True)
            (config / "kwinrc").write_text(
                "[Windows]\nFocusPolicy=ClickToFocus\n",
                encoding="utf-8",
            )
            (config / "plasmarc").write_text(
                "[Wallpapers]\nusersWallpapers=/tmp/example-wallpaper.jpg\n",
                encoding="utf-8",
            )
            before = snapshot_tree(root)
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "supported")
            self.assertEqual(domain["details"]["unmanagedSettings"], [])
            self.assertEqual(domain["details"]["unmanagedFiles"], [])
            self.assertEqual(snapshot_tree(root), before)

            (config / "kwinrc").write_text(
                "[Windows]\nFocusPolicy=ClickToFocus\n"
                "[Plugins]\nglideEnabled=true\n"
                "[org.kde.kdecoration2]\nBorderSize=Tiny\n",
                encoding="utf-8",
            )
            (config / "plasmarc").write_text(
                "[Theme]\nname=default\n"
                "[Wallpapers]\nusersWallpapers=/tmp/example-wallpaper.jpg\n",
                encoding="utf-8",
            )
            before = snapshot_tree(root)
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "unmanaged")
            self.assertEqual(
                domain["details"]["lifecycleState"], "unmanaged-existing"
            )
            self.assertEqual(
                set(domain["details"]["unmanagedSettings"]),
                {
                    "kwinrc [Plugins] glideEnabled",
                    "kwinrc [org.kde.kdecoration2] BorderSize",
                    "plasmarc [Theme] name",
                },
            )
            self.assertEqual(snapshot_tree(root), before)

    def test_05_dry_run_conflicts_adoption_and_preinstall_restore(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-adopt-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=self.class_stage)
            config = root / "config"
            config.mkdir(parents=True)
            original_kwin = (
                "[Windows]\nFocusPolicy=ClickToFocus\n"
                "[Plugins]\nglideEnabled=true\nmagiclampEnabled=false\n"
                "[org.kde.kdecoration2]\nBorderSize=Normal\n"
            )
            original_plasma = (
                "[Theme]\nname=breeze-dark\n"
                "[Wallpapers]\nusersWallpapers=/tmp/example-wallpaper.jpg\n"
            )
            (config / "kwinrc").write_text(original_kwin, encoding="utf-8")
            (config / "kwinrc").chmod(0o600)
            (config / "plasmarc").write_text(original_plasma, encoding="utf-8")
            (config / "plasmarc").chmod(0o640)
            before = snapshot_tree(root)

            dry, _ = self.run_json([
                "install", *args, "--dry-run", "--use-existing-stage"
            ])
            self.assertTrue(dry["ok"])
            result = dry["domains"][0]["result"]
            self.assertEqual(
                set(result["changes"]["conflict"]),
                {
                    "kwinrc [Plugins] glideEnabled",
                    "kwinrc [Plugins] magiclampEnabled",
                    "kwinrc [org.kde.kdecoration2] BorderSize",
                    "plasmarc [Theme] name",
                },
            )
            self.assertEqual(len(result["changes"]["create"]), 28)
            for entry in self.manifest["files"]:
                self.assertIn(entry["target"], result["changes"]["create"])
            self.assertFalse(result["backup"]["required"])
            self.assertEqual(snapshot_tree(root), before)

            refused, _ = self.run_json(
                ["install", *args, "--use-existing-stage"], expect=1
            )
            self.assertFalse(refused["ok"])
            self.assertIn("conflict", refused["domains"][0]["error"].lower())
            self.assertEqual(snapshot_tree(root), before)
            self.assertFalse((root / "state").exists())

            adopted, _ = self.run_json([
                "install", *args, "--use-existing-stage", "--adopt-existing"
            ])
            self.assertTrue(adopted["ok"])
            result = adopted["domains"][0]["result"]
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(result["verification"]["checkedFiles"], 8)
            self.assertEqual(result["verification"]["checkedSettings"], 24)
            kwin_text = (config / "kwinrc").read_text(encoding="utf-8")
            plasma_text = (config / "plasmarc").read_text(encoding="utf-8")
            self.assertIn("FocusPolicy=ClickToFocus", kwin_text)
            self.assertIn("glideEnabled=false", kwin_text)
            self.assertIn("scaleEnabled=true", kwin_text)
            self.assertIn("BorderSize=Tiny", kwin_text)
            self.assertIn("usersWallpapers=/tmp/example-wallpaper.jpg", plasma_text)
            self.assertIn("name=DarkForest", plasma_text)

            status, _ = self.run_json(["status", *args])
            self.assertEqual(status["domains"][0]["status"], "installed")
            state_dir = root / "state/kde-plasma"
            backups = [
                path for path in (state_dir / "backups").iterdir()
                if path.is_dir() and not path.name.startswith(".")
            ]
            self.assertEqual(len(backups), 1)
            manifest = json.loads(
                (backups[0] / "BACKUP_MANIFEST.json").read_text(encoding="utf-8")
            )
            entries = {entry["id"]: entry for entry in manifest["entries"]}
            self.assertEqual(len(entries), 32)
            self.assertEqual(
                sum(1 for e in entries.values() if e["kind"] == "file"), 8
            )
            self.assertEqual(
                sum(1 for e in entries.values() if e["kind"] == "setting"), 24
            )
            for entry in self.manifest["files"]:
                target = entry["target"]
                self.assertEqual(entries[target]["kind"], "file")
                self.assertIn(target, entries)
            self.assertEqual(
                entries["kwinrc [Plugins] glideEnabled"]["origin"],
                "adopted-existing",
            )
            self.assertEqual(
                entries["kwinrc [Plugins] glideEnabled"]["value"], "true"
            )
            self.assertEqual(
                entries["plasmarc [Theme] name"]["origin"], "adopted-existing"
            )
            self.assertEqual(entries["plasmarc [Theme] name"]["value"], "breeze-dark")
            config_states = {item["configFile"]: item for item in manifest["configFiles"]}
            self.assertEqual(config_states["kwinrc"]["mode"], "0600")
            self.assertEqual(config_states["plasmarc"]["mode"], "0640")

            base_args = self.isolated_args(root)
            restored, _ = self.run_json([
                "restore", *base_args, "--backup", str(backups[0])
            ])
            self.assertTrue(restored["ok"])
            self.assertEqual(
                (config / "kwinrc").read_text(encoding="utf-8"), original_kwin
            )
            self.assertEqual(
                (config / "plasmarc").read_text(encoding="utf-8"), original_plasma
            )
            self.assertEqual((config / "kwinrc").stat().st_mode & 0o777, 0o600)
            self.assertEqual((config / "plasmarc").stat().st_mode & 0o777, 0o640)
            self.assertFalse((state_dir / "installation.json").exists())
            for entry in self.manifest["files"]:
                self.assertFalse((root / "share" / entry["target"]).exists())
            status_after, _ = self.run_json(["status", *args])
            self.assertEqual(status_after["domains"][0]["status"], "unmanaged")

    def test_06_install_missing_files_spaces_xdg_backup_restore_recovery(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-lifecycle-") as tmp:
            root = Path(tmp) / "root with spaces"
            root.mkdir(parents=True)
            fake_home = root / "home with spaces" / "user-ü name"
            fake_home.mkdir(parents=True)
            xdg_config = root / "xdg config with spaces"
            env = self._env()
            env.update({
                "HOME": str(fake_home),
                "XDG_CONFIG_HOME": str(xdg_config),
            })
            args = [
                "--domain", DOMAIN_ID,
                "--target-root", str(root / "share with spaces"),
                "--state-root", str(root / "state with spaces"),
                "--stage-dir", str(self.class_stage),
            ]
            # No --config-root: CLI must honor XDG_CONFIG_HOME.
            installed, _ = self.run_json(
                ["install", *args, "--use-existing-stage"], env=env
            )
            self.assertTrue(installed["ok"])
            result = installed["domains"][0]["result"]
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(result["verification"]["checkedFiles"], 8)
            self.assertEqual(result["verification"]["checkedSettings"], 24)
            preinstall_backup = Path(result["backup"]["destination"])
            config = xdg_config
            kwin_path = config / "kwinrc"
            plasma_path = config / "plasmarc"
            self.assertTrue(kwin_path.is_file())
            self.assertTrue(plasma_path.is_file())
            self.assertEqual(kwin_path.stat().st_mode & 0o777, 0o600)
            self.assertIn("BorderSize=Tiny", kwin_path.read_text(encoding="utf-8"))
            self.assertIn("name=DarkForest", plasma_path.read_text(encoding="utf-8"))
            self.assertIn("ButtonsOnLeft=", kwin_path.read_text(encoding="utf-8"))
            self.assertIn("ButtonsOnRight=IAX", kwin_path.read_text(encoding="utf-8"))
            main_js = (
                root / "share with spaces"
                / "kwin/effects/darkforestgeometry/contents/code/main.js"
            )
            self.assertTrue(main_js.is_file())
            self.assertIn("DarkForestGeometryEffect", main_js.read_text(encoding="utf-8"))
            self.assertEqual(main_js.stat().st_mode & 0o777, 0o644)
            scale_js = (
                root / "share with spaces"
                / "kwin/effects/scale/contents/code/main.js"
            )
            self.assertTrue(scale_js.is_file())
            self.assertIn("QEasingCurve.OutQuad", scale_js.read_text(encoding="utf-8"))
            self.assertTrue(
                (root / "share with spaces/kwin/effects/scale/LICENSE").is_file()
            )

            status, _ = self.run_json(["status", *args], env=env)
            domain = status["domains"][0]
            self.assertEqual(domain["status"], "installed")
            self.assertEqual(domain["details"]["managedFiles"], 8)
            self.assertEqual(domain["details"]["managedSettings"], 24)
            self.assertTrue(domain["details"]["verification"]["ok"])
            self.assertEqual(
                [item["package"] for item in domain["details"]["externalPrerequisites"]],
                ["kwin", "plasma-workspace", "libplasma"],
            )

            verify, _ = self.run_json(
                [
                    "verify", "--domain", DOMAIN_ID,
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                env=env,
            )
            self.assertTrue(verify["ok"])
            self.assertEqual(verify["domains"][0]["result"]["checkedFiles"], 8)
            self.assertEqual(verify["domains"][0]["result"]["checkedSettings"], 24)

            backup, _ = self.run_json(
                [
                    "backup", "--domain", DOMAIN_ID, "--label", "cli-kde-plasma-test",
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                env=env,
            )
            self.assertTrue(backup["ok"])
            backup_result = backup["domains"][0]["result"]
            self.assertTrue(backup_result["verified"])
            self.assertEqual(backup_result["backup"]["entryCount"], 32)
            self.assertEqual(backup_result["backup"]["fileCount"], 8)
            self.assertEqual(backup_result["backup"]["settingCount"], 24)
            backup_dir = Path(backup_result["backup"]["destination"])
            self.assertTrue(backup_dir.name.endswith("-cli-kde-plasma-test"))

            # Tamper a key and a managed file, and remove another key;
            # verify/status must detect drift.
            original_kwin = kwin_path.read_text(encoding="utf-8")
            kwin_path.write_text(
                original_kwin.replace("BorderSize=Tiny", "BorderSize=Normal")
                .replace("scaleEnabled=true\n", ""),
                encoding="utf-8",
            )
            original_main_js = main_js.read_text(encoding="utf-8")
            main_js.write_text(original_main_js + "\n// drift\n", encoding="utf-8")
            drift, _ = self.run_json(
                [
                    "verify", "--domain", DOMAIN_ID,
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                expect=1,
                env=env,
            )
            drift_result = drift["domains"][0]["result"]
            self.assertIn(
                "kwinrc [Plugins] scaleEnabled",
                drift_result["missingSettings"],
            )
            self.assertIn(
                "kwinrc [org.kde.kdecoration2] BorderSize",
                [item["setting"] for item in drift_result["modifiedSettings"]],
            )
            self.assertEqual(
                [item["path"] for item in drift_result["modified"]],
                ["kwin/effects/darkforestgeometry/contents/code/main.js"],
            )
            degraded, _ = self.run_json(["status", *args], env=env)
            self.assertEqual(degraded["domains"][0]["status"], "incomplete")

            before_dry = snapshot_tree(xdg_config)
            restore_dry, _ = self.run_json(
                [
                    "restore", "--domain", DOMAIN_ID,
                    "--backup", str(backup_dir), "--dry-run",
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                env=env,
            )
            self.assertTrue(restore_dry["ok"])
            dry_result = restore_dry["domains"][0]["result"]
            self.assertEqual(
                dry_result["changes"]["create"],
                ["kwinrc [Plugins] scaleEnabled"],
            )
            self.assertEqual(
                set(dry_result["changes"]["replace"]),
                {
                    "kwin/effects/darkforestgeometry/contents/code/main.js",
                    "kwinrc [org.kde.kdecoration2] BorderSize",
                },
            )
            self.assertEqual(snapshot_tree(xdg_config), before_dry)

            restore_apply, _ = self.run_json(
                [
                    "restore", "--domain", DOMAIN_ID,
                    "--backup", str(backup_dir),
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                env=env,
            )
            self.assertTrue(restore_apply["ok"])
            self.assertTrue(
                restore_apply["domains"][0]["result"]["verification"]["ok"]
            )
            self.assertIn("BorderSize=Tiny", kwin_path.read_text(encoding="utf-8"))
            self.assertIn("scaleEnabled=true", kwin_path.read_text(encoding="utf-8"))
            self.assertEqual(main_js.read_text(encoding="utf-8"), original_main_js)
            verified, _ = self.run_json(
                [
                    "verify", "--domain", DOMAIN_ID,
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                env=env,
            )
            self.assertTrue(verified["ok"])
            self.assertEqual(verified["domains"][0]["result"]["checkedFiles"], 8)
            self.assertEqual(verified["domains"][0]["result"]["checkedSettings"], 24)

            before_recover = snapshot_tree(root)
            recover_dry, _ = self.run_json(
                [
                    "recover", "--domain", DOMAIN_ID, "--dry-run",
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                env=env,
            )
            self.assertTrue(recover_dry["ok"])
            recover_result = recover_dry["domains"][0]["result"]
            self.assertTrue(recover_result["dryRun"])
            self.assertFalse(recover_result["recovered"])
            self.assertEqual(recover_result["status"], "nothing-to-recover")
            self.assertEqual(snapshot_tree(root), before_recover)

            # Restoring the pre-install backup returns missing config files to absence.
            preinstall_restore, _ = self.run_json(
                [
                    "restore", "--domain", DOMAIN_ID,
                    "--backup", str(preinstall_backup),
                    "--target-root", str(root / "share with spaces"),
                    "--state-root", str(root / "state with spaces"),
                ],
                env=env,
            )
            self.assertTrue(preinstall_restore["ok"])
            self.assertFalse(kwin_path.exists())
            self.assertFalse(plasma_path.exists())
            for entry in self.manifest["files"]:
                self.assertFalse(
                    (root / "share with spaces" / entry["target"]).exists()
                )
            self.assertFalse(
                (root / "state with spaces/kde-plasma/installation.json").exists()
            )

    def test_07_update_drift_repair_noop_and_preservation(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-update-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=self.class_stage)
            config = root / "config"
            config.mkdir(parents=True)
            (config / "kwinrc").write_text(
                "[Windows]\nFocusPolicy=ClickToFocus\n", encoding="utf-8"
            )
            (config / "plasmarc").write_text(
                "[Wallpapers]\nusersWallpapers=/tmp/example-wallpaper.jpg\n",
                encoding="utf-8",
            )
            self.run_json(["install", *args, "--use-existing-stage"])
            kwin_path = config / "kwinrc"
            plasma_path = config / "plasmarc"
            effect_js = root / "share/kwin/effects/darkforestgeometry/contents/code/main.js"
            original_js = effect_js.read_text(encoding="utf-8")
            effect_js.write_text(original_js + "\n// drift\n", encoding="utf-8")
            kwin_path.write_text(
                kwin_path.read_text(encoding="utf-8").replace(
                    "BorderSize=Tiny", "BorderSize=Normal"
                ),
                encoding="utf-8",
            )
            plasma_path.write_text(
                plasma_path.read_text(encoding="utf-8").replace(
                    "name=DarkForest", "name=breeze-dark"
                ),
                encoding="utf-8",
            )
            backups_dir = root / "state/kde-plasma/backups"
            backups_before = len(
                [p for p in backups_dir.iterdir() if p.is_dir() and not p.name.startswith(".")]
            )
            updated, _ = self.run_json(["update", *args, "--use-existing-stage"])
            self.assertTrue(updated["ok"])
            result = updated["domains"][0]["result"]
            self.assertFalse(result["alreadyUpToDate"])
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(
                set(result["changes"]["replace"]),
                {
                    "kwin/effects/darkforestgeometry/contents/code/main.js",
                    "kwinrc [org.kde.kdecoration2] BorderSize",
                    "plasmarc [Theme] name",
                },
            )
            self.assertEqual(effect_js.read_text(encoding="utf-8"), original_js)
            self.assertIn("BorderSize=Tiny", kwin_path.read_text(encoding="utf-8"))
            self.assertIn("FocusPolicy=ClickToFocus", kwin_path.read_text(encoding="utf-8"))
            self.assertIn("name=DarkForest", plasma_path.read_text(encoding="utf-8"))
            self.assertIn(
                "usersWallpapers=/tmp/example-wallpaper.jpg",
                plasma_path.read_text(encoding="utf-8"),
            )
            backups_after = len(
                [p for p in backups_dir.iterdir() if p.is_dir() and not p.name.startswith(".")]
            )
            self.assertEqual(backups_after, backups_before + 1)

            repeated, _ = self.run_json(["update", *args, "--use-existing-stage"])
            self.assertTrue(repeated["ok"])
            repeated_result = repeated["domains"][0]["result"]
            self.assertTrue(repeated_result["alreadyUpToDate"])
            self.assertFalse(repeated_result["backup"]["required"])
            self.assertEqual(
                len([p for p in backups_dir.iterdir() if p.is_dir() and not p.name.startswith(".")]),
                backups_after,
            )

    def test_08_automatic_rollback_and_interrupted_recovery(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-rollback-") as tmp:
            root = Path(tmp)
            request = OperationRequest(
                command="install",
                target_root=root / "share",
                state_root=root / "state",
                config_root=root / "config",
                stage_dir=self.class_stage,
                use_existing_stage=True,
            )
            adapter = KdePlasmaDomain()
            real_verify = resources.verify_installation_or_raise
            calls = {"count": 0}

            def fail_once(*args, **kwargs):
                calls["count"] += 1
                if calls["count"] == 1:
                    raise resources.ResourceLifecycleError("simulated post-apply failure")
                return real_verify(*args, **kwargs)

            with mock.patch.object(
                resources, "verify_installation_or_raise", side_effect=fail_once
            ):
                with self.assertRaises(DomainOperationError) as caught:
                    adapter.execute("install", request)
            self.assertIn("rollback=success", str(caught.exception))
            self.assertFalse((root / "config/kwinrc").exists())
            self.assertFalse((root / "config/plasmarc").exists())
            self.assertFalse(
                (root / "share/kwin/effects/darkforestgeometry/metadata.json").exists()
            )
            self.assertFalse(
                (root / "share/kwin/effects/scale/contents/code/main.js").exists()
            )
            self.assertFalse((root / "state/kde-plasma/installation.json").exists())
            self.assertEqual(
                resources.pending_transactions(root / "state/kde-plasma"), []
            )

            request_clean = OperationRequest(
                command="install",
                target_root=root / "share",
                state_root=root / "state",
                config_root=root / "config",
                stage_dir=self.class_stage,
                use_existing_stage=True,
            )
            adapter.execute("install", request_clean)
            state_dir = root / "state/kde-plasma"
            installation = resources.load_installation(state_dir, DOMAIN_ID)
            backup_manifest, backup_dir = resources.create_backup(
                root / "share",
                root / "config",
                state_dir,
                domain_id=DOMAIN_ID,
                previous_installation=installation,
                files=installation["files"],
                settings=installation["settings"],
                owned_directories=installation.get("ownedDirectories", []),
                label="simulated-interrupted",
            )
            kwin_path = root / "config/kwinrc"
            effect_js = root / "share/kwin/effects/darkforestgeometry/contents/code/main.js"
            original_js = effect_js.read_text(encoding="utf-8")
            effect_js.write_text(original_js + "\n// drift\n", encoding="utf-8")
            kwin_path.write_text(
                kwin_path.read_text(encoding="utf-8").replace(
                    "BorderSize=Tiny", "BorderSize=Normal"
                ),
                encoding="utf-8",
            )
            tx_dir = state_dir / "transactions"
            tx_dir.mkdir(parents=True, exist_ok=True)
            journal = {
                "schemaVersion": 1,
                "id": "desksetup-managed-resources-transaction",
                "domain": DOMAIN_ID,
                "transactionId": "simulated-kde-plasma-txn",
                "status": "in-progress",
                "startedAt": "2026-12-26T00:00:00Z",
                "mode": "update",
                "targetRoot": str((root / "share").resolve()),
                "configRoot": str((root / "config").resolve()),
                "stateDir": str(state_dir.resolve()),
                "backupDir": str(backup_dir),
                "backupContentDigest": backup_manifest["contentDigest"],
                "packageDigest": installation["packageDigest"],
                "operations": [],
            }
            (tx_dir / "simulated-kde-plasma-txn.json").write_text(
                json.dumps(journal, indent=2) + "\n", encoding="utf-8"
            )
            args = self.isolated_args(root)
            interrupted, _ = self.run_json(["status", *args])
            self.assertEqual(interrupted["domains"][0]["status"], "incomplete")
            details = interrupted["domains"][0]["details"]
            self.assertTrue(details["pendingRecovery"])
            self.assertEqual(details["pendingTransactions"], 1)

            before = snapshot_tree(root)
            dry, _ = self.run_json(["recover", *args, "--dry-run"])
            self.assertTrue(dry["ok"])
            dry_result = dry["domains"][0]["result"]
            self.assertTrue(dry_result["dryRun"])
            self.assertFalse(dry_result["recovered"])
            self.assertEqual(
                set(dry_result["changes"]["replace"]),
                {
                    "kwin/effects/darkforestgeometry/contents/code/main.js",
                    "kwinrc [org.kde.kdecoration2] BorderSize",
                },
            )
            self.assertEqual(snapshot_tree(root), before)

            recovered, _ = self.run_json(["recover", *args])
            self.assertTrue(recovered["ok"])
            self.assertTrue(recovered["domains"][0]["result"]["recovered"])
            self.assertEqual(
                recovered["domains"][0]["result"]["transactionId"],
                "simulated-kde-plasma-txn",
            )
            self.assertFalse((tx_dir / "simulated-kde-plasma-txn.json").exists())
            verified, _ = self.run_json(["verify", *args])
            self.assertTrue(verified["ok"])
            self.assertIn("BorderSize=Tiny", kwin_path.read_text(encoding="utf-8"))
            self.assertEqual(effect_js.read_text(encoding="utf-8"), original_js)
            after, _ = self.run_json(["status", *args])
            self.assertEqual(after["domains"][0]["status"], "installed")
            self.assertFalse(after["domains"][0]["details"]["pendingRecovery"])

    def test_11_deployment_acceptance_documentation_invariants(self):
        doc = (REPO / "docs/kde-plasma.md").read_text(encoding="utf-8")
        cli_doc = (REPO / "docs/cli.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        normalized_doc = " ".join(doc.split())
        normalized_readme = " ".join(readme.split())
        required = (
            "Deployment and manual acceptance (2026-12-26)",
            "./desksetup install --domain kde-plasma --adopt-existing --use-existing-stage --json",
            "Without adoption: 9 conflicts",
            "With `--adopt-existing --dry-run`: 9 replacements",
            "0 create, 9 replace, 0 remove",
            "4cdcfb7b703619bc9388037166b523d6ab6dda081123a794489cef9a9f8e960c",
            "2ead6a07d42055c3056c5392f97f25fd66a689bcc9388f3218e4bce858a30626",
            "9 entries (0 files + 9 settings)",
            "all `adopted-existing`",
            "config-file states recorded `kwinrc` and `plasmarc` existed with mode `0600`",
            "no payload files and no full config content stored",
            "Transaction journal cleared; no pending/interrupted operation",
            "Rollback dry-run from pre-install backup",
            "all 121 audited baseline files retained identical content and mtime",
            "Top Bar (45/45 + backup)",
            "KDE Appearance (10/10 files + 5/5 keys)",
            "Dolphin (4/4 files + 24/24 keys)",
            "Manual visual acceptance (user-confirmed)",
            "current state only",
            "future changes are expected",
            "manual acceptance evidence only",
            "not an automated/CI test",
            "no visual change or logout/login was required",
            "normal Plasma/KWin refresh or logout/login",
            "Explicit user approval was obtained before deployment",
            "no package changes",
            "DarkForest Plasma Style selection deployment (2026-12-28)",
            "20261228T143201Z-28b1076a",
            "aaf8201f5c5f8f394536ec95643be88d0f0dbc2f8ffdbfba4f43955832f8ce9f",
            "name=DarkForest",
            "b86986afa20f64d35060a2da36ac8927e90b7b63842bb4c6eca4ac992e6f8dbe",
            "b52ea2dcfbf62dda4525707abfed4adf499897786f0906d80b691ae0d513084c",
            "b57bcb9f995ae60e674655f5c14f213873a95bf803ffcc50e04f51327849a536",
            "9/9",
            "kde-appearance",
            "Manual visual acceptance of the new Plasma Style is pending",
        )
        for term in required:
            self.assertIn(term, normalized_doc)
        for stale in (
            "pending explicit user approval",
            "Deployment to the live KDE/Plasma configuration is pending",
            "Deployment and limitations",
        ):
            self.assertNotIn(stale, doc)
        self.assertNotRegex(doc, r"/home/[A-Za-z0-9._-]+")
        self.assertNotIn("/tmp/" + "opencode", doc)
        self.assertNotIn("20261226T135054Z", doc)
        self.assertIn("KDE / Plasma Settings manages 24 reviewed portable", normalized_readme)
        self.assertIn("deployed through the global CLI on 2026-12-26", normalized_readme)
        self.assertIn("current state only (future changes expected)", normalized_readme)
        self.assertIn("deployed through the global CLI on 2026-12-26", " ".join(cli_doc.split()))

    def test_10_documentation_and_cli_invariants(self):
        doc = (REPO / "docs/kde-plasma.md").read_text(encoding="utf-8")
        cli_doc = (REPO / "docs/cli.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        migration = (REPO / "docs/migration.md").read_text(encoding="utf-8")
        normalized_doc = " ".join(doc.split())
        required = (
            "Implemented as the fourth global CLI management domain",
            "deployed through the global CLI on 2026-12-26",
            "manually accepted for the current state only",
            "future changes are expected",
            "configurations/kde-plasma/resources/",
            "Managed configuration keys and effect files (24 keys, 8 managed files)",
            "glideEnabled", "magiclampEnabled", "scaleEnabled", "squashEnabled",
            "maximizeEnabled", "fullscreenEnabled", "slideEnabled", "slidingpopupsEnabled",
            "fadingpopupsEnabled", "wobblywindowsEnabled", "Effect-scale", "InScale",
            "CloseDuration", "OutScale", "Effect-darkforestgeometry",
            "darkforestgeometryEnabled", "GPL-2.0-or-later", "OutQuad",
            "metadata.json", "main.xml", "config.ui", "main.js", "LICENSE",
            "Effect-slide", "HorizontalGap", "VerticalGap", "SlideBackground",
            "BorderSize", "BorderSizeAuto", "ButtonsOnLeft", "ButtonsOnRight",
            "plasmarc", "Theme", "name", "DarkForest",
            "LGPL-2.0-or-later",
            "panels", "activities", "hardware", "wallpaper", "fonts", "locale",
            "full", "configuration files",
            "status", "build", "validate", "install", "update", "backup",
            "verify", "restore", "recover",
            "./desksetup status --domain kde-plasma --json",
            "./desksetup install --domain kde-plasma --dry-run",
            "./desksetup restore --domain kde-plasma --backup <backup-dir> --dry-run",
            "./desksetup recover --domain kde-plasma",
            "config-file existence/mode",
            "XDG_CONFIG_HOME",
            "pre-operation backup",
            "No recursive deletion",
            "no automatic service/KWin/Plasma restarts",
        )
        for term in required:
            self.assertIn(term, normalized_doc)
        for stale in (
            "Implementation and isolated tests follow in separate published units",
            "Planned implementation architecture",
            "Implementation and isolated testing are in progress",
            "pending explicit user approval",
            "Deployment and limitations",
        ):
            self.assertNotIn(stale, doc)
        self.assertNotRegex(doc, r"/home/[A-Za-z0-9._-]+")
        self.assertNotIn("/tmp/" + "opencode", doc)
        self.assertIn("0.13.0-milestone13", cli_doc)
        self.assertIn("six fully integrated", cli_doc)
        self.assertIn("KDE / Plasma integration", cli_doc)
        self.assertIn("kde_plasma.py", cli_doc)
        self.assertIn("tests/kde_plasma/test_kde_plasma.py", cli_doc)
        self.assertIn("0.13.0-milestone13", readme)
        self.assertIn("Six domains are genuinely supported today", readme)
        self.assertIn("kde-plasma", readme)
        self.assertIn("docs/kde-plasma.md", readme)
        self.assertIn("docs/kde-plasma.md", migration)
        self.assertIn("kde-plasma", migration)

    def test_09_manifest_boundaries_reject_overbroad_or_wrong_metadata(self):
        def expect_invalid(mutator):
            manifest = copy.deepcopy(self.manifest)
            mutator(manifest)
            with self.assertRaises(resources.ResourceLifecycleError):
                validate_manifest(manifest)

        expect_invalid(lambda m: m.__setitem__("license", "Apache-2.0"))
        expect_invalid(lambda m: m["files"].append({
            "source": "x", "target": "y", "role": "x", "origin": "x",
            "license": "MIT", "licenseEvidence": "x", "sha256": "0" * 64, "size": 1,
        }))
        expect_invalid(lambda m: m["files"].pop())
        expect_invalid(lambda m: m["files"][0].__setitem__("target", "elsewhere/x"))
        expect_invalid(lambda m: m["files"][0].__setitem__("mode", "0755"))
        expect_invalid(lambda m: m["files"][0].__setitem__("origin", "upstream"))
        expect_invalid(lambda m: m["files"][0].__setitem__("license", "GPL-3.0"))
        expect_invalid(lambda m: m["files"][3].__setitem__("origin", "original-dark-forest-project-asset"))
        expect_invalid(lambda m: m["files"][3].__setitem__("license", "MIT"))
        expect_invalid(lambda m: m.__setitem__("sources", ["x"]))
        expect_invalid(lambda m: m.__setitem__("ownedDirectories", ["kwin"]))
        expect_invalid(lambda m: m["settings"].pop())
        expect_invalid(lambda m: m["settings"][0].__setitem__("value", "false"))
        expect_invalid(lambda m: m["settings"][0].__setitem__("origin", "personal"))
        expect_invalid(
            lambda m: m["settings"].append({
                "configFile": "kwinrc",
                "group": "Desktops",
                "key": "Number",
                "value": "4",
                "role": "excluded",
                "origin": "reviewed-portable-kde-plasma-preference",
                "license": "MIT",
            })
        )
        expect_invalid(lambda m: m["prerequisites"][0].__setitem__("bundled", True))
        expect_invalid(lambda m: m["prerequisites"][0].__setitem__("license", "MIT"))
        expect_invalid(lambda m: m["prerequisites"][0].__setitem__("package", "other"))

        with tempfile.TemporaryDirectory(prefix="desksetup-kde-plasma-source-") as tmp:
            root = Path(tmp)
            source_copy = root / "resources"
            shutil.copytree(SOURCE_DIR, source_copy)
            manifest_copy = source_copy / "manifest.json"
            manifest_copy.write_text(
                json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
            )
            extra = source_copy / "kwinrc"
            extra.write_text("[Plugins]\nglideEnabled=true\n", encoding="utf-8")
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.prepare_stage(
                    source_copy,
                    manifest_copy,
                    root / "stage-extra",
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=False,
                    validator=validate_manifest,
                )
            extra.unlink()
            bad_manifest = copy.deepcopy(self.manifest)
            bad_manifest["settings"][0]["value"] = "false"
            manifest_copy.write_text(
                json.dumps(bad_manifest, indent=2) + "\n", encoding="utf-8"
            )
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.prepare_stage(
                    source_copy,
                    manifest_copy,
                    root / "stage-bad",
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=False,
                    validator=validate_manifest,
                )

    def test_12_window_motion_selection_reduced_motion_and_docs(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        settings = {
            (entry["configFile"], entry["group"], entry["key"]): entry["value"]
            for entry in manifest["settings"]
        }
        expected_motion = {
            ("kwinrc", "Plugins", "scaleEnabled"): "true",
            ("kwinrc", "Plugins", "glideEnabled"): "false",
            ("kwinrc", "Plugins", "squashEnabled"): "false",
            ("kwinrc", "Plugins", "magiclampEnabled"): "false",
            ("kwinrc", "Plugins", "darkforestgeometryEnabled"): "true",
            ("kwinrc", "Plugins", "maximizeEnabled"): "true",
            ("kwinrc", "Plugins", "fullscreenEnabled"): "true",
            ("kwinrc", "Plugins", "slideEnabled"): "true",
            ("kwinrc", "Plugins", "slidingpopupsEnabled"): "true",
            ("kwinrc", "Plugins", "fadingpopupsEnabled"): "true",
            ("kwinrc", "Plugins", "wobblywindowsEnabled"): "false",
            ("kwinrc", "Effect-scale", "Duration"): "200",
            ("kwinrc", "Effect-scale", "CloseDuration"): "180",
            ("kwinrc", "Effect-scale", "InScale"): "0.94",
            ("kwinrc", "Effect-scale", "OutScale"): "0.975",
            ("kwinrc", "Effect-darkforestgeometry", "Duration"): "220",
            ("kwinrc", "Effect-slide", "HorizontalGap"): "0",
            ("kwinrc", "Effect-slide", "VerticalGap"): "0",
            ("kwinrc", "Effect-slide", "SlideBackground"): "true",
        }
        for key, value in expected_motion.items():
            self.assertEqual(settings.get(key), value, key)
        self.assertNotIn(("kwinrc", "Effect-magiclamp", "AnimationDuration"), settings)
        # Reduced motion is a native user preference, deliberately not a managed key.
        self.assertNotIn(("kwinrc", "KDE", "AnimationDurationFactor"), settings)
        self.assertNotIn(("kdeglobals", "KDE", "AnimationDurationFactor"), settings)
        files = {entry["target"]: entry for entry in manifest["files"]}
        self.assertEqual(
            set(files),
            {
                "kwin/effects/darkforestgeometry/metadata.json",
                "kwin/effects/darkforestgeometry/contents/config/main.xml",
                "kwin/effects/darkforestgeometry/contents/code/main.js",
                "kwin/effects/scale/metadata.json",
                "kwin/effects/scale/contents/config/main.xml",
                "kwin/effects/scale/contents/ui/config.ui",
                "kwin/effects/scale/contents/code/main.js",
                "kwin/effects/scale/LICENSE",
            },
        )
        self.assertEqual(
            files["kwin/effects/darkforestgeometry/contents/code/main.js"]["sha256"],
            "ce21ab150ac428a927319840c598e4ca7ac9f1e8fa0cf615882c2a93ef7b1263",
        )
        self.assertEqual(
            files["kwin/effects/scale/contents/code/main.js"]["sha256"],
            "29faaee9ce9e16c9b54959904890f04eef0e982f1ccaca11245ad38317d10746",
        )
        scale_js = (SOURCE_DIR / "effects/scale/contents/code/main.js").read_text(
            encoding="utf-8"
        )
        # Opening path remains untouched; close-only duration/easing changed.
        self.assertIn("curve: QEasingCurve.OutCubic", scale_js)
        self.assertIn("from: this.inScale", scale_js)
        self.assertIn("duration: this.duration,", scale_js)
        self.assertIn("curve: QEasingCurve.OutQuad", scale_js)
        self.assertIn("duration: this.closeDuration,", scale_js)
        self.assertIn('effect.readConfig("CloseDuration", 0) || duration', scale_js)
        self.assertIn('effect.readConfig("InScale", 0.8)', scale_js)
        self.assertIn('effect.readConfig("OutScale", 0.8)', scale_js)
        self.assertNotIn("InCubic", scale_js)

        motion_doc = (REPO / "docs/kwin-motion.md").read_text(encoding="utf-8")
        normalized = " ".join(motion_doc.split())
        for term in (
            "KWin Window Motion & Animation System",
            "Installed-environment audit",
            "KWin 6.8.4",
            "Scale",
            "Squash",
            "Maximize",
            "Fullscreen",
            "Slide",
            "glide",
            "Magic Lamp",
            "Wobbly disabled",
            "AnimationDurationFactor",
            "kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor 0",
            "reduced motion",
            "No native generic effect",
            "DarkForestGeometryEffect",
            "OutCubic",
            "WindowForceBlurRole",
            "20261231T002336Z-d3a09b77",
            "20261231T010023Z-5c071c54",
            "20261231T012950Z-db06c2b2",
            "20261231T013924Z-30484aec",
            "20261231T055852Z-4fcc5f1f",
            "CloseDuration",
            "OutQuad",
            "OutScale=0.975",
            "slotWindowAdded",
            "slotWindowClosed",
            "GPL-2.0-or-later",
            "8/8",
            "24/24",
            "6dbfbab674e35ac8c059bdcb749b8d6400257cec50d947a23105c2cb6032f5b3",
            "ffec725f9e55495606170b530f20bd1f2b8b43c25fd938bc5310e8ddc392591a",
            "252fb839ab3841bd20c74e874ef013db0165d57b1f4e7bd38f1d25a178bde845",
            "Squash framebuffer warning investigation",
            "zero framebuffer warnings",
            "GL_FRAMEBUFFER_INCOMPLETE_ATTACHMENT",
            "Technical validation",
            "manual visual acceptance",
            "pending",
        ):
            self.assertIn(term, normalized, term)
        self.assertNotRegex(motion_doc, r"/home/[A-Za-z0-9._-]+")
        self.assertNotIn("/tmp/" + "opencode", motion_doc)

        readme = (REPO / "README.md").read_text(encoding="utf-8")
        plasma_doc = (REPO / "docs/kde-plasma.md").read_text(encoding="utf-8")
        self.assertIn("docs/kwin-motion.md", readme)
        self.assertIn("kwin-motion.md", plasma_doc)
        self.assertIn("KWin window motion selection deployment (2026-12-31)", plasma_doc)
        self.assertIn("Restrained geometry motion and custom effect deployment (2026-12-31)", plasma_doc)
        self.assertIn("Close-animation refinement deployment (2026-12-31)", plasma_doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
