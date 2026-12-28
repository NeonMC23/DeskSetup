# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Minimal theme-centric public CLI for DeskSetup."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import TextIO

from . import __version__
from .theme_manager import ThemeManager, ThemeRoots, default_theme_roots
from .themes import ThemeError

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_INTERRUPT = 130


class ThemeCliUsageError(RuntimeError):
    """Invalid public CLI usage."""


class ThemeCliParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ThemeCliUsageError(message)


def build_parser() -> argparse.ArgumentParser:
    parser = ThemeCliParser(
        prog="desksetup",
        description=(
            "DeskSetup theme manager. Select a complete desktop theme or "
            "restore the state captured before the latest theme change."
        ),
        epilog=(
            "Normal use: run `desksetup` with no arguments for the interactive "
            "theme menu. Non-interactive automation: `desksetup --theme ID` and "
            "`desksetup --restore`. Domain lifecycle maintenance is available "
            "through `desksetup-maintenance`."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", action="version", version=f"desksetup {__version__}"
    )
    parser.add_argument(
        "--theme",
        metavar="ID",
        default=None,
        help="apply a theme non-interactively",
    )
    parser.add_argument(
        "--restore",
        action="store_true",
        help="restore the state captured before the latest theme change",
    )
    parser.add_argument(
        "--adopt-existing",
        action="store_true",
        help="with --theme, authorize adopting existing unmanaged resources",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON for --theme or --restore",
    )
    return parser


def default_manager() -> ThemeManager:
    themes_root = os.environ.get("DESKSETUP_THEMES_ROOT")
    if themes_root:
        return ThemeManager(themes_root=Path(themes_root))
    return ThemeManager()


def _print_json(payload: dict, out: TextIO) -> None:
    print(json.dumps(payload, indent=2), file=out)


def _render_plan(plan: dict, out: TextIO) -> None:
    print(f"Theme: {plan.get('themeName')} ({plan.get('themeId')})", file=out)
    active = plan.get("activeTheme") or "none"
    print(f"Active theme: {active}", file=out)
    print("Domain order: " + " -> ".join(plan.get("order") or []), file=out)
    for item in plan.get("domains") or []:
        changes = item.get("changes") or {}
        change_note = ""
        if isinstance(changes, dict):
            parts = [
                f"{key}={len(changes.get(key) or [])}"
                for key in ("create", "replace", "remove", "unchanged", "conflict")
                if changes.get(key)
            ]
            if parts:
                change_note = " " + " ".join(parts)
        status = item.get("status", "unknown")
        extra = f" error={item['error']}" if item.get("error") else ""
        print(
            f"  {item.get('id')}: mode={item.get('mode')} status={status}{change_note}{extra}",
            file=out,
        )
    conflicts = plan.get("conflicts") or []
    if conflicts:
        print(f"Conflicts / unmanaged resources ({len(conflicts)}):", file=out)
        for item in conflicts:
            print(
                f"  {item.get('domain')}: {item.get('path')}: {item.get('reason')}",
                file=out,
            )
    if plan.get("error"):
        print(f"Plan note: {plan['error']}", file=out)


def _render_apply(result: dict, out: TextIO) -> None:
    status = result.get("status", "unknown")
    if result.get("ok"):
        if status == "already-active":
            print(
                result.get("message")
                or f"{result.get('themeName')} is already active and verified.",
                file=out,
            )
            print(
                "No resources were replaced and no recovery point was created.",
                file=out,
            )
            return
        print(f"Theme applied: {result.get('themeName')} ({result.get('themeId')})", file=out)
        print(f"Active theme: {result.get('activeTheme') or 'none'}", file=out)
        previous = result.get("previousActiveTheme") or "none"
        print(f"Previous active theme: {previous}", file=out)
        if result.get("recoveryPoint"):
            print(f"Recovery point: {result['recoveryPoint']}", file=out)
        for item in result.get("domains") or []:
            print(
                f"  {item.get('id')}: {item.get('status')} "
                f"verified={str(bool(item.get('verified'))).lower()}",
                file=out,
            )
        if result.get("message"):
            print(result["message"], file=out)
        return
    print(f"Theme application failed: {status}", file=out)
    if result.get("error"):
        print(f"Error: {result['error']}", file=out)
    for item in result.get("conflicts") or []:
        print(
            f"  conflict {item.get('domain') or ''}:{item.get('path')}: {item.get('reason')}",
            file=out,
        )
    for item in result.get("domains") or []:
        if isinstance(item, dict) and item.get("id"):
            note = item.get("error") or item.get("restoreError") or ""
            print(
                f"  {item.get('id')}: {item.get('status') or item.get('restoreStatus') or 'unknown'}"
                + (f" ({note})" if note else ""),
                file=out,
            )
    if result.get("recoveryPoint"):
        print(f"Recovery point preserved: {result['recoveryPoint']}", file=out)
    if result.get("rollback"):
        rollback = result["rollback"]
        print(f"Rollback ok: {str(bool(rollback.get('ok'))).lower()}", file=out)


def _render_restore(result: dict, out: TextIO) -> None:
    status = result.get("status", "unknown")
    if result.get("ok"):
        if status == "nothing-to-restore":
            print(result.get("message") or "No previous state available.", file=out)
            return
        print("Previous theme state restored.", file=out)
        print(f"Active theme: {result.get('activeTheme') or 'none'}", file=out)
        if result.get("themeName"):
            print(f"Restored from: {result.get('themeName')} ({result.get('themeId')})", file=out)
        if result.get("recoveryPoint"):
            print(f"Recovery point: {result['recoveryPoint']}", file=out)
        for item in result.get("domains") or []:
            print(f"  {item.get('id')}: {item.get('status')}", file=out)
        return
    print(f"Restoration incomplete: {status}", file=out)
    if result.get("error"):
        print(f"Error: {result['error']}", file=out)
    for item in result.get("domains") or []:
        if isinstance(item, dict) and item.get("id"):
            note = item.get("error") or ""
            print(
                f"  {item.get('id')}: {item.get('status') or 'unknown'}"
                + (f" ({note})" if note else ""),
                file=out,
            )
    if result.get("recoveryPoint"):
        print(f"Recovery point preserved: {result['recoveryPoint']}", file=out)


def _stream_is_tty(stream: TextIO) -> bool:
    try:
        return bool(stream.isatty())
    except (AttributeError, OSError):
        return False


def _read_line(
    prompt: str,
    stdin: TextIO,
    out: TextIO,
    *,
    blank_before: bool = False,
) -> str | None:
    if blank_before:
        print("", file=out)
    print(prompt, end="", file=out)
    # Flush before reading so the prompt is visible and strictly precedes input
    # in real terminals (including Bash/ble.sh under Ghostty), not just pipes.
    out.flush()
    line = stdin.readline()
    if not (_stream_is_tty(stdin) and _stream_is_tty(out)):
        # Only a terminal echoes the user's Enter as a newline in-band. For
        # pipes/tests, finish the prompt line explicitly so following output
        # starts on its own line in strict order.
        print("", file=out)
    if line == "":
        return None
    return line.strip()


def _confirmed(answer: str | None) -> bool:
    return bool(answer and answer.strip().lower() in {"y", "yes"})


def _menu_header(manager: ThemeManager, roots: ThemeRoots, out: TextIO) -> dict:
    status = manager.theme_status(roots)
    print(f"DeskSetup {__version__} — Theme Manager", file=out)
    active_name = status.get("activeThemeName") or "none"
    print(f"Active theme: {active_name}", file=out)
    pending = status.get("pendingTransition")
    if pending:
        print(
            "Pending operation: "
            f"{pending.get('themeName') or pending.get('themeId')} "
            f"({pending.get('status')}); choose Restore previous state to recover.",
            file=out,
        )
    return status


def _select_theme(
    manager: ThemeManager,
    roots: ThemeRoots,
    status: dict,
    stdin: TextIO,
    out: TextIO,
) -> None:
    themes = status.get("themes") or []
    if not themes:
        print("No themes are available.", file=out)
        return
    print("Available themes:", file=out)
    for index, theme in enumerate(themes, 1):
        marker = " [active]" if theme.get("active") else ""
        print(f"  {index}. {theme.get('name')} ({theme.get('id')}){marker}", file=out)
        if theme.get("description"):
            print(f"     {theme['description']}", file=out)
    print("  0. Back", file=out)
    choice = _read_line("Choose theme: ", stdin, out)
    if choice is None or choice in {"0", "q", "Q"}:
        return
    selected = None
    for index, theme in enumerate(themes, 1):
        if choice in {str(index), theme.get("id")}:
            selected = theme
            break
    if selected is None:
        print("Invalid theme selection.", file=out)
        return
    theme_id = str(selected["id"])
    plan = manager.plan_theme(theme_id, roots, adopt_existing=False)
    _render_plan(plan, out)
    if plan.get("status") == "blocked" or plan.get("status") == "pending-recovery":
        return
    if plan.get("status") == "conflicts":
        answer = _read_line(
            "Adopt existing unmanaged resources and apply? [y/N]: ",
            stdin,
            out,
            blank_before=True,
        )
        if not _confirmed(answer):
            print("Cancelled.", file=out)
            return
        result = manager.apply_theme(
            theme_id, roots, adopt_existing=True, reuse_stages=True
        )
    elif plan.get("status") == "already-active":
        print(
            f"{plan.get('themeName')} is already active and all managed resources match.",
            file=out,
        )
        answer = _read_line(
            f"Apply theme \"{plan.get('themeName')}\"? [y/N]: ",
            stdin,
            out,
            blank_before=True,
        )
        if not _confirmed(answer):
            print("Cancelled.", file=out)
            return
        # A deliberate reapplication of an already active, fully matching theme
        # validates and reports the existing state without replacing resources
        # or creating an unnecessary recovery point.
        result = manager.apply_theme(
            theme_id, roots, adopt_existing=False, reuse_stages=True
        )
    else:
        answer = _read_line(
            f"Apply theme \"{plan.get('themeName')}\"? [y/N]: ",
            stdin,
            out,
            blank_before=True,
        )
        if not _confirmed(answer):
            print("Cancelled.", file=out)
            return
        result = manager.apply_theme(
            theme_id, roots, adopt_existing=False, reuse_stages=True
        )
    _render_apply(result, out)


def run_interactive(
    manager: ThemeManager,
    roots: ThemeRoots,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    while True:
        try:
            status = _menu_header(manager, roots, out)
        except ThemeError as exc:
            print(f"error: {exc}", file=err)
            return EXIT_ERROR
        print("1. Select theme", file=out)
        print("2. Restore previous state", file=out)
        print("3. Exit", file=out)
        choice = _read_line("Choose an option [1-3]: ", stdin, out)
        if choice is None or choice == "3" or choice.lower() in {"q", "quit", "exit"}:
            return EXIT_OK
        if choice == "1":
            try:
                _select_theme(manager, roots, status, stdin, out)
            except (ThemeError, OSError) as exc:
                print(f"error: {exc}", file=err)
            continue
        if choice == "2":
            try:
                result = manager.restore_previous(roots)
                _render_restore(result, out)
            except (ThemeError, OSError) as exc:
                print(f"error: {exc}", file=err)
            continue
        print("Please enter 1, 2, or 3.", file=out)


def _emit_usage_error(message: str, out: TextIO, err: TextIO, json_mode: bool) -> int:
    if json_mode:
        _print_json(
            {
                "schemaVersion": 1,
                "command": None,
                "version": __version__,
                "ok": False,
                "exitCode": EXIT_USAGE,
                "error": message,
            },
            out,
        )
    else:
        print(f"error: {message}", file=err)
    return EXIT_USAGE


def main(
    argv: list[str] | None = None,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    manager: ThemeManager | None = None,
    roots: ThemeRoots | None = None,
) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    inp = sys.stdin if stdin is None else stdin
    out = sys.stdout if stdout is None else stdout
    err = sys.stderr if stderr is None else stderr
    parser = build_parser()
    try:
        args = parser.parse_args(raw)
    except SystemExit as exc:
        code = exc.code
        if isinstance(code, int):
            return code
        return EXIT_OK if code is None else EXIT_ERROR
    except ThemeCliUsageError as exc:
        return _emit_usage_error(str(exc), out, err, "--json" in raw)
    if args.theme is not None and args.restore:
        return _emit_usage_error(
            "--theme and --restore cannot be combined", out, err, bool(args.json)
        )
    if args.adopt_existing and args.theme is None:
        return _emit_usage_error(
            "--adopt-existing requires --theme", out, err, bool(args.json)
        )
    active_roots = roots if roots is not None else default_theme_roots()
    active_manager = manager if manager is not None else default_manager()
    try:
        if args.theme is not None:
            result = active_manager.apply_theme(
                args.theme,
                active_roots,
                adopt_existing=bool(args.adopt_existing),
            )
            if args.json:
                _print_json(result, out)
            else:
                _render_apply(result, out)
            if result.get("ok"):
                return EXIT_OK
            return int(result.get("exitCode", EXIT_ERROR))
        if args.restore:
            result = active_manager.restore_previous(active_roots)
            if args.json:
                _print_json(result, out)
            else:
                _render_restore(result, out)
            if result.get("ok"):
                return EXIT_OK
            return int(result.get("exitCode", EXIT_ERROR))
        return run_interactive(active_manager, active_roots, inp, out, err)
    except KeyboardInterrupt:
        if args.json:
            _print_json(
                {
                    "schemaVersion": 1,
                    "command": "interrupted",
                    "version": __version__,
                    "ok": False,
                    "exitCode": EXIT_INTERRUPT,
                    "error": "interrupted",
                },
                out,
            )
        else:
            print("error: interrupted", file=err)
        return EXIT_INTERRUPT
    except (ThemeError, OSError) as exc:
        if args.json:
            _print_json(
                {
                    "schemaVersion": 1,
                    "command": "error",
                    "version": __version__,
                    "ok": False,
                    "exitCode": EXIT_ERROR,
                    "error": str(exc),
                },
                out,
            )
        else:
            print(f"error: {exc}", file=err)
        return EXIT_ERROR
