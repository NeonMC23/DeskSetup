#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the reusable managed-resource lifecycle engine."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.desksetup import managed_resources as resources  # noqa: E402
from tools.desksetup.domains.kde_appearance import (  # noqa: E402
    DOMAIN_ID as KDE_DOMAIN_ID,
    MANIFEST_PATH as KDE_MANIFEST_PATH,
    SOURCE_DIR as KDE_SOURCE_DIR,
    validate_manifest as validate_kde_manifest,
)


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


class ManagedResourcesTests(unittest.TestCase):
    maxDiff = None

    def _make_sample(self, root: Path) -> tuple[Path, Path]:
        source = root / "source"
        (source / "assets").mkdir(parents=True)
        config_file = source / "assets/sample.conf"
        config_file.write_text("# sample config-root file\n", encoding="utf-8")
        data_file = source / "assets/sample.svg"
        data_file.write_text("<svg xmlns='http://www.w3.org/2000/svg'/>\n", encoding="utf-8")
        manifest = {
            "schemaVersion": 1,
            "id": "test-config-root-resources",
            "domain": "sample",
            "hashAlgorithm": "sha256",
            "files": [
                {
                    "source": "assets/sample.conf",
                    "target": "dolphin/sample.conf",
                    "root": "config",
                    "role": "config-root test file",
                    "origin": "test",
                    "license": "MIT",
                    "licenseEvidence": "test fixture",
                    "sha256": sha256_file(config_file),
                    "size": config_file.stat().st_size,
                },
                {
                    "source": "assets/sample.svg",
                    "target": "icons/sample.svg",
                    "role": "data-root test file",
                    "origin": "test",
                    "license": "MIT",
                    "licenseEvidence": "test fixture",
                    "sha256": sha256_file(data_file),
                    "size": data_file.stat().st_size,
                },
            ],
            "settings": [
                {
                    "configFile": "dolphinrc",
                    "group": "General",
                    "key": "Example",
                    "value": "enabled",
                }
            ],
            "ownedDirectories": [],
            "prerequisites": [],
        }
        manifest_path = source / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        return source, manifest_path

    def test_config_root_file_full_lifecycle_and_backup_restore(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-resources-") as tmp:
            root = Path(tmp)
            source, manifest_path = self._make_sample(root)
            src_manifest, src_manifest_path = resources.load_source_manifest(
                manifest_path, "sample"
            )
            resources.validate_source_tree(source, src_manifest, src_manifest_path)
            stage_dir = root / "stage"
            stage_manifest, _ = resources.prepare_stage(
                source,
                manifest_path,
                stage_dir,
                "sample",
                repo_root=REPO,
                use_existing=False,
            )
            self.assertEqual(
                stage_manifest["files"],
                [
                    {
                        "path": "dolphin/sample.conf",
                        "sha256": sha256_file(source / "assets/sample.conf"),
                        "size": (source / "assets/sample.conf").stat().st_size,
                        "root": "config",
                    },
                    {
                        "path": "icons/sample.svg",
                        "sha256": sha256_file(source / "assets/sample.svg"),
                        "size": (source / "assets/sample.svg").stat().st_size,
                    },
                ],
            )
            validate_stage = resources.validate_stage(
                stage_dir,
                source,
                manifest_path,
                "sample",
                repo_root=REPO,
            )
            self.assertEqual(validate_stage["files"], stage_manifest["files"])

            target_root = root / "share"
            config_root = root / "config"
            state_dir = root / "state/sample"
            config_root.mkdir(parents=True)
            (config_root / "dolphinrc").write_text(
                "[General]\nUnrelated=keep\n", encoding="utf-8"
            )
            (config_root / "dolphin").mkdir()
            (config_root / "dolphin/keep.txt").write_text("keep\n", encoding="utf-8")
            expected = {
                "files": stage_manifest["files"],
                "settings": stage_manifest["settings"],
                "ownedDirectories": stage_manifest["ownedDirectories"],
            }
            before = snapshot_tree(root)
            status = resources.status_report(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                domain_id="sample",
                expected_manifest=expected,
            )
            self.assertEqual(status["state"], "not-installed")
            self.assertEqual(snapshot_tree(root), before)

            config_path = config_root / "dolphin/sample.conf"
            data_path = target_root / "icons/sample.svg"
            config_path.parent.mkdir(parents=True, exist_ok=True)
            config_path.write_text("unmanaged config-root file\n", encoding="utf-8")
            status = resources.status_report(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                domain_id="sample",
                expected_manifest=expected,
            )
            self.assertEqual(status["state"], "unmanaged-existing")
            self.assertIn("dolphin/sample.conf", status["unmanagedFiles"])
            config_path.unlink()

            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=False,
                dry_run=True,
            )
            self.assertEqual(plan["changes"]["create"], ["dolphin/sample.conf", "icons/sample.svg", "dolphinrc [General] Example"])
            self.assertEqual(plan["changes"]["conflict"], [])
            after_plan = snapshot_tree(root)
            self.assertEqual(after_plan, before)

            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=False,
                dry_run=False,
            )
            result = resources.apply_install_plan(plan, stage_manifest, domain_id="sample")
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(result["verification"]["checkedFiles"], 2)
            self.assertEqual(result["verification"]["checkedSettings"], 1)
            self.assertEqual(config_path.read_text(encoding="utf-8"), "# sample config-root file\n")
            self.assertTrue(data_path.is_file())
            self.assertEqual(
                (config_root / "dolphin/keep.txt").read_text(encoding="utf-8"), "keep\n"
            )
            config_text = (config_root / "dolphinrc").read_text(encoding="utf-8")
            self.assertIn("Unrelated=keep", config_text)
            self.assertIn("Example=enabled", config_text)

            verification = resources.verify_installation_report(
                target_root, config_root, state_dir, "sample"
            )
            self.assertTrue(verification["ok"])

            installation = resources.load_installation(state_dir, "sample")
            self.assertEqual(
                installation["files"][0].get("root"), "config"
            )
            backup_manifest, backup_dir = resources.create_backup(
                target_root,
                config_root,
                state_dir,
                domain_id="sample",
                previous_installation=installation,
                files=installation["files"],
                settings=installation["settings"],
                owned_directories=[],
                label="test-backup",
            )
            self.assertEqual(len(backup_manifest["entries"]), 3)
            cloned_manifest, _ = resources.verify_backup(
                backup_dir, domain_id="sample"
            )
            file_entry = next(
                item for item in cloned_manifest["entries"]
                if item["kind"] == "file" and item["path"] == "dolphin/sample.conf"
            )
            self.assertEqual(file_entry["root"], "config")
            data_entry = next(
                item for item in cloned_manifest["entries"]
                if item["kind"] == "file" and item["path"] == "icons/sample.svg"
            )
            self.assertNotIn("root", data_entry)

            config_path.write_text("drifted\n", encoding="utf-8")
            data_path.write_text("drifted\n", encoding="utf-8")
            (config_root / "dolphinrc").write_text(
                "[General]\nUnrelated=keep\nExample=broken\n", encoding="utf-8"
            )
            drift = resources.verify_installation_report(
                target_root, config_root, state_dir, "sample"
            )
            self.assertFalse(drift["ok"])
            self.assertEqual(
                sorted(item["path"] for item in drift["modified"]),
                ["dolphin/sample.conf", "icons/sample.svg"],
            )
            self.assertEqual(
                [item["setting"] for item in drift["modifiedSettings"]],
                ["dolphinrc [General] Example"],
            )
            before_restore = snapshot_tree(root)
            dry = resources.restore_backup(
                backup_dir,
                target_root,
                config_root,
                state_dir,
                dry_run=True,
                domain_id="sample",
            )
            self.assertEqual(
                set(dry["changes"]["replace"]),
                {
                    "dolphin/sample.conf",
                    "icons/sample.svg",
                    "dolphinrc [General] Example",
                },
            )
            self.assertEqual(snapshot_tree(root), before_restore)
            applied = resources.restore_backup(
                backup_dir,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="sample",
            )
            self.assertTrue(applied["verification"]["ok"])
            self.assertTrue(
                resources.verify_installation_report(
                    target_root, config_root, state_dir, "sample"
                )["ok"]
            )
            config_text = (config_root / "dolphinrc").read_text(encoding="utf-8")
            self.assertIn("Unrelated=keep", config_text)
            self.assertIn("Example=enabled", config_text)
            self.assertNotIn("Example=broken", config_text)

    def test_managed_file_modes_install_verify_backup_and_restore(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-modes-") as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            script = source / "launch.sh"
            script.write_text("#!/bin/sh\nexec /bin/true\n", encoding="utf-8")
            script.chmod(0o755)
            manifest = {
                "schemaVersion": 1,
                "id": "test-modes",
                "domain": "sample",
                "hashAlgorithm": "sha256",
                "files": [
                    {
                        "source": "launch.sh",
                        "target": "bin/launch.sh",
                        "mode": "0755",
                        "role": "executable test script",
                        "origin": "test",
                        "license": "MIT",
                        "licenseEvidence": "test fixture",
                        "sha256": sha256_file(script),
                        "size": script.stat().st_size,
                    }
                ],
                "settings": [],
                "ownedDirectories": [],
                "prerequisites": [],
            }
            manifest_path = source / "manifest.json"
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            loaded, loaded_path = resources.load_source_manifest(
                manifest_path, "sample"
            )
            resources.validate_source_tree(source, loaded, loaded_path)
            script.chmod(0o644)
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.validate_source_tree(source, loaded, loaded_path)
            script.chmod(0o755)

            stage_dir = root / "stage"
            stage_manifest, _ = resources.prepare_stage(
                source,
                manifest_path,
                stage_dir,
                "sample",
                repo_root=REPO,
                use_existing=False,
            )
            self.assertEqual(stage_manifest["files"][0]["mode"], "0755")

            target_root = root / "share"
            config_root = root / "config"
            state_dir = root / "state/sample"
            target = target_root / "bin/launch.sh"
            target.parent.mkdir(parents=True)
            target.write_text("#!/bin/sh\necho old\n", encoding="utf-8")
            target.chmod(0o640)
            old_hash = sha256_file(target)
            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=True,
                dry_run=False,
            )
            self.assertEqual(plan["changes"]["replace"], ["bin/launch.sh"])
            result = resources.apply_install_plan(plan, stage_manifest, domain_id="sample")
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(target.stat().st_mode & 0o777, 0o755)
            preinstall_backup = Path(result["backup"]["destination"])
            backup_manifest, _ = resources.verify_backup(
                preinstall_backup, domain_id="sample"
            )
            self.assertEqual(backup_manifest["entries"][0]["mode"], "0640")
            self.assertEqual(backup_manifest["entries"][0]["sha256"], old_hash)

            installation = resources.load_installation(state_dir, "sample")
            managed_backup_manifest, managed_backup = resources.create_backup(
                target_root,
                config_root,
                state_dir,
                domain_id="sample",
                previous_installation=installation,
                files=installation["files"],
                settings=[],
                owned_directories=[],
                label="managed-mode",
            )
            self.assertEqual(managed_backup_manifest["entries"][0]["mode"], "0755")
            resources.verify_backup(managed_backup, domain_id="sample")

            target.chmod(0o644)
            drift = resources.verify_installation_report(
                target_root, config_root, state_dir, "sample"
            )
            self.assertFalse(drift["ok"])
            self.assertEqual(drift["modified"][0]["reason"], "file mode mismatch")
            update_plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="update",
                adopt_existing=False,
                dry_run=False,
            )
            self.assertEqual(update_plan["changes"]["replace"], ["bin/launch.sh"])
            resources.apply_install_plan(update_plan, stage_manifest, domain_id="sample")
            self.assertEqual(target.stat().st_mode & 0o777, 0o755)

            target.chmod(0o600)
            resources.restore_backup(
                managed_backup,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="sample",
            )
            self.assertEqual(target.stat().st_mode & 0o777, 0o755)
            restored = resources.restore_backup(
                preinstall_backup,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="sample",
            )
            self.assertTrue(restored["verification"]["ok"])
            self.assertEqual(target.stat().st_mode & 0o777, 0o640)
            self.assertEqual(sha256_file(target), old_hash)

            invalid = json.loads(manifest_path.read_text(encoding="utf-8"))
            invalid["files"][0]["mode"] = "755"
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.validate_source_manifest(invalid, "sample")

    def test_missing_config_files_restore_to_absence_and_rollback(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-missingcfg-") as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            manifest = {
                "schemaVersion": 1,
                "id": "test-missing-config",
                "domain": "sample",
                "hashAlgorithm": "sha256",
                "files": [],
                "settings": [
                    {
                        "configFile": "newrc",
                        "group": "General",
                        "key": "NewKey",
                        "value": "yes",
                    },
                    {
                        "configFile": "existingrc",
                        "group": "General",
                        "key": "Managed",
                        "value": "on",
                    },
                ],
                "ownedDirectories": [],
                "prerequisites": [],
            }
            manifest_path = source / "manifest.json"
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            stage_dir = root / "stage"
            stage_manifest, _ = resources.prepare_stage(
                source,
                manifest_path,
                stage_dir,
                "sample",
                repo_root=REPO,
                use_existing=False,
            )
            target_root = root / "share"
            config_root = root / "config"
            state_dir = root / "state/sample"
            config_root.mkdir(parents=True)
            existing = config_root / "existingrc"
            original_text = "[Other]\nKeep=yes\n"
            existing.write_text(original_text, encoding="utf-8")
            existing.chmod(0o600)
            new_file = config_root / "newrc"

            # Failure after settings apply rolls back and removes newly-created
            # config file while restoring existing file exactly.
            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=False,
                dry_run=False,
            )
            with mock.patch.object(
                resources,
                "verify_installation_or_raise",
                side_effect=resources.ResourceLifecycleError("simulated post-apply failure"),
            ):
                with self.assertRaises(resources.ResourceLifecycleError) as caught:
                    resources.apply_install_plan(plan, stage_manifest, domain_id="sample")
            self.assertIn("rollback=success", str(caught.exception))
            self.assertFalse(new_file.exists())
            self.assertEqual(existing.read_text(encoding="utf-8"), original_text)
            self.assertEqual(existing.stat().st_mode & 0o777, 0o600)
            self.assertFalse((state_dir / "installation.json").exists())

            # Clean install, then restore pre-install backup restores absence.
            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=False,
                dry_run=False,
            )
            installed = resources.apply_install_plan(plan, stage_manifest, domain_id="sample")
            self.assertTrue(installed["verification"]["ok"])
            backup_dir = Path(installed["backup"]["destination"])
            backup_manifest, _ = resources.verify_backup(backup_dir, domain_id="sample")
            config_states = {
                item["configFile"]: item for item in backup_manifest["configFiles"]
            }
            self.assertFalse(config_states["newrc"]["existed"])
            self.assertTrue(config_states["existingrc"]["existed"])
            self.assertEqual(config_states["existingrc"]["mode"], "0600")

            new_file.unlink()
            restored = resources.restore_backup(
                backup_dir,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="sample",
            )
            self.assertTrue(restored["verification"]["ok"])
            self.assertFalse(new_file.exists())
            self.assertEqual(existing.read_text(encoding="utf-8"), original_text)
            self.assertEqual(existing.stat().st_mode & 0o777, 0o600)
            self.assertFalse((state_dir / "installation.json").exists())


    def test_generated_lib_root_artifact_lifecycle(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-generated-") as tmp:
            root = Path(tmp)
            source = root / "source"
            (source / "build").mkdir(parents=True)
            input_file = source / "build/input.txt"
            input_file.write_text("build input\n", encoding="utf-8")
            manifest = {
                "schemaVersion": 1,
                "id": "test-generated-artifact",
                "domain": "generated",
                "hashAlgorithm": "sha256",
                "files": [],
                "sources": [
                    {
                        "path": "build/input.txt",
                        "sha256": sha256_file(input_file),
                        "size": input_file.stat().st_size,
                        "mode": "0644",
                    }
                ],
                "generatedFiles": [
                    {
                        "target": "plugins/sample.so",
                        "root": "lib",
                        "mode": "0755",
                    }
                ],
                "settings": [],
                "ownedDirectories": [],
                "prerequisites": [],
            }
            manifest_path = source / "manifest.json"
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            stage_dir = root / "stage"
            lib_root = root / "lib root with spaces"

            def builder(context):
                payload = context["payloadRoot"] / "plugins/sample.so"
                payload.parent.mkdir(parents=True, exist_ok=True)
                payload.write_bytes(b"generated-lib-artifact\n")
                return {"generator": "test-builder"}

            stage_manifest, _ = resources.prepare_stage(
                source,
                manifest_path,
                stage_dir,
                "generated",
                repo_root=REPO,
                use_existing=False,
                builder=builder,
                builder_context={"libRoot": lib_root},
            )
            self.assertEqual(stage_manifest["generatedFiles"], ["plugins/sample.so"])
            self.assertEqual(stage_manifest["build"], {"generator": "test-builder"})
            self.assertEqual(
                stage_manifest["files"],
                [
                    {
                        "path": "plugins/sample.so",
                        "sha256": sha256_file(stage_dir / "payload/plugins/sample.so"),
                        "size": (stage_dir / "payload/plugins/sample.so").stat().st_size,
                        "root": "lib",
                        "mode": "0755",
                    }
                ],
            )
            self.assertEqual(
                resources.package_digest(stage_manifest),
                stage_manifest["packageDigest"],
            )
            validated, _ = resources.prepare_stage(
                source,
                manifest_path,
                stage_dir,
                "generated",
                repo_root=REPO,
                use_existing=True,
            )
            self.assertEqual(validated["packageDigest"], stage_manifest["packageDigest"])

            with self.assertRaises(resources.ResourceLifecycleError):
                resources.resolve_file_path(
                    root / "share", root / "config", stage_manifest["files"][0]
                )

            target_root = root / "share"
            config_root = root / "config"
            state_dir = root / "state/generated"
            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="generated",
                mode="install",
                adopt_existing=False,
                dry_run=True,
                lib_root=lib_root,
            )
            self.assertEqual(plan["changes"]["create"], ["plugins/sample.so"])
            self.assertEqual(plan["libRoot"], str(lib_root.resolve()))
            self.assertFalse((lib_root / "plugins/sample.so").exists())
            installed = resources.apply_install_plan(
                plan, stage_manifest, domain_id="generated"
            )
            target = lib_root / "plugins/sample.so"
            self.assertEqual(target.read_bytes(), b"generated-lib-artifact\n")
            self.assertEqual(target.stat().st_mode & 0o777, 0o755)
            self.assertTrue(installed["verification"]["ok"])
            installation = resources.load_installation(state_dir, "generated")
            self.assertEqual(installation["generatedFiles"], ["plugins/sample.so"])
            self.assertEqual(installation["build"], {"generator": "test-builder"})
            self.assertTrue(
                resources.verify_installation_report(
                    target_root, config_root, state_dir, "generated", lib_root=lib_root
                )["ok"]
            )
            backup_manifest, backup_dir = resources.create_backup(
                target_root,
                config_root,
                state_dir,
                domain_id="generated",
                previous_installation=installation,
                files=installation["files"],
                settings=[],
                owned_directories=[],
                label="generated-backup",
                lib_root=lib_root,
            )
            self.assertEqual(backup_manifest["entries"][0]["root"], "lib")
            restored = resources.restore_backup(
                backup_dir,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="generated",
                lib_root=lib_root,
            )
            self.assertTrue(restored["verification"]["ok"])
            self.assertTrue(
                resources.verify_installation_report(
                    target_root, config_root, state_dir, "generated", lib_root=lib_root
                )["ok"]
            )

    def test_manifest_rejects_invalid_file_root_and_duplicate_target(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-manifest-") as tmp:
            source, manifest_path = self._make_sample(Path(tmp))
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files"][0]["root"] = "home"
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.validate_source_manifest(manifest, "sample")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files"][1]["target"] = "dolphin/sample.conf"
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.validate_source_manifest(manifest, "sample")

    def test_kde_appearance_package_digest_and_symlink_inventory(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-kde-digest-") as tmp:
            stage_manifest, _ = resources.prepare_stage(
                KDE_SOURCE_DIR,
                KDE_MANIFEST_PATH,
                Path(tmp) / "kde-stage",
                KDE_DOMAIN_ID,
                repo_root=REPO,
                use_existing=False,
                validator=validate_kde_manifest,
            )
            self.assertEqual(
                stage_manifest["packageDigest"],
                "8eead98d762a51e23f0ca00d8fe5a44011c1a606122ffe8a4b9797a421928285",
            )
            self.assertEqual(len(stage_manifest["files"]), 105)
            self.assertEqual(len(stage_manifest["symlinks"]), 76)
            self.assertTrue(all("root" not in entry for entry in stage_manifest["files"]))
            self.assertTrue(all("root" not in entry for entry in stage_manifest["symlinks"]))

    def test_static_symlink_staging_install_verify_backup_restore_and_rollback(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-symlink-") as tmp:
            root = Path(tmp)
            source = root / "source"
            (source / "theme/cursors").mkdir(parents=True)
            shape = source / "theme/cursors/shape"
            shape.write_bytes(b"xcursor-fixture\n")
            alias = source / "theme/cursors/alias"
            alias.symlink_to("shape")
            manifest = {
                "schemaVersion": 1,
                "id": "test-symlink-resources",
                "domain": "sample",
                "hashAlgorithm": "sha256",
                "files": [
                    {
                        "source": "theme/cursors/shape",
                        "target": "icons/Sample/cursors/shape",
                        "role": "regular fixture shape",
                        "origin": "test",
                        "license": "MIT",
                        "licenseEvidence": "test fixture",
                        "sha256": sha256_file(shape),
                        "size": shape.stat().st_size,
                    }
                ],
                "symlinks": [
                    {
                        "source": "theme/cursors/alias",
                        "target": "icons/Sample/cursors/alias",
                        "linkTarget": "shape",
                        "role": "fixture alias",
                        "origin": "test",
                        "license": "MIT",
                        "licenseEvidence": "test fixture",
                    }
                ],
                "settings": [],
                "ownedDirectories": ["icons/Sample"],
                "prerequisites": [],
            }
            manifest_path = source / "manifest.json"
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

            # Invalid symlink mappings are rejected before staging.
            for mutate in (
                lambda m: m["symlinks"][0].__setitem__("linkTarget", "missing"),
                lambda m: m["symlinks"][0].__setitem__("linkTarget", "../escape"),
                lambda m: m["symlinks"][0].__setitem__("target", "icons/Sample/cursors/shape"),
                lambda m: m["symlinks"][0].__setitem__("mode", "0644"),
            ):
                bad = json.loads(manifest_path.read_text(encoding="utf-8"))
                mutate(bad)
                with self.assertRaises(resources.ResourceLifecycleError):
                    resources.validate_source_manifest(bad, "sample")

            stage_dir = root / "stage"
            stage_manifest, stage_manifest_path = resources.prepare_stage(
                source,
                manifest_path,
                stage_dir,
                "sample",
                repo_root=REPO,
                use_existing=False,
            )
            self.assertEqual(
                stage_manifest["symlinks"],
                [{"path": "icons/Sample/cursors/alias", "linkTarget": "shape"}],
            )
            staged_alias = stage_dir / "payload/icons/Sample/cursors/alias"
            self.assertTrue(staged_alias.is_symlink())
            self.assertEqual(staged_alias.readlink().as_posix(), "shape")
            validated = resources.validate_stage(
                stage_dir,
                source,
                manifest_path,
                "sample",
                repo_root=REPO,
            )
            self.assertEqual(validated["packageDigest"], stage_manifest["packageDigest"])

            # Tampered staged symlink target is rejected.
            tampered_stage = root / "tampered-stage"
            shutil.copytree(stage_dir, tampered_stage, symlinks=True)
            tampered_alias = tampered_stage / "payload/icons/Sample/cursors/alias"
            tampered_alias.unlink()
            tampered_alias.symlink_to("other")
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.validate_stage(
                    tampered_stage,
                    source,
                    manifest_path,
                    "sample",
                    repo_root=REPO,
                )

            target_root = root / "share"
            config_root = root / "config"
            state_dir = root / "state/sample"
            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=False,
                dry_run=False,
            )
            self.assertEqual(
                plan["changes"]["create"],
                ["icons/Sample/cursors/shape", "icons/Sample/cursors/alias"],
            )
            self.assertEqual(
                sum(1 for item in plan["actions"] if item["kind"] == "symlink"), 1
            )
            installed = resources.apply_install_plan(plan, stage_manifest, domain_id="sample")
            self.assertTrue(installed["verification"]["ok"])
            self.assertEqual(installed["verification"]["checkedFiles"], 1)
            self.assertEqual(installed["verification"]["checkedSymlinks"], 1)
            self.assertEqual(installed["backup"]["symlinkCount"], 1)
            target_alias = target_root / "icons/Sample/cursors/alias"
            target_shape = target_root / "icons/Sample/cursors/shape"
            self.assertTrue(target_alias.is_symlink())
            self.assertEqual(os.readlink(target_alias), "shape")

            # Drifted symlink target is detected and repaired by update.
            target_alias.unlink()
            target_alias.symlink_to("wrong")
            drifted = resources.verify_installation_report(
                target_root, config_root, state_dir, "sample"
            )
            self.assertFalse(drifted["ok"])
            self.assertEqual(
                [item["path"] for item in drifted["modifiedSymlinks"]],
                ["icons/Sample/cursors/alias"],
            )
            update_plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="update",
                adopt_existing=False,
                dry_run=False,
            )
            self.assertEqual(
                update_plan["changes"]["replace"], ["icons/Sample/cursors/alias"]
            )
            updated = resources.apply_install_plan(
                update_plan, stage_manifest, domain_id="sample"
            )
            self.assertTrue(updated["verification"]["ok"])
            self.assertEqual(os.readlink(target_alias), "shape")

            # Managed backup/restore preserves symlink state; pre-install
            # restore removes the entire created theme tree.
            installation = resources.load_installation(state_dir, "sample")
            backup_manifest, backup_dir = resources.create_backup(
                target_root,
                config_root,
                state_dir,
                domain_id="sample",
                previous_installation=installation,
                files=installation["files"],
                symlinks=installation["symlinks"],
                settings=installation["settings"],
                owned_directories=installation["ownedDirectories"],
                label="symlink-backup",
            )
            symlink_entry = next(
                entry for entry in backup_manifest["entries"] if entry["kind"] == "symlink"
            )
            self.assertEqual(symlink_entry["linkTarget"], "shape")
            target_alias.unlink()
            target_alias.symlink_to("broken")
            restored_managed = resources.restore_backup(
                backup_dir,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="sample",
            )
            self.assertTrue(restored_managed["verification"]["ok"])
            self.assertEqual(os.readlink(target_alias), "shape")
            preinstall_backup = Path(installed["backup"]["destination"])
            restored_absence = resources.restore_backup(
                preinstall_backup,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="sample",
            )
            self.assertTrue(restored_absence["verification"]["ok"])
            self.assertFalse(target_alias.exists() or target_alias.is_symlink())
            self.assertFalse(target_shape.exists())
            self.assertFalse((state_dir / "installation.json").exists())

            # Deployment failure after symlink creation rolls back fully.
            failed_plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=False,
                dry_run=False,
            )
            with mock.patch.object(
                resources,
                "verify_installation_or_raise",
                side_effect=resources.ResourceLifecycleError("simulated symlink deploy failure"),
            ):
                with self.assertRaises(resources.ResourceLifecycleError) as caught:
                    resources.apply_install_plan(failed_plan, stage_manifest, domain_id="sample")
            self.assertIn("rollback=success", str(caught.exception))
            self.assertFalse(target_alias.exists() or target_alias.is_symlink())
            self.assertFalse(target_shape.exists())
            self.assertFalse((state_dir / "installation.json").exists())

    def test_restore_accepts_drifted_managed_file_captured_in_backup(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-managed-drift-") as tmp:
            root = Path(tmp)
            source, manifest_path = self._make_sample(root)
            target_root = root / "target"
            config_root = root / "config"
            state_dir = root / "state"
            stage_dir = root / "stage"
            stage_manifest, _ = resources.prepare_stage(
                source,
                manifest_path,
                stage_dir,
                "sample",
                repo_root=REPO,
                use_existing=False,
            )
            plan = resources.plan_install(
                target_root,
                config_root,
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id="sample",
                mode="install",
                adopt_existing=False,
                dry_run=False,
            )
            resources.apply_install_plan(plan, stage_manifest, domain_id="sample")
            installation = resources.load_installation(state_dir, "sample")
            data_target = target_root / "icons/sample.svg"
            drifted = b"<svg>externally rewritten managed content</svg>\n"
            data_target.write_bytes(drifted)
            backup_manifest, backup_dir = resources.create_backup(
                target_root,
                config_root,
                state_dir,
                domain_id="sample",
                previous_installation=installation,
                files=installation["files"],
                settings=installation["settings"],
                owned_directories=installation["ownedDirectories"],
                label="drifted-managed",
            )
            entry = next(
                item
                for item in backup_manifest["entries"]
                if item["kind"] == "file" and item["path"] == "icons/sample.svg"
            )
            self.assertEqual(entry["origin"], "managed")
            self.assertEqual(entry["sha256"], sha256_file(data_target))
            self.assertNotEqual(
                entry["sha256"],
                next(
                    item["sha256"]
                    for item in installation["files"]
                    if item["path"] == "icons/sample.svg"
                ),
            )

            data_target.write_bytes(b"<svg>later replacement</svg>\n")
            restored = resources.restore_backup(
                backup_dir,
                target_root,
                config_root,
                state_dir,
                dry_run=False,
                domain_id="sample",
            )
            self.assertTrue(restored["verification"]["ok"])
            self.assertEqual(data_target.read_bytes(), drifted)
            self.assertEqual(
                resources.load_installation(state_dir, "sample"), installation
            )
            report = resources.verify_installation_report(
                target_root, config_root, state_dir, "sample"
            )
            self.assertFalse(report["ok"])
            self.assertEqual(
                [item["path"] for item in report["modified"]],
                ["icons/sample.svg"],
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
