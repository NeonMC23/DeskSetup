#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only validation for the Milestone 11 GTK appearance audit."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOC = REPO / "docs/gtk-appearance-audit.md"
README = REPO / "README.md"


class GtkAppearanceAuditTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.doc = DOC.read_text(encoding="utf-8")

    def test_01_read_only_status_recommendation_and_evidence(self):
        self.assertTrue(DOC.is_file())
        self.assertTrue(README.is_file())
        self.assertIn("docs/gtk-appearance-audit.md", README.read_text(encoding="utf-8"))
        normalized = re.sub(r"\s+", " ", self.doc)
        for term in (
            "Milestone 11",
            "Read-only audit and implementation proposal only",
            "No GTK management domain has been implemented, staged, or deployed",
            "No live GTK, KDE, XSettings, dconf, portal, package, or service state was modified",
            "Manual visual validation was not performed",
            "Recommendation: **Defer pending missing evidence**",
            "c01d82b52da7c595ad0aed59f8614bfd70bbd0f8",
            "0.10.0-milestone10",
            "CachyOS",
            "KDE Plasma `6.8.4`",
            "GTK 3 `3.24.52`",
            "GTK 4 `4.24.2`",
            "gtk-query-settings",
            "gtk4-query-settings",
            "dump_xsettings",
            "gsettings",
            "dconf read",
            "org.freedesktop.portal.Settings",
            "GTK_USE_PORTAL=1",
            "28e342b0a501f5e3fc86968cde6662587c385be9084c531cb06d5982d6db35cd",
            "5e84bf61078d6dc2c74403bb9b6f9ef3782b24368710a352a4dc2ca9588953b9",
            "cc352aa49b6d12d5a2df5cae81f60e4d8400aa710a294dae519414621dac9af9",
            "929b930fbb6a4b558a231bfe6b8f19fd4b7ff8592d1b500368ea6ba3085ce514",
            "bf6a024c0eeeace68facac969ac71cb184a53b1a80c77795255410e47d41bb18",
            "cc90c56d275f70793160d529c0a7c180031008130f9e8a4504b7440d774c166f",
            "fcf87724d212cc8bcd385502757baf8c0b375ece6cfca2874e85b35be07aac62",
            "2bff7af9575f5bca8336018640fd2d049b8c04c0386ffe51c8edd92424c1025c",
            "c2a88585f408027350097da03fece43a292df0105c4bc88301c6517e8c5618ef",
            "No full live GTK config file, dconf database, or private user file was copied",
        ):
            haystack = normalized if " " in term and "`" not in term and len(term) > 40 else self.doc
            self.assertIn(term, haystack, term)

    def test_02_current_state_and_precedence_model(self):
        normalized = re.sub(r"\s+", " ", self.doc)
        for term in (
            "gtk-3.0/settings.ini",
            "gtk-4.0/settings.ini",
            "gtk-3.0/gtk.css",
            "gtk-4.0/gtk.css",
            "gtk-3.0/colors.css",
            "gtk-4.0/colors.css",
            "gtk-3.0/serpantinum.css",
            "gtk-4.0/serpantinum.css",
            "gtk-3.0/window_decorations.css",
            "gtk-4.0/window_decorations.css",
            "xsettingsd/xsettingsd.conf",
            "dconf/user",
            "gtk-3.0/bookmarks",
            "gtk-application-prefer-dark-theme",
            "gtk-button-images",
            "gtk-menu-images",
            "gtk-toolbar-style",
            "gtk-modules",
            "gtk-xft-dpi",
            "gtk-theme-name",
            "gtk-icon-theme-name",
            "gtk-cursor-theme-name",
            "gtk-cursor-theme-size",
            "gtk-font-name",
            "gtk-decoration-layout",
            "gtk-enable-animations",
            "gtk-primary-button-warps-slider",
            "Net/ThemeName",
            "Net/IconThemeName",
            "Net/CursorBlink",
            "Gtk/FontName",
            "Gtk/CursorThemeName",
            "Gdk/WindowScalingFactor",
            "Gdk/UnscaledDPI",
            "org.gnome.desktop.interface",
            "org.gnome.desktop.wm.preferences",
            "org.gnome.desktop.sound",
            "org.gtk.settings.file-chooser",
            "/org/gnome/desktop/interface/gtk-theme",
            "/org/gnome/desktop/interface/icon-theme",
            "/org/gnome/desktop/interface/cursor-theme",
            "/org/gnome/desktop/interface/font-name",
            "/org/gnome/desktop/interface/color-scheme",
            "DEFAULT < THEME < XSETTING < APPLICATION",
            "settings are obtained via the settings portal",
            "on X11/XWayland",
            "settings.ini fallback",
            "org.gnome.desktop.*",
            "org.freedesktop.appearance",
            "kde-portals.conf",
            "Net/ThemeName \"Breeze-Dark\"",
            "GTK_INTERFACE_COLOR_SCHEME_DARK",
            "Breeze-Dark",
            "Breeze",
            "adw-gtk3",
            "adw-gtk3-dark",
            "Libadwaita",
        ):
            haystack = normalized if (" " in term and "`" not in term and "|" not in term and len(term) > 25) else self.doc
            self.assertIn(term, haystack, term)

    def test_03_kde_sync_ownership_and_licensing_inventory(self):
        doc_lower = self.doc.lower()
        for term in (
            "kde-gtk-config",
            "6.8.4-1.1",
            "gtkconfig",
            "autoload",
            "applyAllSettings",
            "watches `kdeglobals`",
            "settings.ini",
            "xsettingsd.conf",
            "colors.css",
            "window_decorations.css",
            "competing writer",
            "kde-gtk-config` package",
            "breeze-gtk",
            "LGPL-2.0-or-later",
            "gtk3",
            "gtk4",
            "LGPL-2.1-or-later",
            "adw-gtk-theme",
            "LGPL-2.1-only",
            "colloid-everforest-theme",
            "darkforest-graphite",
            "graphite-cursors",
            "GPL-3.0-or-later",
            "MIT",
            "xsettingsd",
            "BSD-3-Clause",
            "dconf",
            "gsettings-desktop-schemas",
            "xdg-desktop-portal",
            "xdg-desktop-portal-gtk",
            "xdg-desktop-portal-kde",
            "ocean-sound-theme",
            "ttf-hack",
            "custom:ttf-hack",
            "Google Sans",
            "no package owner",
            "unresolved",
            "serpantinum.css",
            "no package owner/origin",
            "No attribution invention",
            "never bundled",
        ):
            self.assertIn(term.lower(), doc_lower, term)
        self.assertIn("kde-gtk-config", self.doc)
        self.assertIn("never edits any kde config file/key", self.doc.lower())
        self.assertIn("never installed automatically", self.doc)

    def test_04_overlap_exclusions_and_risks(self):
        doc_lower = re.sub(r"\s+", " ", self.doc).lower()
        for term in (
            "Existing DeskSetup domain overlap analysis",
            "kde-appearance",
            "kde-plasma",
            "dolphin",
            "ghostty",
            "topbar",
            "dock",
            "No path/key collision",
            "semantic overlap",
            "Ghostty compact-tab",
            "kdeglobals [General] ColorScheme",
            "kdeglobals [Icons] Theme",
            "kcminputrc [Mouse] cursorTheme",
            "kwinrc [org.kde.kdecoration2]",
            "Explicit exclusions and privacy boundaries",
            "Never copy, commit, back up whole, or fixture",
            "gtk-3.0/bookmarks",
            "Never manage or modify",
            "No automatic actions",
            "No attribution invention",
            "No theme replacement",
            "no package manager calls",
            "never enter public defaults",
            "machine/private",
            "Risks, unresolved questions, and limitations",
            "Ownership conflict (blocking)",
            "Manual visual validation absent",
            "Do not create separate domain condition",
            "Proceed condition",
            "Do not implement a separate GTK domain",
        ):
            self.assertIn(term.lower(), doc_lower, term)

    def test_05_proposed_domain_design_and_tests(self):
        for term in (
            "Proposed GTK appearance domain design",
            "Candidate domain id: `gtk-appearance`",
            "configurations/gtk-appearance/",
            "configurations/gtk-appearance/resources/manifest.json",
            "`files: []`",
            "`ownedDirectories: []`",
            "Hard precondition / external conflict guard",
            "org.kde.GtkConfig",
            "GTK 3 — `<config-root>/gtk-3.0/settings.ini`, group `Settings`",
            "GTK 4 — `<config-root>/gtk-4.0/settings.ini`, group `Settings`",
            "`gtk-theme-name` | `Breeze`",
            "`gtk-font-name` | `Google Sans, 10`",
            "`gtk-modules` | `colorreload-gtk-module:window-decorations-gtk-module`",
            "`Net/ThemeName` | `\"Breeze-Dark\"`",
            "`Gtk/FontName` | `\"Google Sans, 10\"`",
            "`Gtk/DecorationLayout` | `\":minimize,maximize,close\"`",
            "`/org/gnome/desktop/interface/gtk-theme` | `'Breeze'`",
            "`/org/gnome/desktop/interface/icon-theme` | `'Colloid-Green-Everforest-Dark'`",
            "`/org/gnome/desktop/interface/font-name` | `'Google Sans  10'`",
            "`/org/gnome/desktop/wm/preferences/button-layout` | `':minimize,maximize,close'`",
            "Conditional CSS/resource files",
            "Initial proposal excludes",
            "Conflict and adoption behavior",
            "Backup, restore, verification, and recovery strategy",
            "Required automated tests",
            "dconf backend isolation",
            "KDE sync conflict guard",
            "Clear separation from KDE Appearance ownership",
            "Recommendation and decision gates",
            "Defer pending missing evidence",
            "Do not create separate domain condition",
            "No live deployment, staging, or implementation of a GTK domain is authorized or\nperformed by this audit",
        ):
            self.assertIn(term, self.doc, term)

    def test_06_privacy_source_scan_and_no_live_paths(self):
        forbidden = {
            "personal absolute path": re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+"),
            "transient harness path": re.compile("/tmp/" + "opencode"),
            "containment identifier": re.compile(r"\[Containments\]\[\d+\]"),
            "applet identifier": re.compile(r"\[Applets\]\[\d+\]"),
            "activity UUID": re.compile(
                r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
            ),
            "screen mapping assignment": re.compile(r"^\s*screenMapping\s*=", re.M),
            "runtime activity assignment": re.compile(r"^\s*activityId\s*=", re.M),
        }
        for label, pattern in forbidden.items():
            match = pattern.search(self.doc)
            self.assertIsNone(match, f"forbidden {label} in audit doc: {match.group(0) if match else ''}")
        self.assertNotIn("serpantinum-portal.conf", self.doc)
        self.assertNotIn("file:///", self.doc)


if __name__ == "__main__":
    unittest.main()
