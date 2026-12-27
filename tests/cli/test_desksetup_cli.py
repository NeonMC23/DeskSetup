#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for the global DeskSetup CLI."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.desksetup import __version__, maintenance as cli_module  # noqa: E402
from tools.desksetup.builtin_domains import builtin_registry  # noqa: E402
from tools.desksetup.core import (  # noqa: E402
    DomainRegistry,
    Orchestrator,
    UsageError,
)
from tools.desksetup.domains.base import (  # noqa: E402
    DomainAdapter,
    DomainDescriptor,
    DomainError,
    DomainOperationError,
    DomainStatus,
    DomainStatusReport,
    DomainUnavailableError,
    OperationRequest,
)
from tools.desksetup.platform_profile import (  # noqa: E402
    PlatformProfile,
    default_config_root,
    detect_platform,
)
from tools.desksetup.state import StateLayout  # noqa: E402

CLI = REPO / "desksetup-maintenance"
BUILD_TOOL = REPO / "tools/topbar/build_stage.py"
SOURCE_DIR = REPO / "themes/dark-forest/plasma"
INVENTORY = REPO / "docs/topbar-source-inventory.json"
ALL_CAPABILITIES = [
    "status",
    "build",
    "validate",
    "install",
    "update",
    "backup",
    "verify",
    "restore",
    "recover",
]
CHANGED_REL = "plasma/topbar/TopBarStyle.qml"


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


class StubDomain(DomainAdapter):
    def __init__(
        self,
        domain_id: str,
        status: DomainStatus = DomainStatus.SUPPORTED,
        *,
        capabilities: tuple[str, ...] = ("status",),
        preflight_error: Exception | None = None,
        status_error: Exception | None = None,
        execute_error: Exception | None = None,
        execute_code: int = 0,
    ) -> None:
        self.descriptor = DomainDescriptor(
            id=domain_id,
            name=f"Stub {domain_id}",
            description="Test domain",
            capabilities=capabilities,
            expected_environment="test",
        )
        self._status = status
        self.preflight_error = preflight_error
        self.status_error = status_error
        self.execute_error = execute_error
        self.execute_code = execute_code
        self.preflight_calls = 0
        self.execute_calls: list[str] = []

    def preflight(self, request: OperationRequest) -> None:
        self.preflight_calls += 1
        if self.preflight_error is not None:
            raise self.preflight_error

    def status(self, request: OperationRequest) -> DomainStatusReport:
        if self.status_error is not None:
            raise self.status_error
        return DomainStatusReport(
            descriptor=self.descriptor,
            status=self._status,
            summary=f"stub status {self._status.value}",
            details={"stub": True},
        )

    def execute(self, command: str, request: OperationRequest) -> tuple[dict, int]:
        self.execute_calls.append(command)
        if self.execute_error is not None:
            raise self.execute_error
        return {"command": command, "stub": self.descriptor.id}, self.execute_code


class DesksetupCliTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-cli-tests-")
        cls.base = Path(cls._tmp.name)
        cls.stage1 = cls.base / "stage1"
        cls.stage2 = cls.base / "stage2"
        unused_target = cls.base / "unused-target"
        unused_state = cls.base / "unused-state"

        build_proc = cls._run_cli_static([
            "build",
            "--domain", "topbar",
            "--stage-dir", str(cls.stage1),
            "--source-dir", str(SOURCE_DIR),
            "--inventory", str(INVENTORY),
            "--target-root", str(unused_target),
            "--state-root", str(unused_state),
            "--json",
        ])
        cls.build_payload = json.loads(build_proc.stdout)
        cls.stage1_manifest = json.loads(
            (cls.stage1 / "STAGE_MANIFEST.json").read_text(encoding="utf-8")
        )
        cls.stage1_hashes = {
            entry["path"]: entry["sha256"]
            for entry in cls.stage1_manifest["files"]
        }
        cls.stage1_digest = cls.build_payload["domains"][0]["result"]["stage"][
            "packageDigest"
        ]

        # Build a second valid staging package with one changed canonical file.
        cls.source2 = cls.base / "source2"
        shutil.copytree(SOURCE_DIR, cls.source2)
        changed_file = cls.source2 / "topbar/TopBarStyle.qml"
        changed_file.write_text(
            changed_file.read_text(encoding="utf-8")
            + "\n// global CLI lifecycle test\n",
            encoding="utf-8",
        )
        inventory2 = json.loads(INVENTORY.read_text(encoding="utf-8"))
        for entry in inventory2["files"]:
            if entry["path"] == CHANGED_REL:
                entry["sha256"] = sha256_file(changed_file)
                break
        else:
            raise RuntimeError(f"inventory entry not found: {CHANGED_REL}")
        cls.inventory2 = cls.base / "inventory2.json"
        cls.inventory2.write_text(
            json.dumps(inventory2, indent=2) + "\n", encoding="utf-8"
        )
        stage2_proc = subprocess.run(
            [
                sys.executable,
                str(BUILD_TOOL),
                "stage",
                "--source-dir", str(cls.source2),
                "--inventory", str(cls.inventory2),
                "--stage-dir", str(cls.stage2),
            ],
            cwd=str(REPO),
            env=cls._env(),
            capture_output=True,
            text=True,
            timeout=180,
        )
        if stage2_proc.returncode != 0:
            raise RuntimeError(
                f"second stage build failed: {stage2_proc.stdout}\n{stage2_proc.stderr}"
            )
        validate_proc = cls._run_cli_static([
            "validate",
            "--domain", "topbar",
            "--stage-dir", str(cls.stage2),
            "--source-dir", str(cls.source2),
            "--inventory", str(cls.inventory2),
            "--json",
        ])
        validate_payload = json.loads(validate_proc.stdout)
        cls.stage2_digest = validate_payload["domains"][0]["result"]["stage"][
            "packageDigest"
        ]
        cls.stage2_manifest = json.loads(
            (cls.stage2 / "STAGE_MANIFEST.json").read_text(encoding="utf-8")
        )
        cls.stage2_hashes = {
            entry["path"]: entry["sha256"]
            for entry in cls.stage2_manifest["files"]
        }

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
        cls, args: list[str], expect: int = 0, timeout: int = 180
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

    def run_cli(
        self, args: list[str], expect: int = 0, timeout: int = 180
    ) -> subprocess.CompletedProcess:
        return self._run_cli_static(args, expect=expect, timeout=timeout)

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

    def test_01_entry_help_version_and_usage_errors(self):
        version = self.run_cli(["--version"])
        self.assertEqual(version.stdout.strip(), f"desksetup {__version__}")

        help_proc = self.run_cli(["--help"])
        for command in (
            "status", "build", "validate", "install", "update",
            "backup", "verify", "restore", "recover",
        ):
            self.assertIn(command, help_proc.stdout)
        for option in (
            "--domain", "--json", "--target-root", "--state-root",
            "--config-root", "--version", "Exit codes:",
        ):
            self.assertIn(option, help_proc.stdout)

        status_help = self.run_cli(["status", "--help"])
        for option in ("--domain", "--json", "--stage-dir", "--config-root", "--lib-root"):
            self.assertIn(option, status_help.stdout)

        no_command = self.run_cli([])
        self.assertIn("usage: desksetup-maintenance", no_command.stdout)

        unknown, _ = self.run_json(["frobnicate"], expect=2)
        self.assertFalse(unknown["ok"])
        self.assertEqual(unknown["exitCode"], 2)
        self.assertIn("invalid choice", unknown["error"])

        with tempfile.TemporaryDirectory(prefix="desksetup-cli-usage-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            missing_domain, _ = self.run_json(
                [
                    "status",
                    "--domain", "missing",
                    "--target-root", str(target),
                    "--state-root", str(state),
                ],
                expect=2,
            )
            self.assertFalse(missing_domain["ok"])
            self.assertEqual(missing_domain["exitCode"], 2)
            self.assertIn("unknown domain", missing_domain["error"])
            self.assertIn("topbar", missing_domain["error"])

            missing_backup, _ = self.run_json(
                [
                    "restore",
                    "--target-root", str(target),
                    "--state-root", str(state),
                ],
                expect=2,
            )
            self.assertEqual(missing_backup["exitCode"], 2)
            self.assertIn("--backup", missing_backup["error"])
            self.assertFalse(target.exists())
            self.assertFalse(state.exists())

    def test_02_status_supported_read_only_and_json(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-cli-status-") as tmp:
            root = Path(tmp)
            target, state, stage = root / "target", root / "state", root / "stage"
            human = self.run_cli([
                "status",
                "--domain", "topbar",
                "--target-root", str(target),
                "--state-root", str(state),
                "--stage-dir", str(stage),
            ])
            self.assertIn(f"DeskSetup {__version__}", human.stdout)
            self.assertIn("PLATFORM ", human.stdout)
            self.assertIn("DOMAIN topbar status=supported", human.stdout)
            self.assertIn("automatic_panel_editing: unsupported", human.stdout)

            # Global options before the subcommand are accepted as well.
            payload, _ = self.run_json([
                "--json",
                "--domain", "topbar",
                "status",
                "--target-root", str(target),
                "--state-root", str(state),
                "--stage-dir", str(stage),
            ])
            self.assertEqual(payload["schemaVersion"], 1)
            self.assertEqual(payload["command"], "status")
            self.assertEqual(payload["version"], __version__)
            self.assertTrue(payload["ok"])
            self.assertIn("platform", payload)
            self.assertEqual(len(payload["domains"]), 1)
            domain = payload["domains"][0]
            self.assertEqual(domain["id"], "topbar")
            self.assertEqual(domain["status"], "supported")
            self.assertEqual(domain["capabilities"], ALL_CAPABILITIES)
            self.assertIn("Top Bar", domain["name"])
            details = domain["details"]
            self.assertEqual(details["lifecycleState"], "not-installed")
            self.assertFalse(details["managed"])
            self.assertEqual(details["managedFiles"], 0)
            self.assertFalse(details["pendingRecovery"])
            self.assertFalse(
                details["panelIntegration"]["automaticPanelEditingSupported"]
            )
            self.assertEqual(
                details["stateDir"], str((state / "topbar").resolve())
            )
            self.assertFalse(target.exists())
            self.assertFalse(state.exists())
            self.assertFalse(stage.exists())

            config = root / "config"
            all_domains, _ = self.run_json([
                "status",
                "--target-root", str(target),
                "--state-root", str(state),
                "--config-root", str(config),
                "--lib-root", str(root / "lib"),
            ])
            self.assertEqual(
                [item["id"] for item in all_domains["domains"]],
                ["topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"],
            )
            self.assertEqual(
                [item["status"] for item in all_domains["domains"]],
                ["supported", "supported", "supported", "supported", "supported", "supported"],
            )
            self.assertFalse(target.exists())
            self.assertFalse(state.exists())
            self.assertFalse(config.exists())

            ambiguous, _ = self.run_json(
                [
                    "status",
                    "--target-root", str(target),
                    "--state-root", str(state),
                    "--config-root", str(config),
                    "--lib-root", str(root / "lib"),
                    "--stage-dir", str(stage),
                ],
                expect=2,
            )
            self.assertIn("--stage-dir", ambiguous["error"])
            self.assertFalse(target.exists())
            self.assertFalse(state.exists())
            self.assertFalse(config.exists())

    def test_03_status_classification_and_stub_domains(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-cli-status-states-") as tmp:
            root = Path(tmp)
            target, state, stage = root / "target", root / "state", root / "stage"
            unmanaged_rel = (
                "plasma/plasmoids/org.darkforest.topbar.center/metadata.json"
            )
            unmanaged_file = target / unmanaged_rel
            unmanaged_file.parent.mkdir(parents=True)
            unmanaged_file.write_text("{}\n", encoding="utf-8")
            payload, _ = self.run_json([
                "status",
                "--domain", "topbar",
                "--target-root", str(target),
                "--state-root", str(state),
                "--stage-dir", str(stage),
            ])
            domain = payload["domains"][0]
            self.assertEqual(domain["status"], "unmanaged")
            self.assertEqual(domain["details"]["lifecycleState"], "unmanaged-existing")
            self.assertIn(unmanaged_rel, domain["details"]["unmanagedFiles"])
            self.assertFalse(state.exists())

            adapters = []
            for index, status in enumerate(DomainStatus):
                adapters.append(
                    StubDomain(
                        f"stub-{index}",
                        status,
                        capabilities=("status",),
                    )
                )
            registry = DomainRegistry(adapters)
            out, err = io.StringIO(), io.StringIO()
            exit_code = cli_module.main(
                [
                    "--json",
                    "status",
                    "--target-root", str(root / "stub-target"),
                    "--state-root", str(root / "stub-state"),
                ],
                registry=registry,
                stdout=out,
                stderr=err,
            )
            self.assertEqual(exit_code, 0)
            stub_payload = json.loads(out.getvalue())
            self.assertEqual(
                [item["status"] for item in stub_payload["domains"]],
                [
                    "supported",
                    "installed",
                    "unmanaged",
                    "unavailable",
                    "incomplete",
                ],
            )

            error_registry = DomainRegistry([
                StubDomain(
                    "offline",
                    status_error=DomainUnavailableError("backend unavailable"),
                ),
                StubDomain(
                    "broken",
                    status_error=DomainError("state inspection failed"),
                ),
            ])
            orchestrator = Orchestrator(error_registry, detect_platform())
            reports = orchestrator.collect_status(
                None,
                OperationRequest(
                    command="status",
                    target_root=root / "err-target",
                    state_root=root / "err-state",
                ),
            )
            self.assertEqual(
                [report.status for report in reports],
                [DomainStatus.UNAVAILABLE, DomainStatus.INCOMPLETE],
            )
            self.assertIn("backend unavailable", reports[0].details["error"])
            self.assertIn("state inspection failed", reports[1].details["error"])

    def test_04_registry_planning_order_and_safety(self):
        root = Path(tempfile.gettempdir())
        request = OperationRequest(
            command="build",
            target_root=root / "desksetup-plan-target",
            state_root=root / "desksetup-plan-state",
        )
        valid = dict(
            id="sample",
            name="Sample",
            description="Sample",
            capabilities=("status",),
            expected_environment="test",
        )
        with self.assertRaises(ValueError):
            DomainDescriptor(**{**valid, "id": "Bad_ID"})
        with self.assertRaises(ValueError):
            DomainDescriptor(**{**valid, "capabilities": ("status", "status")})
        with self.assertRaises(ValueError):
            DomainDescriptor(**{**valid, "capabilities": ("status", "nope")})

        first = StubDomain(
            "first", capabilities=("status", "build")
        )
        no_build = StubDomain("no-build", capabilities=("status",))
        registry = DomainRegistry([first, no_build])
        with self.assertRaises(ValueError):
            registry.register(first)
        with self.assertRaises(UsageError):
            registry.require("absent")
        orchestrator = Orchestrator(registry, detect_platform())
        with self.assertRaises(UsageError):
            orchestrator.build_plan("build", None, request)
        self.assertEqual(first.preflight_calls, 0)
        self.assertEqual(first.execute_calls, [])

        ready = StubDomain("ready", capabilities=("status", "build"))
        unavailable = StubDomain(
            "unavailable",
            capabilities=("status", "build"),
            preflight_error=DomainUnavailableError("missing toolchain"),
        )
        registry = DomainRegistry([ready, unavailable])
        orchestrator = Orchestrator(registry, detect_platform())
        with self.assertRaises(DomainUnavailableError):
            orchestrator.build_plan("build", None, request)
        self.assertEqual(ready.execute_calls, [])
        self.assertEqual(unavailable.execute_calls, [])

        left = StubDomain("left", capabilities=("status", "build"))
        right = StubDomain("right", capabilities=("status", "build"))
        registry = DomainRegistry([left, right])
        orchestrator = Orchestrator(registry, detect_platform())
        plan = orchestrator.build_plan("build", None, request)
        self.assertEqual(plan.domain_ids, ("left", "right"))
        outcome = orchestrator.execute_plan(plan, request)
        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.exit_code, 0)
        self.assertEqual(
            [result.domain for result in outcome.results], ["left", "right"]
        )
        self.assertEqual(left.execute_calls, ["build"])
        self.assertEqual(right.execute_calls, ["build"])

        failing = StubDomain(
            "failing",
            capabilities=("status", "build"),
            execute_error=DomainOperationError("operation failed"),
        )
        untouched = StubDomain("untouched", capabilities=("status", "build"))
        registry = DomainRegistry([failing, untouched])
        orchestrator = Orchestrator(registry, detect_platform())
        plan = orchestrator.build_plan("build", None, request)
        outcome = orchestrator.execute_plan(plan, request)
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.exit_code, 1)
        self.assertEqual(outcome.unexecuted, ("untouched",))
        self.assertEqual(untouched.execute_calls, [])
        self.assertIn("operation failed", outcome.results[0].error)

    def test_05_build_validate_and_dry_run_safety(self):
        build = self.build_payload
        self.assertTrue(build["ok"])
        self.assertFalse(build["dryRun"])
        self.assertEqual(build["command"], "build")
        domain = build["domains"][0]
        self.assertEqual(domain["domain"], "topbar")
        stage = domain["result"]["stage"]
        self.assertEqual(stage["fileCount"], 45)
        self.assertEqual(stage["generatedCount"], 2)
        self.assertEqual(stage["packageDigest"], self.stage1_digest)
        self.assertEqual(len(stage["applets"]), 5)

        validate, _ = self.run_json([
            "validate",
            "--domain", "topbar",
            "--stage-dir", str(self.stage1),
            "--source-dir", str(SOURCE_DIR),
            "--inventory", str(INVENTORY),
        ])
        self.assertTrue(validate["ok"])
        self.assertEqual(
            validate["domains"][0]["result"]["stage"]["packageDigest"],
            self.stage1_digest,
        )

        with tempfile.TemporaryDirectory(prefix="desksetup-cli-dry-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            dry, _ = self.run_json([
                "install",
                "--domain", "topbar",
                "--dry-run",
                "--use-existing-stage",
                "--stage-dir", str(self.stage1),
                "--target-root", str(target),
                "--state-root", str(state),
            ])
            self.assertTrue(dry["ok"])
            self.assertTrue(dry["dryRun"])
            result = dry["domains"][0]["result"]
            self.assertTrue(result["dryRun"])
            self.assertEqual(len(result["changes"]["create"]), 45)
            self.assertEqual(result["changes"]["conflict"], [])
            self.assertFalse(
                result["panelIntegration"]["automaticPanelEditingSupported"]
            )
            self.assertFalse(target.exists())
            self.assertFalse(state.exists())

            tampered = root / "tampered-stage"
            shutil.copytree(self.stage1, tampered)
            damaged = tampered / CHANGED_REL
            data = bytearray(damaged.read_bytes())
            data[0] ^= 0xFF
            damaged.write_bytes(data)
            invalid, _ = self.run_json(
                [
                    "validate",
                    "--domain", "topbar",
                    "--stage-dir", str(tampered),
                ],
                expect=1,
            )
            self.assertFalse(invalid["ok"])
            self.assertEqual(invalid["exitCode"], 1)
            self.assertIn("error", invalid["domains"][0])
            self.assertIn("checksum", invalid["domains"][0]["error"].lower())

    def test_06_topbar_end_to_end_lifecycle_safety(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-cli-e2e-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            common = [
                "--domain", "topbar",
                "--target-root", str(target),
                "--state-root", str(state),
            ]
            install, _ = self.run_json([
                "install",
                *common,
                "--use-existing-stage",
                "--stage-dir", str(self.stage1),
            ])
            self.assertTrue(install["ok"])
            result = install["domains"][0]["result"]
            self.assertFalse(result["alreadyUpToDate"])
            self.assertEqual(result["packageDigest"], self.stage1_digest)
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(len(result["changes"]["create"]), 45)
            self.assertTrue((state / "topbar" / "installation.json").is_file())
            self.assertEqual(
                sha256_file(target / CHANGED_REL),
                self.stage1_hashes[CHANGED_REL],
            )
            unmanaged = target / "plasma/topbar/unrelated.txt"
            unmanaged.write_text("keep\n", encoding="utf-8")
            unmanaged_hash = sha256_file(unmanaged)

            status, _ = self.run_json([
                "status", *common, "--stage-dir", str(self.stage1)
            ])
            domain = status["domains"][0]
            self.assertEqual(domain["status"], "installed")
            details = domain["details"]
            self.assertEqual(details["lifecycleState"], "managed-ok")
            self.assertEqual(details["managedFiles"], 45)
            self.assertTrue(details["verification"]["ok"])
            self.assertEqual(details["unmanagedFiles"], ["plasma/topbar/unrelated.txt"])
            self.assertEqual(
                details["packageDigest"], self.stage1_digest
            )
            self.assertFalse(details["updateAvailable"])

            human_verify = self.run_cli(["verify", *common])
            self.assertIn("DOMAIN topbar ok=yes exit=0", human_verify.stdout)
            self.assertIn("VERIFY ok=True kind=installation", human_verify.stdout)
            self.assertIn("CHECKEDFILES 45", human_verify.stdout)

            backup, _ = self.run_json(["backup", *common, "--label", "cli-test"])
            self.assertTrue(backup["ok"])
            backup_result = backup["domains"][0]["result"]
            self.assertTrue(backup_result["verified"])
            self.assertEqual(backup_result["backup"]["entryCount"], 45)
            backup_dir = Path(backup_result["backup"]["destination"])
            self.assertTrue(backup_dir.is_dir())
            self.assertEqual(backup_dir.parent, (state / "topbar" / "backups").resolve())
            self.assertTrue(backup_dir.name.endswith("-cli-test"))

            verify_backup, _ = self.run_json([
                "verify",
                *common,
                "--backup", str(backup_dir),
            ])
            verify_backup_result = verify_backup["domains"][0]["result"]
            self.assertEqual(verify_backup_result["kind"], "backup")
            self.assertTrue(verify_backup_result["ok"])
            self.assertEqual(verify_backup_result["entryCount"], 45)

            original_hash = sha256_file(target / CHANGED_REL)
            target_file = target / CHANGED_REL
            target_file.write_text(
                target_file.read_text(encoding="utf-8") + "\n// tamper\n",
                encoding="utf-8",
            )
            verify_drift, _ = self.run_json(["verify", *common], expect=1)
            self.assertFalse(verify_drift["ok"])
            self.assertEqual(verify_drift["exitCode"], 1)
            drift_result = verify_drift["domains"][0]["result"]
            self.assertFalse(drift_result["ok"])
            self.assertIn(
                CHANGED_REL,
                [item["path"] for item in drift_result["modified"]],
            )

            degraded, _ = self.run_json([
                "status", *common, "--stage-dir", str(self.stage1)
            ])
            self.assertEqual(degraded["domains"][0]["status"], "incomplete")
            self.assertEqual(
                degraded["domains"][0]["details"]["lifecycleState"],
                "managed-degraded",
            )

            before_dry = snapshot_tree(root)
            restore_dry, _ = self.run_json([
                "restore",
                *common,
                "--backup", str(backup_dir),
                "--dry-run",
            ])
            self.assertTrue(restore_dry["ok"])
            restore_dry_result = restore_dry["domains"][0]["result"]
            self.assertTrue(restore_dry_result["dryRun"])
            self.assertEqual(restore_dry_result["changes"]["replace"], [CHANGED_REL])
            self.assertEqual(snapshot_tree(root), before_dry)
            self.assertNotEqual(sha256_file(target_file), original_hash)

            restore_apply, _ = self.run_json([
                "restore", *common, "--backup", str(backup_dir)
            ])
            self.assertTrue(restore_apply["ok"])
            self.assertTrue(
                restore_apply["domains"][0]["result"]["verification"]["ok"]
            )
            self.assertEqual(sha256_file(target_file), original_hash)
            self.assertEqual(sha256_file(unmanaged), unmanaged_hash)
            verified, _ = self.run_json(["verify", *common])
            self.assertTrue(verified["ok"])

            before_update = snapshot_tree(root)
            update_dry, _ = self.run_json([
                "update",
                *common,
                "--dry-run",
                "--use-existing-stage",
                "--stage-dir", str(self.stage2),
                "--source-dir", str(self.source2),
                "--inventory", str(self.inventory2),
            ])
            self.assertTrue(update_dry["ok"])
            update_dry_result = update_dry["domains"][0]["result"]
            self.assertTrue(update_dry_result["dryRun"])
            self.assertEqual(
                update_dry_result["changes"]["replace"], [CHANGED_REL]
            )
            self.assertTrue(update_dry_result["backup"]["required"])
            self.assertEqual(snapshot_tree(root), before_update)
            self.assertEqual(sha256_file(target_file), original_hash)

            backup_count_before = len(
                list((state / "topbar" / "backups").iterdir())
            )
            update_apply, _ = self.run_json([
                "update",
                *common,
                "--use-existing-stage",
                "--stage-dir", str(self.stage2),
                "--source-dir", str(self.source2),
                "--inventory", str(self.inventory2),
            ])
            self.assertTrue(update_apply["ok"])
            update_result = update_apply["domains"][0]["result"]
            self.assertFalse(update_result["alreadyUpToDate"])
            self.assertTrue(update_result["verification"]["ok"])
            self.assertEqual(
                sha256_file(target_file), self.stage2_hashes[CHANGED_REL]
            )
            self.assertEqual(sha256_file(unmanaged), unmanaged_hash)
            backup_count_after = len(
                list((state / "topbar" / "backups").iterdir())
            )
            self.assertGreater(backup_count_after, backup_count_before)

            updated_status, _ = self.run_json([
                "status", *common, "--stage-dir", str(self.stage2)
            ])
            updated_details = updated_status["domains"][0]["details"]
            self.assertEqual(updated_status["domains"][0]["status"], "installed")
            self.assertEqual(updated_details["packageDigest"], self.stage2_digest)
            self.assertFalse(updated_details["updateAvailable"])

            repeated, _ = self.run_json([
                "update",
                *common,
                "--use-existing-stage",
                "--stage-dir", str(self.stage2),
                "--source-dir", str(self.source2),
                "--inventory", str(self.inventory2),
            ])
            self.assertTrue(repeated["ok"])
            repeated_result = repeated["domains"][0]["result"]
            self.assertTrue(repeated_result["alreadyUpToDate"])
            self.assertFalse(repeated_result["backup"]["required"])
            self.assertEqual(
                len(list((state / "topbar" / "backups").iterdir())),
                backup_count_after,
            )

            before_recover = snapshot_tree(root)
            recover_dry, _ = self.run_json([
                "recover", *common, "--dry-run"
            ])
            self.assertTrue(recover_dry["ok"])
            recover_result = recover_dry["domains"][0]["result"]
            self.assertTrue(recover_result["dryRun"])
            self.assertFalse(recover_result["recovered"])
            self.assertEqual(recover_result["status"], "nothing-to-recover")
            self.assertEqual(snapshot_tree(root), before_recover)

    def test_07_topbar_unmanaged_conflict_and_adoption(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-cli-conflict-") as tmp:
            root = Path(tmp)
            target, state = root / "target", root / "state"
            existing_rel = (
                "plasma/plasmoids/org.darkforest.topbar.center/metadata.json"
            )
            existing = target / existing_rel
            existing.parent.mkdir(parents=True)
            existing.write_text('{"unmanaged": true}\n', encoding="utf-8")
            before = sha256_file(existing)
            common = [
                "--domain", "topbar",
                "--use-existing-stage",
                "--stage-dir", str(self.stage1),
                "--target-root", str(target),
                "--state-root", str(state),
            ]
            refused, _ = self.run_json(["install", *common], expect=1)
            self.assertFalse(refused["ok"])
            self.assertIn("conflict", refused["domains"][0]["error"].lower())
            self.assertEqual(sha256_file(existing), before)
            self.assertFalse(state.exists())

            adopted, _ = self.run_json(["install", *common, "--adopt-existing"])
            self.assertTrue(adopted["ok"])
            self.assertEqual(sha256_file(existing), self.stage1_hashes[existing_rel])
            backups_dir = state / "topbar" / "backups"
            backups = [path for path in backups_dir.iterdir() if path.is_dir()]
            self.assertEqual(len(backups), 1)
            manifest = json.loads(
                (backups[0] / "BACKUP_MANIFEST.json").read_text(encoding="utf-8")
            )
            entry = next(
                item for item in manifest["entries"] if item["path"] == existing_rel
            )
            self.assertEqual(entry["origin"], "adopted-existing")
            self.assertEqual(entry["sha256"], before)

    def test_08_platform_state_and_license_headers(self):
        profile = detect_platform(
            env={"XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "wayland"}
        )
        self.assertIsInstance(profile, PlatformProfile)
        self.assertTrue(profile.is_linux)
        self.assertTrue(profile.is_plasma)
        payload = profile.to_dict()
        for key in (
            "system", "distributionId", "distributionName",
            "desktop", "sessionType", "isLinux", "isPlasma",
        ):
            self.assertIn(key, payload)
        unknown = detect_platform(env={})
        self.assertEqual(unknown.desktop, "unknown")
        self.assertEqual(unknown.session_type, "unknown")
        self.assertFalse(unknown.is_plasma)

        with tempfile.TemporaryDirectory(prefix="desksetup-xdg-config-") as tmp:
            custom = Path(tmp) / "config root with spaces"
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(custom)}):
                self.assertEqual(default_config_root(), custom)
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": "relative/path"}):
                self.assertEqual(default_config_root(), Path.home() / ".config")
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertEqual(default_config_root(), Path.home() / ".config")

        with tempfile.TemporaryDirectory(prefix="desksetup-cli-state-") as tmp:
            layout = StateLayout(Path(tmp))
            self.assertEqual(
                layout.domain_dir("topbar"), Path(tmp) / "topbar"
            )
            for invalid in ("../escape", "TopBar", "bad_id", ""):
                with self.assertRaises(ValueError):
                    layout.domain_dir(invalid)

        registry = builtin_registry()
        self.assertEqual(registry.ids(), ("topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"))
        for domain_id in registry.ids():
            domain = registry.require(domain_id)
            self.assertEqual(
                list(domain.descriptor.capabilities), ALL_CAPABILITIES
            )
            self.assertTrue(
                domain.descriptor.expected_environment.startswith("Linux + KDE Plasma 6")
            )
        self.assertTrue(os.access(CLI, os.X_OK))

        files = [CLI, REPO / "tools/__init__.py", REPO / "tools/topbar/__init__.py"]
        files += sorted((REPO / "tools/desksetup").rglob("*.py"))
        files.append(Path(__file__).resolve())
        for path in files:
            text = path.read_text(encoding="utf-8")
            head = "\n".join(text.splitlines()[:6])
            self.assertIn("SPDX-License-Identifier: MIT", head, f"missing SPDX: {path}")
            self.assertIn(
                "Copyright (c) 2026 NeonMC23",
                head,
                f"missing copyright: {path}",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
