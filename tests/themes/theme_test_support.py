#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Shared helpers for isolated theme management tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.desksetup.builtin_domains import builtin_registry
from tools.desksetup.core import DomainRegistry
from tools.desksetup.domains.base import DomainAdapter, DomainOperationError
from tools.desksetup.theme_manager import ThemeManager, ThemeRoots

KDE_APPEARANCE_RESOURCE = "themes/dark-forest/kde-appearance"
KDE_PLASMA_RESOURCE = "configurations/kde-plasma/resources"
DOLPHIN_RESOURCE = "configurations/dolphin/resources"
GHOSTTY_RESOURCE = "configurations/ghostty/resources"
TOPBAR_SOURCE = "themes/dark-forest/plasma"
TOPBAR_INVENTORY = "docs/topbar-source-inventory.json"


class RecordingDomain(DomainAdapter):
    """Delegate to a real adapter while recording orchestration calls."""

    def __init__(self, inner: DomainAdapter, events: list[tuple]) -> None:
        self.inner = inner
        self.descriptor = inner.descriptor
        self.events = events

    def preflight(self, request: OperationRequest) -> None:
        return self.inner.preflight(request)

    def status(self, request: OperationRequest):
        return self.inner.status(request)

    def execute(self, command: str, request: OperationRequest):
        self.events.append(
            (self.descriptor.id, command, bool(request.dry_run), str(request.backup or ""))
        )
        return self.inner.execute(command, request)

    def snapshot_prechange(self, request: OperationRequest, *, label: str) -> dict:
        self.events.append((self.descriptor.id, "snapshot", False, ""))
        return self.inner.snapshot_prechange(request, label=label)

    def format_result(self, command: str, result: dict) -> list[str]:
        return self.inner.format_result(command, result)


class FaultyDomain(RecordingDomain):
    """Delegate to a real adapter, optionally failing selected commands."""

    def __init__(
        self,
        inner: DomainAdapter,
        events: list[tuple],
        *,
        fail_command: str,
        failures: int = 1,
        fail_dry_run: bool = False,
        fail_after: bool = False,
        exception_class=DomainOperationError,
        message: str | None = None,
    ) -> None:
        super().__init__(inner, events)
        self.fail_command = fail_command
        self.remaining = failures
        self.fail_dry_run = fail_dry_run
        self.fail_after = fail_after
        self.exception_class = exception_class
        self.message = message or f"injected {fail_command} failure"
        self.failed_calls = 0

    def execute(self, command: str, request: OperationRequest):
        should_fail = (
            self.remaining > 0
            and command == self.fail_command
            and (self.fail_dry_run or not request.dry_run)
        )
        if should_fail:
            if self.fail_after:
                self.inner.execute(command, request)
            self.remaining -= 1
            self.failed_calls += 1
            if issubclass(self.exception_class, KeyboardInterrupt) or self.exception_class is SystemExit:
                raise self.exception_class(90)
            raise self.exception_class(self.message)
        return super().execute(command, request)


def make_registry(
    *,
    only: tuple[str, ...] | None = None,
    events: list[tuple] | None = None,
    faults: dict[str, dict] | None = None,
) -> DomainRegistry:
    events = events if events is not None else []
    faults = faults or {}
    registry = DomainRegistry()
    for adapter in builtin_registry().all():
        domain_id = adapter.descriptor.id
        if only is not None and domain_id not in only:
            continue
        wrapped: DomainAdapter = RecordingDomain(adapter, events)
        if domain_id in faults:
            wrapped = FaultyDomain(wrapped, events, **faults[domain_id])
        registry.register(wrapped)
    return registry


def write_theme(
    themes_root: Path,
    theme_id: str,
    name: str,
    domains: list[dict],
    *,
    description: str = "Fixture theme",
) -> Path:
    directory = themes_root / theme_id
    directory.mkdir(parents=True)
    payload = {
        "id": theme_id,
        "name": name,
        "description": description,
        "domains": domains,
    }
    (directory / "theme.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    return directory


def domain_ref(domain_id: str) -> dict:
    resources = {
        "kde-appearance": KDE_APPEARANCE_RESOURCE,
        "kde-plasma": KDE_PLASMA_RESOURCE,
        "dolphin": DOLPHIN_RESOURCE,
        "ghostty": GHOSTTY_RESOURCE,
    }
    if domain_id == "topbar":
        return {
            "id": "topbar",
            "sourceDir": TOPBAR_SOURCE,
            "inventory": TOPBAR_INVENTORY,
        }
    return {"id": domain_id, "resourceDir": resources[domain_id]}


def make_roots(base: Path) -> ThemeRoots:
    return ThemeRoots(
        target_root=base / "share root with spaces",
        state_root=base / "state root with spaces",
        config_root=base / "config root with spaces",
        lib_root=base / "lib root with spaces",
        stage_root=base / "stage root with spaces",
    )


def read_transition(roots: ThemeRoots, transition_id: str) -> dict:
    path = roots.state_root / "theme-manager" / "transitions" / transition_id / "TRANSITION.json"
    return json.loads(path.read_text(encoding="utf-8"))


