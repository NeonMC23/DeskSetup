# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Read-only platform and environment profile detection.

The profile is informational: it never reads panel configuration, user
history, or private machine state, and it never modifies the environment.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path


def default_target_root() -> Path:
    return Path.home() / ".local/share"


def default_state_root() -> Path:
    return Path.home() / ".local/state/desksetup"


def default_config_root() -> Path:
    configured = os.environ.get("XDG_CONFIG_HOME")
    if configured:
        path = Path(configured)
        if path.is_absolute():
            return path
    return Path.home() / ".config"


def default_lib_root() -> Path:
    """Default user-local Qt plugin prefix used by the dock domain."""
    return Path.home() / ".local/lib/qt6"


@dataclass(frozen=True)
class PlatformProfile:
    system: str
    distribution_id: str
    distribution_name: str
    desktop: str
    session_type: str

    @property
    def is_linux(self) -> bool:
        return self.system.lower() == "linux"

    @property
    def is_plasma(self) -> bool:
        desktop = self.desktop.upper()
        return "KDE" in desktop or "PLASMA" in desktop

    def to_dict(self) -> dict[str, object]:
        return {
            "system": self.system,
            "distributionId": self.distribution_id,
            "distributionName": self.distribution_name,
            "desktop": self.desktop,
            "sessionType": self.session_type,
            "isLinux": self.is_linux,
            "isPlasma": self.is_plasma,
        }


def _read_os_release() -> dict[str, str]:
    path = Path("/etc/os-release")
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    for line in lines:
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def detect_platform(env: dict[str, str] | None = None) -> PlatformProfile:
    environment = os.environ if env is None else env
    release = _read_os_release()
    system = os.uname().sysname if hasattr(os, "uname") else sys.platform
    distribution_id = release.get("ID") or "unknown"
    distribution_name = (
        release.get("PRETTY_NAME") or release.get("NAME") or "unknown"
    )
    desktop = environment.get("XDG_CURRENT_DESKTOP") or "unknown"
    session_type = environment.get("XDG_SESSION_TYPE") or "unknown"
    return PlatformProfile(
        system=system,
        distribution_id=distribution_id,
        distribution_name=distribution_name,
        desktop=desktop,
        session_type=session_type,
    )
