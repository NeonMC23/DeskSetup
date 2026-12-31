#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-isolated tests for the public theme-centric CLI and maintenance split."""

from __future__ import annotations

import io
import json
import os
import pty
import select
import subprocess
import sys
import tempfile
import time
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
    read_transition,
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
            self.assertIn("scaleEnabled=true", kwinrc.read_text(encoding="utf-8"))
            self.assertIn("glideEnabled=false", kwinrc.read_text(encoding="utf-8"))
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
            kwinrc.write_text("[Custom]\nKeep=yes\n[Plugins]\nglideEnabled=true\n", encoding="utf-8")
            conflict = run(["--theme", "cli-theme"], expect=1)
            self.assertIn("failed", conflict.stdout.lower())
            self.assertIn("conflict", conflict.stdout.lower())
            self.assertIn("[Custom]", kwinrc.read_text(encoding="utf-8"))
            adopted = run(["--theme", "cli-theme", "--adopt-existing", "--json"])
            self.assertTrue(json.loads(adopted.stdout)["ok"])
            run(["--restore", "--json"])
            self.assertIn("[Custom]\nKeep=yes", kwinrc.read_text(encoding="utf-8"))
            self.assertIn("glideEnabled=true", kwinrc.read_text(encoding="utf-8"))

    def test_13_interactive_conflict_prompt_and_cancel(self):
        with tempfile.TemporaryDirectory(prefix="theme-cli-conflict-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "prompt-theme", "Prompt Theme", [domain_ref("kde-plasma")])
            roots = make_roots(base / "runtime")
            config = roots.config_root
            config.mkdir(parents=True)
            kwinrc = config / "kwinrc"
            original = "[Custom]\nKeep=yes\n[Plugins]\nglideEnabled=true\n"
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


    def test_14_interactive_confirmation_prompt_ordering_and_input_handling(self):
        with tempfile.TemporaryDirectory(prefix="theme-cli-confirm-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "confirm-theme", "Confirm Theme", [domain_ref("kde-plasma")])
            manager = self.make_manager(themes)
            prompt = 'Apply theme "Confirm Theme"? [y/N]: '
            cases = [
                ("enter", "1\n1\n\n3\n", False),
                ("n", "1\n1\nn\n3\n", False),
                ("no", "1\n1\nno\n3\n", False),
                ("eof", "1\n1\n", False),
                ("y", "1\n1\ny\n3\n", True),
                ("yes", "1\n1\nyes\n3\n", True),
            ]
            for label, input_text, should_apply in cases:
                with self.subTest(answer=label):
                    roots = make_roots(base / f"runtime-{label}")
                    out, err = io.StringIO(), io.StringIO()
                    code = cli.main(
                        [],
                        stdin=io.StringIO(input_text),
                        stdout=out,
                        stderr=err,
                        manager=manager,
                        roots=roots,
                    )
                    self.assertEqual(code, 0, err.getvalue())
                    text = out.getvalue()
                    # The complete preflight summary precedes a blank line and
                    # the flushed confirmation prompt. Piped output terminates
                    # the prompt line explicitly, so the next line is ordered.
                    self.assertIn(f"\n\n{prompt}\n", text)
                    summary_index = text.index("Theme: Confirm Theme (confirm-theme)")
                    domain_index = text.index(
                        "  kde-plasma: mode=install status=supported"
                    )
                    prompt_index = text.index(prompt)
                    self.assertLess(summary_index, prompt_index)
                    self.assertLess(domain_index, prompt_index)
                    state_file = roots.state_root / "theme-manager/state.json"
                    transitions_dir = roots.state_root / "theme-manager/transitions"
                    kwinrc = roots.config_root / "kwinrc"
                    if should_apply:
                        result_index = text.index(
                            "Theme applied: Confirm Theme (confirm-theme)", prompt_index
                        )
                        self.assertLess(prompt_index, result_index)
                        self.assertGreater(
                            text.index("DeskSetup ", result_index), result_index
                        )
                        state = json.loads(state_file.read_text(encoding="utf-8"))
                        self.assertEqual(state["activeTheme"], "confirm-theme")
                        self.assertTrue(state["restorableTransitionId"])
                        self.assertTrue(kwinrc.is_file())
                        self.assertEqual(
                            len(list(transitions_dir.glob("*/TRANSITION.json"))), 1
                        )
                    else:
                        result_index = text.index("Cancelled.", prompt_index)
                        self.assertLess(prompt_index, result_index)
                        self.assertGreater(
                            text.index("DeskSetup ", result_index), result_index
                        )
                        self.assertNotIn("Theme applied:", text)
                        self.assertFalse(state_file.exists())
                        self.assertFalse(kwinrc.exists())
                        self.assertFalse(
                            transitions_dir.exists()
                            and list(transitions_dir.glob("*/TRANSITION.json"))
                        )

    def test_15_interactive_already_active_reapplication_is_confirmed_noop(self):
        with tempfile.TemporaryDirectory(prefix="theme-cli-active-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "active-theme", "Active Theme", [domain_ref("kde-plasma")])
            roots = make_roots(base / "runtime")
            events: list[tuple] = []
            manager = ThemeManager(
                make_registry(only=("kde-plasma",), events=events),
                themes_root=themes,
                repo_root=REPO,
            )
            initial = manager.apply_theme("active-theme", roots)
            self.assertTrue(initial["ok"], initial)
            self.assertEqual(initial["status"], "applied")
            transition_id = initial["transitionId"]
            state_file = roots.state_root / "theme-manager/state.json"
            state_before = state_file.read_bytes()
            state_stat_before = state_file.stat()
            kwinrc = roots.config_root / "kwinrc"
            kwin_before = kwinrc.read_bytes()
            kwin_stat_before = kwinrc.stat()
            transitions_dir = roots.state_root / "theme-manager/transitions"
            transitions_before = sorted(path.name for path in transitions_dir.iterdir())

            plan = manager.plan_theme("active-theme", roots, reuse_stages=True)
            self.assertEqual(plan["status"], "already-active")
            self.assertTrue(plan["alreadyActive"])
            self.assertFalse(plan["canApply"])

            def destructive_events() -> list[tuple]:
                return [
                    event
                    for event in events
                    if event[1] == "snapshot"
                    or (event[1] in {"install", "update"} and not event[2])
                ]

            prompt = 'Apply theme "Active Theme"? [y/N]: '
            context = "Active Theme is already active and all managed resources match."

            # Enter cancels without touching state or target resources.
            events.clear()
            out = io.StringIO()
            err = io.StringIO()
            code = cli.main(
                [],
                stdin=io.StringIO("1\n1\n\n3\n"),
                stdout=out,
                stderr=err,
                manager=manager,
                roots=roots,
            )
            self.assertEqual(code, 0, err.getvalue())
            text = out.getvalue()
            self.assertIn(context, text)
            self.assertIn(f"\n\n{prompt}\n", text)
            self.assertIn("Cancelled.", text)
            self.assertNotIn("No resources were replaced", text)
            self.assertLess(text.index(context), text.index(prompt))
            self.assertLess(text.index(prompt), text.index("Cancelled."))
            self.assertEqual(destructive_events(), [])
            self.assertEqual(state_file.read_bytes(), state_before)
            self.assertEqual(kwinrc.read_bytes(), kwin_before)
            self.assertEqual(
                sorted(path.name for path in transitions_dir.iterdir()), transitions_before
            )

            # Confirming a deliberate reapplication reports the verified state
            # without creating a recovery point or replacing resources.
            events.clear()
            out2 = io.StringIO()
            err2 = io.StringIO()
            code2 = cli.main(
                [],
                stdin=io.StringIO("1\n1\nyes\n3\n"),
                stdout=out2,
                stderr=err2,
                manager=manager,
                roots=roots,
            )
            self.assertEqual(code2, 0, err2.getvalue())
            text2 = out2.getvalue()
            self.assertIn(context, text2)
            self.assertIn(f"\n\n{prompt}\n", text2)
            result_line = "Active Theme is already active and verified."
            noop_line = "No resources were replaced and no recovery point was created."
            self.assertIn(result_line, text2)
            self.assertIn(noop_line, text2)
            self.assertNotIn("Theme applied:", text2)
            prompt_index = text2.index(prompt)
            result_index = text2.index(result_line, prompt_index)
            self.assertLess(text2.index(context), prompt_index)
            self.assertLess(prompt_index, result_index)
            self.assertGreater(text2.index("DeskSetup ", result_index), result_index)
            self.assertEqual(destructive_events(), [])
            self.assertEqual(state_file.read_bytes(), state_before)
            self.assertEqual(state_file.stat().st_mtime_ns, state_stat_before.st_mtime_ns)
            self.assertEqual(kwinrc.read_bytes(), kwin_before)
            self.assertEqual(kwinrc.stat().st_ino, kwin_stat_before.st_ino)
            self.assertEqual(kwinrc.stat().st_mtime_ns, kwin_stat_before.st_mtime_ns)
            self.assertEqual(
                sorted(path.name for path in transitions_dir.iterdir()), transitions_before
            )
            stored = read_transition(roots, transition_id)
            self.assertEqual(stored["status"], "applied")
            state = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(state["restorableTransitionId"], transition_id)

    def test_16_pty_prompt_is_visible_before_confirmation_input(self):
        with tempfile.TemporaryDirectory(prefix="theme-cli-pty-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "pty-theme", "PTY Theme", [domain_ref("kde-plasma")])
            home = base / "home root"
            env = os.environ.copy()
            env.update(
                {
                    "HOME": str(home),
                    "XDG_CONFIG_HOME": str(home / ".config"),
                    "DESKSETUP_THEMES_ROOT": str(themes),
                    "PYTHONDONTWRITEBYTECODE": "1",
                }
            )
            for key in (
                "XDG_STATE_HOME",
                "XDG_DATA_HOME",
                "DESKSETUP_TOOLCHAIN_CONFIG",
                "DESKSETUP_DOCK_CMAKE",
                "CMAKE_BIN",
            ):
                env.pop(key, None)
            master, slave = pty.openpty()
            proc = subprocess.Popen(
                [sys.executable, str(CLI)],
                cwd=str(REPO),
                env=env,
                stdin=slave,
                stdout=slave,
                stderr=slave,
                close_fds=True,
            )
            os.close(slave)
            transcript = bytearray()
            cursor = 0

            def read_until(marker: str, timeout: float = 30.0) -> str:
                nonlocal cursor
                encoded = marker.encode("utf-8")
                deadline = time.monotonic() + timeout
                while True:
                    index = bytes(transcript).find(encoded, cursor)
                    if index != -1:
                        start = cursor
                        cursor = index + len(encoded)
                        return bytes(transcript[start:cursor]).decode(
                            "utf-8", errors="replace"
                        )
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        self.fail(
                            f"timed out waiting for {marker!r}; "
                            f"transcript={bytes(transcript).decode('utf-8', errors='replace')!r}"
                        )
                    ready, _, _ = select.select([master], [], [], min(0.2, remaining))
                    if not ready:
                        continue
                    try:
                        chunk = os.read(master, 4096)
                    except OSError:
                        chunk = b""
                    if chunk:
                        transcript.extend(chunk)
                        continue
                    if proc.poll() is not None:
                        self.fail(
                            f"process exited before {marker!r}; "
                            f"transcript={bytes(transcript).decode('utf-8', errors='replace')!r}"
                        )

            try:
                read_until("Choose an option [1-3]: ")
                os.write(master, b"1\n")
                read_until("Choose theme: ")
                os.write(master, b"1\n")
                prompt = 'Apply theme "PTY Theme"? [y/N]: '
                before_answer = read_until(prompt)
                preview = bytes(transcript).decode("utf-8", errors="replace")
                summary_index = preview.index("Theme: PTY Theme (pty-theme)")
                domain_index = preview.index(
                    "  kde-plasma: mode=install status=supported"
                )
                prompt_index = preview.index(prompt)
                self.assertLess(summary_index, prompt_index)
                self.assertLess(domain_index, prompt_index)
                normalized_answer = before_answer.replace("\r\n", "\n")
                self.assertIn(f"\n\n{prompt}", normalized_answer)
                self.assertTrue(before_answer.endswith(prompt))
                os.write(master, b"n\n")
                read_until("Cancelled.")
                read_until("Choose an option [1-3]: ")
                os.write(master, b"3\n")
                self.assertEqual(proc.wait(timeout=30), 0)
                text = bytes(transcript).decode("utf-8", errors="replace")
                self.assertNotIn("Theme applied:", text)
                self.assertFalse(
                    (home / ".local/state/desksetup/theme-manager/state.json").exists()
                )
                self.assertFalse((home / ".config/kwinrc").exists())
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
                os.close(master)


if __name__ == "__main__":
    unittest.main()
