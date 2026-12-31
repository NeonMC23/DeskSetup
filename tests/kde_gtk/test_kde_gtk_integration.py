#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only ownership and privacy invariants for KDE/GTK integration."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.desksetup.builtin_domains import builtin_registry  # noqa: E402
from tools.desksetup.domains.kde_appearance import (  # noqa: E402
    EXPECTED_SETTINGS as EXPECTED_APPEARANCE_SETTINGS,
    EXPECTED_SYMLINK_TARGETS as EXPECTED_APPEARANCE_SYMLINKS,
    EXPECTED_TARGETS as EXPECTED_APPEARANCE_TARGETS,
    MANIFEST_PATH as APPEARANCE_MANIFEST_PATH,
    validate_manifest as validate_appearance_manifest,
)
from tools.desksetup.domains.kde_plasma import (  # noqa: E402
    EXPECTED_SETTINGS as EXPECTED_PLASMA_SETTINGS,
    MANIFEST_PATH as PLASMA_MANIFEST_PATH,
    validate_manifest as validate_plasma_manifest,
)

DOC = REPO / "docs/kde-gtk-integration.md"
README = REPO / "README.md"
APPEARANCE_DOC = REPO / "docs/kde-appearance.md"
PLASMA_DOC = REPO / "docs/kde-plasma.md"
M11_AUDIT_DOC = REPO / "docs/gtk-appearance-audit.md"

FORBIDDEN_GTK_DERIVED_TOKENS = (
    "gtk-3.0/",
    "gtk-4.0/",
    "xsettingsd/",
    "xsettingsd.conf",
    "dconf/user",
    "gtk.css",
    "gtk-dark.css",
    "colors.css",
    "window_decorations.css",
    "serpantinum.css",
    "gtk-3.0/bookmarks",
    "gtk-4.0/bookmarks",
    "environment.d",
    "org.gnome.desktop",
    "org.gtk.settings",
    "file-chooser",
    "color-chooser",
    "settings.ini",
)

UNOWNED_KDE_OR_GTK_KEYS = {
    ("kdeglobals", "General", "ColorSchemeHash"),
    ("kdeglobals", "General", "AccentColor"),
    ("kdeglobals", "General", "font"),
    ("kdeglobals", "General", "fixed"),
    ("kdeglobals", "General", "menuFont"),
    ("kdeglobals", "General", "smallestReadableFont"),
    ("kdeglobals", "General", "toolBarFont"),
    ("kdeglobals", "KDE", "LookAndFeelPackage"),
    ("kdeglobals", "KDE", "frameContrast"),
    ("kdeglobals", "KDE", "contrast"),
    ("kdeglobals", "KDE", "widgetStyle"),
    ("kdeglobals", "KDE", "ShowIconsOnPushButtons"),
    ("kdeglobals", "KDE", "ShowIconsInMenuItems"),
    ("kdeglobals", "KDE", "AnimationDurationFactor"),
    ("kdeglobals", "KDE", "DoubleClickInterval"),
    ("kdeglobals", "KDE", "CursorBlinkRate"),
    ("kdeglobals", "KDE", "ScrollbarLeftClickNavigatesByPage"),
    ("kdeglobals", "Toolbar style", "ToolButtonStyle"),
    ("kdeglobals", "Sounds", "Theme"),
    ("kdeglobals", "Sounds", "Enable"),
    ("kcminputrc", "Mouse", "cursorSize"),
    ("kwinrc", "Xwayland", "Scale"),
}


class KdeGtkIntegrationTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.doc = DOC.read_text(encoding="utf-8") if DOC.is_file() else ""
        cls.manifests = cls._load_manifests()

    @staticmethod
    def _load_manifests() -> list[tuple[Path, dict]]:
        paths = sorted(
            set(Path("themes").rglob("manifest.json"))
            | set(Path("configurations").rglob("manifest.json"))
        )
        manifests = []
        for rel in paths:
            path = REPO / rel
            manifests.append((path, json.loads(path.read_text(encoding="utf-8"))))
        return manifests

    def test_01_documentation_present_linked_and_complete(self):
        self.assertTrue(DOC.is_file())
        self.assertTrue(README.is_file())
        readme = README.read_text(encoding="utf-8")
        self.assertIn("docs/kde-gtk-integration.md", readme)
        normalized = re.sub(r"\s+", " ", self.doc)
        for term in (
            "KDE / GTK Appearance Integration Audit and Refinement Plan (Milestone 12)",
            "Read-only integration audit and refinement plan",
            "No live KDE or GTK configuration was modified",
            "no independent GTK domain was created",
            "Recommendation: **No domain implementation required.**",
            "Ownership model",
            "Ownership matrix",
            "KDE-to-GTK synchronization model",
            "Wayland and X11 runtime behavior",
            "Existing domain coverage",
            "Drift and conflict findings",
            "Explicit exclusions and privacy boundaries",
            "Recommended refinements",
            "Unresolved limitations",
            "Reproducible read-only evidence appendix",
            "docs/gtk-appearance-audit.md",
            "docs/kde-appearance.md",
            "docs/kde-plasma.md",
            "kde-gtk-config 6.8.4",
            "6.8.4-1.1",
            "gtkconfig",
            "applyAllSettings()",
            "KConfigWatcher",
            "Forest.colors",
            "kdeglobals [General] ColorScheme",
            "kdeglobals [Icons] Theme",
            "kcminputrc [Mouse] cursorTheme",
            "kwinrc [org.kde.kdecoration2]",
            "ButtonsOnLeft",
            "ButtonsOnRight",
            "BorderSize",
            "plasmarc [Theme] name=DarkForest",
            "org.freedesktop.appearance",
            "org.gnome.desktop.interface",
            "org.gnome.desktop.wm.preferences",
            "org.gnome.desktop.sound",
            "#596650",
            "GTK_INTERFACE_COLOR_SCHEME_DARK",
            "GTK_INTERFACE_COLOR_SCHEME_UNSUPPORTED",
            "Breeze-Dark",
            "Breeze",
            "Colloid-Green-Everforest-Dark",
            "DarkForest-Graphite",
            "Graphite-cursors",
            "105/105",
            "76/76",
            "Google Sans",
            "ttf-hack",
            "custom:ttf-hack",
            "LGPL-2.0-or-later",
            "GPL-3.0-or-later",
            "BSD-3-Clause",
            "LookAndFeelPackage",
            "frameContrast",
            "contrast=7",
            "AccentColor",
            "serpantinum.css",
            "gtk-3.0/bookmarks",
            "dconf/user",
            "xsettingsd.conf",
            "environment.d",
            "GTK_USE_PORTAL=1",
            "Ghostty",
            "libadwaita",
            "mismatches=[]",
            "5/5",
            "9/9",
            "managed-ok",
            "No domain implementation required",
            "do not create an independent GTK domain",
        ):
            haystack = normalized if (" " in term and term[0].isalpha() and len(term) > 22) else self.doc
            self.assertIn(term, haystack, term)
        for doc_path in (APPEARANCE_DOC, PLASMA_DOC, M11_AUDIT_DOC):
            text = doc_path.read_text(encoding="utf-8")
            self.assertIn("docs/kde-gtk-integration.md", text, str(doc_path))

    def test_02_ownership_uniqueness_and_existing_domain_sets_unchanged(self):
        validate_appearance_manifest(
            json.loads(APPEARANCE_MANIFEST_PATH.read_text(encoding="utf-8"))
        )
        validate_plasma_manifest(
            json.loads(PLASMA_MANIFEST_PATH.read_text(encoding="utf-8"))
        )

        settings_owner: dict[tuple[str, str, str], str] = {}
        files_owner: dict[str, str] = {}
        symlinks_owner: dict[str, str] = {}
        domains: set[str] = set()
        for path, manifest in self.manifests:
            domain = manifest.get("domain", "")
            domains.add(domain)
            self.assertNotIn(domain, {"gtk", "gtk-appearance"})
            for entry in manifest.get("settings", []):
                key = (
                    entry.get("configFile"),
                    entry.get("group"),
                    entry.get("key"),
                )
                self.assertNotIn(key, settings_owner, f"duplicate config key ownership: {key}")
                settings_owner[key] = domain
            for entry in manifest.get("files", []):
                target = entry.get("target")
                if not target:
                    continue
                self.assertNotIn(target, files_owner, f"duplicate file target ownership: {target}")
                files_owner[target] = domain
            for entry in manifest.get("symlinks", []):
                target = entry.get("target")
                if not target:
                    continue
                self.assertNotIn(target, files_owner, f"file/symlink target collision: {target}")
                self.assertNotIn(target, symlinks_owner, f"duplicate symlink target ownership: {target}")
                symlinks_owner[target] = domain

        appearance_keys = {
            key for key, owner in settings_owner.items() if owner == "kde-appearance"
        }
        plasma_keys = {
            key for key, owner in settings_owner.items() if owner == "kde-plasma"
        }
        self.assertEqual(appearance_keys, set(EXPECTED_APPEARANCE_SETTINGS))
        self.assertEqual(plasma_keys, set(EXPECTED_PLASMA_SETTINGS))
        self.assertEqual(len(appearance_keys), 5)
        self.assertEqual(len(plasma_keys), 24)
        self.assertTrue(appearance_keys.isdisjoint(plasma_keys))

        appearance_files = {
            target for target, owner in files_owner.items() if owner == "kde-appearance"
        }
        self.assertEqual(appearance_files, set(EXPECTED_APPEARANCE_TARGETS))
        self.assertEqual(len(appearance_files), 105)
        appearance_symlinks = {
            target for target, owner in symlinks_owner.items() if owner == "kde-appearance"
        }
        self.assertEqual(appearance_symlinks, set(EXPECTED_APPEARANCE_SYMLINKS))
        self.assertEqual(len(appearance_symlinks), 76)
        self.assertTrue(appearance_files.isdisjoint(appearance_symlinks))

        registry = builtin_registry()
        self.assertEqual(
            registry.ids(),
            ("topbar", "kde-appearance", "dolphin", "kde-plasma", "dock", "ghostty"),
        )
        self.assertNotIn("gtk", registry.ids())
        self.assertNotIn("gtk-appearance", registry.ids())
        self.assertNotIn("gtk", domains)
        self.assertNotIn("gtk-appearance", domains)

    def test_03_managed_kde_source_keys_cover_kde_gtk_consumers_without_overreach(self):
        all_keys = {
            (entry.get("configFile"), entry.get("group"), entry.get("key"))
            for _, manifest in self.manifests
            for entry in manifest.get("settings", [])
        }
        required_owned_sources = {
            ("kdeglobals", "General", "ColorScheme"),
            ("kdeglobals", "Icons", "Theme"),
            ("kcminputrc", "Mouse", "cursorTheme"),
            ("kwinrc", "org.kde.kdecoration2", "library"),
            ("kwinrc", "org.kde.kdecoration2", "theme"),
            ("kwinrc", "org.kde.kdecoration2", "ButtonsOnLeft"),
            ("kwinrc", "org.kde.kdecoration2", "ButtonsOnRight"),
        }
        self.assertTrue(required_owned_sources.issubset(all_keys))

        for key in UNOWNED_KDE_OR_GTK_KEYS:
            self.assertNotIn(key, all_keys, f"unexpected ownership of excluded key: {key}")
        for config_file in {key[0] for key in all_keys}:
            self.assertFalse(
                config_file.startswith(("gtk-3.0/", "gtk-4.0/", "xsettingsd/", "dconf")),
                config_file,
            )
            self.assertNotIn(config_file, {"settings.ini", "gtk.css", "xsettingsd.conf"})
        for _, group, _ in all_keys:
            self.assertFalse(group.startswith("Colors:"), "expanded KDE color groups are derived state")
        self.assertNotIn(("kwinrc", "Xwayland", "Scale"), all_keys)

    def test_04_no_gtk_derived_or_private_state_in_public_manifests(self):
        for path, manifest in self.manifests:
            raw = path.read_text(encoding="utf-8")
            for token in FORBIDDEN_GTK_DERIVED_TOKENS:
                self.assertNotIn(
                    token,
                    raw,
                    f"GTK-derived/private token {token!r} declared in manifest {path}",
                )
            for entry in manifest.get("files", []):
                target = str(entry.get("target", ""))
                for token in FORBIDDEN_GTK_DERIVED_TOKENS:
                    self.assertNotIn(
                        token,
                        target,
                        f"GTK-derived/private target {target!r} in {path}",
                    )
            for entry in manifest.get("settings", []):
                config_file = str(entry.get("configFile", ""))
                key = (
                    config_file,
                    entry.get("group"),
                    entry.get("key"),
                )
                for token in FORBIDDEN_GTK_DERIVED_TOKENS:
                    self.assertNotIn(
                        token,
                        config_file,
                        f"GTK-derived config file {config_file!r} in {path}",
                    )
                self.assertNotIn(key, UNOWNED_KDE_OR_GTK_KEYS)
        # No independent GTK configuration resource manifest exists.
        self.assertFalse((REPO / "configurations/gtk-appearance").exists())
        self.assertFalse((REPO / "configurations/gtk").exists())

    def test_05_document_privacy_and_runtime_evidence_invariants(self):
        forbidden = {
            "personal absolute path": re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+"),
            "transient harness path": re.compile("/tmp/" + "opencode"),
            "containment identifier": re.compile(r"\[Containments\]\[\d+\]"),
            "applet identifier": re.compile(r"\[Applets\]\[\d+\]"),
            "activity UUID": re.compile(
                r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
            ),
            "screen mapping assignment": re.compile(r"^\s*screenMapping\s*=", re.M),
            "runtime activity assignment": re.compile(r"^\s*activityId\s*=", re.M),
        }
        for label, pattern in forbidden.items():
            match = pattern.search(self.doc)
            self.assertIsNone(
                match,
                f"forbidden {label} in integration document: {match.group(0) if match else ''}",
            )
        self.assertNotIn("BrowserApplication=", self.doc)
        self.assertNotIn("file:///", self.doc)
        self.assertNotIn("serpantinum-portal.conf", self.doc)
        self.assertNotIn("dconf dump /", self.doc.split("## Reproducible", 1)[1])
        # The doc explicitly distinguishes observed behavior from configuration.
        for term in (
            "Read-only runtime probes were run against the live session",
            "Pure X11 Plasma session | Not present on this host",
            "not inferred from configuration files alone",
            "isolated fallback",
            "no automatic service reload or restart",
            "never declare, manage, copy, back up whole, or fixture",
        ):
            self.assertIn(term.lower(), self.doc.lower(), term)


if __name__ == "__main__":
    unittest.main()
