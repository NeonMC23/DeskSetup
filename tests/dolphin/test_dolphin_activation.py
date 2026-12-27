#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Isolated tests for portable Dark Forest Dolphin QSS activation."""

from __future__ import annotations

import configparser
import hashlib
import importlib.util
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.desksetup.domains.dolphin import DOMAIN_ID, MANIFEST_PATH, SOURCE_DIR  # noqa: E402

CLI = REPO / "desksetup-maintenance"
WRAPPER_SOURCE = SOURCE_DIR / "bin/dark-forest-dolphin"
DESKTOP_SOURCE = SOURCE_DIR / "applications/org.kde.dolphin.desktop"
WRAPPER_TARGET = "desksetup/dolphin/dark-forest-dolphin"
DESKTOP_TARGET = "applications/org.kde.dolphin.desktop"
EXEC_LINE = (
    r'Exec=/bin/sh -c "exec \\"\\$HOME/.local/share/desksetup/dolphin/'
    r'dark-forest-dolphin\\" \\"\\$@\\"" sh %U'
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


def make_stub(root: Path) -> Path:
    stub = root / "stub-dolphin"
    stub.write_text(
        "#!/bin/sh\n"
        ': "${STUB_LOG:?}"\n'
        'printf "%s\\n" "$@" > "$STUB_LOG"\n',
        encoding="utf-8",
    )
    stub.chmod(0o755)
    return stub


def make_test_wrapper(root: Path, name: str = "dark-forest-dolphin") -> Path:
    stub = make_stub(root)
    wrapper = root / name
    text = WRAPPER_SOURCE.read_text(encoding="utf-8").replace(
        "/usr/bin/dolphin", shlex.quote(str(stub))
    )
    wrapper.write_text(text, encoding="utf-8")
    wrapper.chmod(0o755)
    return wrapper


class DolphinActivationTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-dolphin-activation-")
        cls.base = Path(cls._tmp.name)
        cls.stage = cls.base / "stage"
        proc = cls._run_cli_static([
            "build",
            "--domain", DOMAIN_ID,
            "--stage-dir", str(cls.stage),
            "--target-root", str(cls.base / "unused-share"),
            "--state-root", str(cls.base / "unused-state"),
            "--config-root", str(cls.base / "unused-config"),
            "--json",
        ])
        cls.build_payload = json.loads(proc.stdout)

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

    def run_json(self, args: list[str], expect: int = 0) -> tuple[dict, subprocess.CompletedProcess]:
        proc = self._run_cli_static([*args, "--json"], expect=expect)
        return json.loads(proc.stdout), proc

    @staticmethod
    def isolated_args(root: Path) -> list[str]:
        return [
            "--domain", DOMAIN_ID,
            "--target-root", str(root / "share"),
            "--state-root", str(root / "state"),
            "--config-root", str(root / "config"),
            "--lib-root", str(root / "lib"),
        ]

    def test_01_activation_manifest_and_desktop_entry_invariants(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        files = {entry["target"]: entry for entry in manifest["files"]}
        self.assertIn(WRAPPER_TARGET, files)
        self.assertIn(DESKTOP_TARGET, files)
        self.assertEqual(files[WRAPPER_TARGET]["source"], "bin/dark-forest-dolphin")
        self.assertEqual(files[WRAPPER_TARGET]["mode"], "0755")
        self.assertEqual(files[DESKTOP_TARGET]["mode"], "0644")
        self.assertEqual(files[DESKTOP_TARGET]["source"], "applications/org.kde.dolphin.desktop")
        self.assertEqual(files[DESKTOP_TARGET]["origin"], "original-dark-forest-project-asset")
        self.assertEqual(files[DESKTOP_TARGET]["license"], "MIT")
        for target in (WRAPPER_TARGET, DESKTOP_TARGET):
            self.assertNotIn("root", files[target])
        self.assertTrue(os.access(WRAPPER_SOURCE, os.X_OK))
        self.assertEqual(WRAPPER_SOURCE.stat().st_mode & 0o777, 0o755)

        wrapper = WRAPPER_SOURCE.read_text(encoding="utf-8")
        self.assertTrue(wrapper.startswith("#!/bin/sh\n"))
        self.assertIn("set -eu", wrapper)
        self.assertIn('config_home="${XDG_CONFIG_HOME:-${HOME:?HOME is not set}/.config}"', wrapper)
        self.assertIn('qss="$config_home/dolphin/forest.qss"', wrapper)
        self.assertIn('if [ ! -f "$qss" ] || [ ! -r "$qss" ]; then', wrapper)
        self.assertIn('launching Dolphin without Dark Forest QSS', wrapper)
        self.assertIn('exec /usr/bin/dolphin "$@"', wrapper)
        self.assertIn('exec /usr/bin/dolphin -stylesheet "$qss" "$@"', wrapper)
        self.assertNotIn("/home/", wrapper)
        self.assertNotIn("/Users/", wrapper)

        desktop_text = DESKTOP_SOURCE.read_text(encoding="utf-8")
        self.assertIn(EXEC_LINE, desktop_text)
        self.assertNotIn("/home/", desktop_text)
        self.assertNotIn("/Users/", desktop_text)
        parser = configparser.ConfigParser(interpolation=None)
        parser.optionxform = str
        parser.read_string(desktop_text)
        self.assertEqual(parser.sections(), ["Desktop Entry"])
        entry = parser["Desktop Entry"]
        self.assertEqual(entry["Type"], "Application")
        self.assertEqual(entry["Name"], "Dolphin")
        self.assertEqual(entry["Icon"], "dark-forest-dolphin")
        self.assertEqual(entry["Terminal"], "false")
        self.assertEqual(entry["StartupWMClass"], "dolphin")
        self.assertEqual(entry["MimeType"], "inode/directory;")
        self.assertIn("Qt;KDE;System;FileTools;FileManager;", entry["Categories"])
        self.assertIn("%U", entry["Exec"])
        self.assertNotIn("%u", entry["Exec"])
        self.assertEqual(
            sorted(path.name for path in (SOURCE_DIR / "applications").iterdir()),
            ["org.kde.dolphin.desktop"],
        )
        validator = shutil.which("desktop-file-validate")
        if validator:
            proc = subprocess.run(
                [validator, str(DESKTOP_SOURCE)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_02_wrapper_handles_spaces_xdg_home_args_and_missing_qss(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-wrapper-test-") as tmp:
            root = Path(tmp)
            home = root / "home with spaces" / "user-ü name"
            (home / ".config/dolphin").mkdir(parents=True)
            qss = home / ".config/dolphin/forest.qss"
            qss.write_text("QMainWindow { background: #141514; }\n", encoding="utf-8")
            wrapper = make_test_wrapper(root)
            # Move wrapper into a path with spaces while keeping the stub available.
            wrapper_dir = root / "tool dir"
            wrapper_dir.mkdir(exist_ok=True)
            spaced_wrapper = wrapper_dir / "dark-forest-dolphin"
            wrapper.replace(spaced_wrapper)
            log = root / "args.log"
            env = {
                "PATH": "/usr/bin:/bin",
                "HOME": str(home),
                "STUB_LOG": str(log),
            }
            args = ["--new-window", "/tmp/some folder/file name.txt", "file:///tmp/other%20file"]
            proc = subprocess.run(
                [str(spaced_wrapper), *args],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(
                log.read_text(encoding="utf-8").splitlines(),
                ["-stylesheet", str(qss), *args],
            )
            self.assertEqual(proc.stderr, "")

            # Respect XDG_CONFIG_HOME even when it differs from HOME/.config.
            xdg_config = root / "xdg config dir"
            (xdg_config / "dolphin").mkdir(parents=True)
            xdg_qss = xdg_config / "dolphin/forest.qss"
            xdg_qss.write_text("QMainWindow { background: #181a18; }\n", encoding="utf-8")
            log.unlink()
            env["XDG_CONFIG_HOME"] = str(xdg_config)
            proc = subprocess.run(
                [str(spaced_wrapper), *args],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(
                log.read_text(encoding="utf-8").splitlines(),
                ["-stylesheet", str(xdg_qss), *args],
            )

            # Missing QSS warns and falls back to stock Dolphin without breaking launch.
            xdg_qss.unlink()
            log.unlink()
            proc = subprocess.run(
                [str(spaced_wrapper), *args],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("warning: stylesheet not found", proc.stderr)
            self.assertIn(str(xdg_qss), proc.stderr)
            self.assertEqual(log.read_text(encoding="utf-8").splitlines(), args)

            # Unreadable QSS uses the same safe fallback.
            xdg_qss.write_text("QMainWindow {}\n", encoding="utf-8")
            xdg_qss.chmod(0o000)
            log.unlink()
            try:
                proc = subprocess.run(
                    [str(spaced_wrapper), *args],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
            finally:
                xdg_qss.chmod(0o644)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("warning: stylesheet not found", proc.stderr)
            self.assertEqual(log.read_text(encoding="utf-8").splitlines(), args)

    @unittest.skipUnless(
        importlib.util.find_spec("gi") is not None,
        "python gi is not available for isolated desktop-entry launch check",
    )
    def test_03_desktop_entry_launches_wrapper_with_spaces_and_uri(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-desktop-test-") as tmp:
            root = Path(tmp)
            home = root / "home with spaces" / "user-ü name"
            wrapper_dir = home / ".local/share/desksetup/dolphin"
            wrapper_dir.mkdir(parents=True)
            wrapper = make_test_wrapper(wrapper_dir)
            qss = home / ".config/dolphin/forest.qss"
            qss.parent.mkdir(parents=True)
            qss.write_text("QMainWindow { background: #141514; }\n", encoding="utf-8")
            desktop_dir = home / ".local/share/applications"
            desktop_dir.mkdir(parents=True)
            desktop_copy = desktop_dir / "org.kde.dolphin.desktop"
            shutil.copyfile(DESKTOP_SOURCE, desktop_copy)
            desktop_copy.chmod(0o644)
            log = root / "args.log"
            runtime = root / "run"
            runtime.mkdir()
            runtime.chmod(0o700)
            env = {
                "PATH": "/usr/bin:/bin",
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(home / ".config"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "XDG_STATE_HOME": str(home / ".local/state"),
                "XDG_CACHE_HOME": str(home / ".cache"),
                "XDG_RUNTIME_DIR": str(runtime),
                "STUB_LOG": str(log),
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            child = (
                "import gi, os, time\n"
                "gi.require_version('Gio', '2.0')\n"
                "from gi.repository import Gio\n"
                "path=os.path.join(os.environ['HOME'], '.local/share/applications/org.kde.dolphin.desktop')\n"
                "info=Gio.DesktopAppInfo.new_from_filename(path)\n"
                "assert info is not None\n"
                "assert info.launch_uris(['file:///tmp/some%20folder/file.txt'], None)\n"
                "for _ in range(80):\n"
                "    if os.path.exists(os.environ['STUB_LOG']): break\n"
                "    time.sleep(0.05)\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", child],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(log.is_file(), "wrapper stub was not launched")
            lines = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 3, lines)
            self.assertEqual(lines[0], "-stylesheet")
            self.assertEqual(lines[1], str(qss))
            self.assertTrue(
                lines[2].endswith("/some folder/file.txt"),
                f"unexpected launched location: {lines[2]!r}",
            )

    def test_05_deployment_acceptance_documentation_invariants(self):
        activation_doc = (REPO / "docs/dolphin-activation.md").read_text(encoding="utf-8")
        domain_doc = (REPO / "docs/dolphin.md").read_text(encoding="utf-8")
        cli_doc = (REPO / "docs/cli.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        required = (
            "Deployment audit, portable activation design, implementation",
            "Implementation and deployment record (2026-12-26)",
            "./desksetup install --domain dolphin --adopt-existing --use-existing-stage --json",
            "27 conflicts",
            "1 create, 27 replace, 0 remove",
            "bd79736000811f3e4e4fb9125766dd9a77d3f5869283891ba358b4e359cd3b46",
            "2d5eb5bb41650ac227469081f51884a6e2b34178d5e259662130909a122ac85e",
            "28 entries",
            "4/4 files and 24/24 keys verified",
            "wrapper mode",
            "desktop entry mode",
            "desktop-file-validate",
            "Rollback dry-run from pre-install backup",
            "No pending transactions",
            "Top Bar (45/45 + backup)",
            "KDE Appearance (10/10 files + 5/5 keys)",
            "Manual visual acceptance",
            "Dolphin launches normally from the application launcher",
            "Forest QSS styling is visibly loaded",
            "tabs, Places, Information panel, and navigation remain correct",
            "Custom Dolphin icon is correct",
            "No other KDE/Qt application inherited Dolphin styling",
            "manual acceptance evidence only",
            "not automated/CI evidence",
            "applies to the current deployed state",
            "normal Plasma logout/login",
        )
        normalized_activation = " ".join(activation_doc.split())
        for term in required:
            self.assertIn(term, normalized_activation)
        for stale in (
            "Implementation, isolated tests, and live deployment follow in",
            "Planned deployment preview constraints",
            "Implementation and isolated testing are in progress",
        ):
            self.assertNotIn(stale, activation_doc)
        for text in (activation_doc, domain_doc):
            self.assertNotRegex(text, r"/home/[A-Za-z0-9._-]+")
            self.assertNotIn("/tmp/" + "opencode", text)
            self.assertNotIn("20261226T131726Z", text)
        self.assertIn("0.10.0-milestone10", cli_doc)
        self.assertIn("portable QSS activation", cli_doc)
        self.assertIn("test_dolphin_activation.py", cli_doc)
        self.assertIn("docs/dolphin-activation.md", readme)
        self.assertIn("deployed through the global CLI on 2026-12-26", " ".join(readme.split()))
        self.assertIn("Deployment and manual acceptance (2026-12-26)", domain_doc)

    def test_04_activation_adoption_backup_restore_and_modes(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-activation-lifecycle-") as tmp:
            root = Path(tmp)
            args = self.isolated_args(root)
            wrapper_target = root / "share" / WRAPPER_TARGET
            desktop_target = root / "share" / DESKTOP_TARGET
            wrapper_target.parent.mkdir(parents=True)
            desktop_target.parent.mkdir(parents=True)
            old_wrapper = b"#!/bin/sh\necho old-wrapper\n"
            wrapper_target.write_bytes(old_wrapper)
            wrapper_target.chmod(0o640)
            old_desktop = (
                "Exec=/usr/bin/dolphin -stylesheet "
                + "/" + "home" + "/example-user/.config/dolphin/forest.qss %u\n"
            ).encode("utf-8")
            desktop_target.write_bytes(old_desktop)
            desktop_target.chmod(0o600)
            before = snapshot_tree(root)

            dry, _ = self.run_json([
                "install", *args, "--use-existing-stage",
                "--stage-dir", str(self.stage), "--dry-run",
            ])
            result = dry["domains"][0]["result"]
            self.assertIn(WRAPPER_TARGET, result["changes"]["conflict"])
            self.assertIn(DESKTOP_TARGET, result["changes"]["conflict"])
            self.assertEqual(snapshot_tree(root), before)

            refused, _ = self.run_json(
                [
                    "install", *args, "--use-existing-stage",
                    "--stage-dir", str(self.stage),
                ],
                expect=1,
            )
            self.assertFalse(refused["ok"])
            self.assertIn("conflict", refused["domains"][0]["error"].lower())
            self.assertEqual(snapshot_tree(root), before)
            self.assertFalse((root / "state").exists())

            adopted, _ = self.run_json([
                "install", *args, "--use-existing-stage",
                "--stage-dir", str(self.stage), "--adopt-existing",
            ])
            self.assertTrue(adopted["ok"])
            result = adopted["domains"][0]["result"]
            self.assertTrue(result["verification"]["ok"])
            self.assertEqual(result["verification"]["checkedFiles"], 4)
            self.assertEqual(result["verification"]["checkedSettings"], 24)
            self.assertEqual(wrapper_target.stat().st_mode & 0o777, 0o755)
            self.assertEqual(
                sha256_file(wrapper_target), sha256_file(WRAPPER_SOURCE)
            )
            self.assertEqual(desktop_target.stat().st_mode & 0o777, 0o644)
            self.assertEqual(
                sha256_file(desktop_target), sha256_file(DESKTOP_SOURCE)
            )
            self.assertTrue((root / "config/dolphin/forest.qss").is_file())
            self.assertTrue(
                (root / "share/icons/hicolor/scalable/apps/dark-forest-dolphin.svg").is_file()
            )

            backup_dir = Path(result["backup"]["destination"])
            backup_manifest = json.loads(
                (backup_dir / "BACKUP_MANIFEST.json").read_text(encoding="utf-8")
            )
            entries = {entry["id"]: entry for entry in backup_manifest["entries"]}
            self.assertEqual(len(entries), 28)
            self.assertEqual(entries[WRAPPER_TARGET]["origin"], "adopted-existing")
            self.assertEqual(entries[WRAPPER_TARGET]["mode"], "0640")
            self.assertEqual(
                entries[WRAPPER_TARGET]["sha256"],
                hashlib.sha256(old_wrapper).hexdigest(),
            )
            self.assertEqual(entries[DESKTOP_TARGET]["origin"], "adopted-existing")
            self.assertEqual(entries[DESKTOP_TARGET]["mode"], "0600")
            self.assertEqual(
                entries[DESKTOP_TARGET]["sha256"],
                hashlib.sha256(old_desktop).hexdigest(),
            )

            restored, _ = self.run_json([
                "restore", *args, "--backup", str(backup_dir)
            ])
            self.assertTrue(restored["ok"])
            self.assertEqual(wrapper_target.read_bytes(), old_wrapper)
            self.assertEqual(wrapper_target.stat().st_mode & 0o777, 0o640)
            self.assertEqual(desktop_target.read_bytes(), old_desktop)
            self.assertEqual(desktop_target.stat().st_mode & 0o777, 0o600)
            self.assertFalse((root / "config/dolphin/forest.qss").exists())
            self.assertFalse(
                (root / "share/icons/hicolor/scalable/apps/dark-forest-dolphin.svg").exists()
            )
            self.assertFalse(
                (root / "state/dolphin/installation.json").exists()
            )
            status, _ = self.run_json([
                "status", *args, "--stage-dir", str(self.stage)
            ])
            self.assertEqual(status["domains"][0]["status"], "unmanaged")


if __name__ == "__main__":
    unittest.main(verbosity=2)
