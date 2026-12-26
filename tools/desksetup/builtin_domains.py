# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Registration point for built-in DeskSetup management domains."""

from __future__ import annotations

from .core import DomainRegistry
from .domains.dock import DockDomain
from .domains.dolphin import DolphinDomain
from .domains.ghostty import GhosttyDomain
from .domains.kde_appearance import KdeAppearanceDomain
from .domains.kde_plasma import KdePlasmaDomain
from .domains.topbar import TopBarDomain


def builtin_registry() -> DomainRegistry:
    """Return a fresh registry containing the implemented domains."""
    registry = DomainRegistry()
    registry.register(TopBarDomain())
    registry.register(KdeAppearanceDomain())
    registry.register(DolphinDomain())
    registry.register(KdePlasmaDomain())
    registry.register(DockDomain())
    registry.register(GhosttyDomain())
    return registry


__all__ = [
    "GhosttyDomain",
    "DockDomain",
    "DolphinDomain",
    "KdeAppearanceDomain",
    "KdePlasmaDomain",
    "TopBarDomain",
    "builtin_registry",
]
