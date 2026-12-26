#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the Top Bar lifecycle workflow."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
LIFECYCLE = REPO / "tools/topbar/lifecycle.py"
BUILD_TOOL = REPO / "tools/topbar/build_stage.py"
SOURCE_DIR = REPO / "themes/dark-forest/plasma"
INVENTORY = REPO / "docs/topbar-source-inventory.json"
APPLET_IDS = (
    "org.darkforest.topbar.center",
    "org.darkforest.topbar.tray",
    "org.darkforest.topbar.workspaces",
    "org.darkforest.topbar.showdesktop",
    "org.darkforest.topbar.activewindow",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class TopbarLifecycleTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-topbar-lifecycle-")
        cls.base = Path(cls._tmp.name)
        cls.class_stage = cls.base / "class-stage"
        cls._run_build_tool([
            "stage", "--stage-dir", str(cls.class_stage),
        ])
        cls.stage_manifest = json.loads(
            (cls.class_stage / "STAGE_MANIFEST.json").read_text(encoding="utf-8")
        )

        # Build a second staging package with one original source file changed
        # so update/backup/rollback behavior can be tested independently.
        cls.source2 = cls.base / "source-stage2"
        shutil.copytree(SOURCE_DIR, cls.source2)
        cls.inventory2 = cls.base / "inventory-stage2.json"
        inv = json.loads(INVENTORY.read_text(encoding="utf-8"))
        changed_source_rels = sorted([
            "plasmoids/org.darkforest.topbar.activewindow/contents/ui/ActiveWindowFormat.js",
            "plasmoids/org.darkforest.topbar.activewindow/contents/ui/main.qml",
            "topbar/TopBarStyle.qml",
        ])
        changed_hashes = {}
        for changed_rel in changed_source_rels:
            changed_file = cls.source2 / changed_rel
            changed_file.write_text(
                changed_file.read_text(encoding="utf-8") + "\n// lifecycle update test\n",
                encoding="utf-8",
            )
            changed_hashes[changed_rel] = sha256_file(changed_file)
            for entry in inv["files"]:
                if entry["path"] == f"plasma/{changed_rel}":
                    entry["sha256"] = changed_hashes[changed_rel]
                    break
            else:
                raise RuntimeError(f"could not find stage2 inventory entry: {changed_rel}")
        cls.inventory2.write_text(json.dumps(inv, indent=2) + "\n", encoding="utf-8")
        cls.class_stage2 = cls.base / "class-stage2"
        cls._run_build_tool([
            "stage",
            "--source-dir", str(cls.source2),
            "--inventory", str(cls.inventory2),
            "--stage-dir", str(cls.class_stage2),
        ])
        cls.stage2_manifest = json.loads(
            (cls.class_stage2 / "STAGE_MANIFEST.json").read_text(encoding="utf-8")
        )
        cls.changed_rels = sorted(f"plasma/{rel}" for rel in changed_source_rels)
        cls.changed_rel = cls.changed_rels[0]
        cls.stage1_hashes = {e["path"]: e["sha256"] for e in cls.stage_manifest["files"]}
        cls.stage2_hashes = {e["path"]: e["sha256"] for e in cls.stage2_manifest["files"]}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @staticmethod
    def _env() -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return env

    @classmethod
    def _run_build_tool(cls, args: list[str]) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            [sys.executable, str(BUILD_TOOL), *args],
            cwd=str(REPO), env=cls._env(), capture_output=True, text=True, timeout=180,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"build tool failed: {proc.stdout}\n{proc.stderr}")
        return proc

    def run_raw(self, args: list[str], expect: int = 0, timeout: int = 120) -> dict:
        proc = subprocess.run(
            [sys.executable, str(LIFECYCLE), *args, "--json"],
            cwd=str(REPO), env=self._env(), capture_output=True, text=True, timeout=timeout,
        )
        self.assertEqual(proc.returncode, expect, f"args={args}\nstdout={proc.stdout}\nstderr={proc.stderr}")
        if proc.stdout.strip():
            try:
                return json.loads(proc.stdout)
            except json.JSONDecodeError as exc:
                self.fail(f"invalid JSON output for {args}: {exc}\n{proc.stdout}\n{proc.stderr}")
        self.assertEqual(proc.stderr.strip() != "", True, "expected JSON or error output")
        return {"error": proc.stderr.strip(), "returncode": proc.returncode}

    def copy_stage(self, root: Path, source: Path | None = None, name: str = "stage") -> Path:
        destination = root / name
        shutil.copytree(source or self.class_stage, destination)
        return destination

    def install(
        self,
        target: Path,
        state: Path,
        stage: Path,
        *,
        adopt: bool = False,
        dry_run: bool = False,
        expect: int = 0,
        source_dir: Path | None = None,
        inventory: Path | None = None,
    ) -> dict:
        args = [
            "install",
            "--target-root", str(target),
            "--state-dir", str(state),
            "--stage-dir", str(stage),
            "--use-existing-stage",
        ]
        if source_dir is not None:
            args += ["--source-dir", str(source_dir)]
        if inventory is not None:
            args += ["--inventory", str(inventory)]
        if adopt:
            args.append("--adopt-existing")
        if dry_run:
            args.append("--dry-run")
        return self.run_raw(args, expect=expect)

    def update(
        self,
        target: Path,
        state: Path,
        stage: Path,
        *,
        dry_run: bool = False,
        expect: int = 0,
        source_dir: Path | None = None,
        inventory: Path | None = None,
    ) -> dict:
        args = [
            "update",
            "--target-root", str(target),
            "--state-dir", str(state),
            "--stage-dir", str(stage),
            "--use-existing-stage",
        ]
        if source_dir is not None:
            args += ["--source-dir", str(source_dir)]
        if inventory is not None:
            args += ["--inventory", str(inventory)]
        if dry_run:
            args.append("--dry-run")
        return self.run_raw(args, expect=expect)

    def assert_installed_hashes(self, target: Path, hashes: dict[str, str]) -> None:
        for rel, expected in hashes.items():
            path = target / rel
            self.assertTrue(path.is_file(), f"missing deployed file {rel}")
            self.assertEqual(sha256_file(path), expected, f"checksum mismatch for {rel}")

    def test_01_build_validate_and_manifest_integrity(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-build-") as tmp:
            root = Path(tmp)
            new_stage = root / "stage"
            build = self.run_raw(["build", "--stage-dir", str(new_stage)], timeout=180)
            self.assertEqual(build["command"], "build")
            self.assertEqual(build["stage"]["fileCount"], 45)
            self.assertEqual(build["stage"]["generatedCount"], 2)
            self.assertEqual(build["stage"]["applets"], [f"plasma/plasmoids/{a}" for a in APPLET_IDS])
            validate = self.run_raw(["validate", "--stage-dir", str(new_stage)])
            self.assertEqual(validate["command"], "validate")
            self.assertEqual(validate["stage"]["packageDigest"], build["stage"]["packageDigest"])
            self.assertEqual(validate["stage"]["fileCount"], 45)

            # Corrupt staged file content: validation and dry-run install must fail.
            tampered_stage = self.copy_stage(root, name="tampered-stage")
            target_file = tampered_stage / "plasma/topbar/TopBarStyle.qml"
            data = bytearray(target_file.read_bytes())
            data[0] ^= 0xFF
            target_file.write_bytes(data)
            invalid = self.run_raw(["validate", "--stage-dir", str(tampered_stage)], expect=1)
            self.assertIn("error", invalid)
            target, state = root / "target", root / "state"
            dry = self.install(target, state, tampered_stage, dry_run=True, expect=1)
            self.assertIn("error", dry)
            self.assertFalse(target.exists())
            self.assertFalse(state.exists())

            # Corrupt manifest content digest: validation must fail.
            manifest_tampered = self.copy_stage(root, name="manifest-tampered")
            manifest_path = manifest_tampered / "STAGE_MANIFEST.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files"][0]["sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            bad_manifest = self.run_raw(["validate", "--stage-dir", str(manifest_tampered)], expect=1)
            self.assertIn("error", bad_manifest)

    def test_02_dry_run_plan_panel_integration_and_no_side_effects(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-dry-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            stage = self.copy_stage(root)
            plan = self.install(target, state, stage, dry_run=True)
            self.assertTrue(plan["dryRun"])
            self.assertFalse(plan["installation"]["managed"])
            self.assertEqual(plan["changes"]["create"], sorted(self.stage1_hashes))
            self.assertEqual(plan["changes"]["replace"], [])
            self.assertEqual(plan["changes"]["remove"], [])
            self.assertEqual(plan["changes"]["conflict"], [])
            self.assertFalse(target.exists(), "dry-run must not create target files")
            self.assertFalse(state.exists(), "dry-run must not create state or backups")
            self.assertTrue(plan["backup"]["required"])
            self.assertFalse(plan["backup"]["created"])
            self.assertIn(
                str(state.resolve() / "backups"),
                plan["backup"]["destination"],
            )
            self.assertEqual(
                [a["state"] for a in plan["currentAppletStates"]["applets"]],
                ["missing"] * len(APPLET_IDS),
            )
            self.assertEqual(plan["currentAppletStates"]["sharedStyles"]["state"], "missing")
            self.assertTrue(plan["updateRequired"])
            panel = plan["panelIntegration"]
            self.assertFalse(panel["automaticPanelEditingSupported"])
            self.assertTrue(panel["requiresExplicitUserAuthorization"])
            self.assertIn("Active Window Indicator", " ".join(panel["intendedComposition"]["left"]))
            self.assertEqual(
                panel["intendedComposition"]["center"],
                ["MONOL", "MPRIS", "Clock / Date", "Weather", "rightVisualizer"],
            )
            self.assertIn("Show Desktop", " ".join(panel["intendedComposition"]["right"]))
            self.assertGreater(len(panel["manualProcedure"]), 3)
            self.assertIn("weather coordinates and saved location labels", panel["privateStateExcluded"])
            self.assertIsNone(re.search(r"\[(?:Containments|Applets)\]\[\d+\]", json.dumps(plan)))
            self.assertIsNone(re.search(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", json.dumps(plan)))

    def test_03_install_consistency_private_state_exclusion(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-install-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            unrelated_applet = target / "plasma/plasmoids/org.kde.plasma.weather/contents/ui/main.qml"
            unrelated_applet.parent.mkdir(parents=True)
            unrelated_applet.write_text("// unrelated Plasma applet\n", encoding="utf-8")
            extra_inside_package = target / "plasma/plasmoids/org.darkforest.topbar.center/contents/ui/local-note.txt"
            extra_inside_package.parent.mkdir(parents=True)
            extra_inside_package.write_text("preserve me\n", encoding="utf-8")
            extra_shared = target / "plasma/topbar/unmanaged-note.txt"
            extra_shared.parent.mkdir(parents=True)
            extra_shared.write_text("shared preserve\n", encoding="utf-8")
            before_unrelated = sha256_file(unrelated_applet)
            before_extra = sha256_file(extra_inside_package)
            before_shared = sha256_file(extra_shared)

            stage = self.copy_stage(root)
            result = self.install(target, state, stage)
            self.assertFalse(result["dryRun"])
            self.assertFalse(result["alreadyUpToDate"])
            self.assertTrue(result["backup"]["created"])
            self.assertTrue(Path(result["backup"]["destination"]).is_dir())
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(result["changes"]["create"], sorted(self.stage1_hashes))
            self.assertEqual(result["changes"]["replace"], [])
            self.assertEqual(result["changes"]["remove"], [])
            self.assert_installed_hashes(target, self.stage1_hashes)
            self.assertEqual(
                sorted(p.relative_to(root / "state").as_posix() for p in state.rglob("*") if p.is_file() and p.name == "installation.json"),
                ["installation.json"],
            )
            installation = json.loads((state / "installation.json").read_text(encoding="utf-8"))
            self.assertEqual(installation["schemaVersion"], 1)
            self.assertEqual(installation["id"], "dark-forest-topbar-installation")
            self.assertEqual(installation["format"], "desksetup-topbar-installation")
            self.assertEqual(installation["applets"], [f"plasma/plasmoids/{a}" for a in APPLET_IDS])
            self.assertEqual(len(installation["files"]), 45)
            self.assertEqual(
                {e["path"]: e["sha256"] for e in installation["files"]},
                self.stage1_hashes,
            )
            self.assertEqual(
                installation["sourceManifest"]["manifestSha256"],
                sha256_file(self.class_stage / "STAGE_MANIFEST.json"),
            )
            self.assertEqual(sha256_file(unrelated_applet), before_unrelated)
            self.assertEqual(sha256_file(extra_inside_package), before_extra)
            self.assertEqual(sha256_file(extra_shared), before_shared)
            self.assertIn("plasma/plasmoids/org.darkforest.topbar.center/contents/ui/local-note.txt", result["preserved"])
            self.assertIn("plasma/topbar/unmanaged-note.txt", result["preserved"])
            self.assertNotIn("plasma/plasmoids/org.kde.plasma.weather/contents/ui/main.qml", result["preserved"])

            # Private/runtime state must not leak into installation or backup metadata.
            state_text = (state / "installation.json").read_text(encoding="utf-8")
            backup_manifest = Path(result["backup"]["destination"]) / "BACKUP_MANIFEST.json"
            backup_text = backup_manifest.read_text(encoding="utf-8")
            for text in (state_text, backup_text):
                self.assertNotIn("weatherLatitude", text)
                self.assertNotIn("weatherLocationName", text)
                self.assertNotIn("weatherLongitude", text)
                self.assertNotIn("[Containments]", text)
                self.assertNotIn(str(root), text)
                self.assertIsNone(re.search(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", text))
            backup = json.loads(backup_text)
            self.assertTrue(all(
                entry["path"].startswith("plasma/topbar/")
                or entry["path"].startswith("plasma/plasmoids/org.darkforest.topbar.")
                for entry in backup["entries"]
            ))

            verify = self.run_raw(["verify", "--target-root", str(target), "--state-dir", str(state)])
            self.assertTrue(verify["ok"])
            self.assertEqual(verify["checkedFiles"], 45)
            self.assertEqual(verify["okFiles"], 45)
            status = self.run_raw([
                "status", "--target-root", str(target), "--state-dir", str(state),
                "--stage-dir", str(stage),
            ])
            self.assertEqual(status["state"], "managed-ok")
            self.assertEqual(status["installation"]["fileCount"], 45)
            self.assertFalse(status["interruptedDeployment"])
            self.assertTrue(all(a["state"] == "installed" for a in status["appletStates"]["applets"]))
            self.assertEqual(status["appletStates"]["sharedStyles"]["state"], "installed")
            self.assertFalse(status["updateAvailable"])

    def test_04_existing_unmanaged_conflicts_adoption_and_rollback(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-adopt-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            conflict_rel = "plasma/plasmoids/org.darkforest.topbar.center/metadata.json"
            conflict_path = target / conflict_rel
            conflict_path.parent.mkdir(parents=True)
            original = b"{ \"unmanaged\": true }\n"
            conflict_path.write_bytes(original)
            unrelated = target / "plasma/plasmoids/org.kde.plasma.clock/metadata.json"
            unrelated.parent.mkdir(parents=True)
            unrelated.write_bytes(b"{ \"other\": true }\n")
            unrelated_hash = sha256_file(unrelated)
            stage = self.copy_stage(root)

            dry = self.install(target, state, stage, dry_run=True)
            self.assertEqual(len(dry["conflicts"]), 1)
            self.assertEqual(dry["conflicts"][0]["path"], conflict_rel)
            self.assertIn(conflict_rel, dry["changes"]["conflict"])
            self.assertFalse(dry["backup"]["required"])
            self.assertFalse(state.exists())
            self.assertEqual(conflict_path.read_bytes(), original)

            blocked = self.install(target, state, stage, expect=1)
            self.assertIn("conflicts", blocked["error"])
            self.assertEqual(conflict_path.read_bytes(), original)
            self.assertFalse(state.exists())
            self.assertFalse((state / "backups").exists())

            dry_adopt = self.install(target, state, stage, adopt=True, dry_run=True)
            self.assertEqual(dry_adopt["conflicts"], [])
            self.assertIn(conflict_rel, dry_adopt["changes"]["replace"])
            self.assertTrue(dry_adopt["backup"]["required"])
            self.assertFalse(state.exists())

            adopted = self.install(target, state, stage, adopt=True)
            self.assertTrue(adopted["backup"]["created"])
            self.assertEqual(sha256_file(conflict_path), self.stage1_hashes[conflict_rel])
            backup_dir = Path(adopted["backup"]["destination"])
            backup_manifest = json.loads((backup_dir / "BACKUP_MANIFEST.json").read_text(encoding="utf-8"))
            adopted_entry = next(e for e in backup_manifest["entries"] if e["path"] == conflict_rel)
            self.assertTrue(adopted_entry["existed"])
            self.assertEqual(adopted_entry["origin"], "adopted-existing")
            self.assertEqual((backup_dir / "payload" / conflict_rel).read_bytes(), original)
            self.assertEqual(sha256_file(unrelated), unrelated_hash)
            self.assertTrue(unrelated.is_file())

            preview = self.run_raw([
                "restore", "--backup", str(backup_dir),
                "--target-root", str(target), "--state-dir", str(state), "--dry-run",
            ])
            self.assertTrue(preview["dryRun"])
            self.assertIn(conflict_rel, preview["changes"]["replace"])
            self.assertTrue(any(
                path == "plasma/plasmoids/org.darkforest.topbar.activewindow/metadata.json"
                for path in preview["changes"]["remove"]
            ))
            self.assertEqual(sha256_file(conflict_path), self.stage1_hashes[conflict_rel])

            restored = self.run_raw([
                "restore", "--backup", str(backup_dir),
                "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertTrue(restored["verification"]["ok"])
            self.assertEqual(conflict_path.read_bytes(), original)
            self.assertFalse((target / "plasma/plasmoids/org.darkforest.topbar.activewindow").exists())
            self.assertFalse((state / "installation.json").exists())
            self.assertTrue(unrelated.is_file())

    def test_05_safe_update_and_version_differences(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-update-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            stage1 = self.copy_stage(root, name="stage1")
            installed = self.install(target, state, stage1)
            self.assertFalse(installed["alreadyUpToDate"])
            unmanaged = target / "plasma/topbar/unrelated.txt"
            unmanaged.write_text("keep\n", encoding="utf-8")

            no_install_target, no_install_state = root / "empty-target", root / "empty-state"
            stage2_for_empty = self.copy_stage(root, source=self.class_stage2, name="stage2-empty")
            missing = self.update(
                no_install_target, no_install_state, stage2_for_empty,
                expect=1, source_dir=self.source2, inventory=self.inventory2,
            )
            self.assertIn("no managed Top Bar installation", missing["error"])

            stage2 = self.copy_stage(root, source=self.class_stage2, name="stage2")
            dry = self.update(
                target, state, stage2, dry_run=True,
                source_dir=self.source2, inventory=self.inventory2,
            )
            self.assertTrue(dry["dryRun"])
            self.assertEqual(dry["changes"]["replace"], self.changed_rels)
            self.assertEqual(dry["changes"]["create"], [])
            self.assertEqual(dry["changes"]["remove"], [])
            self.assertTrue(dry["backup"]["required"])
            self.assertNotEqual(dry["installation"]["packageDigest"], dry["packageDigest"])
            self.assertEqual(sha256_file(target / self.changed_rel), self.stage1_hashes[self.changed_rel])

            updated = self.update(
                target, state, stage2,
                source_dir=self.source2, inventory=self.inventory2,
            )
            self.assertFalse(updated["alreadyUpToDate"])
            self.assertTrue(updated["backup"]["created"])
            self.assertTrue(updated["verification"]["ok"])
            self.assertEqual(updated["changes"]["replace"], self.changed_rels)
            self.assert_installed_hashes(target, self.stage2_hashes)
            self.assertEqual(sha256_file(unmanaged), sha256_bytes(b"keep\n"))
            backup_dir = Path(updated["backup"]["destination"])
            backup_manifest = json.loads((backup_dir / "BACKUP_MANIFEST.json").read_text(encoding="utf-8"))
            previous_changed = next(e for e in backup_manifest["entries"] if e["path"] == self.changed_rel)
            self.assertEqual(previous_changed["sha256"], self.stage1_hashes[self.changed_rel])
            self.assertEqual(backup_manifest["packageDigest"], installed["packageDigest"])

            # Repeating update with same stage is a no-op and creates no extra backup.
            backup_count_before = len(list((state / "backups").iterdir()))
            repeated = self.update(
                target, state, stage2,
                source_dir=self.source2, inventory=self.inventory2,
            )
            self.assertTrue(repeated["alreadyUpToDate"])
            self.assertFalse(repeated["backup"]["required"])
            self.assertEqual(len(list((state / "backups").iterdir())), backup_count_before)

            restored = self.run_raw([
                "restore", "--backup", str(backup_dir),
                "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertTrue(restored["verification"]["ok"])
            self.assert_installed_hashes(target, self.stage1_hashes)
            self.assertTrue(unmanaged.is_file())

    def test_06_backup_integrity_and_incompatible_backup_rejection(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-backup-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            stage = self.copy_stage(root)
            self.install(target, state, stage)
            backup_result = self.run_raw([
                "backup", "--target-root", str(target), "--state-dir", str(state), "--label", "snapshot",
            ])
            backup_dir = Path(backup_result["backup"]["destination"])
            self.assertTrue(backup_result["verified"])
            self.assertTrue(backup_dir.is_dir())
            manifest_path = backup_dir / "BACKUP_MANIFEST.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["schemaVersion"], 1)
            self.assertEqual(manifest["id"], "dark-forest-topbar-backup")
            self.assertEqual(manifest["format"], "desksetup-topbar-backup")
            self.assertEqual(manifest["packageDigest"], json.loads((state / "installation.json").read_text())["packageDigest"])
            self.assertEqual(len(manifest["entries"]), 45)
            self.assertTrue(all(e["existed"] and e["origin"] == "managed" for e in manifest["entries"]))
            self.assertEqual(len([p for p in (backup_dir / "payload").rglob("*") if p.is_file()]), 45)
            self.assertEqual(len(manifest["contentDigest"]), 64)
            verify_backup = self.run_raw([
                "verify", "--backup", str(backup_dir),
                "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertTrue(verify_backup["ok"])
            self.assertEqual(verify_backup["kind"], "backup")
            self.assertEqual(verify_backup["entryCount"], 45)

            # Payload tamper: verification must fail.
            payload_copy = root / "backup-payload-tamper"
            shutil.copytree(backup_dir, payload_copy)
            payload_file = payload_copy / "payload/plasma/topbar/TopBarStyle.qml"
            payload_file.write_bytes(payload_file.read_bytes() + b"\n// tamper\n")
            bad_payload = self.run_raw(["verify", "--backup", str(payload_copy)], expect=1)
            self.assertIn("error", bad_payload)
            self.assertIn("checksum", bad_payload["error"].lower())

            # Manifest content tamper: contentDigest must catch it.
            manifest_copy = root / "backup-manifest-tamper"
            shutil.copytree(backup_dir, manifest_copy)
            manifest_file = manifest_copy / "BACKUP_MANIFEST.json"
            data = json.loads(manifest_file.read_text(encoding="utf-8"))
            data["entries"][0]["size"] = int(data["entries"][0]["size"]) + 1
            manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            bad_manifest = self.run_raw(["verify", "--backup", str(manifest_copy)], expect=1)
            self.assertIn("integrity", bad_manifest["error"].lower())

            # Incompatible schema version must be rejected before target changes.
            incompatible = root / "backup-incompatible"
            shutil.copytree(backup_dir, incompatible)
            manifest_file = incompatible / "BACKUP_MANIFEST.json"
            data = json.loads(manifest_file.read_text(encoding="utf-8"))
            data["schemaVersion"] = 99
            manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            target_before = {p.relative_to(target).as_posix(): sha256_file(p) for p in target.rglob("*") if p.is_file()}
            rejected = self.run_raw([
                "restore", "--backup", str(incompatible),
                "--target-root", str(target), "--state-dir", str(state),
            ], expect=1)
            self.assertIn("incompatible", rejected["error"].lower())
            self.assertEqual(
                {p.relative_to(target).as_posix(): sha256_file(p) for p in target.rglob("*") if p.is_file()},
                target_before,
            )

            # Missing payload must be rejected too.
            missing_payload = root / "backup-missing-payload"
            shutil.copytree(backup_dir, missing_payload)
            (missing_payload / "payload/plasma/topbar/TopBarStyle.qml").unlink()
            bad_missing = self.run_raw(["verify", "--backup", str(missing_payload)], expect=1)
            self.assertIn("payload", bad_missing["error"].lower())

    def test_07_restore_preview_and_apply_preserve_unmanaged_files(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-restore-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            stage = self.copy_stage(root)
            self.install(target, state, stage)
            unmanaged = target / "plasma/topbar/user-extra.txt"
            unmanaged.write_text("unmanaged stay\n", encoding="utf-8")
            unmanaged_hash = sha256_file(unmanaged)
            backup_result = self.run_raw([
                "backup", "--target-root", str(target), "--state-dir", str(state), "--label", "restore-test",
            ])
            backup_dir = Path(backup_result["backup"]["destination"])
            self.run_raw(["verify", "--backup", str(backup_dir)])

            modified_rel = "plasma/topbar/TopBarStyle.qml"
            missing_rel = "plasma/plasmoids/org.darkforest.topbar.tray/metadata.json"
            modified_path = target / modified_rel
            missing_path = target / missing_rel
            modified_path.write_bytes(modified_path.read_bytes() + b"\n// modified\n")
            missing_path.unlink()
            modified_hash = sha256_file(modified_path)

            preview = self.run_raw([
                "restore", "--backup", str(backup_dir),
                "--target-root", str(target), "--state-dir", str(state), "--dry-run",
            ])
            self.assertTrue(preview["dryRun"])
            self.assertIn(modified_rel, preview["changes"]["replace"])
            self.assertIn(missing_rel, preview["changes"]["create"])
            self.assertIn("plasma/topbar/user-extra.txt", preview["preserved"])
            self.assertEqual(sha256_file(modified_path), modified_hash)
            self.assertFalse(missing_path.exists())

            applied = self.run_raw([
                "restore", "--backup", str(backup_dir),
                "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertFalse(applied["dryRun"])
            self.assertTrue(applied["verification"]["ok"])
            self.assertTrue(applied["selfVerification"]["ok"])
            self.assertIn(modified_rel, applied["changes"]["replace"])
            self.assertIn(missing_rel, applied["changes"]["create"])
            self.assert_installed_hashes(target, self.stage1_hashes)
            self.assertEqual(sha256_file(unmanaged), unmanaged_hash)
            verify = self.run_raw(["verify", "--target-root", str(target), "--state-dir", str(state)])
            self.assertTrue(verify["ok"])

    def _load_lifecycle_module(self):
        spec = importlib.util.spec_from_file_location("topbar_lifecycle_test_module", LIFECYCLE)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module

    def test_08_interrupted_deployment_rollback_and_recovery(self):
        lifecycle = self._load_lifecycle_module()
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-interrupt-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            stage1 = self.copy_stage(root, name="stage1")
            self.install(target, state, stage1)
            unmanaged = target / "plasma/topbar/unmanaged.txt"
            unmanaged.write_text("keep during recovery\n", encoding="utf-8")
            unmanaged_hash = sha256_file(unmanaged)
            stage2 = self.copy_stage(root, source=self.class_stage2, name="stage2")
            manifest, manifest_path = lifecycle.prepare_stage(
                stage2, self.source2, self.inventory2, use_existing=True
            )
            plan = lifecycle.plan_install(
                target, state, manifest, manifest_path,
                mode="update", adopt_existing=False, dry_run=False, stage_dir=stage2,
            )

            original_deploy = lifecycle._atomic_deploy_from_path

            # Automatic rollback on a normal deployment error.
            calls = {"count": 0}

            def failing_deploy(source, destination, expected_sha):
                if str(stage2) in str(source):
                    calls["count"] += 1
                    if calls["count"] > 1:
                        raise RuntimeError("injected deployment failure")
                return original_deploy(source, destination, expected_sha)

            lifecycle._atomic_deploy_from_path = failing_deploy
            try:
                with self.assertRaises(lifecycle.LifecycleError) as raised:
                    lifecycle.apply_install_plan(plan, manifest, manifest_path, stage2)
                self.assertIn("rollback=success", str(raised.exception))
            finally:
                lifecycle._atomic_deploy_from_path = original_deploy
            self.assert_installed_hashes(target, self.stage1_hashes)
            self.assertEqual(sha256_file(unmanaged), unmanaged_hash)
            status = self.run_raw([
                "status", "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertEqual(status["state"], "managed-ok")
            self.assertFalse(status["interruptedDeployment"])
            self.assertEqual(status["installation"]["packageDigest"], plan["installation"]["packageDigest"])

            # Hard interruption (BaseException: not caught by automatic rollback).
            calls = {"count": 0}

            def interrupting_deploy(source, destination, expected_sha):
                if str(stage2) in str(source):
                    calls["count"] += 1
                    if calls["count"] > 1:
                        raise KeyboardInterrupt("simulated hard interruption")
                return original_deploy(source, destination, expected_sha)

            lifecycle._atomic_deploy_from_path = interrupting_deploy
            try:
                with self.assertRaises(KeyboardInterrupt):
                    lifecycle.apply_install_plan(plan, manifest, manifest_path, stage2)
            finally:
                lifecycle._atomic_deploy_from_path = original_deploy
            status = self.run_raw([
                "status", "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertTrue(status["interruptedDeployment"])
            self.assertEqual(len(status["pendingTransactions"]), 1)
            self.assertEqual(status["pendingTransactions"][0]["status"], "in-progress")

            preview = self.run_raw([
                "recover", "--target-root", str(target), "--state-dir", str(state), "--dry-run",
            ])
            self.assertEqual(preview["command"], "recover")
            self.assertTrue(preview["dryRun"])
            self.assertTrue(status["interruptedDeployment"])

            recovered = self.run_raw([
                "recover", "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertTrue(recovered["recovered"])
            self.assertTrue(recovered["verification"]["ok"])
            self.assert_installed_hashes(target, self.stage1_hashes)
            self.assertEqual(sha256_file(unmanaged), unmanaged_hash)
            status_after = self.run_raw([
                "status", "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertFalse(status_after["interruptedDeployment"])
            self.assertEqual(status_after["state"], "managed-ok")
            verify = self.run_raw(["verify", "--target-root", str(target), "--state-dir", str(state)])
            self.assertTrue(verify["ok"])

    def test_09_status_verify_and_detection(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-lifecycle-status-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            empty_status = self.run_raw([
                "status", "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertEqual(empty_status["state"], "not-installed")
            self.assertFalse(empty_status["installation"]["managed"] if empty_status["installation"] else False)
            missing_verify = self.run_raw([
                "verify", "--target-root", str(target), "--state-dir", str(state),
            ], expect=1)
            self.assertIn("no managed", missing_verify["error"].lower())
            missing_backup = self.run_raw([
                "backup", "--target-root", str(target), "--state-dir", str(state),
            ], expect=1)
            self.assertIn("no managed", missing_backup["error"].lower())

            # Existing unmanaged Top Bar files are detected without adoption.
            existing_dir = target / "plasma/plasmoids/org.darkforest.topbar.center"
            existing_dir.mkdir(parents=True)
            (existing_dir / "metadata.json").write_text("{}\n", encoding="utf-8")
            detected = self.run_raw([
                "status", "--target-root", str(target), "--state-dir", str(state),
            ])
            self.assertEqual(detected["state"], "unmanaged-existing")
            self.assertIn(
                "plasma/plasmoids/org.darkforest.topbar.center/metadata.json",
                detected["unmanagedFiles"],
            )
            center_state = next(a for a in detected["appletStates"]["applets"] if a["id"] == "org.darkforest.topbar.center")
            self.assertEqual(center_state["state"], "unmanaged-present")
            self.assertIn("no managed", self.run_raw([
                "backup", "--target-root", str(target), "--state-dir", str(state),
            ], expect=1)["error"].lower())

            # Drift detection after installation.
            fresh_target, fresh_state = root / "fresh-target", root / "fresh-state"
            stage = self.copy_stage(root)
            self.install(fresh_target, fresh_state, stage)
            tampered = fresh_target / "plasma/topbar/TopBarStyle.qml"
            tampered.write_bytes(tampered.read_bytes() + b"\n// drift\n")
            (fresh_target / "plasma/plasmoids/org.darkforest.topbar.tray/metadata.json").unlink()
            drifted = self.run_raw([
                "status", "--target-root", str(fresh_target), "--state-dir", str(fresh_state),
            ])
            self.assertEqual(drifted["state"], "managed-degraded")
            self.assertFalse(drifted["verification"]["ok"])
            self.assertIn("plasma/topbar/TopBarStyle.qml", [m["path"] for m in drifted["verification"]["modified"]])
            self.assertIn("plasma/plasmoids/org.darkforest.topbar.tray/metadata.json", drifted["verification"]["missing"])
            verify_drift = self.run_raw([
                "verify", "--target-root", str(fresh_target), "--state-dir", str(fresh_state),
            ], expect=1)
            self.assertFalse(verify_drift["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
