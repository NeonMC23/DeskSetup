#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the Ghostty configuration domain (Milestone 10)."""

from __future__ import annotations

import copy
import hashlib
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

from tools.desksetup import __version__  # noqa: E402
from tools.desksetup import managed_resources as resources  # noqa: E402
from tools.desksetup.builtin_domains import builtin_registry  # noqa: E402
from tools.desksetup.domains.base import DomainOperationError, OperationRequest  # noqa: E402
from tools.desksetup.domains.ghostty import (  # noqa: E402
    ALTERNATE_CONFIG_REL,
    DOMAIN_ID,
    EXPECTED_EFFECTIVE,
    EXPECTED_EXPLICIT_DEFAULTS,
    EXPECTED_FILE_SOURCE,
    EXPECTED_MODE,
    EXPECTED_PREREQUISITES,
    EXPECTED_TARGET,
    MANIFEST_PATH,
    SOURCE_DIR,
    GhosttyDomain,
    GhosttyValidationError,
    active_settings_lines,
    alternate_config_status,
    detect_ghostty,
    validate_ghostty_config_file,
    validate_manifest,
)

CLI = REPO / "desksetup-maintenance"
EXPECTED_CONFIG_HASH = "163fcb06a1f7b3930497a20db7d3d1cf31f4790f9285ac542af974f616436458"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def error_text(payload: dict) -> str:
    if payload.get("error"):
        return str(payload["error"])
    domains = payload.get("domains") or []
    if domains and isinstance(domains[0], dict):
        return str(domains[0].get("error") or "")
    return ""


def _find_ghostty() -> str | None:
    return shutil.which("ghostty")


class GhosttyDomainTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-ghostty-tests-")
        cls.base = Path(cls._tmp.name) / "ghostty base with spaces"
        cls.ghostty = _find_ghostty()
        cls.build_available = cls.ghostty is not None
        cls.class_stage = cls.base / "class stage with spaces"
        cls.build_payload = None
        cls.stage_manifest = None
        if cls.build_available:
            env = cls._env()
            proc = cls._run_cli_static(
                [
                    "build",
                    "--domain", DOMAIN_ID,
                    "--stage-dir", str(cls.class_stage),
                    "--target-root", str(cls.base / "unused-share"),
                    "--state-root", str(cls.base / "unused-state"),
                    "--config-root", str(cls.base / "unused-config"),
                    "--json",
                ],
                env=env,
                timeout=120,
            )
            cls.build_payload = json.loads(proc.stdout)
            cls.stage_manifest = json.loads(
                (cls.class_stage / "STAGE_MANIFEST.json").read_text(encoding="utf-8")
            )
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
        timeout: int = 120,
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

    def require_ghostty(self) -> None:
        if not self.build_available:
            self.skipTest("ghostty binary unavailable; install Ghostty to run build/validation tests")

    def make_case(self, name: str) -> dict:
        self.require_ghostty()
        root = Path(tempfile.mkdtemp(prefix=f"{name} ", dir=self.base))
        return {
            "root": root,
            "share": root / "share",
            "state": root / "state",
            "config": root / "config root with spaces",
            "stage": self.class_stage,
        }

    def case_args(self, case: dict, *, stage: bool = True) -> list[str]:
        args = [
            "--domain", DOMAIN_ID,
            "--target-root", str(case["share"]),
            "--state-root", str(case["state"]),
            "--config-root", str(case["config"]),
        ]
        if stage:
            args += ["--stage-dir", str(case["stage"])]
        return args

    def case_json(self, command: str, case: dict, extra: list[str] | None = None, expect: int = 0, env=None) -> dict:
        stage = command in {"status", "build", "validate", "install", "update"}
        args = [command, *self.case_args(case, stage=stage), *(extra or []), "--json"]
        payload, _ = self.run_json(args, expect=expect, env=env)
        return payload

    def test_01_manifest_inventory_config_and_licensing(self):
        validate_manifest(self.manifest)
        self.assertEqual(self.manifest["domain"], DOMAIN_ID)
        self.assertEqual(self.manifest["license"], "MIT")
        self.assertEqual(self.manifest["settings"], [])
        self.assertEqual(self.manifest["ownedDirectories"], [])
        self.assertFalse(self.manifest.get("generatedFiles"))
        self.assertFalse(self.manifest.get("sources"))
        self.assertEqual(len(self.manifest["files"]), 1)
        entry = self.manifest["files"][0]
        self.assertEqual(entry["source"], EXPECTED_FILE_SOURCE)
        self.assertEqual(entry["target"], EXPECTED_TARGET)
        self.assertEqual(entry.get("root"), "config")
        self.assertEqual(entry.get("mode"), EXPECTED_MODE)
        self.assertEqual(entry.get("origin"), "original-dark-forest-project-asset")
        self.assertEqual(entry.get("license"), "MIT")
        self.assertTrue(entry.get("role"))
        self.assertTrue(entry.get("licenseEvidence"))
        self.assertEqual(entry["sha256"], EXPECTED_CONFIG_HASH)
        self.assertEqual(entry["size"], (SOURCE_DIR / "config").stat().st_size)
        self.assertEqual(sha256_file(SOURCE_DIR / "config"), EXPECTED_CONFIG_HASH)
        self.assertEqual((SOURCE_DIR / "config").stat().st_mode & 0o777, 0o644)
        actual_sources = {
            path.relative_to(SOURCE_DIR).as_posix()
            for path in SOURCE_DIR.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        self.assertEqual(actual_sources, {"config", "manifest.json"})
        cfg = (SOURCE_DIR / "config").read_text(encoding="utf-8")
        for forbidden in ("/home/", "/tmp/", "font-thicken", "font-size = 11.5"):
            self.assertNotIn(forbidden, cfg)
        self.assertEqual(cfg.count("font-size = 10"), 1)
        self.assertLess(cfg.index("font-family = JetBrains Mono"), cfg.index("font-family = Iosevka NF"))
        for line in (
            "font-style = Medium",
            "window-theme = ghostty",
            "window-decoration = auto",
            "window-width = 124",
            "window-height = 30",
            "background-opacity = 0.64",
            "background-blur = true",
            "window-padding-x = 0",
            "window-padding-y = 0",
            "window-padding-balance = true",
            "cursor-style = block",
            "cursor-color = #A7C080",
            "cursor-text = #282828",
            "selection-background = #4B565C",
            "selection-foreground = #D3C6AA",
            "background = #282828",
            "foreground = #D3C6AA",
            "gtk-wide-tabs = false",
            "gtk-toolbar-style = flat",
        ):
            self.assertIn(line, cfg)
        self.assertNotIn("window-save-state", cfg)
        for i, expected in enumerate(EXPECTED_EFFECTIVE["palette"]):
            idx, value = expected.split("=", 1)
            self.assertEqual(int(idx), i)
            self.assertIn(f"palette = {idx}={value.upper()}", cfg)
        self.assertEqual(self.manifest["validation"]["expectedEffective"], EXPECTED_EFFECTIVE)
        self.assertEqual(self.manifest["validation"]["explicitDefaultSettings"], EXPECTED_EXPLICIT_DEFAULTS)
        self.assertEqual(self.manifest["validation"]["tool"], "ghostty")
        self.assertEqual(self.manifest["validation"]["testedVersion"], "1.4.0-2.1")
        self.assertTrue({"+validate-config", "+show-config"}.issubset(set(self.manifest["validation"]["commands"])))
        prereqs = {item["id"]: item for item in self.manifest["prerequisites"]}
        self.assertEqual({k: v["identifier"] for k, v in prereqs.items()}, EXPECTED_PREREQUISITES)
        self.assertTrue(prereqs["ghostty"]["required"])
        self.assertEqual(prereqs["ghostty"]["license"], "MIT")
        self.assertFalse(prereqs["iosevka-nerd-font"]["required"])
        self.assertIn("unresolved", prereqs["iosevka-nerd-font"]["license"])
        self.assertIn("unresolved", prereqs["iosevka-nerd-font"]["upstream"])
        for item in prereqs.values():
            self.assertFalse(item["bundled"])
            self.assertFalse(item["managedAssets"])
        for path in (
            REPO / "tools/desksetup/domains/ghostty.py",
            REPO / "tests/ghostty/test_ghostty.py",
        ):
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:6])
            self.assertIn("SPDX-License-Identifier: MIT", head, str(path))
            self.assertIn("Copyright (c) 2026 NeonMC23", head, str(path))

    def test_02_ghostty_config_validation_effective_and_invalid_rejection(self):
        self.require_ghostty()
        info = detect_ghostty()
        self.assertEqual(info["version"], "1.4.0-arch2.1")
        report = validate_ghostty_config_file(
            SOURCE_DIR / "config", self.manifest["validation"], info
        )
        self.assertTrue(report["ok"])
        self.assertEqual(report["ghosttyVersion"], "1.4.0-arch2.1")
        self.assertTrue(report["validated"])
        # Ghostty itself accepts the canonical config and reports expected effective values.
        with tempfile.TemporaryDirectory(prefix="desksetup-ghostty-direct-") as tmp:
            root = Path(tmp)
            cfg_dir = root / "ghostty"
            cfg_dir.mkdir()
            shutil.copyfile(SOURCE_DIR / "config", cfg_dir / "config")
            home = root / "home"
            home.mkdir()
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(root),
                "LC_ALL": "C",
                "LANG": "C",
            }
            validate = subprocess.run(
                [self.ghostty, "+validate-config"], env=env, capture_output=True, text=True, timeout=30
            )
            self.assertEqual(validate.returncode, 0, validate.stdout + validate.stderr)
            show = subprocess.run(
                [self.ghostty, "+show-config"], env=env, capture_output=True, text=True, timeout=30
            )
            self.assertEqual(show.returncode, 0, show.stderr)
            effective = {}
            for line in show.stdout.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    effective.setdefault(k.strip(), []).append(v.strip())
            self.assertEqual(effective.get("font-family"), ["JetBrains Mono", "Iosevka NF"])
            self.assertEqual(effective.get("font-style"), ["Medium"])
            self.assertEqual(effective.get("font-size"), ["10"])
            self.assertEqual(effective.get("window-width"), ["124"])
            self.assertEqual(effective.get("window-height"), ["30"])
            self.assertEqual(effective.get("background-blur"), ["true"])
            self.assertEqual(effective.get("background-opacity"), ["0.64"])
            self.assertNotIn("font-thicken", effective)
            # Invalid syntax/values are rejected by Ghostty and by the validation helper.
            (cfg_dir / "config").write_text("window-width = not-a-number\n", encoding="utf-8")
            bad = subprocess.run(
                [self.ghostty, "+validate-config"], env=env, capture_output=True, text=True, timeout=30
            )
            self.assertNotEqual(bad.returncode, 0)
            with self.assertRaises(GhosttyValidationError) as ctx:
                validate_ghostty_config_file(
                    cfg_dir / "config", self.manifest["validation"], info
                )
            self.assertIn("invalid value", str(ctx.exception).lower())

    def test_03_build_validate_stage_and_paths_with_spaces(self):
        self.require_ghostty()
        self.assertTrue(self.build_payload["ok"])
        result = self.build_payload["domains"][0]["result"]
        stage = result["stage"]
        self.assertEqual(stage["fileCount"], 1)
        self.assertEqual(stage["generatedCount"], 0)
        self.assertEqual(stage["settingCount"], 0)
        self.assertEqual(result["ghostty"]["version"], "1.4.0-arch2.1")
        self.assertTrue(result["validation"]["ok"])
        staged = self.class_stage / "payload" / EXPECTED_TARGET
        self.assertEqual(staged.stat().st_mode & 0o777, 0o644)
        self.assertEqual(sha256_file(staged), EXPECTED_CONFIG_HASH)
        self.assertNotEqual(self.class_stage.resolve(), (REPO / "build/ghostty-stage").resolve())
        validated, _ = self.run_json(
            [
                "validate", "--domain", DOMAIN_ID,
                "--stage-dir", str(self.class_stage),
                "--target-root", str(self.base / "unused-share"),
                "--state-root", str(self.base / "unused-state"),
                "--config-root", str(self.base / "unused-config"),
            ]
        )
        self.assertTrue(validated["ok"])
        self.assertEqual(
            validated["domains"][0]["result"]["stage"]["packageDigest"],
            stage["packageDigest"],
        )
        tampered = self.base / "tampered stage"
        shutil.copytree(self.class_stage, tampered)
        (tampered / "payload" / EXPECTED_TARGET).write_text("background = #000000\n", encoding="utf-8")
        bad, _ = self.run_json(
            [
                "validate", "--domain", DOMAIN_ID,
                "--stage-dir", str(tampered),
                "--target-root", str(self.base / "unused-share"),
                "--state-root", str(self.base / "unused-state"),
                "--config-root", str(self.base / "unused-config"),
            ],
            expect=1,
        )
        self.assertIn("checksum", error_text(bad).lower())
        # Stage path safety.
        with self.assertRaises(resources.ResourceLifecycleError):
            resources.validate_stage_path(REPO, SOURCE_DIR, REPO)
        with self.assertRaises(resources.ResourceLifecycleError):
            resources.validate_stage_path(REPO / "configurations" / "ghostty-stage", SOURCE_DIR, REPO)

    def test_04_status_dry_run_clean_install_modes_and_idempotence(self):
        case = self.make_case("clean install")
        status = self.case_json("status", case)
        report = status["domains"][0]
        self.assertEqual(report["status"], "supported")
        self.assertEqual(report["details"]["managedFiles"], 0)
        self.assertEqual(report["details"]["unmanagedFiles"], [])
        self.assertTrue(report["details"]["ghostty"]["available"])
        self.assertEqual(report["details"]["ghostty"]["version"], "1.4.0-arch2.1")
        self.assertFalse(report["details"]["alternateConfigConflict"]["conflict"])
        self.assertEqual(
            [item["id"] for item in report["details"]["externalPrerequisites"]],
            list(EXPECTED_PREREQUISITES),
        )
        for leaf in ("share", "state", "config"):
            self.assertFalse(case[leaf].exists())
        dry = self.case_json("install", case, ["--use-existing-stage", "--dry-run"])
        plan = dry["domains"][0]["result"]
        self.assertEqual(plan["changes"]["create"], [EXPECTED_TARGET])
        self.assertEqual(plan["conflicts"], [])
        self.assertTrue(plan["backup"]["required"])
        self.assertFalse(plan["backup"]["created"])
        for leaf in ("share", "state", "config"):
            self.assertFalse(case[leaf].exists())
        installed = self.case_json("install", case, ["--use-existing-stage"])
        result = installed["domains"][0]["result"]
        self.assertTrue(installed["ok"])
        self.assertEqual(result["changes"]["create"], [EXPECTED_TARGET])
        self.assertTrue(result["backup"]["created"])
        config_path = case["config"] / EXPECTED_TARGET
        self.assertEqual(config_path.stat().st_mode & 0o777, 0o644)
        self.assertEqual(sha256_file(config_path), EXPECTED_CONFIG_HASH)
        self.assertTrue((case["state"] / "ghostty/installation.json").is_file())
        status2 = self.case_json("status", case)
        self.assertEqual(status2["domains"][0]["status"], "installed")
        self.assertEqual(status2["domains"][0]["details"]["lifecycleState"], "managed-ok")
        self.assertTrue(status2["domains"][0]["details"]["verification"]["ok"])
        verify, _ = self.run_json(["verify", *self.case_args(case, stage=False), "--json"])
        self.assertEqual(verify["domains"][0]["result"]["okFiles"], 1)
        pre_backup = Path(result["backup"]["destination"])
        backup_verify, _ = self.run_json(
            ["verify", "--domain", DOMAIN_ID, "--backup", str(pre_backup), "--json"]
        )
        self.assertTrue(backup_verify["domains"][0]["result"]["ok"])
        noop_dry = self.case_json("update", case, ["--use-existing-stage", "--dry-run"])
        self.assertFalse(noop_dry["domains"][0]["result"]["updateRequired"])
        self.assertEqual(noop_dry["domains"][0]["result"]["changes"]["unchanged"], [EXPECTED_TARGET])
        noop = self.case_json("update", case, ["--use-existing-stage"])
        self.assertTrue(noop["domains"][0]["result"]["alreadyUpToDate"])
        self.assertEqual(len(list((case["state"] / "ghostty/backups").iterdir())), 1)

    def test_05_adoption_preserves_original_bytes_modes_and_adjacent_files(self):
        case = self.make_case("adoption")
        config_path = case["config"] / EXPECTED_TARGET
        config_path.parent.mkdir(parents=True)
        original = b"background = #000000\nfont-size = 14\n# legacy user config\n"
        config_path.write_bytes(original)
        os.chmod(config_path, 0o600)
        alt = case["config"] / ALTERNATE_CONFIG_REL
        alt.write_text("# comments-only template\n\n   # indented comment\n", encoding="utf-8")
        backup_file = case["config"] / "ghostty/config.backup"
        backup_file.write_bytes(b"old backup bytes\n")
        status = self.case_json("status", case)
        self.assertEqual(status["domains"][0]["status"], "unmanaged")
        self.assertEqual(status["domains"][0]["details"]["unmanagedFiles"], [EXPECTED_TARGET])
        self.assertFalse(status["domains"][0]["details"]["alternateConfigConflict"]["conflict"])
        dry_conflict = self.case_json("install", case, ["--use-existing-stage", "--dry-run"])
        conflict_result = dry_conflict["domains"][0]["result"]
        self.assertEqual(conflict_result["changes"]["conflict"], [EXPECTED_TARGET])
        self.assertFalse(conflict_result["backup"]["required"])
        self.assertIn(ALTERNATE_CONFIG_REL, conflict_result["preserved"])
        self.assertIn("ghostty/config.backup", conflict_result["preserved"])
        dry_adopt = self.case_json(
            "install", case, ["--use-existing-stage", "--dry-run", "--adopt-existing"]
        )
        adopt_result = dry_adopt["domains"][0]["result"]
        self.assertEqual(adopt_result["changes"]["replace"], [EXPECTED_TARGET])
        self.assertEqual(adopt_result["conflicts"], [])
        adopted = self.case_json("install", case, ["--use-existing-stage", "--adopt-existing"])
        self.assertTrue(adopted["ok"])
        backup_dir = Path(adopted["domains"][0]["result"]["backup"]["destination"])
        backup_manifest = json.loads((backup_dir / "BACKUP_MANIFEST.json").read_text(encoding="utf-8"))
        entry = backup_manifest["entries"][0]
        self.assertEqual(entry["origin"], "adopted-existing")
        self.assertEqual(entry["mode"], "0600")
        self.assertEqual((backup_dir / "payload" / EXPECTED_TARGET).read_bytes(), original)
        self.assertEqual(config_path.stat().st_mode & 0o777, 0o644)
        self.assertEqual(sha256_file(config_path), EXPECTED_CONFIG_HASH)
        self.assertEqual(alt.read_text(encoding="utf-8"), "# comments-only template\n\n   # indented comment\n")
        self.assertEqual(backup_file.read_bytes(), b"old backup bytes\n")
        restored = self.case_json("restore", case, ["--backup", str(backup_dir)])
        self.assertTrue(restored["ok"])
        self.assertEqual(config_path.read_bytes(), original)
        self.assertEqual(config_path.stat().st_mode & 0o777, 0o600)
        self.assertFalse((case["state"] / "ghostty/installation.json").exists())
        self.assertEqual(alt.read_text(encoding="utf-8"), "# comments-only template\n\n   # indented comment\n")

    def test_06_parser_and_alternate_config_conflict_protection(self):
        self.assertEqual(active_settings_lines(""), [])
        self.assertEqual(active_settings_lines("\n# comment\n   # indented\n\t# tabbed\n\n"), [])
        active = active_settings_lines(
            "# comment\n"
            "background = #282828\n"
            "font-family = \"JetBrains Mono\"\n"
            "font-family = \"A\\\\#B\"\n"
            "key = value # inline comment is still part of value\n"
            "\\#not-a-comment\n"
        )
        self.assertEqual([lineno for lineno, _ in active], [2, 3, 4, 5, 6])
        self.assertIn("background = #282828", active[0][1])
        self.assertIn("\\#not-a-comment", active[-1][1])

        case = self.make_case("alternate conflict")
        alt = case["config"] / ALTERNATE_CONFIG_REL
        alt.parent.mkdir(parents=True)
        alt.write_text("# auto-generated template\n\n  # still only a comment\n", encoding="utf-8")
        alt_before = alt.read_bytes()
        status = self.case_json("status", case)
        self.assertEqual(status["domains"][0]["status"], "supported")
        self.assertEqual(status["domains"][0]["details"]["alternateConfigConflict"]["state"], "comments-only")
        dry = self.case_json("install", case, ["--use-existing-stage", "--dry-run"])
        self.assertEqual(dry["domains"][0]["result"]["conflicts"], [])
        installed = self.case_json("install", case, ["--use-existing-stage"])
        self.assertTrue(installed["ok"])
        self.assertEqual(alt.read_bytes(), alt_before)
        # Active setting in config.ghostty is a hard conflict even with adoption.
        alt.write_text("# template comment\nbackground = #000000\n", encoding="utf-8")
        alt_after = alt.read_bytes()
        conflict_status = self.case_json("status", case)
        report = conflict_status["domains"][0]
        self.assertEqual(report["status"], "incomplete")
        alt_info = report["details"]["alternateConfigConflict"]
        self.assertTrue(alt_info["conflict"])
        self.assertEqual(alt_info["activeSettings"], 1)
        self.assertIn("would override", alt_info["reason"])
        for extra in (
            ["--use-existing-stage", "--dry-run"],
            ["--use-existing-stage", "--dry-run", "--adopt-existing"],
            ["--use-existing-stage", "--adopt-existing"],
        ):
            blocked = self.case_json("update", case, extra, expect=1 if "--dry-run" not in extra else 0)
            if "--dry-run" in extra:
                result = blocked["domains"][0]["result"]
                self.assertIn(ALTERNATE_CONFIG_REL, result["changes"]["conflict"])
                self.assertTrue(result["conflicts"])
                self.assertFalse(result["backup"]["required"])
            else:
                self.assertIn("deployment blocked by conflicts", error_text(blocked))
        self.assertEqual(alt.read_bytes(), alt_after)
        self.assertEqual(sha256_file(case["config"] / EXPECTED_TARGET), EXPECTED_CONFIG_HASH)
        # Restoring comments-only alternate file unblocks status/deployment.
        alt.write_bytes(alt_before)
        unblocked = self.case_json("status", case)
        self.assertEqual(unblocked["domains"][0]["status"], "installed")
        self.assertFalse(unblocked["domains"][0]["details"]["alternateConfigConflict"]["conflict"])
        update_dry = self.case_json("update", case, ["--use-existing-stage", "--dry-run"])
        self.assertFalse(update_dry["domains"][0]["result"]["updateRequired"])
        # Non-regular alternate path is also a hard conflict.
        alt.unlink()
        alt.mkdir()
        dir_status = self.case_json("status", case)
        self.assertTrue(dir_status["domains"][0]["details"]["alternateConfigConflict"]["conflict"])
        self.assertEqual(dir_status["domains"][0]["details"]["alternateConfigConflict"]["state"], "directory")
        blocked_dir = self.case_json("update", case, ["--use-existing-stage", "--dry-run"])
        self.assertTrue(blocked_dir["domains"][0]["result"]["conflicts"])

    def test_07_backup_restore_absence_and_ownership_bounded_removal(self):
        case = self.make_case("restore absence")
        installed = self.case_json("install", case, ["--use-existing-stage"])
        pre_backup = Path(installed["domains"][0]["result"]["backup"]["destination"])
        config_path = case["config"] / EXPECTED_TARGET
        # Manual backup restore to installed state.
        manual = self.case_json("backup", case, ["--label", "manual"])
        manual_dir = Path(manual["domains"][0]["result"]["backup"]["destination"])
        self.assertTrue(manual["domains"][0]["result"]["verified"])
        config_path.write_text("background = #000000\n", encoding="utf-8")
        os.chmod(config_path, 0o600)
        broken_status = self.case_json("status", case)
        self.assertEqual(broken_status["domains"][0]["status"], "incomplete")
        verify_bad, _ = self.run_json(
            ["verify", *self.case_args(case, stage=False), "--json"], expect=1
        )
        self.assertFalse(verify_bad["domains"][0]["result"]["ok"])
        update_dry = self.case_json("update", case, ["--use-existing-stage", "--dry-run"])
        self.assertEqual(update_dry["domains"][0]["result"]["changes"]["replace"], [EXPECTED_TARGET])
        updated = self.case_json("update", case, ["--use-existing-stage"])
        self.assertTrue(updated["domains"][0]["result"]["verification"]["ok"])
        self.assertEqual(config_path.stat().st_mode & 0o777, 0o644)
        restored_manual = self.case_json("restore", case, ["--backup", str(manual_dir)])
        self.assertTrue(restored_manual["domains"][0]["result"]["verification"]["ok"])
        self.assertEqual(sha256_file(config_path), EXPECTED_CONFIG_HASH)
        # Adjacent unmanaged files are preserved when restoring pre-install absence.
        backup_file = case["config"] / "ghostty/config.backup"
        backup_file.write_bytes(b"keep-backup\n")
        theme_file = case["config"] / "ghostty/themes/custom"
        theme_file.parent.mkdir(parents=True)
        theme_file.write_text("theme data\n", encoding="utf-8")
        pre_restore = self.case_json("restore", case, ["--backup", str(pre_backup)])
        self.assertEqual(pre_restore["domains"][0]["result"]["changes"]["remove"], [EXPECTED_TARGET])
        self.assertFalse(config_path.exists())
        self.assertFalse((case["state"] / "ghostty/installation.json").exists())
        self.assertEqual(backup_file.read_bytes(), b"keep-backup\n")
        self.assertEqual(theme_file.read_text(encoding="utf-8"), "theme data\n")
        # When no adjacent files exist, removing the managed file prunes empty dirs.
        clean = self.make_case("prune empty")
        clean_install = self.case_json("install", clean, ["--use-existing-stage"])
        clean_backup = Path(clean_install["domains"][0]["result"]["backup"]["destination"])
        self.case_json("restore", clean, ["--backup", str(clean_backup)])
        self.assertFalse((clean["config"] / EXPECTED_TARGET).exists())
        self.assertFalse((clean["config"] / "ghostty").exists())

    def test_08_rollback_and_interrupted_recovery(self):
        case = self.make_case("rollback")
        req = OperationRequest(
            command="install",
            target_root=case["share"],
            state_root=case["state"],
            config_root=case["config"],
            stage_dir=case["stage"],
            use_existing_stage=True,
        )
        with mock.patch.object(
            resources,
            "_atomic_deploy_file",
            side_effect=resources.ResourceLifecycleError("injected deployment failure"),
        ):
            with self.assertRaises(DomainOperationError) as ctx:
                GhosttyDomain().execute("install", req)
        self.assertIn("injected deployment failure", str(ctx.exception))
        self.assertFalse((case["config"] / EXPECTED_TARGET).exists())
        self.assertFalse((case["state"] / "ghostty/installation.json").exists())
        self.assertEqual(resources.pending_transactions(case["state"] / "ghostty"), [])
        self.assertEqual(self.case_json("status", case)["domains"][0]["status"], "supported")

        installed = self.case_json("install", case, ["--use-existing-stage"])
        backup_dir = Path(installed["domains"][0]["result"]["backup"]["destination"])
        backup_manifest, _ = resources.verify_backup(backup_dir, domain_id=DOMAIN_ID)
        config_path = case["config"] / EXPECTED_TARGET
        config_path.write_bytes(b"partial deployment\n")
        tx_dir = case["state"] / "ghostty/transactions"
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
            "stateDir": str((case["state"] / "ghostty").resolve()),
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
        self.assertEqual(resources.pending_transactions(case["state"] / "ghostty"), [])
        self.assertEqual(self.case_json("status", case)["domains"][0]["status"], "supported")
        self.assertFalse(config_path.exists())

    def test_09_missing_ghostty_prerequisite_and_override_rejection(self):
        case = self.make_case("missing ghostty")
        fake_bin = case["root"] / "empty bin"
        fake_bin.mkdir()
        env = self._env(
            {
                "PATH": str(fake_bin),
                "HOME": str(case["root"] / "home"),
                "XDG_CONFIG_HOME": str(case["config"]),
            }
        )
        status, _ = self.run_json(
            [
                "status", "--domain", DOMAIN_ID,
                "--target-root", str(case["share"]),
                "--state-root", str(case["state"]),
                "--config-root", str(case["config"]),
                "--stage-dir", str(case["stage"]),
                "--json",
            ],
            env=env,
        )
        report = status["domains"][0]
        self.assertEqual(report["status"], "unavailable")
        self.assertFalse(report["details"]["ghostty"]["available"])
        self.assertIn("Ghostty executable was not found", report["details"]["ghostty"]["error"])
        stage_new = case["root"] / "missing stage"
        build, _ = self.run_json(
            [
                "build", "--domain", DOMAIN_ID,
                "--stage-dir", str(stage_new),
                "--target-root", str(case["share"]),
                "--state-root", str(case["state"]),
                "--config-root", str(case["config"]),
            ],
            expect=1,
            env=env,
        )
        self.assertIn("Ghostty executable was not found", error_text(build))
        self.assertFalse(stage_new.exists())
        self.assertFalse(case["share"].exists())
        self.assertFalse(case["state"].exists())
        self.assertFalse(case["config"].exists())
        # Top Bar-only overrides rejected by the domain.
        rejected, _ = self.run_json(
            [
                "build", "--domain", DOMAIN_ID,
                "--stage-dir", str(case["root"] / "override stage"),
                "--target-root", str(case["share"]),
                "--state-root", str(case["state"]),
                "--config-root", str(case["config"]),
                "--source-dir", str(SOURCE_DIR),
            ],
            expect=1,
        )
        self.assertIn("Top Bar-only", error_text(rejected))

    def test_10_six_domain_coexistence_and_documentation_invariants(self):
        self.require_ghostty()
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
        self.assertTrue(domain.descriptor.expected_environment.startswith("Linux + KDE Plasma 6"))
        with tempfile.TemporaryDirectory(prefix="desksetup-ghostty-all-") as tmp:
            root = Path(tmp)
            payload, _ = self.run_json(
                [
                    "status",
                    "--target-root", str(root / "share"),
                    "--state-root", str(root / "state"),
                    "--config-root", str(root / "config"),
                    "--lib-root", str(root / "lib"),
                    "--json",
                ]
            )
            self.assertEqual(
                [item["id"] for item in payload["domains"]],
                ["topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"],
            )
            self.assertEqual(
                [item["status"] for item in payload["domains"]],
                ["supported", "supported", "supported", "supported", "supported", "supported"],
            )
            ghostty = payload["domains"][5]
            self.assertEqual(ghostty["details"]["ghostty"]["version"], "1.4.0-arch2.1")
            self.assertFalse(ghostty["details"]["alternateConfigConflict"]["conflict"])
            self.assertEqual(
                [item["id"] for item in ghostty["details"]["externalPrerequisites"]],
                list(EXPECTED_PREREQUISITES),
            )
            for leaf in ("share", "state", "config", "lib"):
                self.assertFalse((root / leaf).exists())
            human = self.run_cli(
                [
                    "status",
                    "--target-root", str(root / "share"),
                    "--state-root", str(root / "state"),
                    "--config-root", str(root / "config"),
                    "--lib-root", str(root / "lib"),
                ]
            )
            self.assertIn("DOMAIN ghostty status=supported", human.stdout)

        self.assertEqual(__version__, "0.13.0-milestone13")
        doc = (REPO / "docs/ghostty.md").read_text(encoding="utf-8")
        cli_doc = (REPO / "docs/cli.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        config_doc = (REPO / "configurations/ghostty/README.md").read_text(encoding="utf-8")
        migration = (REPO / "docs/migration.md").read_text(encoding="utf-8")
        for term in (
            "Milestone 10", "JetBrains Mono", "Iosevka NF", "unresolved",
            "font-style", "font-size", "10", "124", "30", "0.64",
            "background-blur", "config.ghostty", "hard conflict",
            "never modified", "+validate-config", "+show-config",
            "Noto", "KWin", "OFL-1.1-no-RFN", "Exclusions" if "Exclusions" in doc else "Explicit exclusions",
            "Licensing and provenance caveats", "Manual post-deployment acceptance checklist",
            "Forest Retro", "Everforest x Gruvbox", "window-save-state",
        ):
            self.assertIn(term, doc, term)
        self.assertNotRegex(doc, r"/home/[A-Za-z0-9._-]+")
        self.assertNotIn("/tmp/" + "opencode", doc)
        self.assertNotIn("299", doc)
        self.assertNotIn("300", doc)
        self.assertIn("0.13.0-milestone13", cli_doc)
        self.assertIn("six fully integrated", cli_doc)
        self.assertIn("Ghostty integration", cli_doc)
        self.assertIn("domains/ghostty.py", cli_doc)
        self.assertIn("tests/ghostty/test_ghostty.py", cli_doc)
        self.assertIn("0.13.0-milestone13", readme)
        self.assertIn("Six domains are genuinely supported today", readme)
        self.assertIn("docs/ghostty.md", readme)
        self.assertIn("`ghostty`", readme)
        self.assertIn("resources/config", config_doc)
        self.assertIn("resources/manifest.json", config_doc)
        self.assertIn("docs/ghostty.md", config_doc)
        self.assertIn("ghostty", migration.lower())
        self.assertIn("managed by the `ghostty` domain", migration)


if __name__ == "__main__":
    unittest.main()
