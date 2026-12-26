#!/usr/bin/env python3
"""Repository-only validation for the Top Bar licensing/provenance audit."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
INVENTORY = REPO / "docs/topbar-licensing-inventory.json"
DOC = REPO / "docs/topbar-licensing.md"
TOPBAR_DOC = REPO / "docs/topbar.md"
THEME_PLASMA = REPO / "themes/dark-forest/plasma"
LAUNCHER_PATH = "~/.local/share/icons/hicolor/scalable/apps/dark-forest-launcher-symbolic.svg"
ALLOWED_REDISTRIBUTION_STATUS = {"unclear", "withheld-from-repository"}


def canonical_sources() -> set[str]:
    return {
        p.relative_to(REPO).as_posix()
        for p in THEME_PLASMA.rglob("*")
        if p.is_file()
    }


class TopbarLicensingAuditTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.inv = json.loads(INVENTORY.read_text(encoding="utf-8"))
        cls.doc = DOC.read_text(encoding="utf-8")

    def test_inventory_schema_and_no_ownership_or_permission_claims(self):
        inv = self.inv
        self.assertEqual(inv["schemaVersion"], 1)
        self.assertEqual(inv["id"], "dark-forest-topbar-licensing-inventory")
        self.assertIn("No entry asserts copyright ownership", inv["ownershipDisclaimer"])
        self.assertIn("not legal advice", inv["scope"].lower())
        for level in ("high", "medium", "low"):
            self.assertIn(level, inv["evidenceConfidenceScale"])
        entries = inv["entries"]
        self.assertEqual(len(entries), 15)
        self.assertEqual(len({e["id"] for e in entries}), len(entries))
        required = {
            "id", "component", "title", "paths", "kind", "declaredLicense",
            "declaredLicenseEvidence", "authorshipEvidence", "upstreamProvenance",
            "thirdPartyDependencies", "redistributionStatus",
            "gplMetadataCompatibility", "evidenceConfidence",
        }
        for entry in entries:
            for key in required:
                self.assertIn(key, entry, f"missing {key} in {entry.get('id')}")
            self.assertTrue(entry["paths"])
            self.assertTrue(entry["declaredLicense"])
            self.assertTrue(entry["declaredLicenseEvidence"])
            self.assertTrue(entry["authorshipEvidence"])
            self.assertTrue(entry["upstreamProvenance"])
            self.assertTrue(entry["gplMetadataCompatibility"])
            self.assertTrue(entry["evidenceConfidence"])
            self.assertIn(entry["redistributionStatus"], ALLOWED_REDISTRIBUTION_STATUS)
            combined = " ".join(
                str(entry[k]) for k in (
                    "declaredLicense", "redistributionStatus",
                    "gplMetadataCompatibility", "evidenceConfidence",
                )
            ).lower()
            self.assertNotIn("redistribution permitted", combined)
            self.assertNotIn("confirmed compatible", combined)
            self.assertNotIn("public domain", combined)

    def test_inventory_covers_canonical_sources_and_exclusion(self):
        all_paths = []
        for entry in self.inv["entries"]:
            all_paths.extend(entry["paths"])
        self.assertEqual(len(all_paths), len(set(all_paths)), "duplicate inventory paths")
        canonical = canonical_sources()
        self.assertEqual(len(canonical), 37)
        listed_repo_paths = {p for p in all_paths if not p.startswith("~/")}
        self.assertTrue(canonical.issubset(listed_repo_paths))
        self.assertIn(LAUNCHER_PATH, all_paths)
        launcher = next(e for e in self.inv["entries"] if e["id"] == "excluded-launcher-svg")
        self.assertEqual(launcher["paths"], [LAUNCHER_PATH])
        self.assertEqual(launcher["redistributionStatus"], "withheld-from-repository")
        self.assertIn("No author", " ".join(launcher["declaredLicenseEvidence"]))
        for rel in listed_repo_paths:
            self.assertTrue((REPO / rel).is_file(), f"inventory path does not exist: {rel}")
        self.assertFalse(list(THEME_PLASMA.rglob("*.svg")), "launcher SVG must remain excluded")
        self.assertFalse((REPO / "LICENSE").exists(), "audit must not add a LICENSE")

    def test_source_license_declarations_preserved_and_no_new_headers(self):
        for applet in ("center", "tray", "workspaces", "showdesktop"):
            metadata = json.loads(
                (THEME_PLASMA / "plasmoids" / f"org.darkforest.topbar.{applet}" / "metadata.json")
                .read_text(encoding="utf-8")
            )
            self.assertEqual(metadata["KPlugin"]["License"], "GPL-2.0+")
            self.assertEqual(metadata["KPlugin"]["Authors"], [{"Name": "Dark Forest local"}])
        for path in sorted(THEME_PLASMA.rglob("*")):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("SPDX-License-Identifier", text, f"unexpected license header in {path}")
            self.assertNotRegex(text, r"(?i)copyright\s+\(c\)|copyright\s+©|copyright\s+\d{4}")
        # Shared styles and DFAudio must still be treated as unconfirmed in the audit.
        shared = next(e for e in self.inv["entries"] if e["id"] == "shared-topbar-styles")
        self.assertIn("No license declaration", shared["declaredLicense"])
        self.assertIn("outside applet package metadata", shared["declaredLicense"])
        self.assertIn("unconfirmed", shared["gplMetadataCompatibility"].lower())
        dfaudio = next(e for e in self.inv["entries"] if e["id"] == "center-dfaudio")
        self.assertIn("No file-level license declaration", dfaudio["declaredLicense"])
        self.assertIn("unconfirmed", dfaudio["gplMetadataCompatibility"].lower())

    def test_third_party_dependency_inventory(self):
        deps = self.inv["thirdPartyDependencies"]
        ids = [d["id"] for d in deps]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            set(ids),
            {
                "plasma-runtime", "kde-frameworks", "qt6", "pipewire-stack",
                "open-meteo", "colloid-icon-theme", "external-font-and-plasma-theme",
                "python-runtime", "build-tools",
            },
        )
        for dep in deps:
            for key in (
                "id", "name", "packages", "installedLicenseMetadata", "usage",
                "bundledInRepository", "attributionObligations",
            ):
                self.assertIn(key, dep, f"missing {key} in {dep.get('id')}")
            self.assertFalse(dep["bundledInRepository"])
            self.assertTrue(dep["installedLicenseMetadata"])
            self.assertTrue(dep["attributionObligations"])
        open_meteo = next(d for d in deps if d["id"] == "open-meteo")
        self.assertIn("CC BY 4.0", " ".join(open_meteo["installedLicenseMetadata"]))
        self.assertIn("Open-Meteo", open_meteo["attributionObligations"])
        qt = next(d for d in deps if d["id"] == "qt6")
        self.assertIn("LGPL-3.0-only", qt["installedLicenseMetadata"])
        self.assertNotIn("legal conclusion", " ".join(dep["usage"] for dep in deps).lower())

    def test_owner_decisions_and_documentation(self):
        decisions = self.inv["ownerDecisions"]
        self.assertEqual([d["id"] for d in decisions], [f"OD-{n}" for n in range(1, 8)])
        for decision in decisions:
            self.assertEqual(decision["status"], "open")
            self.assertTrue(decision["topic"])
            self.assertTrue(decision["missingInformationOrAuthorization"])
            self.assertTrue(decision["implications"])
            self.assertIn(decision["id"], self.doc)
        required_doc_terms = (
            "Evidence confidence levels",
            "Confirmed by direct evidence",
            "Unconfirmed or unresolved",
            "Third-party dependencies",
            "GPL-2.0+ metadata compatibility concerns",
            "Local use",
            "Local staging",
            "Public source publication",
            "Binary redistribution",
            "Owner decision list",
            "No `LICENSE` file was added",
            "topbar-licensing-inventory.json",
            "CC BY 4.0",
            "Open-Meteo",
            "launcher SVG",
        )
        for term in required_doc_terms:
            self.assertIn(term, self.doc)
        self.assertIn("topbar-licensing.md", TOPBAR_DOC.read_text(encoding="utf-8"))
        self.assertIn("topbar-licensing-inventory.json", TOPBAR_DOC.read_text(encoding="utf-8"))
        self.assertTrue(DOC.read_text(encoding="utf-8").endswith("\n"))
        self.assertTrue(INVENTORY.read_text(encoding="utf-8").endswith("\n"))
        # No unsupported ownership assertion in the audit document.
        self.assertNotRegex(self.doc.lower(), r"we (?:own|authored|created) (?:all|the) source")
        self.assertNotIn("redistribution is permitted", self.doc.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
