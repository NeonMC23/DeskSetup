# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Per-domain state layout helpers for the global CLI."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

DOMAIN_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")


def validate_domain_id(domain_id: str) -> str:
    if not isinstance(domain_id, str) or not DOMAIN_ID_PATTERN.fullmatch(domain_id):
        raise ValueError(f"invalid domain id: {domain_id!r}")
    return domain_id


@dataclass(frozen=True)
class StateLayout:
    """Maps a global state root to safe per-domain state directories."""

    root: Path

    def domain_dir(self, domain_id: str) -> Path:
        return self.root / validate_domain_id(domain_id)
