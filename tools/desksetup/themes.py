# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Portable theme definition and composition model."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import managed_resources as resources

REPO = Path(__file__).resolve().parents[2]
THEMES_DIR = REPO / "themes"
THEME_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
DOMAIN_OPTION_KEYS = {"id", "sourceDir", "inventory", "resourceDir"}
REQUIRED_DOMAIN_CAPABILITIES = {
    "status",
    "build",
    "install",
    "update",
    "verify",
    "restore",
}


class ThemeError(RuntimeError):
    """Base error for theme definition/composition failures."""


class ThemeValidationError(ThemeError):
    """A theme definition or composition is invalid."""


class ThemeNotFoundError(ThemeError):
    """A requested theme identifier is not available."""


@dataclass(frozen=True)
class ThemeDomainRef:
    id: str
    order: int
    source_dir: Path | None = None
    inventory: Path | None = None
    resource_dir: Path | None = None

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {"id": self.id, "order": self.order}
        if self.source_dir is not None:
            payload["sourceDir"] = str(self.source_dir)
        if self.inventory is not None:
            payload["inventory"] = str(self.inventory)
        if self.resource_dir is not None:
            payload["resourceDir"] = str(self.resource_dir)
        return payload


@dataclass(frozen=True)
class ThemeDefinition:
    id: str
    name: str
    description: str
    default_palette: str | None
    path: Path
    root: Path
    domains: tuple[ThemeDomainRef, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "defaultPalette": self.default_palette,
            "path": str(self.path),
            "root": str(self.root),
            "domains": [item.to_dict() for item in self.domains],
        }


def _require_repo_relative_string(
    value: object, label: str, repo_root: Path
) -> Path:
    if not isinstance(value, str) or not value:
        raise ThemeValidationError(f"{label} must be a non-empty relative path")
    if not resources.is_safe_relative(value):
        raise ThemeValidationError(f"unsafe {label}: {value!r}")
    resolved = (repo_root / value).resolve()
    root = repo_root.resolve()
    if resolved != root and root not in resolved.parents:
        raise ThemeValidationError(f"{label} escapes repository root: {value!r}")
    return resolved


def _validate_theme_domains(
    raw_domains: object, theme_dir: Path, repo_root: Path
) -> tuple[ThemeDomainRef, ...]:
    if not isinstance(raw_domains, list) or not raw_domains:
        raise ThemeValidationError("theme domains must be a non-empty ordered list")
    refs: list[ThemeDomainRef] = []
    seen: set[str] = set()
    for index, raw in enumerate(raw_domains):
        if not isinstance(raw, dict):
            raise ThemeValidationError(f"theme domain entry {index} must be an object")
        unexpected = set(raw) - DOMAIN_OPTION_KEYS
        if unexpected:
            raise ThemeValidationError(
                f"unsupported theme domain option(s) for entry {index}: "
                + ", ".join(sorted(unexpected))
            )
        domain_id = raw.get("id")
        if not isinstance(domain_id, str) or not resources.is_safe_relative(domain_id) or "/" in domain_id:
            raise ThemeValidationError(f"invalid theme domain id at entry {index}: {domain_id!r}")
        if domain_id in seen:
            raise ThemeValidationError(f"duplicate theme domain id: {domain_id}")
        seen.add(domain_id)
        source_dir = None
        resource_dir = None
        inventory = None
        if "sourceDir" in raw:
            source_dir = _require_repo_relative_string(
                raw["sourceDir"], f"{domain_id}.sourceDir", repo_root
            )
            if not source_dir.is_dir():
                raise ThemeValidationError(
                    f"theme sourceDir does not exist or is not a directory: {source_dir}"
                )
        if "resourceDir" in raw:
            resource_dir = _require_repo_relative_string(
                raw["resourceDir"], f"{domain_id}.resourceDir", repo_root
            )
            if not resource_dir.is_dir():
                raise ThemeValidationError(
                    f"theme resourceDir does not exist or is not a directory: {resource_dir}"
                )
        if source_dir is not None and resource_dir is not None:
            raise ThemeValidationError(
                f"theme domain {domain_id} cannot declare both sourceDir and resourceDir"
            )
        if "inventory" in raw:
            inventory = _require_repo_relative_string(
                raw["inventory"], f"{domain_id}.inventory", repo_root
            )
            if not inventory.is_file():
                raise ThemeValidationError(
                    f"theme inventory does not exist or is not a file: {inventory}"
                )
            if source_dir is None:
                raise ThemeValidationError(
                    f"theme domain {domain_id} inventory requires sourceDir"
                )
        refs.append(
            ThemeDomainRef(
                id=domain_id,
                order=index,
                source_dir=source_dir,
                inventory=inventory,
                resource_dir=resource_dir,
            )
        )
    return tuple(refs)


def load_theme_definitions(
    themes_root: Path | None = None,
    *,
    repo_root: Path | None = None,
) -> list[ThemeDefinition]:
    """Load and validate all explicit theme definitions in deterministic order."""
    root_repo = (REPO if repo_root is None else Path(repo_root)).resolve()
    root_themes = (THEMES_DIR if themes_root is None else Path(themes_root)).resolve()
    if not root_themes.is_dir():
        raise ThemeValidationError(f"themes directory does not exist: {root_themes}")
    themes: list[ThemeDefinition] = []
    seen_ids: set[str] = set()
    for theme_dir in sorted(
        (path for path in root_themes.iterdir() if path.is_dir()),
        key=lambda path: path.name,
    ):
        theme_file = theme_dir / "theme.json"
        if not theme_file.is_file():
            raise ThemeValidationError(f"theme directory is missing theme.json: {theme_dir.name}")
        try:
            data = json.loads(theme_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ThemeValidationError(f"cannot read {theme_file}: {exc}") from exc
        if not isinstance(data, dict):
            raise ThemeValidationError(f"theme metadata must be an object: {theme_file}")
        theme_id = data.get("id")
        if not isinstance(theme_id, str) or not THEME_ID_RE.fullmatch(theme_id):
            raise ThemeValidationError(f"invalid theme id in {theme_file}: {theme_id!r}")
        if theme_id != theme_dir.name:
            raise ThemeValidationError(
                f"theme id {theme_id!r} does not match directory {theme_dir.name!r}"
            )
        if theme_id in seen_ids:
            raise ThemeValidationError(f"duplicate theme id: {theme_id}")
        seen_ids.add(theme_id)
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ThemeValidationError(f"theme {theme_id} requires a non-empty name")
        description = data.get("description", "")
        if not isinstance(description, str):
            raise ThemeValidationError(f"theme {theme_id} description must be a string")
        default_palette = data.get("defaultPalette")
        if default_palette is not None:
            if not isinstance(default_palette, str) or not THEME_ID_RE.fullmatch(default_palette):
                raise ThemeValidationError(
                    f"theme {theme_id} defaultPalette must be a lowercase id or null"
                )
        domains = _validate_theme_domains(data.get("domains"), theme_dir, root_repo)
        themes.append(
            ThemeDefinition(
                id=theme_id,
                name=name.strip(),
                description=description.strip(),
                default_palette=default_palette,
                path=theme_file.resolve(),
                root=theme_dir.resolve(),
                domains=domains,
            )
        )
    themes.sort(key=lambda item: item.id)
    return themes


def load_theme(
    theme_id: str,
    themes_root: Path | None = None,
    *,
    repo_root: Path | None = None,
) -> ThemeDefinition:
    if not isinstance(theme_id, str) or not THEME_ID_RE.fullmatch(theme_id):
        raise ThemeNotFoundError(f"invalid theme id: {theme_id!r}")
    for theme in load_theme_definitions(themes_root, repo_root=repo_root):
        if theme.id == theme_id:
            return theme
    raise ThemeNotFoundError(f"unknown theme: {theme_id!r}")


def validate_theme_composition(theme: ThemeDefinition, registry) -> None:
    """Ensure every declared domain is registered and supports orchestration."""
    registered = registry.ids()
    for ref in theme.domains:
        adapter = registry.get(ref.id)
        if adapter is None:
            raise ThemeValidationError(
                f"theme {theme.id} references unknown domain {ref.id!r}; "
                f"registered domains: {', '.join(registered) or '(none)'}"
            )
        missing = REQUIRED_DOMAIN_CAPABILITIES - set(adapter.descriptor.capabilities)
        if missing:
            raise ThemeValidationError(
                f"theme {theme.id} domain {ref.id!r} lacks required capabilities: "
                + ", ".join(sorted(missing))
            )
