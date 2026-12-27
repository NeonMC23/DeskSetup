#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the Dolphin configuration domain."""

from __future__ import annotations

import copy
import hashlib
import io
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

from tools.desksetup import maintenance as cli_module  # noqa: E402
from tools.desksetup import managed_resources as resources  # noqa: E402
from tools.desksetup.builtin_domains import builtin_registry  # noqa: E402
from tools.desksetup.domains.base import (  # noqa: E402
    DomainOperationError,
    OperationRequest,
)
from tools.desksetup.domains.dolphin import (  # noqa: E402
    DOMAIN_ID,
    EXPECTED_FILES,
    EXPECTED_SETTINGS,
    DolphinDomain,
    MANIFEST_PATH,
    SOURCE_DIR,
    validate_manifest,
)

CLI = REPO / "desksetup-maintenance"
QSS_SOURCE = SOURCE_DIR / "forest.qss"
ICON_SOURCE = SOURCE_DIR / "assets/dark-forest-dolphin.svg"
QSS_TARGET = "dolphin/forest.qss"
ICON_TARGET = "icons/hicolor/scalable/apps/dark-forest-dolphin.svg"
PALETTE_PATH = REPO / "palettes/forest-sage/palette.json"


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


class DolphinDomainTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-dolphin-tests-")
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
        cls, args: list[str], expect: int = 0, timeout: int = 120
    ) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            [str(CLI), *args],
            cwd=str(REPO),
            env=cls._env(),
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

    def run_cli(self, args: list[str], expect: int = 0) -> subprocess.CompletedProcess:
        return self._run_cli_static(args, expect=expect)

    def run_json(self, args: list[str], expect: int = 0) -> tuple[dict, subprocess.CompletedProcess]:
        command = list(args)
        if "--json" not in command:
            command.append("--json")
        proc = self.run_cli(command, expect=expect)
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

    def test_01_manifest_inventory_ownership_licensing_and_palette(self):
        manifest = self.manifest
        validate_manifest(manifest)
        self.assertEqual(manifest["license"], "MIT")
        self.assertEqual(manifest["domain"], DOMAIN_ID)
        self.assertEqual(manifest["ownedDirectories"], [])
        self.assertEqual(
            {entry["target"] for entry in manifest["files"]},
            set(EXPECTED_FILES),
        )
        self.assertEqual(len(manifest["files"]), 4)
        self.assertEqual(len(manifest["settings"]), 24)
        self.assertEqual(
            {(e["group"], e["key"]): e["value"] for e in manifest["settings"]},
            EXPECTED_SETTINGS,
        )
        self.assertTrue(all(e["configFile"] == "dolphinrc" for e in manifest["settings"]))
        actual_sources = {
            path.relative_to(SOURCE_DIR).as_posix()
            for path in SOURCE_DIR.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        self.assertEqual(
            actual_sources,
            {"manifest.json", *(entry["source"] for entry in manifest["files"])},
        )
        for entry in manifest["files"]:
            path = SOURCE_DIR / entry["source"]
            self.assertTrue(path.is_file())
            self.assertFalse(path.is_symlink())
            self.assertEqual(path.stat().st_size, entry["size"])
            self.assertEqual(sha256_file(path), entry["sha256"])
            self.assertEqual(entry["origin"], "original-dark-forest-project-asset")
            self.assertEqual(entry["license"], "MIT")
            self.assertTrue(entry["licenseEvidence"])
        config_entry = next(
            e for e in manifest["files"] if e["target"] == QSS_TARGET
        )
        self.assertEqual(config_entry["root"], "config")
        data_entry = next(
            e for e in manifest["files"] if e["target"] == ICON_TARGET
        )
        self.assertNotIn("root", data_entry)

        prerequisites = manifest["prerequisites"]
        self.assertEqual(len(prerequisites), 1)
        dolphin = prerequisites[0]
        self.assertEqual(dolphin["id"], "dolphin-application")
        self.assertEqual(dolphin["package"], "dolphin")
        self.assertEqual(dolphin["kind"], "external-application")
        self.assertEqual(dolphin["license"], "LGPL-2.0-or-later")
        self.assertFalse(dolphin["bundled"])
        self.assertFalse(dolphin["managedAssets"])
        self.assertNotEqual(dolphin["license"], "MIT")

        # QSS is original and only uses Forest palette token colors.
        qss = QSS_SOURCE.read_text(encoding="utf-8")
        self.assertIn("Dark Forest", qss)
        self.assertIn("no global theme is changed", qss)
        self.assertNotIn("url(", qss)
        self.assertNotIn("@import", qss)
        palette = json.loads(PALETTE_PATH.read_text(encoding="utf-8"))
        tokens = {value.lower() for value in palette["tokens"].values()}
        hex_colors = {match.lower() for match in re.findall(r"#[0-9a-fA-F]{6}", qss)}
        self.assertTrue(hex_colors)
        self.assertTrue(hex_colors.issubset(tokens), hex_colors - tokens)
        for r, g, b in re.findall(r"rgba\(\s*(\d+),\s*(\d+),\s*(\d+),", qss):
            rgb_hex = f"#{int(r):02x}{int(g):02x}{int(b):02x}"
            self.assertIn(rgb_hex, tokens, rgb_hex)

        # No personal configuration copies, bookmarks, session data, or
        # third-party assets may appear in the Dolphin resource tree.
        forbidden_names = {
            "dolphinrc", "dolphinstaterc", "dolphinui.rc",
            "user-places.xbel", "mimeapps.list", "kdeglobals",
            "plasma-org.kde.plasma.desktop-appletsrc",
        }
        for path in SOURCE_DIR.rglob("*"):
            if path.is_file():
                self.assertNotIn(path.name, forbidden_names)
                self.assertNotEqual(path.suffix.lower(), ".png")
        icon = ICON_SOURCE.read_text(encoding="utf-8")
        self.assertIn("<svg", icon)
        self.assertNotIn("http://", icon.replace("http://www.w3.org/2000/svg", ""))

        for path in (
            REPO / "tools/desksetup/domains/dolphin.py",
            REPO / "tools/desksetup/managed_resources.py",
            REPO / "tests/dolphin/test_dolphin.py",
        ):
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:6])
            self.assertIn("SPDX-License-Identifier: MIT", head)
            self.assertIn("Copyright (c) 2026 NeonMC23", head)

    def test_02_global_cli_five_domain_status_and_registration(self):
        registry = builtin_registry()
        self.assertEqual(registry.ids(), ("topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"))
        dolphin = registry.require("dolphin")
        self.assertEqual(
            list(dolphin.descriptor.capabilities),
            ["status", "build", "validate", "install", "update", "backup", "verify", "restore", "recover"],
        )
        self.assertEqual(
            dolphin.descriptor.expected_environment, "Linux + KDE Plasma 6 + Dolphin"
        )
        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-multi-") as tmp:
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
            dolphin_payload = payload["domains"][2]
            self.assertEqual(dolphin_payload["id"], "dolphin")
            self.assertEqual(
                [item["id"] for item in dolphin_payload["details"]["externalPrerequisites"]],
                ["dolphin-application"],
            )
            self.assertFalse(dolphin_payload["details"]["runtimeActivationSupported"])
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
            self.assertIn("DOMAIN dolphin status=supported", human.stdout)
            self.assertIn("external_prerequisites: 1", human.stdout)

    def test_03_build_validate_and_manifest_tamper_detection(self):
        build = self.build_payload
        self.assertTrue(build["ok"])
        self.assertEqual(build["command"], "build")
        stage = build["domains"][0]["result"]["stage"]
        self.assertEqual(stage["fileCount"], 4)
        self.assertEqual(stage["settingCount"], 24)
        self.assertEqual(stage["packageDigest"], self.stage_digest)
        self.assertEqual(
            self.stage_manifest["sourceManifest"]["sha256"], sha256_file(MANIFEST_PATH)
        )
        config_entry = next(
            e for e in self.stage_manifest["files"] if e["path"] == QSS_TARGET
        )
        self.assertEqual(config_entry["root"], "config")
        data_entry = next(
            e for e in self.stage_manifest["files"] if e["path"] == ICON_TARGET
        )
        self.assertNotIn("root", data_entry)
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

        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-tamper-") as tmp:
            root = Path(tmp)
            tampered = root / "stage"
            shutil.copytree(self.class_stage, tampered)
            damaged = tampered / "payload" / QSS_TARGET
            damaged.write_bytes(damaged.read_bytes() + b"\n/* drift */\n")
            invalid, _ = self.run_json(
                [
                    "validate",
                    "--domain", DOMAIN_ID,
                    "--stage-dir", str(tampered),
                ],
                expect=1,
            )
            self.assertFalse(invalid["ok"])
            self.assertIn("checksum", invalid["domains"][0]["error"].lower())

    def test_04_status_unmanaged_detection_and_no_side_effects(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-status-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=root / "missing-stage")
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "supported")
            for leaf in ("share", "state", "config", "missing-stage"):
                self.assertFalse((root / leaf).exists())

            config = root / "config"
            config.mkdir(parents=True)
            (config / "dolphinrc").write_text(
                "[Other]\nPersonalSetting=keep\n", encoding="utf-8"
            )
            unrelated = config / "dolphin/unrelated.txt"
            unrelated.parent.mkdir(parents=True)
            unrelated.write_text("keep\n", encoding="utf-8")
            before = snapshot_tree(root)
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "supported")
            self.assertEqual(domain["details"]["unmanagedFiles"], [])
            self.assertEqual(domain["details"]["unmanagedSettings"], [])
            self.assertEqual(snapshot_tree(root), before)

            qss = config / "dolphin/forest.qss"
            qss.write_bytes(QSS_SOURCE.read_bytes())
            icon = root / "share" / ICON_TARGET
            icon.parent.mkdir(parents=True)
            icon.write_bytes(ICON_SOURCE.read_bytes())
            (config / "dolphinrc").write_text(
                "[IconsMode]\nIconSize=99\n[Other]\nPersonalSetting=keep\n",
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
                set(domain["details"]["unmanagedFiles"]),
                {QSS_TARGET, ICON_TARGET},
            )
            self.assertIn(
                "dolphinrc [IconsMode] IconSize",
                domain["details"]["unmanagedSettings"],
            )
            self.assertEqual(snapshot_tree(root), before)

    def test_05_dry_run_conflicts_adoption_and_preinstall_restore(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-adopt-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=self.class_stage)
            config = root / "config"
            qss_target = config / QSS_TARGET
            qss_target.parent.mkdir(parents=True)
            original_qss = b"/* user qss before adoption */\n"
            qss_target.write_bytes(original_qss)
            icon_target = root / "share" / ICON_TARGET
            icon_target.parent.mkdir(parents=True)
            original_icon = b"<svg xmlns='http://www.w3.org/2000/svg'/>\n"
            icon_target.write_bytes(original_icon)
            (config / "dolphinrc").write_text(
                "[IconsMode]\nIconSize=99\n[Other]\nKeep=yes\n",
                encoding="utf-8",
            )
            unrelated = config / "dolphin/unrelated.txt"
            unrelated.write_text("keep\n", encoding="utf-8")
            unrelated_hash = sha256_file(unrelated)
            before = snapshot_tree(root)

            dry, _ = self.run_json([
                "install", *args, "--dry-run", "--use-existing-stage"
            ])
            self.assertTrue(dry["ok"])
            result = dry["domains"][0]["result"]
            self.assertEqual(
                set(result["changes"]["conflict"]),
                {QSS_TARGET, ICON_TARGET, "dolphinrc [IconsMode] IconSize"},
            )
            self.assertEqual(len(result["changes"]["conflict"]), 3)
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
            adopted_result = adopted["domains"][0]["result"]
            self.assertTrue(adopted_result["verification"]["ok"])
            self.assertEqual(adopted_result["verification"]["checkedFiles"], 4)
            self.assertEqual(adopted_result["verification"]["checkedSettings"], 24)
            self.assertEqual(sha256_file(qss_target), sha256_file(QSS_SOURCE))
            self.assertEqual(sha256_file(icon_target), sha256_file(ICON_SOURCE))
            self.assertEqual(sha256_file(unrelated), unrelated_hash)
            updated_rc = (config / "dolphinrc").read_text(encoding="utf-8")
            self.assertIn("IconSize=22", updated_rc)
            self.assertIn("[Other]\nKeep=yes", updated_rc)

            status, _ = self.run_json(["status", *args])
            self.assertEqual(status["domains"][0]["status"], "installed")
            state_dir = root / "state/dolphin"
            backups = [
                path for path in (state_dir / "backups").iterdir()
                if path.is_dir() and not path.name.startswith(".")
            ]
            self.assertEqual(len(backups), 1)
            backup_manifest = json.loads(
                (backups[0] / "BACKUP_MANIFEST.json").read_text(encoding="utf-8")
            )
            entries = {entry["id"]: entry for entry in backup_manifest["entries"]}
            self.assertEqual(len(entries), 28)
            self.assertEqual(entries[QSS_TARGET]["origin"], "adopted-existing")
            self.assertEqual(entries[QSS_TARGET]["root"], "config")
            self.assertEqual(entries[QSS_TARGET]["sha256"], hashlib.sha256(original_qss).hexdigest())
            self.assertEqual(entries[ICON_TARGET]["origin"], "adopted-existing")
            self.assertNotIn("root", entries[ICON_TARGET])
            setting_entry = entries["dolphinrc [IconsMode] IconSize"]
            self.assertEqual(setting_entry["origin"], "adopted-existing")
            self.assertEqual(setting_entry["value"], "99")

            base_args = self.isolated_args(root)
            restored, _ = self.run_json([
                "restore", *base_args, "--backup", str(backups[0])
            ])
            self.assertTrue(restored["ok"])
            self.assertEqual(qss_target.read_bytes(), original_qss)
            self.assertEqual(icon_target.read_bytes(), original_icon)
            restored_rc = (config / "dolphinrc").read_text(encoding="utf-8")
            self.assertIn("IconSize=99", restored_rc)
            self.assertNotIn("IconSize=22", restored_rc)
            self.assertIn("Keep=yes", restored_rc)
            self.assertEqual(sha256_file(unrelated), unrelated_hash)
            self.assertFalse((state_dir / "installation.json").exists())
            status_after, _ = self.run_json(["status", *args])
            self.assertEqual(status_after["domains"][0]["status"], "unmanaged")

    def test_06_install_backup_verify_restore_and_preservation(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-lifecycle-") as tmp:
            root = Path(tmp)
            base_args = self.isolated_args(root)
            stage_args = self.isolated_args(root, stage=self.class_stage)
            args = stage_args
            config = root / "config"
            config.mkdir(parents=True)
            (config / "dolphinrc").write_text(
                "# user comment\n[Other]\nPersonalSetting=keep\n",
                encoding="utf-8",
            )
            unrelated = config / "dolphin/unrelated.txt"
            unrelated.parent.mkdir(parents=True)
            unrelated.write_text("keep\n", encoding="utf-8")
            unrelated_hash = sha256_file(unrelated)

            installed, _ = self.run_json(["install", *args, "--use-existing-stage"])
            self.assertTrue(installed["ok"])
            result = installed["domains"][0]["result"]
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(result["verification"]["checkedFiles"], 4)
            self.assertEqual(result["verification"]["checkedSettings"], 24)
            qss_target = config / QSS_TARGET
            icon_target = root / "share" / ICON_TARGET
            self.assertEqual(sha256_file(qss_target), sha256_file(QSS_SOURCE))
            self.assertEqual(sha256_file(icon_target), sha256_file(ICON_SOURCE))
            rc_text = (config / "dolphinrc").read_text(encoding="utf-8")
            self.assertIn("# user comment", rc_text)
            self.assertIn("PersonalSetting=keep", rc_text)
            for (group, key), value in EXPECTED_SETTINGS.items():
                self.assertIn(f"{key}={value}", rc_text)
            # Spot-check section placement.
            self.assertIn("[IconsMode]", rc_text)
            self.assertIn("MaximumTextLines=2", rc_text)
            self.assertIn("[PlacesPanel]", rc_text)
            self.assertEqual(sha256_file(unrelated), unrelated_hash)

            status, _ = self.run_json(["status", *args])
            domain = status["domains"][0]
            self.assertEqual(domain["status"], "installed")
            self.assertEqual(domain["details"]["managedFiles"], 4)
            self.assertEqual(domain["details"]["managedSettings"], 24)
            self.assertTrue(domain["details"]["verification"]["ok"])
            self.assertFalse(domain["details"]["runtimeActivationSupported"])
            self.assertEqual(
                domain["details"]["externalPrerequisites"][0]["package"], "dolphin"
            )
            human_status = self.run_cli(["status", *args])
            self.assertIn("config_root:", human_status.stdout)
            self.assertIn("managed_settings: 24", human_status.stdout)
            self.assertIn("external_prerequisites: 1", human_status.stdout)

            verify, _ = self.run_json(["verify", *base_args])
            self.assertTrue(verify["ok"])
            self.assertEqual(verify["domains"][0]["result"]["checkedFiles"], 4)
            self.assertEqual(verify["domains"][0]["result"]["checkedSettings"], 24)

            backup, _ = self.run_json(["backup", *base_args, "--label", "cli-dolphin-test"])
            self.assertTrue(backup["ok"])
            backup_result = backup["domains"][0]["result"]
            self.assertTrue(backup_result["verified"])
            self.assertEqual(backup_result["backup"]["entryCount"], 28)
            self.assertEqual(backup_result["backup"]["fileCount"], 4)
            self.assertEqual(backup_result["backup"]["settingCount"], 24)
            backup_dir = Path(backup_result["backup"]["destination"])
            self.assertTrue(backup_dir.name.endswith("-cli-dolphin-test"))
            self.assertEqual(
                backup_dir.parent,
                (root / "state/dolphin/backups").resolve(),
            )
            verify_backup, _ = self.run_json([
                "verify", *base_args, "--backup", str(backup_dir)
            ])
            vb_result = verify_backup["domains"][0]["result"]
            self.assertEqual(vb_result["kind"], "backup")
            self.assertTrue(vb_result["ok"])
            self.assertEqual(vb_result["fileCount"], 4)
            self.assertEqual(vb_result["settingCount"], 24)

            qss_hash = sha256_file(qss_target)
            icon_hash = sha256_file(icon_target)
            qss_target.write_bytes(qss_target.read_bytes() + b"\n/* drift */\n")
            icon_target.write_bytes(icon_target.read_bytes() + b"\n")
            (config / "dolphinrc").write_text(
                rc_text.replace("[IconsMode]\nCompactSpacing=false", "[IconsMode]\nCompactSpacing=true"),
                encoding="utf-8",
            )
            drift, _ = self.run_json(["verify", *base_args], expect=1)
            self.assertFalse(drift["ok"])
            drift_result = drift["domains"][0]["result"]
            self.assertEqual(
                {item["path"] for item in drift_result["modified"]},
                {QSS_TARGET, ICON_TARGET},
            )
            self.assertEqual(
                [item["setting"] for item in drift_result["modifiedSettings"]],
                ["dolphinrc [IconsMode] CompactSpacing"],
            )
            degraded, _ = self.run_json(["status", *stage_args])
            self.assertEqual(degraded["domains"][0]["status"], "incomplete")

            before_dry = snapshot_tree(root)
            restore_dry, _ = self.run_json([
                "restore", *base_args, "--backup", str(backup_dir), "--dry-run"
            ])
            self.assertTrue(restore_dry["ok"])
            dry_result = restore_dry["domains"][0]["result"]
            self.assertEqual(
                set(dry_result["changes"]["replace"]),
                {QSS_TARGET, ICON_TARGET, "dolphinrc [IconsMode] CompactSpacing"},
            )
            self.assertEqual(snapshot_tree(root), before_dry)
            self.assertNotEqual(sha256_file(qss_target), qss_hash)

            restore_apply, _ = self.run_json([
                "restore", *base_args, "--backup", str(backup_dir)
            ])
            self.assertTrue(restore_apply["ok"])
            self.assertTrue(restore_apply["domains"][0]["result"]["verification"]["ok"])
            self.assertEqual(sha256_file(qss_target), qss_hash)
            self.assertEqual(sha256_file(icon_target), icon_hash)
            restored_text = (config / "dolphinrc").read_text(encoding="utf-8")
            self.assertIn("CompactSpacing=false", restored_text)
            self.assertNotIn("CompactSpacing=true", restored_text)
            self.assertIn("PersonalSetting=keep", restored_text)
            self.assertEqual(sha256_file(unrelated), unrelated_hash)
            verified, _ = self.run_json(["verify", *base_args])
            self.assertTrue(verified["ok"])
            self.assertEqual(verified["domains"][0]["result"]["checkedSettings"], 24)

            before_recover = snapshot_tree(root)
            recover_dry, _ = self.run_json(["recover", *base_args, "--dry-run"])
            self.assertTrue(recover_dry["ok"])
            recover_result = recover_dry["domains"][0]["result"]
            self.assertTrue(recover_result["dryRun"])
            self.assertFalse(recover_result["recovered"])
            self.assertEqual(recover_result["status"], "nothing-to-recover")
            self.assertEqual(snapshot_tree(root), before_recover)

    def test_07_update_drift_repair_noop_and_unmanaged_preservation(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-update-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=self.class_stage)
            self.run_json(["install", *args, "--use-existing-stage"])
            config = root / "config"
            qss = config / QSS_TARGET
            icon = root / "share" / ICON_TARGET
            expected_qss = sha256_file(qss)
            expected_icon = sha256_file(icon)
            unrelated = config / "dolphin/unrelated.txt"
            unrelated.parent.mkdir(parents=True, exist_ok=True)
            unrelated.write_text("keep\n", encoding="utf-8")
            unrelated_hash = sha256_file(unrelated)
            qss.write_bytes(qss.read_bytes() + b"\n/* drift */\n")
            icon.write_bytes(icon.read_bytes() + b"\n")
            rc_path = config / "dolphinrc"
            rc_path.write_text(
                rc_path.read_text(encoding="utf-8").replace(
                    "AlwaysShowTabBar=true", "AlwaysShowTabBar=false"
                ),
                encoding="utf-8",
            )
            backups_dir = root / "state/dolphin/backups"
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
                {QSS_TARGET, ICON_TARGET, "dolphinrc [General] AlwaysShowTabBar"},
            )
            self.assertEqual(sha256_file(qss), expected_qss)
            self.assertEqual(sha256_file(icon), expected_icon)
            self.assertIn("AlwaysShowTabBar=true", rc_path.read_text(encoding="utf-8"))
            self.assertEqual(sha256_file(unrelated), unrelated_hash)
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
        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-rollback-") as tmp:
            root = Path(tmp)
            request = OperationRequest(
                command="install",
                target_root=root / "share",
                state_root=root / "state",
                config_root=root / "config",
                stage_dir=self.class_stage,
                use_existing_stage=True,
            )
            adapter = DolphinDomain()
            with mock.patch.object(
                resources,
                "make_installation_metadata",
                side_effect=resources.ResourceLifecycleError("simulated deploy failure"),
            ):
                with self.assertRaises(DomainOperationError) as caught:
                    adapter.execute("install", request)
            self.assertIn("rollback=success", str(caught.exception))
            self.assertFalse((root / "config" / QSS_TARGET).exists())
            self.assertFalse((root / "share" / ICON_TARGET).exists())
            self.assertFalse((root / "config/dolphinrc").exists())
            self.assertFalse((root / "state/dolphin/installation.json").exists())
            self.assertEqual(
                resources.pending_transactions(root / "state/dolphin"), []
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
            state_dir = root / "state/dolphin"
            installation = resources.load_installation(state_dir, DOMAIN_ID)
            backup_manifest, backup_dir = resources.create_backup(
                root / "share",
                root / "config",
                state_dir,
                domain_id=DOMAIN_ID,
                previous_installation=installation,
                files=installation["files"],
                settings=installation["settings"],
                owned_directories=installation["ownedDirectories"],
                label="simulated-interrupted",
            )
            qss = root / "config" / QSS_TARGET
            icon = root / "share" / ICON_TARGET
            qss.write_bytes(qss.read_bytes() + b"\n/* interrupted */\n")
            icon.write_bytes(icon.read_bytes() + b"\n")
            rc_path = root / "config/dolphinrc"
            rc_path.write_text(
                rc_path.read_text(encoding="utf-8").replace(
                    "ShowToolTips=true", "ShowToolTips=false"
                ),
                encoding="utf-8",
            )
            tx_dir = state_dir / "transactions"
            tx_dir.mkdir(parents=True, exist_ok=True)
            journal = {
                "schemaVersion": 1,
                "id": "desksetup-managed-resources-transaction",
                "domain": DOMAIN_ID,
                "transactionId": "simulated-dolphin-txn",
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
            (tx_dir / "simulated-dolphin-txn.json").write_text(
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
                {QSS_TARGET, ICON_TARGET, "dolphinrc [General] ShowToolTips"},
            )
            self.assertEqual(snapshot_tree(root), before)

            recovered, _ = self.run_json(["recover", *args])
            self.assertTrue(recovered["ok"])
            self.assertTrue(recovered["domains"][0]["result"]["recovered"])
            self.assertEqual(
                recovered["domains"][0]["result"]["transactionId"],
                "simulated-dolphin-txn",
            )
            self.assertFalse((tx_dir / "simulated-dolphin-txn.json").exists())
            verified, _ = self.run_json(["verify", *args])
            self.assertTrue(verified["ok"])
            self.assertIn("ShowToolTips=true", rc_path.read_text(encoding="utf-8"))
            after, _ = self.run_json(["status", *args])
            self.assertEqual(after["domains"][0]["status"], "installed")
            self.assertFalse(after["domains"][0]["details"]["pendingRecovery"])

    def test_10_documentation_and_cli_invariants(self):
        doc = (REPO / "docs/dolphin.md").read_text(encoding="utf-8")
        cli_doc = (REPO / "docs/cli.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        migration = (REPO / "docs/migration.md").read_text(encoding="utf-8")
        required = (
            "Dolphin configuration domain implemented as the third global CLI",
            "configurations/dolphin/resources/",
            "Managed files (4)",
            "Managed Dolphin configuration keys (24)",
            "Portable QSS activation",
            "Dolphin stylesheet",
            "Dolphin launcher icon",
            "Portable QSS launcher wrapper",
            "Portable user-level Dolphin desktop entry",
            "original Dark Forest project asset",
            "LGPL-2.0-or-later",
            "bookmarks",
            "dolphinui.rc",
            "org.kde.dolphin.desktop",
            "PreviewSettings",
            "MIME associations",
            "view_properties/global",
            "user-places.xbel",
            "Deployment and manual acceptance (2026-12-26)",
            "manual acceptance evidence only",
            "./desksetup status --domain dolphin",
            "./desksetup install --domain dolphin --dry-run",
            "./desksetup restore --domain dolphin --backup <backup-dir> --dry-run",
            "./desksetup recover --domain dolphin",
            "pre-operation backup",
            "interrupted",
            "Palette-token QSS generation",
            "dolphin-activation.md",
        )
        for term in required:
            self.assertIn(term, doc)
        normalized_doc = " ".join(doc.split())
        self.assertIn(
            "deployed through the global CLI on 2026-12-26",
            normalized_doc,
        )
        self.assertIn(
            "manual acceptance evidence only",
            normalized_doc.lower(),
        )
        for key in (
            "AlwaysShowTabBar", "LockPanels", "ShowCloseButtonOnTabs",
            "ShowFullPath", "ShowFullPathInTitlebar", "ShowToolTips", "TabStyle",
            "DynamicColumnWidth", "MaxVisibleColumns", "MinColumnWidth",
            "MaximumTextWidthIndex", "RightPadding", "CompactSpacing",
            "MaximumTextLines", "TextWidthIndex", "PlacesPanel",
        ):
            self.assertIn(key, doc)
        for stale in (
            "Configuration and asset audit complete",
            "Implementation and isolated testing are in progress",
            "No live Dolphin configuration was changed during this audit",
            "implementation and isolated testing only",
            "launcher overrides with personal paths",
        ):
            self.assertNotIn(stale, doc)
        self.assertNotRegex(doc, r"/home/[A-Za-z0-9._-]+")
        self.assertNotIn("/tmp/" + "opencode", doc)
        self.assertIn("0.10.0-milestone10", cli_doc)
        self.assertIn("six fully integrated", cli_doc)
        for text in (cli_doc, readme, migration):
            self.assertIn("dolphin", text.lower())
        self.assertIn("dolphin.md", cli_doc)
        self.assertIn("docs/dolphin.md", readme)
        self.assertIn("docs/dolphin-activation.md", readme)
        self.assertIn("docs/dolphin.md", migration)
        self.assertIn("docs/dolphin-activation.md", migration)
        self.assertIn("Dolphin (`dolphin`)", cli_doc)
        self.assertIn("**Supported domains:** `topbar`, `kde-appearance`, `dolphin`, `kde-plasma`,", readme)
        self.assertIn("`dock`, and `ghostty`", readme)

    def test_09_manifest_boundaries_reject_overbroad_or_external_content(self):
        def expect_invalid(mutator):
            manifest = copy.deepcopy(self.manifest)
            mutator(manifest)
            with self.assertRaises(resources.ResourceLifecycleError):
                validate_manifest(manifest)

        expect_invalid(lambda m: m.__setitem__("license", "Apache-2.0"))
        expect_invalid(lambda m: m.__setitem__("ownedDirectories", ["dolphin"]))
        expect_invalid(lambda m: m["settings"].pop())
        expect_invalid(lambda m: m["settings"][0].__setitem__("value", "false"))
        expect_invalid(
            lambda m: m["settings"].append({
                "configFile": "dolphinrc",
                "group": "PreviewSettings",
                "key": "Plugins",
                "value": "ffmpegthumbnailer",
                "role": "unreviewed",
                "origin": "reviewed-portable-dolphin-preference",
                "license": "MIT",
            })
        )
        def file_entry(manifest, target):
            return next(
                entry for entry in manifest["files"] if entry["target"] == target
            )

        expect_invalid(lambda m: file_entry(m, QSS_TARGET).__setitem__("root", "data"))
        expect_invalid(
            lambda m: file_entry(m, ICON_TARGET).__setitem__("origin", "third-party")
        )
        expect_invalid(lambda m: m["files"].append({
            "source": "forest.qss",
            "target": "dolphinui.rc",
            "role": "overbroad",
            "origin": "original-dark-forest-project-asset",
            "license": "MIT",
            "licenseEvidence": "test",
            "sha256": "0" * 64,
            "size": 1,
        }))
        expect_invalid(lambda m: m["prerequisites"][0].__setitem__("bundled", True))
        expect_invalid(lambda m: m["prerequisites"][0].__setitem__("license", "MIT"))

        with tempfile.TemporaryDirectory(prefix="desksetup-dolphin-source-") as tmp:
            root = Path(tmp)
            source_copy = root / "resources"
            shutil.copytree(SOURCE_DIR, source_copy)
            manifest_copy = source_copy / "manifest.json"
            manifest_copy.write_text(
                json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
            )
            extra = source_copy / "user-places.xbel"
            extra.write_text("<xbel/>\n", encoding="utf-8")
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
            qss = source_copy / "forest.qss"
            qss.write_bytes(qss.read_bytes() + b"\n/* drift */\n")
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.prepare_stage(
                    source_copy,
                    manifest_copy,
                    root / "stage-drift",
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=False,
                    validator=validate_manifest,
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
