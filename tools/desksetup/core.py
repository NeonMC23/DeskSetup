# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Core orchestration for the global DeskSetup CLI."""

from __future__ import annotations

from dataclasses import dataclass

from .domains.base import (
    OPERATIONS,
    DomainAdapter,
    DomainError,
    DomainOperationError,
    DomainStatus,
    DomainUnavailableError,
    OperationRequest,
    error_status_report,
)
from .platform_profile import PlatformProfile


class UsageError(RuntimeError):
    """Invalid CLI selection or command usage (exit code 2)."""


class DomainRegistry:
    """Explicit registry of independently owned management domains."""

    def __init__(self, adapters: tuple[DomainAdapter, ...] | list[DomainAdapter] = ()) -> None:
        self._adapters: dict[str, DomainAdapter] = {}
        for adapter in adapters:
            self.register(adapter)

    def register(self, adapter: DomainAdapter) -> None:
        if not isinstance(adapter, DomainAdapter):
            raise TypeError("domain adapter must implement DomainAdapter")
        domain_id = adapter.descriptor.id
        if domain_id in self._adapters:
            raise ValueError(f"domain already registered: {domain_id!r}")
        self._adapters[domain_id] = adapter

    def ids(self) -> tuple[str, ...]:
        return tuple(self._adapters)

    def all(self) -> tuple[DomainAdapter, ...]:
        return tuple(self._adapters.values())

    def get(self, domain_id: str) -> DomainAdapter | None:
        return self._adapters.get(domain_id)

    def require(self, domain_id: str) -> DomainAdapter:
        adapter = self.get(domain_id)
        if adapter is None:
            available = ", ".join(self.ids()) or "(none)"
            raise UsageError(
                f"unknown domain: {domain_id!r}; registered domains: {available}"
            )
        return adapter


@dataclass(frozen=True)
class ExecutionPlan:
    command: str
    adapters: tuple[DomainAdapter, ...]
    dry_run: bool

    @property
    def domain_ids(self) -> tuple[str, ...]:
        return tuple(adapter.descriptor.id for adapter in self.adapters)


@dataclass(frozen=True)
class DomainOperationOutcome:
    domain: str
    ok: bool
    exit_code: int
    result: dict | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "domain": self.domain,
            "ok": self.ok,
            "exitCode": self.exit_code,
        }
        if self.result is not None:
            payload["result"] = self.result
        if self.error is not None:
            payload["error"] = self.error
        return payload


@dataclass(frozen=True)
class OperationOutcome:
    command: str
    dry_run: bool
    results: tuple[DomainOperationOutcome, ...]
    unexecuted: tuple[str, ...]
    exit_code: int

    @property
    def ok(self) -> bool:
        return self.exit_code == 0

    def to_dict(self) -> dict[str, object]:
        return {
            "schemaVersion": 1,
            "command": self.command,
            "ok": self.ok,
            "exitCode": self.exit_code,
            "dryRun": self.dry_run,
            "domains": [result.to_dict() for result in self.results],
            "unexecutedDomains": list(self.unexecuted),
        }


class Orchestrator:
    """Coordinates domain selection, planning, status, and execution."""

    def __init__(self, registry: DomainRegistry, platform: PlatformProfile) -> None:
        self.registry = registry
        self.platform = platform

    def _select_adapters(self, domain_id: str | None) -> tuple[DomainAdapter, ...]:
        if domain_id:
            return (self.registry.require(domain_id),)
        adapters = self.registry.all()
        if not adapters:
            raise UsageError("no management domains are registered")
        return adapters

    def collect_status(
        self, domain_id: str | None, request: OperationRequest
    ) -> list:
        reports = []
        adapters = self._select_adapters(domain_id)
        if len(adapters) > 1 and request.stage_dir is not None:
            raise UsageError(
                "--stage-dir override requires --domain when multiple domains "
                "are selected"
            )
        for adapter in adapters:
            try:
                reports.append(adapter.status(request))
            except DomainUnavailableError as exc:
                reports.append(
                    error_status_report(
                        adapter.descriptor,
                        DomainStatus.UNAVAILABLE,
                        "Domain implementation or prerequisites are unavailable",
                        str(exc),
                    )
                )
            except DomainError as exc:
                reports.append(
                    error_status_report(
                        adapter.descriptor,
                        DomainStatus.INCOMPLETE,
                        "Domain status could not be completed",
                        str(exc),
                    )
                )
            except OSError as exc:
                reports.append(
                    error_status_report(
                        adapter.descriptor,
                        DomainStatus.INCOMPLETE,
                        "Filesystem error while inspecting domain",
                        f"filesystem operation failed: {exc}",
                    )
                )
        return reports

    def build_plan(
        self, command: str, domain_id: str | None, request: OperationRequest
    ) -> ExecutionPlan:
        if command not in OPERATIONS:
            raise UsageError(f"unsupported operation: {command!r}")
        adapters = self._select_adapters(domain_id)
        if len(adapters) > 1 and request.stage_dir is not None:
            raise UsageError(
                "--stage-dir override requires --domain when multiple domains "
                "are selected"
            )
        for adapter in adapters:
            if command not in adapter.descriptor.capabilities:
                raise UsageError(
                    f"domain '{adapter.descriptor.id}' does not support command "
                    f"'{command}'; supported: "
                    f"{', '.join(adapter.descriptor.capabilities) or '(none)'}"
                )
        # Preflight every selected domain before any domain changes its target.
        for adapter in adapters:
            try:
                adapter.preflight(request)
            except DomainUnavailableError as exc:
                raise DomainUnavailableError(
                    f"domain '{adapter.descriptor.id}' is unavailable: {exc}"
                ) from exc
        return ExecutionPlan(
            command=command,
            adapters=adapters,
            dry_run=request.dry_run,
        )

    def execute_plan(
        self, plan: ExecutionPlan, request: OperationRequest
    ) -> OperationOutcome:
        adapters = list(plan.adapters)
        results: list[DomainOperationOutcome] = []
        for index, adapter in enumerate(adapters):
            domain_id = adapter.descriptor.id
            unexecuted = tuple(item.descriptor.id for item in adapters[index + 1 :])
            try:
                result, exit_code = adapter.execute(plan.command, request)
            except DomainError as exc:
                results.append(
                    DomainOperationOutcome(
                        domain=domain_id,
                        ok=False,
                        exit_code=1,
                        error=str(exc),
                    )
                )
                return OperationOutcome(
                    command=plan.command,
                    dry_run=request.dry_run,
                    results=tuple(results),
                    unexecuted=unexecuted,
                    exit_code=1,
                )
            except OSError as exc:
                results.append(
                    DomainOperationOutcome(
                        domain=domain_id,
                        ok=False,
                        exit_code=1,
                        error=f"filesystem operation failed: {exc}",
                    )
                )
                return OperationOutcome(
                    command=plan.command,
                    dry_run=request.dry_run,
                    results=tuple(results),
                    unexecuted=unexecuted,
                    exit_code=1,
                )
            exit_code = int(exit_code)
            results.append(
                DomainOperationOutcome(
                    domain=domain_id,
                    ok=exit_code == 0,
                    exit_code=exit_code,
                    result=result,
                )
            )
            if exit_code != 0:
                return OperationOutcome(
                    command=plan.command,
                    dry_run=request.dry_run,
                    results=tuple(results),
                    unexecuted=unexecuted,
                    exit_code=exit_code,
                )
        return OperationOutcome(
            command=plan.command,
            dry_run=request.dry_run,
            results=tuple(results),
            unexecuted=(),
            exit_code=0,
        )
