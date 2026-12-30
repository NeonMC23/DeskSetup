#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the KDE Appearance domain."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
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
from tools.desksetup.domains.kde_appearance import (  # noqa: E402
    DOMAIN_ID,
    EXPECTED_OWNED_DIRECTORIES,
    ICON_OVERLAY_ALIASES,
    ICON_OVERLAY_FILE_TARGETS,
    ICON_OVERLAY_IDENTIFIER,
    ICON_OVERLAY_ORIGIN,
    ICON_OVERLAY_SVGS,
    ICON_OVERLAY_SYMLINK_TARGETS,
    ICON_OVERLAY_TARGET_DIR,
    EXPECTED_SETTINGS,
    EXPECTED_SYMLINK_TARGETS,
    EXPECTED_TARGETS,
    KdeAppearanceDomain,
    CURSOR_ALIASES,
    CURSOR_ANIMATED_SHAPES,
    CURSOR_ANIMATION_FRAMES,
    CURSOR_ASSET_MD5,
    CURSOR_ASSET_SHA256,
    CURSOR_BODY_COLOR,
    CURSOR_BUILDER_PATH,
    CURSOR_FILE_TARGETS,
    CURSOR_IDENTIFIER,
    CURSOR_LICENSE,
    CURSOR_LICENSE_SHA256,
    CURSOR_ORIGIN,
    CURSOR_OUTLINE_COLOR,
    CURSOR_RELEASE,
    CURSOR_SHAPES,
    CURSOR_SIZE_PIXELS,
    CURSOR_SOURCE_COMMIT,
    CURSOR_SOURCE_CONFIG_PATHS,
    CURSOR_SOURCE_LIST_PATH,
    CURSOR_SOURCE_PATHS,
    CURSOR_SOURCE_SVG_PATHS,
    CURSOR_SOURCE_THEME_DIR,
    CURSOR_STORE_CONTENT_ID,
    CURSOR_STORE_URL,
    CURSOR_SYMLINK_TARGETS,
    CURSOR_TAG_COMMIT,
    CURSOR_TARGET_DIR,
    CURSOR_UPSTREAM,
    CURSOR_UPSTREAM_ORIGIN,
    MANIFEST_PATH,
    PLASMA_STYLE_IDENTIFIER,
    PLASMA_STYLE_RELATIVE_FILES,
    PLASMA_STYLE_TARGETS,
    PLASMA_STYLE_TARGET_DIR,
    SOURCE_DIR,
    validate_manifest,
)

CLI = REPO / "desksetup-maintenance"
THEME_ROOT = SOURCE_DIR
FILES_DIR = THEME_ROOT / "color-schemes" / "Forest.colors"
AURORAE_DIR = THEME_ROOT / "aurorae" / "DarkForest"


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


class KdeAppearanceTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-kde-tests-")
        cls.base = Path(cls._tmp.name)
        cls.class_stage = cls.base / "class-stage"
        proc = cls._run_cli_static([
            "build",
            "--domain", DOMAIN_ID,
            "--stage-dir", str(cls.class_stage),
            "--target-root", str(cls.base / "unused-target"),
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

    def test_01_manifest_inventory_ownership_and_licensing(self):
        manifest = self.manifest
        validate_manifest(manifest)
        self.assertEqual(manifest["license"], "MIT")
        self.assertEqual(manifest["domain"], DOMAIN_ID)
        self.assertEqual(
            {entry["target"] for entry in manifest["files"]}, EXPECTED_TARGETS
        )
        self.assertEqual(len(manifest["files"]), 105)
        self.assertEqual(len(manifest["symlinks"]), 76)
        self.assertEqual(
            {entry["target"] for entry in manifest["symlinks"]},
            EXPECTED_SYMLINK_TARGETS,
        )
        self.assertEqual(
            manifest["ownedDirectories"], EXPECTED_OWNED_DIRECTORIES
        )
        self.assertEqual(
            {
                (entry["configFile"], entry["group"], entry["key"]): entry["value"]
                for entry in manifest["settings"]
            },
            EXPECTED_SETTINGS,
        )
        self.assertEqual(len(manifest["settings"]), 5)
        self.assertEqual(
            next(
                entry["value"]
                for entry in manifest["settings"]
                if (entry["configFile"], entry["group"], entry["key"])
                == ("kcminputrc", "Mouse", "cursorTheme")
            ),
            CURSOR_IDENTIFIER,
        )
        self.assertEqual(
            next(
                entry["value"]
                for entry in manifest["settings"]
                if (entry["configFile"], entry["group"], entry["key"])
                == ("kdeglobals", "Icons", "Theme")
            ),
            ICON_OVERLAY_IDENTIFIER,
        )
        manifest_text = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertNotIn("Colloid-" + "dark-cursors", manifest_text)
        self.assertNotIn("colloid-" + "cursors", manifest_text)
        self.assertNotIn("colloid-" + "dark-cursors", manifest_text)

        actual_sources = {
            path.relative_to(SOURCE_DIR).as_posix()
            for path in SOURCE_DIR.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        expected_sources = {
            "manifest.json",
            *(entry["source"] for entry in manifest["files"]),
            *(entry["source"] for entry in manifest["symlinks"]),
            *(entry["path"] for entry in manifest["sources"]),
        }
        self.assertEqual(actual_sources, expected_sources)
        self.assertEqual(len(manifest["sources"]), 142)
        for entry in manifest["sources"]:
            path = SOURCE_DIR / entry["path"]
            self.assertTrue(path.is_file(), entry["path"])
            self.assertFalse(path.is_symlink(), entry["path"])
            self.assertEqual(path.stat().st_size, entry["size"])
            self.assertEqual(sha256_file(path), entry["sha256"])
            self.assertTrue(entry["role"])
            if entry["path"] in CURSOR_SOURCE_SVG_PATHS:
                expected_origin, expected_license = CURSOR_ORIGIN, CURSOR_LICENSE
            elif entry["path"] in CURSOR_SOURCE_CONFIG_PATHS or entry["path"] == CURSOR_SOURCE_LIST_PATH:
                expected_origin, expected_license = CURSOR_UPSTREAM_ORIGIN, CURSOR_LICENSE
            else:
                expected_origin, expected_license = "original-dark-forest-project-asset", "MIT"
            self.assertEqual(entry["origin"], expected_origin)
            self.assertEqual(entry["license"], expected_license)
            self.assertTrue(entry["licenseEvidence"])
        self.assertFalse((SOURCE_DIR / ("cursors/" + "M" + "3E-Graphite")).exists())
        for entry in manifest["files"]:
            path = SOURCE_DIR / entry["source"]
            self.assertTrue(path.is_file())
            self.assertFalse(path.is_symlink())
            self.assertEqual(path.stat().st_size, entry["size"])
            self.assertEqual(sha256_file(path), entry["sha256"])
            if entry["target"] in CURSOR_FILE_TARGETS:
                expected_origin, expected_license = CURSOR_ORIGIN, CURSOR_LICENSE
            elif entry["target"] in ICON_OVERLAY_FILE_TARGETS:
                if entry["target"].endswith("/index.theme"):
                    expected_origin, expected_license = "original-dark-forest-project-asset", "MIT"
                else:
                    expected_origin, expected_license = ICON_OVERLAY_ORIGIN, "GPL-3.0-or-later"
            else:
                expected_origin, expected_license = "original-dark-forest-project-asset", "MIT"
            self.assertEqual(entry["origin"], expected_origin)
            self.assertEqual(entry["license"], expected_license)
            self.assertTrue(entry["licenseEvidence"])
        for entry in manifest["symlinks"]:
            path = SOURCE_DIR / entry["source"]
            self.assertTrue(path.is_symlink())
            self.assertEqual(os.readlink(path), entry["linkTarget"])
            target = entry["target"]
            if target in ICON_OVERLAY_SYMLINK_TARGETS:
                self.assertEqual(entry["linkTarget"], ICON_OVERLAY_ALIASES[target.rsplit("/", 1)[1]])
                self.assertEqual(entry["origin"], "original-dark-forest-project-asset")
                self.assertEqual(entry["license"], "MIT")
            else:
                self.assertEqual(
                    entry["linkTarget"],
                    CURSOR_ALIASES[target.rsplit("/", 1)[1]],
                )
                self.assertEqual(entry["origin"], CURSOR_ORIGIN)
                self.assertEqual(entry["license"], CURSOR_LICENSE)
            self.assertTrue(entry["licenseEvidence"])

        aurorae_meta = json.loads(
            (AURORAE_DIR / "metadata.json").read_text(encoding="utf-8")
        )
        self.assertEqual(aurorae_meta["KPlugin"]["License"], "MIT")
        self.assertEqual(aurorae_meta["KPlugin"]["Authors"], [{"Name": "Neon"}])
        desktop_meta = (AURORAE_DIR / "metadata.desktop").read_text(encoding="utf-8")
        self.assertIn("X-KDE-PluginInfo-License=MIT", desktop_meta)
        readme = (AURORAE_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("Original, user-level KDE Plasma 6 Aurorae", readme)
        self.assertIn("no third-party theme files", readme)

        prerequisites = {item["id"]: item for item in manifest["prerequisites"]}
        self.assertEqual(
            set(prerequisites),
            {"colloid-green-everforest-dark-icons"},
        )
        for item in prerequisites.values():
            self.assertFalse(item["bundled"])
            self.assertFalse(item["managedAssets"])
            self.assertEqual(item["license"], "GPL-3.0-or-later")
            self.assertIn("Colloid-icon-theme", item["upstream"])
            self.assertNotEqual(item["license"], "MIT")

        # No external Colloid assets, full live KDE config files, wallpapers,
        # or unrelated themes may be imported into this narrow domain tree.
        forbidden_names = {
            "kdeglobals", "kwinrc", "kcminputrc",
            "plasma-org.kde.plasma.desktop-appletsrc",
            "plasmashellrc", "plasmarc", "kwinoutputconfig.json",
            "wallpaper.png",
        }
        for path in SOURCE_DIR.rglob("*"):
            rel = path.relative_to(SOURCE_DIR).as_posix()
            if path.is_file() or path.is_symlink():
                if path.name == "index.theme":
                    self.assertIn(
                        rel,
                        {
                            f"{CURSOR_SOURCE_THEME_DIR}/index.theme",
                            "icons/DarkForest-Colloid/index.theme",
                        },
                    )
                elif path.name == "plasmarc":
                    self.assertEqual(
                        rel,
                        f"{PLASMA_STYLE_TARGET_DIR}/plasmarc",
                    )
                else:
                    self.assertNotIn(path.name, forbidden_names)
                self.assertNotIn("Colloid", path.name)
                if not path.is_symlink():
                    self.assertNotIn(path.suffix.lower(), {".png", ".jpg", ".jpeg", ".webp"})

        license_files = [
            REPO / "tools/desksetup/managed_resources.py",
            REPO / "tools/desksetup/domains/kde_appearance.py",
            REPO / "tests/kde_appearance/test_kde_appearance.py",
        ]
        for path in license_files:
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:6])
            self.assertIn("SPDX-License-Identifier: MIT", head)
            self.assertIn("Copyright (c) 2026 NeonMC23", head)

    def test_02_global_cli_multi_domain_status_and_registration(self):
        registry = builtin_registry()
        self.assertEqual(registry.ids(), ("topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"))
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-multi-") as tmp:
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
            kde = payload["domains"][1]
            self.assertEqual(kde["expectedEnvironment"], "Linux + KDE Plasma 6")
            self.assertEqual(
                len(kde["details"]["externalPrerequisites"]), 1
            )
            for leaf in ("share", "state", "config", "lib"):
                self.assertFalse((root / leaf).exists())

            human, _ = self.run_json(
                ["--domain", DOMAIN_ID, "status", *self.isolated_args(root)]
            )
            self.assertEqual(human["domains"][0]["status"], "supported")

            human_proc = self.run_cli([
                "status",
                "--target-root", str(root / "share"),
                "--state-root", str(root / "state"),
                "--config-root", str(root / "config"),
            ])
            self.assertIn("DOMAIN topbar status=supported", human_proc.stdout)
            self.assertIn(
                "DOMAIN kde-appearance status=supported", human_proc.stdout
            )
            self.assertIn("external_prerequisites: 1", human_proc.stdout)

    def test_03_build_validate_and_manifest_tamper_detection(self):
        build = self.build_payload
        self.assertTrue(build["ok"])
        self.assertEqual(build["command"], "build")
        stage = build["domains"][0]["result"]["stage"]
        self.assertEqual(stage["fileCount"], 105)
        self.assertEqual(stage["symlinkCount"], 76)
        self.assertEqual(stage["settingCount"], 5)
        self.assertEqual(stage["packageDigest"], self.stage_digest)
        self.assertEqual(
            stage["sourceManifest"]["sha256"], sha256_file(MANIFEST_PATH)
        )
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

        with tempfile.TemporaryDirectory(prefix="desksetup-kde-tamper-") as tmp:
            root = Path(tmp)
            tampered_stage = root / "stage"
            shutil.copytree(self.class_stage, tampered_stage)
            damaged = tampered_stage / "payload" / "color-schemes" / "Forest.colors"
            data = bytearray(damaged.read_bytes())
            data[0] ^= 0xFF
            damaged.write_bytes(data)
            invalid, _ = self.run_json(
                [
                    "validate",
                    "--domain", DOMAIN_ID,
                    "--stage-dir", str(tampered_stage),
                ],
                expect=1,
            )
            self.assertFalse(invalid["ok"])
            self.assertIn("checksum", invalid["domains"][0]["error"].lower())

            manifest_copy = root / "manifest.json"
            manifest_copy.write_text(
                json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
            )
            modified_manifest = copy.deepcopy(self.manifest)
            modified_manifest["files"][0]["sha256"] = "0" * 64
            manifest_copy.write_text(
                json.dumps(modified_manifest, indent=2) + "\n", encoding="utf-8"
            )
            copy_source = root / "source"
            shutil.copytree(SOURCE_DIR, copy_source)
            with self.assertRaises(resources.ResourceLifecycleError):
                resources.prepare_stage(
                    copy_source,
                    manifest_copy,
                    root / "bad-stage",
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=False,
                    validator=validate_manifest,
                )

    def test_04_status_unmanaged_detection_and_no_side_effects(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-status-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=root / "missing-stage")
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "supported")
            for leaf in ("share", "state", "config", "missing-stage"):
                self.assertFalse((root / leaf).exists())

            # Unrelated KDE keys and unrelated color schemes are not owned.
            config = root / "config"
            config.mkdir(parents=True)
            (config / "kdeglobals").write_text(
                "[KDE]\nSingleClick=false\n", encoding="utf-8"
            )
            other_scheme = root / "share/color-schemes/Ant-Dark.colors"
            other_scheme.parent.mkdir(parents=True)
            other_scheme.write_text("[General]\nName=Other\n", encoding="utf-8")
            before = snapshot_tree(root)
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "supported")
            self.assertEqual(domain["details"]["unmanagedFiles"], [])
            self.assertEqual(domain["details"]["unmanagedSettings"], [])
            self.assertEqual(snapshot_tree(root), before)

            # Existing managed resources without ownership metadata are unmanaged.
            forest_target = root / "share/color-schemes/Forest.colors"
            forest_target.write_bytes(FILES_DIR.read_bytes())
            (config / "kdeglobals").write_text(
                "[General]\nColorScheme=Other\n[KDE]\nSingleClick=false\n",
                encoding="utf-8",
            )
            before = snapshot_tree(root)
            payload, _ = self.run_json(["status", *args])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "unmanaged")
            self.assertEqual(
                domain["details"]["lifecycleState"], "unmanaged-existing"
            )
            self.assertIn("color-schemes/Forest.colors", domain["details"]["unmanagedFiles"])
            self.assertIn(
                "kdeglobals [General] ColorScheme",
                domain["details"]["unmanagedSettings"],
            )
            self.assertEqual(snapshot_tree(root), before)

    def test_05_dry_run_conflicts_and_explicit_adoption(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-adopt-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=self.class_stage)
            original_file = b"# user managed before adoption\n"
            forest_target = root / "share/color-schemes/Forest.colors"
            forest_target.parent.mkdir(parents=True)
            forest_target.write_bytes(original_file)
            original_file_hash = sha256_file(forest_target)
            unmanaged_extra = root / "share/aurorae/themes/DarkForest/user-note.txt"
            unmanaged_extra.parent.mkdir(parents=True)
            unmanaged_extra.write_text("preserve me\n", encoding="utf-8")
            extra_hash = sha256_file(unmanaged_extra)
            config = root / "config"
            config.mkdir(parents=True)
            (config / "kdeglobals").write_text(
                "[General]\nColorScheme=Other\n[KDE]\nSingleClick=false\n",
                encoding="utf-8",
            )
            before = snapshot_tree(root)

            dry, _ = self.run_json([
                "install", *args, "--dry-run", "--use-existing-stage"
            ])
            self.assertTrue(dry["ok"])
            self.assertTrue(dry["dryRun"])
            result = dry["domains"][0]["result"]
            self.assertIn("color-schemes/Forest.colors", result["changes"]["conflict"])
            self.assertIn(
                "kdeglobals [General] ColorScheme",
                result["changes"]["conflict"],
            )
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
            self.assertEqual(
                sha256_file(forest_target),
                sha256_file(self.class_stage / "payload/color-schemes/Forest.colors"),
            )
            self.assertEqual(sha256_file(unmanaged_extra), extra_hash)
            new_globals = (config / "kdeglobals").read_text(encoding="utf-8")
            self.assertIn("ColorScheme=Forest", new_globals)
            self.assertIn("[KDE]\nSingleClick=false", new_globals)
            state_dir = root / "state/kde-appearance"
            self.assertTrue((state_dir / "installation.json").is_file())
            backups = [
                path for path in (state_dir / "backups").iterdir()
                if path.is_dir() and not path.name.startswith(".")
            ]
            self.assertEqual(len(backups), 1)
            manifest = json.loads(
                (backups[0] / "BACKUP_MANIFEST.json").read_text(encoding="utf-8")
            )
            entries = {entry["id"]: entry for entry in manifest["entries"]}
            file_entry = entries["color-schemes/Forest.colors"]
            self.assertEqual(file_entry["origin"], "adopted-existing")
            self.assertEqual(file_entry["sha256"], original_file_hash)
            setting_entry = entries["kdeglobals [General] ColorScheme"]
            self.assertEqual(setting_entry["origin"], "adopted-existing")
            self.assertEqual(setting_entry["value"], "Other")

            status, _ = self.run_json(["status", *args])
            self.assertEqual(status["domains"][0]["status"], "installed")
            self.assertIn(
                "aurorae/themes/DarkForest/user-note.txt",
                status["domains"][0]["details"]["unmanagedFiles"],
            )

            # Restoring the pre-install adoption backup returns the original
            # unmanaged resource states and removes other first-install files.
            base_args = self.isolated_args(root)
            preinstall_backup = backups[0]
            restored, _ = self.run_json([
                "restore", *base_args, "--backup", str(preinstall_backup)
            ])
            self.assertTrue(restored["ok"])
            self.assertEqual(forest_target.read_bytes(), original_file)
            self.assertEqual(sha256_file(unmanaged_extra), extra_hash)
            restored_globals = (config / "kdeglobals").read_text(encoding="utf-8")
            self.assertIn("ColorScheme=Other", restored_globals)
            self.assertNotIn("ColorScheme=Forest", restored_globals)
            self.assertIn("SingleClick=false", restored_globals)
            self.assertFalse(
                (root / "share/aurorae/themes/DarkForest/DarkForestrc").exists()
            )
            self.assertFalse(
                (root / "state/kde-appearance/installation.json").exists()
            )
            post_restore_status, _ = self.run_json(["status", *args])
            self.assertEqual(post_restore_status["domains"][0]["status"], "unmanaged")

    def test_06_install_backup_verify_restore_and_settings_preservation(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-lifecycle-") as tmp:
            root = Path(tmp)
            base_args = self.isolated_args(root)
            stage_args = self.isolated_args(root, stage=self.class_stage)
            args = stage_args
            config = root / "config"
            config.mkdir(parents=True)
            (config / "kdeglobals").write_text(
                "[General]\nBrowserApplication=test-browser\n"
                "[KDE]\nSingleClick=false\n",
                encoding="utf-8",
            )
            (config / "kwinrc").write_text(
                "[Windows]\nFocusPolicy=ClickToFocus\n", encoding="utf-8"
            )
            (config / "kcminputrc").write_text(
                "[Mouse]\ncursorSize=24\n", encoding="utf-8"
            )

            installed, _ = self.run_json([
                "install", *args, "--use-existing-stage"
            ])
            self.assertTrue(installed["ok"])
            install_result = installed["domains"][0]["result"]
            self.assertFalse(install_result["alreadyUpToDate"])
            self.assertTrue(install_result["verification"]["ok"])
            self.assertEqual(install_result["verification"]["checkedFiles"], 105)
            self.assertEqual(install_result["verification"]["checkedSymlinks"], 76)
            self.assertEqual(install_result["verification"]["checkedSettings"], 5)
            self.assertEqual(len(install_result["changes"]["create"]), 186)

            globals_text = (config / "kdeglobals").read_text(encoding="utf-8")
            self.assertIn("ColorScheme=Forest", globals_text)
            self.assertIn("BrowserApplication=test-browser", globals_text)
            self.assertIn("SingleClick=false", globals_text)
            self.assertIn("Theme=DarkForest-Colloid", globals_text)
            kwin_text = (config / "kwinrc").read_text(encoding="utf-8")
            self.assertIn("FocusPolicy=ClickToFocus", kwin_text)
            self.assertIn("library=org.kde.kwin.aurorae.v2", kwin_text)
            self.assertIn("theme=__aurorae__svg__DarkForest", kwin_text)
            self.assertIn(
                f"cursorTheme={CURSOR_IDENTIFIER}",
                (config / "kcminputrc").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "cursorSize=24",
                (config / "kcminputrc").read_text(encoding="utf-8"),
            )
            for entry in self.manifest["files"]:
                target = root / "share" / entry["target"]
                self.assertTrue(target.is_file(), entry["target"])
                self.assertFalse(target.is_symlink(), entry["target"])
                self.assertEqual(sha256_file(target), entry["sha256"])
            for entry in self.manifest["symlinks"]:
                target = root / "share" / entry["target"]
                self.assertTrue(target.is_symlink(), entry["target"])
                self.assertEqual(os.readlink(target), entry["linkTarget"])

            status, _ = self.run_json(["status", *args])
            domain = status["domains"][0]
            self.assertEqual(domain["status"], "installed")
            details = domain["details"]
            self.assertEqual(details["lifecycleState"], "managed-ok")
            self.assertEqual(details["managedFiles"], 105)
            self.assertEqual(details["managedSymlinks"], 76)
            self.assertEqual(details["managedSettings"], 5)
            self.assertTrue(details["verification"]["ok"])
            self.assertEqual(details["externalPrerequisites"][0]["license"], "GPL-3.0-or-later")

            human_status = self.run_cli(["status", *args])
            self.assertIn("config_root:", human_status.stdout)
            self.assertIn("managed_settings: 5", human_status.stdout)
            self.assertIn("external_prerequisites: 1", human_status.stdout)

            unmanaged = root / "share/aurorae/themes/DarkForest/unrelated.txt"
            unmanaged.write_text("keep\n", encoding="utf-8")
            unmanaged_hash = sha256_file(unmanaged)

            backup, _ = self.run_json(["backup", *base_args, "--label", "cli-kde-test"])
            self.assertTrue(backup["ok"])
            backup_result = backup["domains"][0]["result"]
            self.assertTrue(backup_result["verified"])
            self.assertEqual(backup_result["backup"]["entryCount"], 186)
            self.assertEqual(backup_result["backup"]["fileCount"], 105)
            self.assertEqual(backup_result["backup"]["symlinkCount"], 76)
            self.assertEqual(backup_result["backup"]["settingCount"], 5)
            backup_dir = Path(backup_result["backup"]["destination"])
            self.assertEqual(
                backup_dir.parent,
                (root / "state/kde-appearance/backups").resolve(),
            )
            self.assertTrue(backup_dir.name.endswith("-cli-kde-test"))

            verified_backup, _ = self.run_json([
                "verify", *base_args, "--backup", str(backup_dir)
            ])
            verify_b = verified_backup["domains"][0]["result"]
            self.assertEqual(verify_b["kind"], "backup")
            self.assertTrue(verify_b["ok"])
            self.assertEqual(verify_b["fileCount"], 105)
            self.assertEqual(verify_b["symlinkCount"], 76)
            self.assertEqual(verify_b["settingCount"], 5)

            forest_target = root / "share/color-schemes/Forest.colors"
            forest_original = sha256_file(forest_target)
            forest_target.write_bytes(forest_target.read_bytes() + b"\n# drift\n")
            (config / "kdeglobals").write_text(
                globals_text.replace("ColorScheme=Forest", "ColorScheme=Broken"),
                encoding="utf-8",
            )
            drift, _ = self.run_json(["verify", *base_args], expect=1)
            self.assertFalse(drift["ok"])
            drift_result = drift["domains"][0]["result"]
            self.assertFalse(drift_result["ok"])
            self.assertIn(
                "color-schemes/Forest.colors",
                [item["path"] for item in drift_result["modified"]],
            )
            self.assertIn(
                "kdeglobals [General] ColorScheme",
                [item["setting"] for item in drift_result["modifiedSettings"]],
            )
            degraded, _ = self.run_json(["status", *stage_args])
            self.assertEqual(degraded["domains"][0]["status"], "incomplete")
            self.assertEqual(
                degraded["domains"][0]["details"]["lifecycleState"],
                "managed-degraded",
            )

            before_dry = snapshot_tree(root)
            restore_dry, _ = self.run_json([
                "restore", *base_args, "--backup", str(backup_dir), "--dry-run"
            ])
            self.assertTrue(restore_dry["ok"])
            restore_result = restore_dry["domains"][0]["result"]
            self.assertEqual(
                set(restore_result["changes"]["replace"]),
                {
                    "color-schemes/Forest.colors",
                    "kdeglobals [General] ColorScheme",
                },
            )
            self.assertEqual(snapshot_tree(root), before_dry)
            self.assertNotEqual(sha256_file(forest_target), forest_original)

            restore_apply, _ = self.run_json([
                "restore", *base_args, "--backup", str(backup_dir)
            ])
            self.assertTrue(restore_apply["ok"])
            self.assertTrue(
                restore_apply["domains"][0]["result"]["verification"]["ok"]
            )
            self.assertEqual(sha256_file(forest_target), forest_original)
            restored_globals = (config / "kdeglobals").read_text(encoding="utf-8")
            self.assertIn("ColorScheme=Forest", restored_globals)
            self.assertNotIn("ColorScheme=Broken", restored_globals)
            self.assertIn("BrowserApplication=test-browser", restored_globals)
            self.assertIn("SingleClick=false", restored_globals)
            self.assertEqual(sha256_file(unmanaged), unmanaged_hash)
            verified, _ = self.run_json(["verify", *base_args])
            self.assertTrue(verified["ok"])
            self.assertEqual(verified["domains"][0]["result"]["checkedSettings"], 5)

            before_recover = snapshot_tree(root)
            recover_dry, _ = self.run_json(["recover", *base_args, "--dry-run"])
            self.assertTrue(recover_dry["ok"])
            recover_result = recover_dry["domains"][0]["result"]
            self.assertTrue(recover_result["dryRun"])
            self.assertFalse(recover_result["recovered"])
            self.assertEqual(recover_result["status"], "nothing-to-recover")
            self.assertEqual(snapshot_tree(root), before_recover)

    def test_07_update_drift_repair_noop_and_unmanaged_preservation(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-update-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root, stage=self.class_stage)
            self.run_json(["install", *args, "--use-existing-stage"])
            unmanaged = root / "share/aurorae/themes/DarkForest/keep.txt"
            unmanaged.write_text("keep\n", encoding="utf-8")
            unmanaged_hash = sha256_file(unmanaged)
            forest = root / "share/color-schemes/Forest.colors"
            config = root / "config"
            expected_forest = sha256_file(forest)
            forest.write_bytes(forest.read_bytes() + b"\n# drift\n")
            globals_path = config / "kdeglobals"
            globals_path.write_text(
                globals_path.read_text(encoding="utf-8").replace(
                    "ColorScheme=Forest", "ColorScheme=Drifted"
                ),
                encoding="utf-8",
            )
            backups_before = len(
                [
                    path for path in (root / "state/kde-appearance/backups").iterdir()
                    if path.is_dir() and not path.name.startswith(".")
                ]
            )
            updated, _ = self.run_json([
                "update", *args, "--use-existing-stage"
            ])
            self.assertTrue(updated["ok"])
            result = updated["domains"][0]["result"]
            self.assertFalse(result["alreadyUpToDate"])
            self.assertTrue(result["verification"]["ok"])
            self.assertIn("color-schemes/Forest.colors", result["changes"]["replace"])
            self.assertIn(
                "kdeglobals [General] ColorScheme", result["changes"]["replace"]
            )
            self.assertEqual(sha256_file(forest), expected_forest)
            self.assertIn("ColorScheme=Forest", globals_path.read_text(encoding="utf-8"))
            self.assertEqual(sha256_file(unmanaged), unmanaged_hash)
            backups_after = len(
                [
                    path for path in (root / "state/kde-appearance/backups").iterdir()
                    if path.is_dir() and not path.name.startswith(".")
                ]
            )
            self.assertEqual(backups_after, backups_before + 1)

            repeated, _ = self.run_json([
                "update", *args, "--use-existing-stage"
            ])
            self.assertTrue(repeated["ok"])
            repeated_result = repeated["domains"][0]["result"]
            self.assertTrue(repeated_result["alreadyUpToDate"])
            self.assertFalse(repeated_result["backup"]["required"])
            self.assertEqual(
                len(
                    [
                        path for path in (root / "state/kde-appearance/backups").iterdir()
                        if path.is_dir() and not path.name.startswith(".")
                    ]
                ),
                backups_after,
            )

    def test_08_automatic_rollback_and_interrupted_recovery(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-kde-rollback-") as tmp:
            root = Path(tmp)
            request = OperationRequest(
                command="install",
                target_root=root / "share",
                state_root=root / "state",
                config_root=root / "config",
                stage_dir=self.class_stage,
                use_existing_stage=True,
            )
            adapter = KdeAppearanceDomain()
            with mock.patch.object(
                resources,
                "make_installation_metadata",
                side_effect=resources.ResourceLifecycleError("simulated deploy failure"),
            ):
                with self.assertRaises(DomainOperationError) as caught:
                    adapter.execute("install", request)
            self.assertIn("rollback=success", str(caught.exception))
            self.assertFalse((root / "share/color-schemes/Forest.colors").exists())
            self.assertFalse((root / "share/icons/DarkForest-Graphite").exists())
            self.assertFalse((root / "share/icons/DarkForest-Colloid").exists())
            self.assertFalse((root / "config/kdeglobals").exists())
            self.assertFalse(
                (root / "state/kde-appearance/installation.json").exists()
            )
            self.assertEqual(
                resources.pending_transactions(root / "state/kde-appearance"), []
            )

            # Clean install, then simulate an interrupted journal and recover.
            request_clean = OperationRequest(
                command="install",
                target_root=root / "share",
                state_root=root / "state",
                config_root=root / "config",
                stage_dir=self.class_stage,
                use_existing_stage=True,
            )
            adapter.execute("install", request_clean)
            state_dir = root / "state/kde-appearance"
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
            # Make post-backup edits, then add an in-progress journal.
            forest = root / "share/color-schemes/Forest.colors"
            forest.write_bytes(forest.read_bytes() + b"\n# interrupted\n")
            globals_path = root / "config/kdeglobals"
            globals_path.write_text(
                globals_path.read_text(encoding="utf-8").replace(
                    "ColorScheme=Forest", "ColorScheme=Interrupted"
                ),
                encoding="utf-8",
            )
            tx_dir = state_dir / "transactions"
            tx_dir.mkdir(parents=True, exist_ok=True)
            journal = {
                "schemaVersion": 1,
                "id": "desksetup-managed-resources-transaction",
                "domain": DOMAIN_ID,
                "transactionId": "simulated-interrupted-txn",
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
            (tx_dir / "simulated-interrupted-txn.json").write_text(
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
            result = dry["domains"][0]["result"]
            self.assertTrue(result["dryRun"])
            self.assertFalse(result["recovered"])
            self.assertIn("color-schemes/Forest.colors", result["changes"]["replace"])
            self.assertIn(
                "kdeglobals [General] ColorScheme", result["changes"]["replace"]
            )
            self.assertEqual(snapshot_tree(root), before)

            recovered, _ = self.run_json(["recover", *args])
            self.assertTrue(recovered["ok"])
            self.assertTrue(recovered["domains"][0]["result"]["recovered"])
            self.assertEqual(
                recovered["domains"][0]["result"]["transactionId"],
                "simulated-interrupted-txn",
            )
            self.assertFalse((tx_dir / "simulated-interrupted-txn.json").exists())
            verified, _ = self.run_json(["verify", *args])
            self.assertTrue(verified["ok"])
            self.assertIn("ColorScheme=Forest", globals_path.read_text(encoding="utf-8"))
            after_status, _ = self.run_json(["status", *args])
            self.assertEqual(after_status["domains"][0]["status"], "installed")
            self.assertFalse(after_status["domains"][0]["details"]["pendingRecovery"])

    def test_12_darkforest_graphite_cursor_provenance_sources_resources_and_metadata(self):
        manifest = self.manifest
        provenance = manifest["provenance"]["bundledThirdParty"][0]
        self.assertEqual(provenance["id"], "graphite-dark-forest-cursors")
        self.assertEqual(provenance["identifier"], CURSOR_IDENTIFIER)
        self.assertEqual(provenance["storeUrl"], CURSOR_STORE_URL)
        self.assertEqual(provenance["storeContentId"], CURSOR_STORE_CONTENT_ID)
        self.assertEqual(provenance["upstream"], CURSOR_UPSTREAM)
        self.assertEqual(provenance["release"], CURSOR_RELEASE)
        self.assertEqual(provenance["tagCommit"], CURSOR_TAG_COMMIT)
        self.assertEqual(provenance["sourceCommit"], CURSOR_SOURCE_COMMIT)
        self.assertEqual(provenance["asset"], "Graphite-normal.tar.xz")
        self.assertEqual(provenance["assetMd5"], CURSOR_ASSET_MD5)
        self.assertEqual(provenance["assetSha256"], CURSOR_ASSET_SHA256)
        self.assertEqual(provenance["license"], CURSOR_LICENSE)
        self.assertEqual(provenance["licenseFile"], f"{CURSOR_SOURCE_THEME_DIR}/LICENSE")
        self.assertIn("only Graphite body #333333 and outline/detail #e0e0e0", provenance["adaptation"])
        self.assertIn("#3a3f3a", provenance["adaptation"])
        self.assertIn("#d5d8cd", provenance["adaptation"])
        self.assertTrue(provenance["importedNotices"])
        license_path = SOURCE_DIR / provenance["licenseFile"]
        license_text = license_path.read_text(encoding="utf-8")
        self.assertEqual(sha256_file(license_path), CURSOR_LICENSE_SHA256)
        self.assertTrue(license_text.startswith("GNU GENERAL PUBLIC LICENSE"))
        self.assertIn("Version 3, 29 June 2007", license_text)
        self.assertNotIn("MIT License", license_text)

        index_path = SOURCE_DIR / CURSOR_SOURCE_THEME_DIR / "index.theme"
        index_text = index_path.read_text(encoding="utf-8")
        self.assertIn("[Icon Theme]", index_text)
        self.assertIn("Name=DarkForest Graphite", index_text)
        self.assertIn("Comment=Dark Forest adapted Graphite dark cursors", index_text)
        self.assertNotIn("Inherits=", index_text)

        # Complete adapted GPL source and original build helper are bundled as
        # repo-only source inputs, not installed as runtime theme files.
        sources = {entry["path"]: entry for entry in manifest["sources"]}
        self.assertEqual(set(sources), CURSOR_SOURCE_PATHS)
        self.assertEqual(len(CURSOR_SOURCE_SVG_PATHS), 93)
        self.assertEqual(len(CURSOR_SOURCE_CONFIG_PATHS), 47)
        for path in sorted(CURSOR_SOURCE_SVG_PATHS):
            text = (SOURCE_DIR / path).read_text(encoding="utf-8")
            self.assertNotIn("#333333", text, path)
            self.assertNotIn("#e0e0e0", text, path)
            self.assertIn("#d5d8cd", text.lower(), path)
            if path.rsplit("/", 1)[1] not in {
                "not-allowed.svg", "pirate.svg", "wayland-cursor.svg",
            }:
                self.assertIn("#3a3f3a", text.lower(), path)
        pointer_config = (
            SOURCE_DIR / CURSOR_SOURCE_THEME_DIR / "source/config/pointer.cursor"
        ).read_text(encoding="utf-8").splitlines()
        self.assertEqual(
            pointer_config,
            [
                "24 15 4 x1/pointer.png",
                "30 19 5 x1_25/pointer.png",
                "36 23 6 x1_5/pointer.png",
                "48 31 9 x2/pointer.png",
            ],
        )
        for shape in sorted(CURSOR_ANIMATED_SHAPES):
            config_lines = [
                line for line in (
                    SOURCE_DIR
                    / f"{CURSOR_SOURCE_THEME_DIR}/source/config/{shape}.cursor"
                ).read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(len(config_lines), 4 * CURSOR_ANIMATION_FRAMES)
            self.assertTrue(all(line.endswith(" 30") for line in config_lines))
            for nominal in CURSOR_SIZE_PIXELS:
                self.assertEqual(
                    sum(1 for line in config_lines if line.startswith(f"{nominal} ")),
                    CURSOR_ANIMATION_FRAMES,
                )
        for shape in sorted(CURSOR_SHAPES - CURSOR_ANIMATED_SHAPES):
            config_lines = [
                line for line in (
                    SOURCE_DIR
                    / f"{CURSOR_SOURCE_THEME_DIR}/source/config/{shape}.cursor"
                ).read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(len(config_lines), 4, shape)
            self.assertTrue(all(len(line.split()) == 4 for line in config_lines), shape)
        cursor_list = (SOURCE_DIR / CURSOR_SOURCE_LIST_PATH).read_text(encoding="utf-8")
        for mapping in (
            "arrow default", "watch wait", "ew-resize size_hor", "ns-resize size_ver",
            "forbidden no-drop", "hand2 pointer", "xterm text",
        ):
            self.assertIn(mapping, cursor_list)
        builder = (SOURCE_DIR / CURSOR_BUILDER_PATH).read_text(encoding="utf-8")
        self.assertIn("rsvg-convert", builder)
        self.assertIn("encode_xcursor", builder)
        self.assertNotIn("SPDX-License-Identifier: GPL", builder)
        self.assertIn("SPDX-License-Identifier: MIT", builder)

        cursor_dir = SOURCE_DIR / CURSOR_SOURCE_THEME_DIR / "cursors"
        shapes = sorted(
            path.name for path in cursor_dir.iterdir()
            if path.is_file() and not path.is_symlink()
        )
        aliases = sorted(path.name for path in cursor_dir.iterdir() if path.is_symlink())
        self.assertEqual(set(shapes), set(CURSOR_SHAPES))
        self.assertEqual(set(aliases), set(CURSOR_ALIASES))
        self.assertEqual(len(shapes), 47)
        self.assertEqual(len(aliases), 71)
        for alias in aliases:
            self.assertEqual(os.readlink(cursor_dir / alias), CURSOR_ALIASES[alias])
            self.assertFalse(os.path.isabs(os.readlink(cursor_dir / alias)))
            resolved = cursor_dir / alias
            for _ in range(4):
                if not resolved.is_symlink():
                    break
                resolved = resolved.parent / os.readlink(resolved)
            self.assertTrue(resolved.is_file() and not resolved.is_symlink(), alias)
            self.assertIn(resolved.name, CURSOR_SHAPES, alias)
        self.assertEqual(os.readlink(cursor_dir / "circle"), "not-allowed")
        self.assertEqual(
            os.readlink(cursor_dir / "03b6e0fcb3499374a867c041f52298f0"), "circle"
        )

        expected_hotspots = {
            "default": (4, 4),
            "pointer": (15, 4),
            "text": (16, 16),
            "help": (4, 4),
            "openhand": (16, 16),
            "pencil": (4, 29),
            "draft": (4, 29),
            "not-allowed": (16, 16),
            "wait": (16, 16),
            "progress": (4, 4),
            "zoom-in": (16, 16),
            "color-picker": (12, 12),
            "top_left_corner": (5, 4),
            "right_ptr": (28, 4),
        }
        for name in shapes:
            path = cursor_dir / name
            buf = path.read_bytes()
            self.assertEqual(buf[:4], b"Xcur", name)
            header_size, version, count = struct.unpack_from("<III", buf, 4)
            self.assertEqual((header_size, version), (16, 0x10000), name)
            animated = name in CURSOR_ANIMATED_SHAPES
            per_nominal = {}
            expected_bytes = 16 + 12 * count
            for index in range(count):
                chunk_type, nominal, offset = struct.unpack_from(
                    "<III", buf, 16 + 12 * index
                )
                self.assertEqual(chunk_type, 0xFFFD0002, name)
                (
                    chunk_size,
                    ctype,
                    subtype,
                    cversion,
                    width,
                    height,
                    hot_x,
                    hot_y,
                    delay,
                ) = struct.unpack_from("<9I", buf, offset)
                self.assertEqual(
                    (chunk_size, ctype, subtype, cversion),
                    (36, 0xFFFD0002, nominal, 1),
                    name,
                )
                px = CURSOR_SIZE_PIXELS[nominal]
                self.assertEqual((width, height), (px, px), (name, nominal))
                self.assertTrue(0 <= hot_x < width and 0 <= hot_y < height, (name, nominal, hot_x, hot_y))
                self.assertEqual(delay, 30 if animated else 50, (name, nominal))
                self.assertLessEqual(offset + 36 + width * height * 4, len(buf), name)
                expected_bytes += 36 + px * px * 4
                per_nominal.setdefault(nominal, []).append((hot_x, hot_y, delay))
            self.assertEqual(expected_bytes, len(buf), name)
            self.assertEqual(set(per_nominal), set(CURSOR_SIZE_PIXELS), name)
            self.assertEqual(count, 4 * (23 if animated else 1), name)
            for nominal, rows in per_nominal.items():
                self.assertEqual(len(rows), 23 if animated else 1, (name, nominal))
                self.assertEqual(sum(delay for _, _, delay in rows), 690 if animated else 50, (name, nominal))
                self.assertEqual(len({(hot_x, hot_y) for hot_x, hot_y, _ in rows}), 1, (name, nominal))
                if nominal == 24 and name in expected_hotspots:
                    self.assertEqual(rows[0][:2], expected_hotspots[name], name)
            if name == "pointer":
                self.assertEqual(
                    {nominal: rows[0][:2] for nominal, rows in per_nominal.items()},
                    {24: (15, 4), 30: (19, 5), 36: (23, 6), 48: (31, 9)},
                )

        def opaque_colors(name: str) -> set[str]:
            buf = (cursor_dir / name).read_bytes()
            count = struct.unpack_from("<I", buf, 12)[0]
            seen = set()
            for index in range(count):
                _, nominal, offset = struct.unpack_from("<III", buf, 16 + 12 * index)
                if nominal != 24:
                    continue
                header = struct.unpack_from("<9I", buf, offset)
                width, height = header[4], header[5]
                for pixel in range(width * height):
                    value = struct.unpack_from("<I", buf, offset + 36 + pixel * 4)[0]
                    if (value >> 24) == 0xFF:
                        seen.add(
                            f"#{(value >> 16) & 0xFF:02X}{(value >> 8) & 0xFF:02X}{value & 0xFF:02X}"
                        )
                break
            return seen

        self.assertIn(CURSOR_BODY_COLOR.upper(), opaque_colors("default"))
        self.assertIn(CURSOR_OUTLINE_COLOR.upper(), opaque_colors("default"))
        self.assertIn(CURSOR_BODY_COLOR.upper(), opaque_colors("text"))
        self.assertIn(CURSOR_OUTLINE_COLOR.upper(), opaque_colors("text"))
        self.assertIn("#FFAA07", opaque_colors("help"))
        self.assertIn("#FF5555", opaque_colors("not-allowed"))
        self.assertIn("#4CAF50", opaque_colors("copy"))
        self.assertIn("#F67400", opaque_colors("wayland-cursor"))
        for name in ("default", "text", "help", "not-allowed", "copy", "zoom-in", "progress"):
            colors = opaque_colors(name)
            self.assertNotIn("#333333", colors, name)
            self.assertNotIn("#E0E0E0", colors, name)

        palette = json.loads(
            (REPO / "palettes/forest-sage/palette.json").read_text(encoding="utf-8")
        )["tokens"]

        def luminance(value: str) -> float:
            hex_value = value.lstrip("#")
            channels = [int(hex_value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            def linear(channel: float) -> float:
                return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
            red, green, blue = (linear(channel) for channel in channels)
            return 0.2126 * red + 0.7152 * green + 0.0722 * blue

        def contrast(first: str, second: str) -> float:
            high, low = sorted((luminance(first), luminance(second)), reverse=True)
            return (high + 0.05) / (low + 0.05)

        for surface_key in ("background", "surface", "surfaceRaised", "surfaceStrong"):
            self.assertGreaterEqual(
                contrast(CURSOR_OUTLINE_COLOR, palette[surface_key]), 7.0,
                f"outline contrast too low against {surface_key}",
            )
        for surface_key in ("background", "surface", "surfaceRaised"):
            self.assertGreaterEqual(
                contrast(CURSOR_BODY_COLOR, palette[surface_key]), 1.4,
                f"body contrast too low against {surface_key}",
            )
        self.assertGreaterEqual(contrast(CURSOR_OUTLINE_COLOR, CURSOR_BODY_COLOR), 7.0)
        self.assertNotIn("M" + "3E", MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_13_darkforest_colloid_overlay_icons_svg_validity_and_aliases(self):
        manifest = self.manifest
        overlay = manifest["provenance"]["derivedOverlay"]
        self.assertEqual(overlay["identifier"], ICON_OVERLAY_IDENTIFIER)
        self.assertEqual(overlay["baseTheme"], "Colloid-Green-Everforest-Dark")
        self.assertEqual(overlay["license"], "GPL-3.0-or-later")
        self.assertEqual(overlay["overrideSvgCount"], 9)
        self.assertEqual(overlay["aliasSymlinkCount"], 5)
        self.assertIn(ICON_OVERLAY_TARGET_DIR, manifest["ownedDirectories"])

        overlay_dir = SOURCE_DIR / ICON_OVERLAY_TARGET_DIR
        index_text = (overlay_dir / "index.theme").read_text(encoding="utf-8")
        self.assertIn("Name=DarkForest-Colloid", index_text)
        self.assertIn("Inherits=Colloid-Green-Everforest-Dark", index_text)
        self.assertIn("Directories=apps/scalable", index_text)
        self.assertIn("Type=Scalable", index_text)
        actual_svgs = {
            p.name for p in (overlay_dir / "apps/scalable").iterdir()
            if p.is_file() and not p.is_symlink()
        }
        actual_aliases = {
            p.name: os.readlink(p)
            for p in (overlay_dir / "apps/scalable").iterdir()
            if p.is_symlink()
        }
        self.assertEqual(actual_svgs, ICON_OVERLAY_SVGS)
        self.assertEqual(actual_aliases, ICON_OVERLAY_ALIASES)
        self.assertEqual(len(actual_svgs), 9)
        self.assertEqual(len(actual_aliases), 5)
        self.assertEqual((overlay_dir / "index.theme").stat().st_mode & 0o777, 0o644)
        for name, target in actual_aliases.items():
            self.assertEqual(os.readlink(overlay_dir / "apps/scalable" / name), target)
            self.assertFalse(os.path.isabs(target))
        for name in actual_svgs:
            path = overlay_dir / "apps/scalable" / name
            self.assertEqual(path.stat().st_mode & 0o777, 0o644)
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("#f2f2f2", text)
            self.assertEqual(text.count("#2b2f2b"), 1, name)
            self.assertNotIn('opacity=".5"', text, name)
            self.assertTrue(
                '<svg' in text and 'width="64"' in text and 'height="64"' in text,
                name,
            )
            # XML well-formedness and preserved embedded shadow asset.
            import xml.etree.ElementTree as ET

            root = ET.fromstring(text)
            tags = [el.tag.split("}")[-1] for el in root.iter()]
            self.assertIn("image", tags, name)
            self.assertIn("path", tags, name)
            self.assertNotIn("script", tags, name)

        def read(name: str) -> str:
            return (overlay_dir / "apps/scalable" / name).read_text(encoding="utf-8")

        self.assertIn('fill="gray"', read("preferences-system.svg"))
        for color in ("#ff3944", "#9a46eb", "#ffcd34", "#fff"):
            self.assertIn(f'fill="{color}"', read("firefox.svg"))
        self.assertIn('fill="#ef7527"', read("btrfs-assistant.svg"))
        self.assertIn('fill="#ffe490"', read("preferences-desktop-emoticons.svg"))
        self.assertIn('fill="#6d4aff"', read("protonvpn-gui.svg"))
        self.assertIn('fill="#24ecc6"', read("protonvpn-gui.svg"))
        self.assertIn('fill="#0192ed"', read("rustdesk.svg"))
        spectacle = read("accessories-screenshot.svg")
        self.assertIn('fill="#c5c6ba"', spectacle)
        self.assertIn('opacity=".8"', spectacle)
        self.assertNotIn('fill="#363636"', spectacle)
        volume = read("multimedia-volume-control.svg")
        self.assertIn('fill="#7a817a"', volume)
        self.assertIn('fill="#e5e7da"', volume)
        self.assertNotIn('fill="#4d4d4d"', volume)
        self.assertNotIn('fill="#ccc"', volume)
        for color in ("#f4587a", "#7e68fe", "#e5e7da"):
            self.assertIn(color, volume)
        self.assertIn('fill="#3e9def"', read("vscodium.svg"))
        self.assertIn('fill="#2689fd"', read("vscodium.svg"))
        # Target overrides must remain SVG-only, with no duplicate folder assets.
        for name in actual_svgs:
            self.assertTrue(name.endswith(".svg"))
            self.assertNotIn("folder", name.lower())

        # Render and inspect alpha/dimensions when local SVG tooling is present.
        rsvg = shutil.which("rsvg-convert")
        magick = shutil.which("magick")
        if rsvg and magick:
            with tempfile.TemporaryDirectory(prefix="desksetup-overlay-render-") as tmp:
                for name in sorted(actual_svgs):
                    png = Path(tmp) / f"{name}.png"
                    subprocess.run(
                        [rsvg, "-w", "64", "-h", "64", "-o", str(png),
                         str(overlay_dir / "apps/scalable" / name)],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    info = subprocess.run(
                        [magick, str(png), "-format",
                         "%wx%h|%[pixel:p{0,0}]|%[opaque]|%k", "info:"],
                        check=True,
                        capture_output=True,
                        text=True,
                    ).stdout
                    dims, corner, opaque, colors = info.split("|")
                    self.assertEqual(dims, "64x64", name)
                    self.assertIn("srgba(0,0,0,0)", corner, name)
                    self.assertEqual(opaque, "False", name)
                    self.assertGreater(int(colors), 5, name)


    def test_14_darkforest_aurorae_refinement_geometry_controls_and_blur(self):
        import configparser
        import xml.etree.ElementTree as ET

        def local(element):
            return element.tag.split("}")[-1]

        def attrs(element):
            return {key.split("}")[-1]: value for key, value in element.attrib.items()}

        def by_id(root):
            return {
                attrs(element)["id"]: element
                for element in root.iter()
                if "id" in attrs(element)
            }

        def geometry(element):
            result = []
            for child in element:
                item = attrs(child)
                result.append(
                    (
                        local(child),
                        tuple(
                            (key, item[key])
                            for key in (
                                "x", "y", "width", "height", "rx", "ry", "d",
                                "fill-rule", "transform",
                            )
                            if key in item
                        ),
                    )
                )
            return result

        def fills(element):
            result = []
            for child in element:
                item = attrs(child)
                result.append(
                    (
                        item.get("fill"),
                        item.get("fill-opacity", "1"),
                        item.get("fill-rule"),
                    )
                )
            return result

        sides = (
            "topleft", "top", "topright", "left", "center",
            "right", "bottomleft", "bottom", "bottomright",
        )
        decoration_root = ET.parse(AURORAE_DIR / "decoration.svg").getroot()
        decoration_text = (AURORAE_DIR / "decoration.svg").read_text(encoding="utf-8")
        self.assertLessEqual(
            {local(e) for e in decoration_root.iter()},
            {"svg", "title", "desc", "g", "path", "rect"},
        )
        for forbidden in ("/home/", "/Users/", "/tmp/", "href=", "url(", "filter", "script"):
            self.assertNotIn(forbidden, decoration_text)
        ids = by_id(decoration_root)
        expected_ids = {
            *(f"decoration-{side}" for side in sides),
            *(f"decoration-inactive-{side}" for side in sides),
            *(f"mask-{side}" for side in sides),
            "decoration-maximized-center",
            "decoration-maximized-inactive-center",
        }
        self.assertEqual(set(ids), expected_ids)
        self.assertFalse(any("hint-" in key for key in ids))
        for element in decoration_root.iter():
            self.assertNotIn("stroke", attrs(element))
            self.assertNotIn("stroke-width", attrs(element))

        # Explicit 12 px corner slices and 1 px filled outline bands; active and
        # inactive frames share identical geometry and differ only in palette.
        expected_geometry = {
            "topleft": [
                ("path", (("d", "M 12,0 A 12,12 0 0 0 0,12 L 0,32 L 12,32 Z"),)),
                ("path", (("d", "M 12,0 A 12,12 0 0 0 0,12 L 0,32 L 12,32 Z M 12,1 A 11,11 0 0 0 1,12 L 1,32 L 12,32 Z"), ("fill-rule", "evenodd"))),
            ],
            "top": [
                ("rect", (("x", "0"), ("y", "0"), ("width", "8"), ("height", "32"))),
                ("rect", (("x", "0"), ("y", "0"), ("width", "8"), ("height", "1"))),
            ],
            "topright": [
                ("path", (("d", "M 0,0 A 12,12 0 0 1 12,12 L 12,32 L 0,32 Z"),)),
                ("path", (("d", "M 0,0 A 12,12 0 0 1 12,12 L 12,32 L 0,32 Z M 0,1 A 11,11 0 0 1 11,12 L 11,32 L 0,32 Z"), ("fill-rule", "evenodd"))),
            ],
            "left": [
                ("rect", (("x", "0"), ("y", "0"), ("width", "12"), ("height", "8"))),
                ("rect", (("x", "0"), ("y", "0"), ("width", "1"), ("height", "8"))),
            ],
            "center": [
                ("rect", (("x", "0"), ("y", "0"), ("width", "8"), ("height", "8"))),
            ],
            "right": [
                ("rect", (("x", "0"), ("y", "0"), ("width", "12"), ("height", "8"))),
                ("rect", (("x", "11"), ("y", "0"), ("width", "1"), ("height", "8"))),
            ],
            "bottomleft": [
                ("path", (("d", "M 0,0 L 12,0 L 12,12 A 12,12 0 0 1 0,0 Z"),)),
                ("path", (("d", "M 0,0 L 12,0 L 12,12 A 12,12 0 0 1 0,0 Z M 1,0 L 12,0 L 12,11 A 11,11 0 0 1 1,0 Z"), ("fill-rule", "evenodd"))),
            ],
            "bottom": [
                ("rect", (("x", "0"), ("y", "0"), ("width", "8"), ("height", "12"))),
                ("rect", (("x", "0"), ("y", "11"), ("width", "8"), ("height", "1"))),
            ],
            "bottomright": [
                ("path", (("d", "M 12,0 L 0,0 L 0,12 A 12,12 0 0 0 12,0 Z"),)),
                ("path", (("d", "M 12,0 L 0,0 L 0,12 A 12,12 0 0 0 12,0 Z M 11,0 L 0,0 L 0,11 A 11,11 0 0 0 11,0 Z"), ("fill-rule", "evenodd"))),
            ],
        }
        for side in sides:
            active = ids[f"decoration-{side}"]
            inactive = ids[f"decoration-inactive-{side}"]
            self.assertEqual(geometry(active), expected_geometry[side], side)
            self.assertEqual(geometry(active), geometry(inactive), side)
            active_fills = fills(active)
            inactive_fills = fills(inactive)
            self.assertEqual(
                [entry[0] for entry in active_fills],
                ["#232723", "#394438"] if len(active_fills) == 2 else ["#232723"],
                side,
            )
            self.assertEqual(
                [entry[0] for entry in inactive_fills],
                ["#141514", "#2b2f2b"] if len(inactive_fills) == 2 else ["#141514"],
                side,
            )
            self.assertEqual(active_fills[0][1], "0.86", side)
            self.assertEqual(inactive_fills[0][1], "0.84", side)
            if len(active_fills) == 2:
                self.assertEqual(active_fills[1][1], "1", side)
                self.assertEqual(inactive_fills[1][1], "1", side)

        for target, fill, opacity in (
            ("decoration-maximized-center", "#232723", "0.86"),
            ("decoration-maximized-inactive-center", "#141514", "0.84"),
        ):
            maximized = attrs(ids[target])
            self.assertEqual(local(ids[target]), "rect")
            self.assertEqual(
                (maximized["width"], maximized["height"]), ("8", "8")
            )
            self.assertEqual(maximized["fill"], fill)
            self.assertEqual(maximized["fill-opacity"], opacity)
            self.assertEqual(len(list(ids[target])), 0)

        # Black mask-* slices match the rounded outer silhouette for real KWin
        # decoration blur (org.kde.kwin.aurorae.v2 FrameSvg::mask()).
        for side in sides:
            mask = ids[f"mask-{side}"]
            self.assertEqual(len(list(mask)), 1, side)
            mask_shape = list(mask)[0]
            self.assertEqual(
                geometry(mask),
                [(local(mask_shape), expected_geometry[side][0][1])],
                side,
            )
            mask_attrs = attrs(mask_shape)
            self.assertEqual(mask_attrs.get("fill"), "#000000", side)
            self.assertNotIn("fill-opacity", mask_attrs, side)
            self.assertNotIn("stroke", mask_attrs, side)

        metadata = json.loads((AURORAE_DIR / "metadata.json").read_text(encoding="utf-8"))
        self.assertIs(metadata["KPlugin"]["X-KDE-PluginInfo-blur"], True)
        desktop_meta = (AURORAE_DIR / "metadata.desktop").read_text(encoding="utf-8")
        self.assertIn("X-KDE-PluginInfo-blur=true", desktop_meta)

        rc_text = (AURORAE_DIR / "DarkForestrc").read_text(encoding="utf-8")
        rc = configparser.ConfigParser(interpolation=None)
        rc.optionxform = str
        rc.read_string(rc_text)
        general = {
            key: value for key, value in rc["General"].items()
        }
        layout = {key: value for key, value in rc["Layout"].items()}
        self.assertEqual(general["Animation"], "150")
        self.assertEqual(general["TitleAlignment"], "Left")
        self.assertEqual(general["TitleVerticalAlignment"], "Center")
        self.assertEqual(general["UseTextShadow"], "false")
        self.assertEqual(general["Shadow"], "false")
        self.assertEqual(general["LeftButtons"], "")
        self.assertEqual(general["RightButtons"], "IAX")
        self.assertEqual(general["ButtonGroupHover"], "false")
        self.assertEqual(layout["BorderLeft"], "1")
        self.assertEqual(layout["BorderRight"], "1")
        self.assertEqual(layout["BorderBottom"], "1")
        self.assertEqual(layout["TitleHeight"], "20")
        self.assertEqual(layout["ButtonWidth"], "28")
        self.assertEqual(layout["ButtonHeight"], "24")
        self.assertEqual(layout["ButtonSpacing"], "2")
        self.assertEqual(layout["ExplicitButtonSpacer"], "8")
        self.assertEqual(layout["ButtonMarginTop"], "0")
        self.assertEqual(layout["ButtonMarginTopMaximized"], "0")
        for key in ("PaddingTop", "PaddingBottom", "PaddingLeft", "PaddingRight"):
            self.assertEqual(layout[key], "0", key)
        self.assertEqual(
            (layout["TitleEdgeTop"], layout["TitleEdgeBottom"],
             layout["TitleEdgeLeft"], layout["TitleEdgeRight"]),
            ("4", "4", "8", "8"),
        )
        self.assertEqual(
            (layout["TitleEdgeTopMaximized"], layout["TitleEdgeBottomMaximized"],
             layout["TitleEdgeLeftMaximized"], layout["TitleEdgeRightMaximized"]),
            ("4", "4", "10", "10"),
        )

        states = (
            "active", "inactive", "hover", "hover-inactive",
            "pressed", "pressed-inactive", "deactivated", "deactivated-inactive",
        )
        button_specs = {
            "minimize.svg": ("#b6a989", "#9c9175"),
            "maximize.svg": ("#89957e", "#75806c"),
            "restore.svg": ("#89957e", "#75806c"),
            "close.svg": ("#ae7069", "#95605a"),
        }
        rendered_specs = {}
        for filename, (hover_color, pressed_color) in button_specs.items():
            root = ET.parse(AURORAE_DIR / filename).getroot()
            self.assertLessEqual(
                {local(e) for e in root.iter()},
                {"svg", "title", "g", "rect"},
                filename,
            )
            text = (AURORAE_DIR / filename).read_text(encoding="utf-8")
            for forbidden in ("<path", "<circle", "<line", "<polygon", "<text", "<use", "stroke"):
                self.assertNotIn(forbidden, text, filename)
            button_ids = by_id(root)
            self.assertEqual(
                set(button_ids),
                {f"{state}-center" for state in states},
                filename,
            )
            expected_state_values = {
                "active": ("#2b302b", "0.55"),
                "inactive": ("#1c201c", "0.42"),
                "hover": (hover_color, "1.0"),
                "hover-inactive": (hover_color, "1.0"),
                "pressed": (pressed_color, "1.0"),
                "pressed-inactive": (pressed_color, "1.0"),
                "deactivated": ("#2b302b", "0.18"),
                "deactivated-inactive": ("#1c201c", "0.14"),
            }
            state_signature = []
            for index, state in enumerate(states):
                group = button_ids[f"{state}-center"]
                self.assertEqual(
                    attrs(group).get("transform"), f"translate({index * 28},0)"
                )
                children = list(group)
                self.assertEqual(len(children), 2, (filename, state))
                self.assertTrue(all(local(child) == "rect" for child in children))
                hitbox, chip = (attrs(child) for child in children)
                self.assertEqual(
                    hitbox,
                    {
                        "x": "0", "y": "0", "width": "28", "height": "24",
                        "fill": "#000000", "fill-opacity": "0.003",
                    },
                    (filename, state),
                )
                expected_color, expected_opacity = expected_state_values[state]
                self.assertEqual(
                    chip,
                    {
                        "x": "6", "y": "4", "width": "16", "height": "16",
                        "rx": "5", "ry": "5",
                        "fill": expected_color, "fill-opacity": expected_opacity,
                    },
                    (filename, state),
                )
                state_signature.append(
                    (state, chip["fill"], chip["fill-opacity"])
                )
            rendered_specs[filename] = state_signature
            semantic = {hover_color, pressed_color}
            for state in states[:2] + states[-2:]:
                self.assertNotIn(expected_state_values[state][0], semantic)
        self.assertEqual(rendered_specs["maximize.svg"], rendered_specs["restore.svg"])
        for semantic in ("#b6a989", "#89957e", "#ae7069"):
            for filename in ("minimize.svg", "maximize.svg", "restore.svg", "close.svg"):
                text = (AURORAE_DIR / filename).read_text(encoding="utf-8")
                if semantic == button_specs[filename][0]:
                    self.assertIn(f'fill="{semantic}"', text)
                else:
                    self.assertNotIn(f'fill="{semantic}"', text)

        readme = (AURORAE_DIR / "README.md").read_text(encoding="utf-8")
        for term in (
            "12 px corner radius",
            "Active surface: Forest `[WM]` charcoal `#232723` at 86% opacity",
            "Inactive surface: `#141514` at 84% opacity",
            "mask-*",
            "X-KDE-PluginInfo-blur=true",
            "No button glyphs",
            "16×16 rounded-square",
            "Minimize `#b6a989`",
            "Maximize/Restore `#89957e`",
            "Close `#ae7069`",
            "Animation=150",
            "org.kde.kwin.aurorae.v2",
        ):
            self.assertIn(term, readme)

        rsvg = shutil.which("rsvg-convert")
        magick = shutil.which("magick")
        if rsvg and magick:
            with tempfile.TemporaryDirectory(prefix="desksetup-aurorae-render-") as tmp:
                tmp_path = Path(tmp)
                decoration_png = tmp_path / "decoration.png"
                subprocess.run(
                    [rsvg, "-w", "96", "-h", "240", "-o", str(decoration_png),
                     str(AURORAE_DIR / "decoration.svg")],
                    check=True, capture_output=True, text=True,
                )
                for filename, (hover_color, pressed_color) in button_specs.items():
                    button_png = tmp_path / f"{filename}.png"
                    subprocess.run(
                        [rsvg, "-o", str(button_png), str(AURORAE_DIR / filename)],
                        check=True, capture_output=True, text=True,
                    )
                    for index, state in enumerate(states):
                        expected_color = (
                            "#2b302b" if state in {"active", "deactivated"}
                            else "#1c201c" if state in {"inactive", "deactivated-inactive"}
                            else hover_color if state in {"hover", "hover-inactive"}
                            else pressed_color
                        )
                        expected_alpha = round(
                            float({
                                "active": "0.55",
                                "inactive": "0.42",
                                "hover": "1.0",
                                "hover-inactive": "1.0",
                                "pressed": "1.0",
                                "pressed-inactive": "1.0",
                                "deactivated": "0.18",
                                "deactivated-inactive": "0.14",
                            }[state]) * 255
                        )
                        raw = subprocess.run(
                            [
                                magick, str(button_png), "-crop",
                                f"28x24+{index * 28}+0", "+repage",
                                "-depth", "8", "rgba:-",
                            ],
                            check=True, capture_output=True,
                        ).stdout
                        self.assertEqual(len(raw), 28 * 24 * 4, (filename, state))
                        center_offset = (12 * 28 + 14) * 4
                        red, green, blue, alpha = raw[center_offset:center_offset + 4]
                        if expected_alpha == 255:
                            self.assertEqual(
                                f"#{red:02x}{green:02x}{blue:02x}",
                                expected_color.lower(),
                                (filename, state),
                            )
                        else:
                            expected_rgb = tuple(
                                int(expected_color[i:i + 2], 16)
                                for i in (1, 3, 5)
                            )
                            for channel, expected_channel in zip(
                                (red, green, blue), expected_rgb
                            ):
                                self.assertLessEqual(
                                    abs(channel - expected_channel), 8,
                                    (filename, state),
                                )
                        self.assertLessEqual(abs(alpha - expected_alpha), 2, (filename, state))
                        outside_offset = (12 * 28 + 2) * 4
                        self.assertLessEqual(raw[outside_offset + 3], 2, (filename, state))

    def test_11_deployment_acceptance_documentation_invariants(self):
        doc = (REPO / "docs/kde-appearance.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        required_terms = (
            "DarkForest-Graphite cursor replacement and deployment (2026-12-28)",
            "./desksetup --theme dark-forest --json",
            "https://store.kde.org/p/1651517/",
            "1651517",
            "vinceliuice",
            "0249b10b36d30746f08fcb925d456fedb3c54b9d",
            "4d712ade52817b3970ae929f28beaf9301e922ee",
            "61812cdfeef32484f6c17f7a4f6c0067",
            "4b05fc839066a22c2d1c154e4aa9ace11c0167d51dfc97b79a46ea34d5ad0e3a",
            "605e9047a563c5c8396ffb18232aa4304ec56586aee537c45064c6fb425e44ad",
            "20261228T035209Z-81d65d73",
            "b7c0226f056af5f6f6dc2e925e89fa85cb12f49ce4c781be24775ea53dc69ff4",
            "20261228T035734Z-c2e28a21",
            "e25ed5c69222012fce5e742ad24662c7a03018fecf0495a178f20210e7e13565",
            "fa89534c6b3cc3de19da2ee7f4ba28294a29db51a7e6937d96a2b6ef9ee62301",
            "16ea8fb12b33174a0a87bf265875166ba49992c6e749b4fe98ca31b197bc0aff",
            "20261228T040529Z-10ffda01",
            "956b024217a77b6743f88f4b4f305af53a697d0f62de2392c0497ed0005e5e75",
            "50c0b778706deede83243ecfeeeb969d39ac408d37640df27beceac95114279a",
            "c8571a95d1b17bedc8f1a45e4cfd6a80e21f789c024afa7e9ce33e5703c82c1c",
            "d8995f094e78124b930a785820168bf110e9205b5885734c1d7e5990790dd53f",
            "69/69",
            "76/76",
            "5/5",
            "GPL-3.0-only",
            "DarkForest-Graphite",
            "docs/dark-forest-graphite-cursor-contact-sheet.png",
            "2026-12-28T03:57:02Z",
            "2026-12-28T03:57:35Z",
            "2026-12-28T04:05:07Z",
            "2026-12-28T04:05:30Z",
            "test_restore_accepts_drifted_managed_file_captured_in_backup",
            "DarkForest-Colloid targeted application icon overlay (2026-12-28)",
            "20261228T031543Z-a2210889",
            "2faa6a77052cfc1be5699ec41e21f335d0a8b057906ee6db6701416fc9e02989",
            "84174cd3b548d881a4d7a02fd18b19ca381a07d3e6ce848c12d73d8fa41c5741",
            "56/56",
            "85/85",
            "DarkForest-Colloid",
            "docs/dark-forest-icon-refinement-contact-sheet.png",
            "GPL-3.0-or-later",
            "Colloid-Green-Everforest-Dark",
            "cursor size at 24 px",
            "one-way previous-state restore remains available",
            "not yet fully removable",
            "icon-theme dependency will be handled in a later milestone",
            "manual acceptance evidence only",
            "not an automated test",
            "Forest color scheme",
            "window decoration",
            "visually correct",
            "may be changed in future",
            "no logout/login or panel refresh",
            "No cursor size, fonts, wallpaper, panels",
            "Previous deployment and manual acceptance (2026-12-26)",
            "10/10",
            "user visual acceptance of the new cursor theme is pending",
            "DarkForest Aurorae window decoration refinement (2026-12-28)",
            "20261228T131552Z-b67cc1a0",
            "b16bb08f16962039e0c5747f3bc40878185cc1124aa5c2082d5132533ced5eaa",
            "35df43dc1b9888caddd2edd7332d5a93a56c8e5baafe665fead2ff4a40cbba12",
            "f6874d3daf30b4f90048c8d37578f647677891b2ac54053f09f923aefe431a69",
            "799da7dc6760a72832983e0c35ad4d2b10b3198cd307f1c91c9f4a2f0055c0f3",
            "2026-12-28T13:15:52Z",
            "true 12 px corner radius",
            "no glyphs",
            "X-KDE-PluginInfo-blur=true",
            "mask-topleft",
            "org.kde.kwin.aurorae.v2",
            "does not interpolate",
            "DarkForest Plasma Style (2026-12-28)",
            "plasma/desktoptheme/DarkForest",
            "20261228T143201Z-28b1076a",
            "2026-12-28T14:32:02Z",
            "aaf8201f5c5f8f394536ec95643be88d0f0dbc2f8ffdbfba4f43955832f8ce9f",
            "8eead98d762a51e23f0ca00d8fe5a44011c1a606122ffe8a4b9797a421928285",
            "e6b7265054cdc5032ee658bbfb2d39ab886fa415a461a4d8f971639b74f80c5f",
            "00d891356b53d3059120de99c9f2dbb0488d059faa169e30253bc2d8cc47af00",
            "105/105",
            "native KWin blur",
            "default` fallback style",
            "aesthetic acceptance by the user is pending",
            "test_15_darkforest_plasma_style_package_surfaces_palette_and_blur",
            "DarkForest Plasma Style strong glass and seam elimination (2026-12-29)",
            "20261229T021742Z-4ab7d8d7",
            "2026-12-29T02:17:42Z",
            "0324eaf6cf469c05944a5574b17238f8cc5aa100dfeb96352924e0da2fcfcf42",
            "dee6b2ebe8c744fffb92e08df86b8d4a42ade7445b0427e4b8d7612b881853dd",
            "968d91f246f3a7a6d72cff4f6a222eca8cffe3a3731d8434040a0bdaca041682",
            "876c0ace868cde06cfd21bd5eb76ef4b65b037381fadf748f46ab119cfe30611",
            "880d9b1c83d81dc8b2145542fb7e03ac88cf3f3903bb676572069fb0534ddbc7",
            "001eca3c86f7e71fb77cb9e4bcb77d04cb597c007c0caeadd85a11774e45791f",
            "70118017a7a4002e0a1729393b9d7fb2f6946d78a532d2fa41a02a42374813d8",
            "0cd0e3b9b896381be7fa195d62bea67a9c85befb3128ccf68e5b63e4659638fd",
            "239c68e039e100ee68e3953a71612a49657deb06cbeb68cd87079b0aab0eb145",
            "61a086f4149ea1f302657423976be7619fe81284324a64aed954c8bccb32c365",
            "fcdf3d2a36020286bb7df503518a54cc72bf9233aaf9843d561f414e8dfd013c",
            "553f99c36db307071465643255b913f1bb7d2f1cd949aabb3fff276376cc348e",
            "hint-stretch-borders",
            "40% see-through",
            "44% see-through",
            "36% see-through",
            "No-seam geometry",
            "moduleColor",
            "appTileColor",
            "DarkForest indicator SVG regression fix (2026-12-30)",
            "20261230T215150Z-c1a6b08e",
            "2026-12-30T21:51:50Z",
            "32eb84ed5e05f7bfbd376e1c6cb4e8f2429a13c72ca3540b0d8c229a01584c6d",
            "8b4647868c813017c88d5d7b9a1dd89e3c03110f023c0f13366a57dcb097fc17",
            "7a7862aebaca527c9e736dd98aa63979927157de6bf919657d27e865c0006ba3",
            "7a8b0c9d7ef50ea0974a55ecc039a90c6a8eafaa7194f354965d42c17cd97182",
            "b7df0c34acb20fa314bcf362b20fc24dfe305a139cd2a5510ffdb302575aabf2",
            "4b10a6239457aa46e0c88790c0511f0b72e5a712ae4230d4186cbcb4f9d44912",
            "e1a5c8b96d28e39dfc345030e8a11996d0ac1ae0fef475c5c2d569471caa4644",
            "bar_meter_horizontal.svg",
            "slider.svg",
            "hasElementPrefix",
            "0.01",
            "zero-height",
        )
        normalized = re.sub(r"\s+", " ", doc)
        for term in required_terms:
            haystack = normalized if " " in term else doc
            self.assertIn(term, haystack)
        for stale in (
            "No live KDE appearance configuration was changed during this milestone",
            "implemented and tested in isolation",
            "Colloid-" + "dark-cursors",
            "colloid-" + "cursors",
            "M" + "3E-Graphite",
            "M" + "3E Graphite",
            "XDanfr/" + "M" + "3E-Cursors",
        ):
            self.assertNotIn(stale, doc)
        self.assertNotRegex(doc, r"/home/[A-Za-z0-9._-]+")
        self.assertNotIn("/tmp/" + "opencode", doc)
        self.assertNotIn("20261226T120304Z", doc)
        self.assertIn("docs/kde-appearance.md", readme)
        self.assertIn("global CLI on 2026-12-26", readme)
        self.assertIn("manual", readme.lower())

    def test_10_stage_path_validation_allows_build_but_refuses_unsafe_paths(self):
        allowed = REPO / "build" / "kde-appearance-stage-regression"
        self.assertEqual(
            resources.validate_stage_path(allowed, SOURCE_DIR, REPO),
            allowed.resolve(),
        )
        for unsafe in (
            REPO,
            REPO.parent,
            Path("/"),
            Path.home(),
            SOURCE_DIR,
            SOURCE_DIR / "nested-stage",
            REPO / "themes/other-stage",
            REPO / "docs/stage",
            REPO / "tests/stage",
            REPO / "tools/stage",
            REPO / "configurations/stage",
            REPO / "palettes/stage",
            REPO / ".git/stage",
        ):
            with self.subTest(unsafe=str(unsafe)):
                with self.assertRaises(resources.ResourceLifecycleError):
                    resources.validate_stage_path(unsafe, SOURCE_DIR, REPO)

    def test_09_manifest_boundaries_reject_external_or_overbroad_resources(self):
        def expect_invalid(mutator):
            manifest = copy.deepcopy(self.manifest)
            mutator(manifest)
            with self.assertRaises(resources.ResourceLifecycleError):
                validate_manifest(manifest)

        expect_invalid(lambda m: m.__setitem__("license", "Apache-2.0"))
        expect_invalid(
            lambda m: m.__setitem__(
                "ownedDirectories", ["color-schemes", "aurorae/themes/DarkForest"]
            )
        )
        expect_invalid(lambda m: m["settings"].append({
            "configFile": "plasma-org.kde.plasma.desktop-appletsrc",
            "group": "Containments",
            "key": "foo",
            "value": "bar",
        }))
        expect_invalid(lambda m: m["prerequisites"][0].__setitem__("bundled", True))
        expect_invalid(lambda m: m["prerequisites"][0].__setitem__("license", "MIT"))
        expect_invalid(lambda m: m["files"].append({
            "source": "color-schemes/Forest.colors",
            "target": "color-schemes/Extra.colors",
            "role": "overbroad",
            "origin": "original-dark-forest-project-asset",
            "license": "MIT",
            "licenseEvidence": "test",
            "sha256": "0" * 64,
            "size": 1,
        }))
        expect_invalid(
            lambda m: m["symlinks"][0].__setitem__("linkTarget", "not-allowed")
        )
        expect_invalid(lambda m: m["prerequisites"].append({
            "id": "colloid-" + "dark-cursors",
            "identifier": "Colloid-" + "dark-cursors",
            "kind": "external-system-package",
            "package": "colloid-" + "cursors",
            "upstream": "https://github.com/vinceliuice/Colloid-icon-theme",
            "license": "GPL-3.0-or-later",
            "bundled": False,
            "managedAssets": False,
            "purpose": "obsolete",
        }))
        expect_invalid(lambda m: m["provenance"]["bundledThirdParty"][0].__setitem__("assetSha256", "0" * 64))
        expect_invalid(lambda m: m["provenance"]["bundledThirdParty"][0].__setitem__("license", "MIT"))
        expect_invalid(lambda m: m["provenance"]["bundledThirdParty"][0].__setitem__("sourceCommit", "0" * 40))
        expect_invalid(lambda m: next(
            entry for entry in m["sources"] if entry["path"].endswith(".svg")
        ).__setitem__("license", "MIT"))
        expect_invalid(lambda m: m["sources"].pop())
        expect_invalid(lambda m: m["provenance"]["derivedOverlay"].__setitem__("license", "MIT"))
        expect_invalid(lambda m: next(
            f for f in m["files"] if f["target"] == "icons/DarkForest-Colloid/apps/scalable/firefox.svg"
        ).__setitem__("license", "MIT"))
        expect_invalid(lambda m: m["settings"][1].__setitem__("value", "Breeze"))

        with tempfile.TemporaryDirectory(prefix="desksetup-kde-source-") as tmp:
            root = Path(tmp)
            source_copy = root / "source"
            shutil.copytree(SOURCE_DIR, source_copy)
            manifest_copy = source_copy / "manifest.json"
            manifest_copy.write_text(
                json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
            )
            extra = source_copy / "color-schemes/Unreviewed.colors"
            extra.write_text("[General]\nName=Unreviewed\n", encoding="utf-8")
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
            forest = source_copy / "color-schemes/Forest.colors"
            forest.write_bytes(forest.read_bytes() + b"\n# drift\n")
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

    def test_15_darkforest_plasma_style_package_surfaces_palette_and_blur(self):
        style_root = SOURCE_DIR / PLASMA_STYLE_TARGET_DIR
        self.assertTrue(style_root.is_dir())
        actual = {
            path.relative_to(style_root).as_posix()
            for path in style_root.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        self.assertEqual(actual, PLASMA_STYLE_RELATIVE_FILES)
        self.assertEqual(len(actual), 36)
        self.assertIn(
            PLASMA_STYLE_TARGET_DIR, self.manifest["ownedDirectories"]
        )
        style_manifest_entries = {
            entry["target"]: entry
            for entry in self.manifest["files"]
            if entry["target"].startswith(PLASMA_STYLE_TARGET_DIR + "/")
        }
        self.assertEqual(set(style_manifest_entries), PLASMA_STYLE_TARGETS)
        for target, entry in style_manifest_entries.items():
            self.assertEqual(entry["source"], target)
            self.assertEqual(entry["origin"], "original-dark-forest-project-asset")
            self.assertEqual(entry["license"], "MIT")
            self.assertTrue(entry["role"])
            self.assertTrue(entry["licenseEvidence"])
        self.assertNotIn("colors", actual)
        self.assertNotIn("colors.theme", actual)

        metadata = json.loads(
            (style_root / "metadata.json").read_text(encoding="utf-8")
        )
        self.assertEqual(metadata["X-Plasma-API"], "5.0")
        plugin = metadata["KPlugin"]
        self.assertEqual(plugin["Id"], PLASMA_STYLE_IDENTIFIER)
        self.assertEqual(plugin["Name"], "Dark Forest")
        self.assertEqual(plugin["License"], "MIT")
        self.assertTrue(plugin["Version"])
        self.assertIs(plugin["EnabledByDefault"], True)
        self.assertIn("native KWin blur", plugin["Description"])

        import configparser

        plasmarc = configparser.ConfigParser(interpolation=None)
        plasmarc.read_string((style_root / "plasmarc").read_text(encoding="utf-8"))
        self.assertEqual(plasmarc["BlurBehindEffect"]["enabled"], "true")
        self.assertEqual(plasmarc["AdaptiveTransparency"]["enabled"], "true")
        self.assertNotIn("Wallpaper", plasmarc.sections())
        self.assertNotIn("ContrastEffect", plasmarc.sections())

        allowed_classes = {
            "ColorScheme-Background",
            "ColorScheme-Text",
            "ColorScheme-ViewBackground",
            "ColorScheme-ViewText",
            "ColorScheme-TooltipBackground",
            "ColorScheme-TooltipText",
            "ColorScheme-ButtonBackground",
            "ColorScheme-ButtonText",
            "ColorScheme-Highlight",
            "ColorScheme-HighlightedText",
            "ColorScheme-ButtonFocus",
            "ColorScheme-ButtonHover",
            "ColorScheme-ViewFocus",
            "ColorScheme-ViewHover",
            "ColorScheme-Frame",
        }
        svg_files = sorted(style_root.rglob("*.svg"))
        self.assertEqual(len(svg_files), 33)
        svg_roots = {}
        for path in svg_files:
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(style_root).as_posix()
            self.assertNotIn("/home/", text, rel)
            self.assertNotIn("/tmp/", text, rel)
            self.assertNotRegex(
                text,
                r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
                rel,
            )
            root = ET.fromstring(text)
            svg_roots[rel] = root
            ns = "{http://www.w3.org/2000/svg}"
            styles = [el for el in root.iter(ns + "style")]
            self.assertEqual(len(styles), 1, rel)
            self.assertEqual(styles[0].attrib.get("id"), "current-color-scheme", rel)
            self.assertEqual((styles[0].text or "").strip(), "", rel)
            classes = set(re.findall(r'class="([^"]+)"', text))
            self.assertTrue(classes, rel)
            self.assertTrue(classes.issubset(allowed_classes), (rel, classes - allowed_classes))
            self.assertIn('class="ColorScheme-', text, rel)
            self.assertIn("currentColor", text, rel)
            # Only opaque black is allowed as a literal SVG color (mask geometry
            # and invisible hint placeholders); palette RGB values are never
            # hardcoded in the package.
            literal_colors = {
                value.lower()
                for value in re.findall(r"#[0-9a-fA-F]{3,8}\b", text)
            }
            self.assertTrue(
                literal_colors.issubset({"#000000"}),
                (rel, literal_colors),
            )
            self.assertNotIn("Breeze", text, rel)
            self.assertNotIn("inkscape", text.lower(), rel)

        ids_by_file = {}
        for rel, root in svg_roots.items():
            ids_by_file[rel] = {
                el.attrib["id"] for el in root.iter() if "id" in el.attrib
            }

        # Native blur masks are present on every compositor-blurred surface
        # family (dialogs, panels, tooltips) and every opacity variant.
        mask_parts = {
            "topleft", "top", "topright", "left", "center",
            "right", "bottomleft", "bottom", "bottomright",
        }
        for family in ("dialogs/background", "widgets/panel-background", "widgets/tooltip"):
            for variant, opacity in (
                ("", None),
                ("translucent/", None),
                ("solid/", "1"),
                ("opaque/", "1"),
            ):
                rel = f"{variant}{family}.svg"
                self.assertIn(rel, ids_by_file)
                for part in mask_parts:
                    self.assertIn(f"mask-{part}", ids_by_file[rel], (rel, part))
                center = next(
                    el for el in svg_roots[rel].iter()
                    if el.attrib.get("id") == "mask-center"
                )
                rects = list(center)
                self.assertEqual(len(rects), 1, rel)
                self.assertEqual(rects[0].attrib.get("fill"), "#000000", rel)
                self.assertEqual(rects[0].attrib.get("fill-opacity"), "1", rel)
                for corner in ("mask-topleft", "mask-topright", "mask-bottomleft", "mask-bottomright"):
                    group = next(
                        el for el in svg_roots[rel].iter()
                        if el.attrib.get("id") == corner
                    )
                    shape = list(group)[0]
                    self.assertEqual(shape.tag.split("}")[-1], "path", (rel, corner))
                    self.assertIn("A ", shape.attrib["d"], (rel, corner))
                # Verify opaque/translucent fill opacity contract.
                root = svg_roots[rel]
                fills = [
                    el.attrib.get("style", "")
                    for el in root.iter()
                    if "ColorScheme-" in el.attrib.get("class", "")
                    and "fill-opacity:1" in el.attrib.get("style", "")
                ]
                if opacity == "1":
                    self.assertTrue(fills, rel)
        expected_opacities = {
            "dialogs/background.svg": "0.92",
            "translucent/dialogs/background.svg": "0.6",
            "solid/dialogs/background.svg": "1",
            "opaque/dialogs/background.svg": "1",
            "widgets/panel-background.svg": "0.88",
            "translucent/widgets/panel-background.svg": "0.56",
            "solid/widgets/panel-background.svg": "1",
            "opaque/widgets/panel-background.svg": "1",
            "widgets/tooltip.svg": "0.92",
            "translucent/widgets/tooltip.svg": "0.64",
            "solid/widgets/tooltip.svg": "1",
            "opaque/widgets/tooltip.svg": "1",
            "widgets/background.svg": "0.92",
            "translucent/widgets/background.svg": "0.92",
            "solid/widgets/background.svg": "1",
            "opaque/widgets/background.svg": "1",
        }
        for rel, opacity in expected_opacities.items():
            text = (style_root / rel).read_text(encoding="utf-8")
            self.assertIn(f"fill-opacity:{opacity}", text, rel)
        # Strong Dark Glass tier: effective see-through is at least the
        # Ghostty 36% baseline for blurred surfaces (dialogs 40%, panels 44%,
        # tooltips 36%), while no-blur QtQuick widgets/background stays at the
        # 92% fallback instead of becoming accidentally transparent.
        self.assertGreaterEqual(1 - 0.60, 0.36)
        self.assertGreaterEqual(1 - 0.56, 0.36)
        self.assertGreaterEqual(1 - 0.64, 0.36)
        self.assertEqual(
            expected_opacities["translucent/dialogs/background.svg"], "0.6"
        )
        self.assertEqual(
            expected_opacities["translucent/widgets/panel-background.svg"], "0.56"
        )
        self.assertEqual(
            expected_opacities["translucent/widgets/tooltip.svg"], "0.64"
        )
        self.assertEqual(
            expected_opacities["translucent/widgets/background.svg"],
            expected_opacities["widgets/background.svg"],
        )
        self.assertGreaterEqual(
            float(expected_opacities["widgets/background.svg"]), 0.90
        )
        button_text = (style_root / "widgets/button.svg").read_text(encoding="utf-8")
        self.assertIn("fill-opacity:0.32", button_text)
        lineedit_text = (style_root / "widgets/lineedit.svg").read_text(encoding="utf-8")
        self.assertIn("fill-opacity:0.4", lineedit_text)

        # No-seam geometry: nine-slice frame assets must not use SVG strokes
        # (which produced fractional bounds and tiled seam grids) and must
        # opt into KSvg border stretching; every SVG carries the stretch hint.
        nine_slice_files = (
            "dialogs/background.svg",
            "translucent/dialogs/background.svg",
            "solid/dialogs/background.svg",
            "opaque/dialogs/background.svg",
            "widgets/panel-background.svg",
            "translucent/widgets/panel-background.svg",
            "solid/widgets/panel-background.svg",
            "opaque/widgets/panel-background.svg",
            "widgets/tooltip.svg",
            "translucent/widgets/tooltip.svg",
            "solid/widgets/tooltip.svg",
            "opaque/widgets/tooltip.svg",
            "widgets/background.svg",
            "translucent/widgets/background.svg",
            "solid/widgets/background.svg",
            "opaque/widgets/background.svg",
            "widgets/plasmoidheading.svg",
            "widgets/button.svg",
            "widgets/lineedit.svg",
            "widgets/viewitem.svg",
            "widgets/listitem.svg",
            "widgets/scrollbar.svg",
            "widgets/tabbar.svg",
            "widgets/frame.svg",
            "widgets/bar_meter_horizontal.svg",
            "widgets/slider.svg",
            "widgets/switch.svg",
        )
        for rel in nine_slice_files:
            text = (style_root / rel).read_text(encoding="utf-8")
            self.assertIn('id="hint-stretch-borders"', text, rel)
            if rel in ("widgets/slider.svg", "widgets/switch.svg"):
                # Slider/switch handle circles may use a stroked ring; the
                # nine-slice groove/track frames must remain filled geometry
                # without strokes.
                frame_prefixes = (
                    ("groove",) if rel.endswith("slider.svg")
                    else ("inactive", "active")
                )
                for g in svg_roots[rel].iter():
                    gid = g.attrib.get("id", "")
                    if gid.startswith(frame_prefixes):
                        for child in g.iter():
                            self.assertNotIn(
                                "stroke:currentColor",
                                child.attrib.get("style", ""),
                                (rel, gid),
                            )
            else:
                self.assertNotIn("stroke:currentColor", text, rel)
        for rel in svg_roots:
            text = (style_root / rel).read_text(encoding="utf-8")
            self.assertIn('id="hint-stretch-borders"', text, rel)
        dialog_ids = {
            el.attrib.get("id"): el for el in svg_roots["dialogs/background.svg"].iter()
            if "id" in el.attrib
        }
        for corner in ("topleft", "topright", "bottomleft", "bottomright"):
            group = dialog_ids[corner]
            fill = next(
                child for child in group
                if "ColorScheme-Background" in child.attrib.get("class", "")
            )
            self.assertIn("A 12,12", fill.attrib["d"], corner)

        # Regression guard: no SVG rect may have zero width or height.
        # QSvgRenderer::boundsOnElement() returns invalid bounds for zero-sized
        # rects, KSvg::Svg::hasElementPrefix() then becomes false, and FrameSvg
        # skips the whole prefix (which hid bar_meter_horizontal progress bars
        # and slider grooves/tracks in the live desktop).
        for rel, root in svg_roots.items():
            for el in root.iter():
                if el.tag.split("}")[-1] != "rect":
                    continue
                width = float(el.attrib.get("width", "0") or 0)
                height = float(el.attrib.get("height", "0") or 0)
                self.assertGreater(width, 0, (rel, el.attrib))
                self.assertGreater(height, 0, (rel, el.attrib))
                for attr in ("width", "height"):
                    self.assertNotEqual(
                        (el.attrib.get(attr) or "").strip(),
                        "0",
                        (rel, el.attrib),
                    )
        # Full-height 6 px bar/slider frames must keep valid transparent
        # 0.01-height placeholders for their zero-thickness slices.
        for rel, prefixes in (
            ("widgets/bar_meter_horizontal.svg", ("bar-inactive", "bar-active")),
            ("widgets/slider.svg", ("groove", "groove-highlight")),
        ):
            root = svg_roots[rel]
            for prefix in prefixes:
                for part in ("left", "center", "right"):
                    group = next(
                        el for el in root.iter()
                        if el.attrib.get("id") == f"{prefix}-{part}"
                    )
                    rects = [child for child in group if child.tag.split("}")[-1] == "rect"]
                    self.assertEqual(len(rects), 1, (rel, prefix, part))
                    placeholder = rects[0]
                    self.assertEqual(placeholder.attrib.get("height"), "0.01", (rel, prefix, part))
                    self.assertEqual(placeholder.attrib.get("fill"), "none", (rel, prefix, part))
                    self.assertEqual(placeholder.attrib.get("stroke"), "none", (rel, prefix, part))
                    self.assertEqual(placeholder.attrib.get("class"), None, (rel, prefix, part))
            # And the top/bottom/corner slices remain real visible frames.
            for prefix in prefixes:
                for part in ("top", "bottom", "topleft", "topright", "bottomleft", "bottomright"):
                    group = next(
                        el for el in root.iter()
                        if el.attrib.get("id") == f"{prefix}-{part}"
                    )
                    self.assertTrue(list(group), (rel, prefix, part))

        # Hint margins preserve panel/Kickoff/PlasmaComponents layout metrics.
        def hint_size(rel, element_id, attr):
            root = svg_roots[rel]
            for el in root.iter():
                if el.attrib.get("id") == element_id:
                    return el.attrib.get(attr)
            self.fail(f"missing {element_id} in {rel}")

        self.assertEqual(hint_size("widgets/panel-background.svg", "hint-top-margin", "height"), "4")
        self.assertEqual(hint_size("widgets/panel-background.svg", "hint-left-margin", "width"), "4")
        self.assertEqual(hint_size("widgets/panel-background.svg", "thick-hint-top-margin", "height"), "8")
        self.assertEqual(hint_size("widgets/panel-background.svg", "thick-hint-left-margin", "width"), "8")
        self.assertIn("thick-center", ids_by_file["widgets/panel-background.svg"])
        self.assertEqual(hint_size("dialogs/background.svg", "hint-top-margin", "height"), "8")
        self.assertEqual(hint_size("widgets/tooltip.svg", "hint-top-margin", "height"), "8")
        self.assertEqual(hint_size("widgets/background.svg", "hint-top-margin", "height"), "14")
        self.assertEqual(hint_size("widgets/listitem.svg", "normal-hint-top-margin", "height"), "6")
        self.assertEqual(hint_size("widgets/button.svg", "normal-hint-top-margin", "height"), "6")
        self.assertEqual(hint_size("widgets/lineedit.svg", "base-hint-top-margin", "height"), "6")
        self.assertEqual(hint_size("widgets/viewitem.svg", "normal-hint-top-margin", "height"), "5")

        # Transparent shadow prefixes must exist so FrameSvg does not fall back
        # to the visible surface when QML requests a shadow frame.
        for rel, prefixes in (
            ("widgets/button.svg", ("hover", "focus", "toolbutton-hover", "toolbutton-pressed", "toolbutton-focus", "shadow", "focus-background")),
            ("widgets/tooltip.svg", ("shadow",)),
            ("solid/widgets/tooltip.svg", ("shadow",)),
            ("translucent/widgets/tooltip.svg", ("shadow",)),
            ("widgets/background.svg", ("shadow",)),
            ("translucent/widgets/background.svg", ("shadow",)),
            ("solid/widgets/background.svg", ("shadow",)),
        ):
            for prefix in prefixes:
                self.assertIn(f"{prefix}-center", ids_by_file[rel], (rel, prefix))
                self.assertIn(f"{prefix}-topleft", ids_by_file[rel], (rel, prefix))
            root = svg_roots[rel]
            shadow_center = next(
                el for el in root.iter()
                if el.attrib.get("id") == "shadow-center"
            )
            shadow_text = ET.tostring(shadow_center, encoding="unicode")
            self.assertNotIn("currentColor", shadow_text, rel)
            self.assertNotIn("#000000", shadow_text, rel)

        # Heading frame is transparent with a single 1 px separator line.
        heading_text = (style_root / "widgets/plasmoidheading.svg").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("stroke:currentColor", heading_text)
        self.assertIn("fill:currentColor", heading_text)
        self.assertIn("fill-opacity:0.12", heading_text)
        self.assertIn('id="header-bottom"', heading_text)
        self.assertIn('id="footer-top"', heading_text)
        self.assertEqual(hint_size("widgets/plasmoidheading.svg", "header-hint-top-margin", "height"), "6")

        # Controls required by Kickoff, tray/overflow, calendar/clock,
        # notifications/history and widget configuration popups.
        control_expectations = {
            "widgets/button.svg": (
                "normal-center", "hover-center", "pressed-center",
                "focus-center", "toolbutton-hover-center",
                "toolbutton-pressed-center", "toolbutton-focus-center",
                "focus-background-center",
            ),
            "widgets/lineedit.svg": (
                "base-center", "hover-center", "focus-center",
                "focusframe-center",
            ),
            "widgets/viewitem.svg": (
                "normal-center", "hover-center", "selected-center",
                "selected+hover-center",
            ),
            "widgets/listitem.svg": (
                "normal-center", "hover-center", "pressed-center",
                "section-center", "separator",
            ),
            "widgets/scrollbar.svg": (
                "slider-center", "mouseover-slider-center",
                "background-vertical-center", "background-horizontal-center",
                "hint-scrollbar-size",
            ),
            "widgets/tabbar.svg": (
                "north-active-tab-center", "south-active-tab-center",
                "east-active-tab-center", "west-active-tab-center",
            ),
            "widgets/frame.svg": (
                "plain-center", "raised-center", "sunken-center",
            ),
            "widgets/bar_meter_horizontal.svg": (
                "bar-active-center", "bar-inactive-center", "hint-bar-size",
            ),
            "widgets/slider.svg": (
                "groove-center", "groove-highlight-center",
                "horizontal-slider-handle", "vertical-slider-handle",
                "horizontal-slider-hover", "vertical-slider-hover",
                "horizontal-slider-focus", "vertical-slider-focus",
                "horizontal-slider-shadow", "vertical-slider-shadow",
                "hint-handle-size",
            ),
            "widgets/switch.svg": (
                "inactive-left", "inactive-center", "inactive-right",
                "active-left", "active-center", "active-right",
                "handle", "handle-hover", "handle-pressed",
                "handle-focus", "handle-shadow", "hint-bar-size",
            ),
            "widgets/actionbutton.svg": (
                "normal", "hover", "pressed", "focus", "shadow",
            ),
            "widgets/arrows.svg": (
                "up-arrow", "down-arrow", "left-arrow", "right-arrow",
            ),
            "widgets/checkmarks.svg": ("checkbox", "radiobutton"),
            "widgets/radiobutton.svg": (
                "normal", "shadow", "checked", "hover", "focus",
                "symbol", "hint-size",
            ),
            "widgets/line.svg": ("horizontal-line", "vertical-line"),
            "dialogs/background.svg": ("center", "topleft", "bottomright"),
            "widgets/panel-background.svg": ("center", "topleft", "bottomright"),
            "widgets/tooltip.svg": ("center", "topleft", "bottomright"),
            "widgets/background.svg": ("center", "topleft", "bottomright"),
            "widgets/translucentbackground.svg": ("center", "topleft", "bottomright"),
        }
        for rel, expected_ids in control_expectations.items():
            for element_id in expected_ids:
                self.assertIn(element_id, ids_by_file[rel], (rel, element_id))
        self.assertIn(
            "hint-focus-over-base",
            ids_by_file["widgets/lineedit.svg"],
        )
        self.assertEqual(
            hint_size("widgets/scrollbar.svg", "hint-scrollbar-size", "width"), "6"
        )
        self.assertEqual(
            hint_size("widgets/scrollbar.svg", "hint-scrollbar-size", "height"), "6"
        )
        self.assertEqual(
            hint_size("widgets/bar_meter_horizontal.svg", "hint-bar-size", "height"), "6"
        )
        self.assertEqual(
            hint_size("widgets/switch.svg", "hint-bar-size", "width"), "38"
        )
        self.assertEqual(
            hint_size("widgets/switch.svg", "hint-bar-size", "height"), "16"
        )
        self.assertEqual(
            hint_size("widgets/slider.svg", "hint-handle-size", "width"), "18"
        )
        self.assertEqual(
            hint_size("widgets/radiobutton.svg", "hint-size", "width"), "16"
        )
        # Mask-corner slice element geometry: corners are rounded arcs; the
        # center is full-area black so KSvg extracts a rounded QRegion.
        dialog_root = svg_roots["dialogs/background.svg"]
        pan = {
            el.attrib.get("id"): el for el in dialog_root.iter()
            if "id" in el.attrib
        }
        self.assertEqual(pan["mask-topleft"][0].attrib["d"].split()[0], "M")
        self.assertIn("A 12,12", pan["mask-topleft"][0].attrib["d"])
        self.assertIn("A 12,12", pan["mask-bottomright"][0].attrib["d"])
        self.assertEqual(pan["mask-center"][0].attrib["fill"], "#000000")
        self.assertEqual(pan["mask-center"][0].attrib["width"], "133")

        readme = (style_root / "README.md").read_text(encoding="utf-8")
        for term in (
            "Dark Forest Plasma Style",
            "X-Plasma-API",
            "12 px rounded corners",
            "ColorScheme-*",
            "No `colors` file",
            "BlurBehindEffect",
            "AdaptiveTransparency",
            "KWindowEffects::enableBlurBehind",
            "widgets/background` (PlasmaComponents",
            "do not pass a blur region",
            "Unbundled Plasma Style assets",
            "default` fallback style",
            "no copied Breeze",
            "MIT license",
            "strong Dark Glass tier",
            "60% fill / 40% see-through",
            "56% fill / 44% see-through",
            "64% fill / 36% see-through",
            "hint-stretch-borders",
            "No-seam geometry",
            "checkerboard",
            "no-blur fallback",
        ):
            self.assertIn(term, readme)
        for forbidden in ("/home/", "/tmp/", "Ant-Dark"):
            self.assertNotIn(forbidden, readme)


if __name__ == "__main__":
    unittest.main(verbosity=2)
