# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Maintainer/domain lifecycle CLI for DeskSetup (advanced interface)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from . import __version__
from .core import (
    DomainRegistry,
    OperationOutcome,
    Orchestrator,
    UsageError,
)
from .builtin_domains import builtin_registry
from .domains.base import (
    DomainAdapter,
    DomainError,
    DomainStatusReport,
    OperationRequest,
)
from .platform_profile import (
    PlatformProfile,
    default_config_root,
    default_lib_root,
    default_state_root,
    default_target_root,
    detect_platform,
)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_INTERRUPT = 130
KNOWN_COMMANDS = (
    "status",
    "build",
    "validate",
    "install",
    "update",
    "backup",
    "verify",
    "restore",
    "recover",
)


class DeskSetupArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise UsageError(message)


def _add_common_options(parser: argparse.ArgumentParser, suppress: bool) -> None:
    default = argparse.SUPPRESS if suppress else None
    parser.add_argument(
        "--domain",
        metavar="ID",
        default=default,
        help=(
            "limit selection to one registered domain (status shows all "
            "domains; operations target all supported domains when omitted)"
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS if suppress else False,
        help="emit machine-readable JSON",
    )
    parser.add_argument(
        "--target-root",
        type=Path,
        default=default,
        help="override managed target root (default: ~/.local/share)",
    )
    parser.add_argument(
        "--state-root",
        type=Path,
        default=default,
        help="override DeskSetup state root (default: ~/.local/state/desksetup)",
    )
    parser.add_argument(
        "--config-root",
        type=Path,
        default=default,
        help="override user configuration root (default: ~/.config)",
    )
    parser.add_argument(
        "--lib-root",
        type=Path,
        default=default,
        help="override user-local library root (default: ~/.local/lib/qt6; dock domain)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = DeskSetupArgumentParser(
        prog="desksetup-maintenance",
        description=(
            "Advanced domain lifecycle interface for DeskSetup maintainers "
            "and OpenCode. Normal users use the theme-centric `desksetup` CLI."
        ),
        epilog=(
            "Domain status values:\n"
            "  supported   domain is available and has no managed installation\n"
            "  installed   managed installation is verified\n"
            "  unmanaged   existing files are present but not managed\n"
            "  incomplete  managed state is degraded, invalid, or needs recovery\n"
            "  unavailable domain implementation or prerequisites are unavailable\n"
            "\n"
            "Exit codes: 0 success, 1 operation/verification failure, "
            "2 usage or selection error, 130 interrupted.\n"
            "\n"
            "Examples:\n"
            "  desksetup status\n"
            "  desksetup status --domain topbar --json\n"
            "  desksetup build --domain topbar\n"
            "  desksetup install --domain topbar --dry-run\n"
            "  desksetup verify --domain topbar\n"
            "  desksetup restore --domain topbar --backup <dir> --dry-run\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"desksetup {__version__}",
    )
    _add_common_options(parser, suppress=False)
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    def add_sub(name: str, help_text: str) -> argparse.ArgumentParser:
        child = sub.add_parser(name, help=help_text, description=help_text)
        _add_common_options(child, suppress=True)
        return child

    p_status = add_sub(
        "status", "inspect platform, domain support, installations, and drift"
    )
    p_status.add_argument(
        "--stage-dir",
        type=Path,
        default=None,
        help="override staging directory for domain inspection",
    )

    def add_staging_options(child: argparse.ArgumentParser) -> None:
        child.add_argument(
            "--stage-dir",
            type=Path,
            default=None,
            help="override staging directory",
        )
        child.add_argument(
            "--source-dir",
            type=Path,
            default=None,
            help="override Top Bar canonical source tree (domain-specific)",
        )
        child.add_argument(
            "--inventory",
            type=Path,
            default=None,
            help="override Top Bar source inventory JSON (domain-specific)",
        )

    for name, help_text in (
        ("build", "build and validate selected domain staging output"),
        ("validate", "validate existing selected domain staging output"),
    ):
        p = add_sub(name, help_text)
        add_staging_options(p)

    for name, help_text in (
        ("install", "install selected managed domains"),
        ("update", "update verified managed domains"),
    ):
        p = add_sub(name, help_text)
        add_staging_options(p)
        p.add_argument(
            "--dry-run",
            action="store_true",
            help="preview the execution plan without changing targets or state",
        )
        p.add_argument(
            "--adopt-existing",
            action="store_true",
            help="explicitly back up and adopt existing unmanaged target files",
        )
        p.add_argument(
            "--use-existing-stage",
            action="store_true",
            help="validate an existing stage tree instead of rebuilding it",
        )

    p_backup = add_sub("backup", "back up verified managed domains")
    p_backup.add_argument(
        "--label",
        default=None,
        help="optional backup label",
    )

    p_verify = add_sub("verify", "verify managed installations or a domain backup")
    p_verify.add_argument(
        "--backup",
        type=Path,
        default=None,
        help="verify a backup directory instead of the live installation",
    )

    p_restore = add_sub("restore", "preview or restore a verified domain backup")
    p_restore.add_argument(
        "--backup",
        type=Path,
        required=True,
        help="backup directory to restore",
    )
    p_restore.add_argument(
        "--dry-run",
        action="store_true",
        help="preview restore actions without changing targets or state",
    )

    p_recover = add_sub(
        "recover", "recover an interrupted deployment from its transaction backup"
    )
    p_recover.add_argument(
        "--dry-run",
        action="store_true",
        help="preview recovery without changing targets, state, or journals",
    )

    return parser


def _guess_command(argv: list[str]) -> str | None:
    for token in argv:
        if token in KNOWN_COMMANDS:
            return token
    return None


def _emit_error(
    message: str,
    *,
    json_mode: bool,
    command: str | None,
    exit_code: int,
    out: TextIO,
    err: TextIO,
) -> int:
    if json_mode:
        payload = {
            "schemaVersion": 1,
            "command": command,
            "version": __version__,
            "ok": False,
            "exitCode": exit_code,
            "error": message,
        }
        print(json.dumps(payload, indent=2), file=out)
    else:
        print(f"error: {message}", file=err)
    return exit_code


def _bool_text(value: object) -> str:
    return "yes" if bool(value) else "no"


def _render_status_details(details: dict, out: TextIO) -> None:
    def line(label: str, value: object) -> None:
        print(f"  {label}: {value}", file=out)

    if details.get("error"):
        line("error", details["error"])
        return
    for key, label in (
        ("targetRoot", "target_root"),
        ("configRoot", "config_root"),
        ("stateDir", "state_dir"),
        ("stageDir", "stage_dir"),
        ("lifecycleState", "lifecycle_state"),
        ("managedFiles", "managed_files"),
        ("managedSettings", "managed_settings"),
        ("packageDigest", "package_digest"),
    ):
        if details.get(key) is not None:
            line(label, details[key])
    verification = details.get("verification")
    if isinstance(verification, dict):
        summary = (
            f"ok={_bool_text(verification.get('ok'))} "
            f"checked={verification.get('checkedFiles')} "
            f"verified={verification.get('okFiles')} "
            f"missing={len(verification.get('missing') or [])} "
            f"modified={len(verification.get('modified') or [])}"
        )
        if "checkedSettings" in verification:
            summary += (
                f" settings_checked={verification.get('checkedSettings')} "
                f"settings_verified={verification.get('okSettings')} "
                f"settings_missing={len(verification.get('missingSettings') or [])} "
                f"settings_modified={len(verification.get('modifiedSettings') or [])}"
            )
        line("verification", summary)
    unmanaged = details.get("unmanagedFiles") or []
    if unmanaged:
        line("unmanaged_files", len(unmanaged))
        for path in unmanaged:
            print(f"    {path}", file=out)
    elif "unmanagedFiles" in details:
        line("unmanaged_files", 0)
    unmanaged_settings = details.get("unmanagedSettings") or []
    if unmanaged_settings:
        line("unmanaged_settings", len(unmanaged_settings))
        for item in unmanaged_settings:
            print(f"    {item}", file=out)
    elif "unmanagedSettings" in details:
        line("unmanaged_settings", 0)
    for key, label in (
        ("updateAvailable", "update_available"),
        ("pendingRecovery", "pending_recovery"),
        ("pendingTransactions", "pending_transactions"),
        ("backupCount", "backups"),
    ):
        if key in details:
            value = details[key]
            line(label, _bool_text(value) if isinstance(value, bool) else value)
    staged = details.get("staged")
    if staged is None:
        line("staged", "none")
    elif isinstance(staged, dict):
        if staged.get("error"):
            line("staged", f"error: {staged['error']}")
        else:
            line(
                "staged",
                f"packageDigest={staged.get('packageDigest')} "
                f"files={staged.get('fileCount')} "
                f"generated={staged.get('generatedCount')}",
            )
    panel = details.get("panelIntegration")
    if isinstance(panel, dict):
        line(
            "automatic_panel_editing",
            "supported" if panel.get("automaticPanelEditingSupported") else "unsupported",
        )
        line(
            "panel_authorization_required",
            _bool_text(panel.get("requiresExplicitUserAuthorization")),
        )
    prerequisites = details.get("externalPrerequisites")
    if isinstance(prerequisites, list) and prerequisites:
        line("external_prerequisites", len(prerequisites))
        for item in prerequisites:
            if isinstance(item, dict):
                print(
                    f"    {item.get('id')} "
                    f"(package={item.get('package')}, license={item.get('license')}, "
                    f"bundled={'yes' if item.get('bundled') else 'no'})",
                    file=out,
                )


def _render_status(
    reports: list[DomainStatusReport],
    platform: PlatformProfile,
    out: TextIO,
) -> None:
    print(f"DeskSetup {__version__}", file=out)
    profile = platform.to_dict()
    print(
        f"PLATFORM system={profile['system']} "
        f"distribution={profile['distributionName']} "
        f"id={profile['distributionId']} "
        f"desktop={profile['desktop']} "
        f"session={profile['sessionType']}",
        file=out,
    )
    if not reports:
        print("DOMAINS none", file=out)
        return
    for report in reports:
        descriptor = report.descriptor
        print(
            f"DOMAIN {descriptor.id} status={report.status.value} "
            f"name={descriptor.name}",
            file=out,
        )
        print(
            f"  capabilities: {', '.join(descriptor.capabilities) or '(none)'}",
            file=out,
        )
        print(
            f"  expected_environment: {descriptor.expected_environment}",
            file=out,
        )
        print(f"  summary: {report.summary}", file=out)
        _render_status_details(report.details, out)


def _render_operation(
    outcome: OperationOutcome,
    registry: DomainRegistry,
    out: TextIO,
) -> None:
    title = f"DeskSetup {outcome.command}"
    if outcome.dry_run:
        title += " (dry-run)"
    print(title, file=out)
    for result in outcome.results:
        print(
            f"DOMAIN {result.domain} ok={_bool_text(result.ok)} "
            f"exit={result.exit_code}",
            file=out,
        )
        if result.result is not None:
            adapter: DomainAdapter | None = registry.get(result.domain)
            if adapter is not None:
                for line in adapter.format_result(
                    outcome.command, result.result
                ):
                    print(line, file=out)
        if result.error:
            print(f"ERROR {result.error}", file=out)
    if outcome.unexecuted:
        print(f"NOT_RUN {' '.join(outcome.unexecuted)}", file=out)


def main(
    argv: list[str] | None = None,
    *,
    registry: DomainRegistry | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    out = sys.stdout if stdout is None else stdout
    err = sys.stderr if stderr is None else stderr
    json_hint = "--json" in raw
    parser = build_parser()
    try:
        args = parser.parse_args(raw)
    except SystemExit as exc:
        code = exc.code
        if isinstance(code, int):
            return code
        return EXIT_OK if code is None else EXIT_ERROR
    except UsageError as exc:
        return _emit_error(
            str(exc),
            json_mode=json_hint,
            command=_guess_command(raw),
            exit_code=EXIT_USAGE,
            out=out,
            err=err,
        )

    if args.command is None:
        parser.print_help(file=out)
        return EXIT_OK

    command = args.command
    json_mode = bool(getattr(args, "json", False))
    domain_id = getattr(args, "domain", None)
    target_root = getattr(args, "target_root", None) or default_target_root()
    state_root = getattr(args, "state_root", None) or default_state_root()
    config_root = getattr(args, "config_root", None) or default_config_root()
    lib_root = getattr(args, "lib_root", None) or default_lib_root()
    stage_dir = getattr(args, "stage_dir", None)
    request = OperationRequest(
        command=command,
        target_root=Path(target_root),
        state_root=Path(state_root),
        config_root=Path(config_root),
        lib_root=Path(lib_root),
        stage_dir=Path(stage_dir) if stage_dir is not None else None,
        dry_run=bool(getattr(args, "dry_run", False)),
        adopt_existing=bool(getattr(args, "adopt_existing", False)),
        use_existing_stage=bool(getattr(args, "use_existing_stage", False)),
        backup=(
            Path(args.backup)
            if getattr(args, "backup", None) is not None
            else None
        ),
        label=getattr(args, "label", None),
        source_dir=(
            Path(args.source_dir)
            if getattr(args, "source_dir", None) is not None
            else None
        ),
        inventory=(
            Path(args.inventory)
            if getattr(args, "inventory", None) is not None
            else None
        ),
    )
    platform = detect_platform()
    active_registry = registry if registry is not None else builtin_registry()
    orchestrator = Orchestrator(active_registry, platform)

    try:
        if command == "status":
            reports = orchestrator.collect_status(domain_id, request)
            if json_mode:
                payload = {
                    "schemaVersion": 1,
                    "command": "status",
                    "version": __version__,
                    "ok": True,
                    "platform": platform.to_dict(),
                    "domains": [report.to_dict() for report in reports],
                }
                print(json.dumps(payload, indent=2), file=out)
            else:
                _render_status(reports, platform, out)
            return EXIT_OK

        plan = orchestrator.build_plan(command, domain_id, request)
        outcome = orchestrator.execute_plan(plan, request)
        if json_mode:
            payload = outcome.to_dict()
            payload["version"] = __version__
            payload["platform"] = platform.to_dict()
            print(json.dumps(payload, indent=2), file=out)
        else:
            _render_operation(outcome, active_registry, out)
        return outcome.exit_code
    except UsageError as exc:
        return _emit_error(
            str(exc),
            json_mode=json_mode,
            command=command,
            exit_code=EXIT_USAGE,
            out=out,
            err=err,
        )
    except DomainError as exc:
        return _emit_error(
            str(exc),
            json_mode=json_mode,
            command=command,
            exit_code=EXIT_ERROR,
            out=out,
            err=err,
        )
    except OSError as exc:
        return _emit_error(
            f"filesystem operation failed: {exc}",
            json_mode=json_mode,
            command=command,
            exit_code=EXIT_ERROR,
            out=out,
            err=err,
        )
    except KeyboardInterrupt:
        return _emit_error(
            "interrupted",
            json_mode=json_mode,
            command=command,
            exit_code=EXIT_INTERRUPT,
            out=out,
            err=err,
        )
    except Exception as exc:  # pragma: no cover - final defensive boundary
        return _emit_error(
            f"unexpected failure: {exc}",
            json_mode=json_mode,
            command=command,
            exit_code=EXIT_ERROR,
            out=out,
            err=err,
        )
