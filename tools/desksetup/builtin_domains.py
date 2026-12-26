# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Registration point for built-in DeskSetup management domains."""

from __future__ import annotations

from .core import DomainRegistry
from .domains.kde_appearance import KdeAppearanceDomain
from .domains.topbar import TopBarDomain


def builtin_registry() -> DomainRegistry:
    """Return a fresh registry containing the implemented domains."""
    registry = DomainRegistry()
    registry.register(TopBarDomain())
    registry.register(KdeAppearanceDomain())
    return registry


__all__ = ["KdeAppearanceDomain", "TopBarDomain", "builtin_registry"]
