#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-isolated tests for the public theme-centric CLI and maintenance split."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
THEMES_TEST_DIR = Path(__file__).resolve().parent
if str(THEMES_TEST_DIR) not in sys.path:
    sys.path.insert(0, str(THEMES_TEST_DIR))

from theme_test_support import (  # noqa: E402
    domain_ref,
    make_registry,
    make_roots,
    write_theme,
)
from tools.desksetup import __version__, cli  # noqa: E402
from tools.desksetup.theme_manager import ThemeManager  # noqa: E402
from tools.desksetup.themes import ThemeError  # noqa: E402

CLI = REPO / "desksetup"
MAINTENANCE_CLI = REPO / "desksetup-maintenance"


class ThemeCliTests(unittest.TestCase):
    maxDiff = None

    def make_manager(
        self,
        themes_root: Path,
        *,
        only: tuple[str, ...] | None = None,
    ) -> ThemeManager:
        return ThemeManager(
            make_registry(only=only),
            themes_root=themes_root,
            repo_root=REPO,
        )

    def test_12_public_cli_interactive_noninteractive_and_maintenance_separation(self):
        with tempfile.TemporaryDirectory(prefix="theme-cli-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "cli-theme", "CLI Theme", [domain_ref("kde-plasma")])
            home = base / "home root"
            xdg_config = home / ".config"
            env = os.environ.copy()
            env.update(
                {
                    "HOME": str(home),
                    "XDG_CONFIG_HOME": str(xdg_config),
                    "DESKSETUP_THEMES_ROOT": str(themes),
                    "PYTHONDONTWRITEBYTECODE": "1",
                }
            )
            env.pop("XDG_STATE_HOME", None)
            env.pop("XDG_DATA_HOME", None)

            def run(args: list[str], *, stdin: str | None = None, expect: int = 0):
                proc = subprocess.run(
                    [sys.executable, str(CLI), *args],
                    cwd=str(REPO),
                    env=env,
                    input=stdin,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    proc.returncode,
                    expect,
                    f"unexpected exit for {args}: {proc.returncode}\nstdout={proc.stdout}\nstderr={proc.stderr}",
                )
                return proc

            version = run(["--version"])
            self.assertEqual(version.stdout.strip(), f"desksetup {__version__}")
            help_proc = run(["--help"])
            for term in ("theme manager", "--theme", "--restore", "desksetup-maintenance"):
                self.assertIn(term, help_proc.stdout)
            for old in ("status", "install", "verify", "recover"):
                self.assertNotIn(f"  {old}", help_proc.stdout)
            invalid = run(["status"], expect=2)
            self.assertIn("error:", invalid.stderr.lower())

            maintenance = subprocess.run(
                [
                    sys.executable,
                    str(MAINTENANCE_CLI),
                    "status",
                    "--domain",
                    "kde-plasma",
                    "--target-root",
                    str(home / "maint-share"),
                    "--state-root",
                    str(home / "maint-state"),
                    "--config-root",
                    str(home / "maint-config"),
                    "--json",
                ],
                cwd=str(REPO),
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(maintenance.returncode, 0, maintenance.stderr)
            self.assertEqual(json.loads(maintenance.stdout)["domains"][0]["id"], "kde-plasma")

            # Interactive exit without changes.
            exit_proc = run([], stdin="3\n")
            self.assertIn("Active theme: none", exit_proc.stdout)
            self.assertIn("1. Select theme", exit_proc.stdout)
            self.assertIn("2. Restore previous state", exit_proc.stdout)
            self.assertIn("3. Exit", exit_proc.stdout)
            self.assertFalse((home / ".local/share").exists())
            self.assertFalse((home / ".local/state").exists())
            self.assertFalse(xdg_config.exists())

            # Interactive select and apply.
            apply_proc = run([], stdin="1\n1\ny\n3\n")
            self.assertIn("Active theme: CLI Theme", apply_proc.stdout)
            self.assertIn("Theme applied: CLI Theme (cli-theme)", apply_proc.stdout)
            kwinrc = xdg_config / "kwinrc"
            self.assertTrue(kwinrc.is_file())
            self.assertIn("glideEnabled=true", kwinrc.read_text(encoding="utf-8"))
            state_file = home / ".local/state/desksetup/theme-manager/state.json"
            state = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(state["activeTheme"], "cli-theme")
            self.assertTrue(state["restorableTransitionId"])

            # Active theme identification is explicit state, not inferred only from files.
            kwinrc.write_text("[Plugins]\nglideEnabled=false\n", encoding="utf-8")
            active_proc = run([], stdin="1\n0\n3\n")
            self.assertIn("Active theme: CLI Theme", active_proc.stdout)
            self.assertIn("[active]", active_proc.stdout)
            self.assertEqual(json.loads(state_file.read_text(encoding="utf-8"))["activeTheme"], "cli-theme")

            # Interactive restore one-way.
            restore_proc = run([], stdin="2\n3\n")
            self.assertIn("Previous theme state restored.", restore_proc.stdout)
            self.assertIn("Active theme: none", restore_proc.stdout)
            self.assertFalse(kwinrc.exists())
            repeated = run([], stdin="2\n3\n")
            self.assertIn("No previous theme state is available to restore.", repeated.stdout)

            # Non-interactive --theme/--restore and conflict adoption.
            first = run(["--theme", "cli-theme", "--json"])
            payload = json.loads(first.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["activeTheme"], "cli-theme")
            self.assertTrue(Path(payload["recoveryPoint"]).is_dir())
            restore_noninteractive = run(["--restore", "--json"])
            payload2 = json.loads(restore_noninteractive.stdout)
            self.assertTrue(payload2["ok"])
            self.assertEqual(payload2["status"], "restored")
            self.assertFalse(kwinrc.exists())

            xdg_config.mkdir(parents=True, exist_ok=True)
            kwinrc.write_text("[Custom]\nKeep=yes\n[Plugins]\nglideEnabled=false\n", encoding="utf-8")
            conflict = run(["--theme", "cli-theme"], expect=1)
            self.assertIn("failed", conflict.stdout.lower())
            self.assertIn("conflict", conflict.stdout.lower())
            self.assertIn("[Custom]", kwinrc.read_text(encoding="utf-8"))
            adopted = run(["--theme", "cli-theme", "--adopt-existing", "--json"])
            self.assertTrue(json.loads(adopted.stdout)["ok"])
            run(["--restore", "--json"])
            self.assertIn("[Custom]\nKeep=yes", kwinrc.read_text(encoding="utf-8"))
            self.assertIn("glideEnabled=false", kwinrc.read_text(encoding="utf-8"))

    def test_13_interactive_conflict_prompt_and_cancel(self):
        with tempfile.TemporaryDirectory(prefix="theme-cli-conflict-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "prompt-theme", "Prompt Theme", [domain_ref("kde-plasma")])
            roots = make_roots(base / "runtime")
            config = roots.config_root
            config.mkdir(parents=True)
            kwinrc = config / "kwinrc"
            original = "[Custom]\nKeep=yes\n[Plugins]\nglideEnabled=false\n"
            kwinrc.write_text(original, encoding="utf-8")
            manager = self.make_manager(themes)
            out, err = io.StringIO(), io.StringIO()
            code = cli.main(
                [],
                stdin=io.StringIO("1\n1\nn\n3\n"),
                stdout=out,
                stderr=err,
                manager=manager,
                roots=roots,
            )
            self.assertEqual(code, 0)
            text = out.getvalue()
            self.assertIn("Conflicts / unmanaged resources", text)
            self.assertIn("Adopt existing unmanaged resources and apply?", text)
            self.assertIn("Cancelled.", text)
            self.assertEqual(kwinrc.read_text(encoding="utf-8"), original)
            self.assertFalse((roots.state_root / "theme-manager/state.json").exists())

            out2 = io.StringIO()
            code2 = cli.main(
                [],
                stdin=io.StringIO("1\n1\ny\n2\n3\n"),
                stdout=out2,
                stderr=err,
                manager=manager,
                roots=roots,
            )
            self.assertEqual(code2, 0)
            self.assertIn("Theme applied: Prompt Theme (prompt-theme)", out2.getvalue())
            self.assertIn("Previous theme state restored.", out2.getvalue())
            self.assertEqual(kwinrc.read_text(encoding="utf-8"), original)
            end_state = json.loads(
                (roots.state_root / "theme-manager/state.json").read_text(encoding="utf-8")
            )
            self.assertIsNone(end_state["activeTheme"])
            self.assertIsNone(end_state["restorableTransitionId"])


if __name__ == "__main__":
    unittest.main()
