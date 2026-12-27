# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Domain contract shared by global CLI orchestration and adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from ..state import StateLayout, validate_domain_id

OPERATIONS = (
    "build",
    "validate",
    "install",
    "update",
    "backup",
    "verify",
    "restore",
    "recover",
)
ALL_CAPABILITIES = ("status",) + OPERATIONS


class DomainStatus(str, Enum):
    """User-facing domain state classification."""

    SUPPORTED = "supported"
    INSTALLED = "installed"
    UNMANAGED = "unmanaged"
    UNAVAILABLE = "unavailable"
    INCOMPLETE = "incomplete"


class DomainError(RuntimeError):
    """Base class for actionable domain failures."""


class DomainUnavailableError(DomainError):
    """The domain implementation or its prerequisites are unavailable."""


class DomainOperationError(DomainError):
    """A domain operation could not be completed safely."""


@dataclass(frozen=True)
class DomainDescriptor:
    id: str
    name: str
    description: str
    capabilities: tuple[str, ...]
    expected_environment: str

    def __post_init__(self) -> None:
        validate_domain_id(self.id)
        capabilities = tuple(self.capabilities)
        if len(capabilities) != len(set(capabilities)):
            raise ValueError(f"duplicate capability in domain {self.id!r}")
        unknown = [item for item in capabilities if item not in ALL_CAPABILITIES]
        if unknown:
            raise ValueError(
                f"unsupported capability for domain {self.id!r}: {', '.join(unknown)}"
            )
        object.__setattr__(self, "capabilities", capabilities)


@dataclass(frozen=True)
class OperationRequest:
    command: str
    target_root: Path
    state_root: Path
    config_root: Path | None = None
    lib_root: Path | None = None
    stage_dir: Path | None = None
    dry_run: bool = False
    adopt_existing: bool = False
    use_existing_stage: bool = False
    backup: Path | None = None
    label: str | None = None
    source_dir: Path | None = None
    inventory: Path | None = None
    resource_dir: Path | None = None

    def __post_init__(self) -> None:
        if self.command not in ALL_CAPABILITIES:
            raise ValueError(f"unsupported command: {self.command!r}")

    def state_dir_for(self, domain_id: str) -> Path:
        return StateLayout(self.state_root).domain_dir(domain_id)


@dataclass(frozen=True)
class DomainStatusReport:
    descriptor: DomainDescriptor
    status: DomainStatus
    summary: str
    details: dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.descriptor.id,
            "name": self.descriptor.name,
            "description": self.descriptor.description,
            "status": self.status.value,
            "capabilities": list(self.descriptor.capabilities),
            "expectedEnvironment": self.descriptor.expected_environment,
            "summary": self.summary,
            "details": self.details,
        }


def error_status_report(
    descriptor: DomainDescriptor,
    status: DomainStatus,
    summary: str,
    error: str,
) -> DomainStatusReport:
    return DomainStatusReport(
        descriptor=descriptor,
        status=status,
        summary=summary,
        details={"error": error},
    )


class DomainAdapter(ABC):
    """Contract implemented by each independently managed domain."""

    descriptor: DomainDescriptor

    @abstractmethod
    def status(self, request: OperationRequest) -> DomainStatusReport:
        """Inspect the domain without modifying target, state, or backups."""

    @abstractmethod
    def execute(
        self, command: str, request: OperationRequest
    ) -> tuple[dict, int]:
        """Run a non-status operation and return (result, exit_code)."""

    def preflight(self, request: OperationRequest) -> None:
        """Validate availability before any selected domain is executed."""
        return None

    def snapshot_prechange(self, request: OperationRequest, *, label: str) -> dict:
        """Create and verify a pre-change backup for theme-managed resources."""
        raise DomainOperationError(
            f"domain '{self.descriptor.id}' does not support theme pre-change snapshots"
        )

    def format_result(self, command: str, result: dict) -> list[str]:
        """Render concise human-readable result lines."""
        lines = []
        for key in ("command", "dryRun", "state", "ok", "error"):
            if key in result:
                lines.append(f"{key.upper()} {result[key]}")
        return lines
