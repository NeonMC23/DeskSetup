#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only validation for the Top Bar MIT licensing formalization."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
INVENTORY = REPO / "docs/topbar-licensing-inventory.json"
DOC = REPO / "docs/topbar-licensing.md"
TOPBAR_DOC = REPO / "docs/topbar.md"
README = REPO / "README.md"
LICENSE = REPO / "LICENSE"
THEME_PLASMA = REPO / "themes/dark-forest/plasma"
LAUNCHER_PATH = "~/.local/share/icons/hicolor/scalable/apps/dark-forest-launcher-symbolic.svg"


def canonical_sources() -> set[str]:
    return {
        p.relative_to(REPO).as_posix()
        for p in THEME_PLASMA.rglob("*")
        if p.is_file()
    }


class TopbarLicensingTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.inv = json.loads(INVENTORY.read_text(encoding="utf-8"))
        cls.doc = DOC.read_text(encoding="utf-8")

    def test_mit_license_file_and_notice(self):
        self.assertTrue(LICENSE.is_file())
        text = LICENSE.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("MIT License\n"))
        self.assertIn("Copyright (c) 2026 NeonMC23", text)
        self.assertEqual(len(re.findall(r"Copyright \(c\) \d{4}", text)), 1)
        self.assertIn("Permission is hereby granted, free of charge", text)
        self.assertIn("The above copyright notice and this permission notice shall be included", text)
        self.assertIn("THE SOFTWARE IS PROVIDED \"AS IS\"", text)
        self.assertNotIn("GPL", text)
        self.assertTrue(text.endswith("\n"))

    def test_inventory_schema_and_resolved_policy(self):
        inv = self.inv
        self.assertEqual(inv["schemaVersion"], 2)
        self.assertEqual(inv["id"], "dark-forest-topbar-licensing-inventory")
        self.assertEqual(inv["milestone"], "milestone-2.2")
        self.assertEqual(inv["license"]["id"], "MIT")
        self.assertEqual(inv["license"]["licenseFile"], "LICENSE")
        self.assertEqual(inv["license"]["copyrightHolder"], "NeonMC23")
        self.assertEqual(inv["license"]["copyrightYear"], 2026)
        self.assertEqual(inv["license"]["copyrightNotice"], "Copyright (c) 2026 NeonMC23")
        self.assertTrue(inv["license"]["ownerConfirmed"])
        self.assertTrue(inv["license"]["permissiveDerivativesAllowed"])
        self.assertTrue(inv["thirdPartyPolicy"]["repositoryLicenseDoesNotCoverThirdParty"])
        self.assertTrue(inv["thirdPartyPolicy"]["thirdPartyMaterialDistributedInRepository"])
        self.assertTrue(inv["thirdPartyPolicy"]["thirdPartyLicenseTextsCopied"])
        history = inv["historicalAudit"]
        self.assertEqual(history["milestone"], "milestone-2.1")
        self.assertEqual(history["commit"], "2042fde298b8730d02b405f577911dd5439b0e76")
        self.assertTrue(history["findingsAtAuditTime"])
        self.assertTrue(history["supersededBy"])

        entries = inv["entries"]
        self.assertEqual(len(entries), 17)
        self.assertEqual(len({e["id"] for e in entries}), len(entries))
        required = {
            "id", "component", "title", "paths", "kind", "declaredLicense",
            "declaredLicenseEvidence", "authorshipEvidence", "upstreamProvenance",
            "thirdPartyDependencies", "redistributionStatus", "resolutionStatus",
            "licenseScopeNotes", "evidenceConfidence",
        }
        for entry in entries:
            for key in required:
                self.assertIn(key, entry, f"missing {key} in {entry.get('id')}")
            self.assertTrue(entry["paths"])
            self.assertTrue(entry["declaredLicense"])
            self.assertTrue(entry["declaredLicenseEvidence"])
            self.assertTrue(entry["authorshipEvidence"])
            self.assertTrue(entry["upstreamProvenance"])
            self.assertTrue(entry["licenseScopeNotes"])
            self.assertTrue(entry["evidenceConfidence"])
            if entry["id"] == "excluded-launcher-svg":
                self.assertEqual(entry["redistributionStatus"], "withheld-from-repository")
                self.assertEqual(entry["resolutionStatus"], "open-excluded")
                self.assertIn("Not covered by MIT", entry["licenseScopeNotes"])
            else:
                self.assertEqual(entry["redistributionStatus"], "mit-owner-confirmed")
                self.assertEqual(entry["resolutionStatus"], "resolved")
                self.assertIn("MIT", entry["declaredLicense"])
                self.assertIn("NeonMC23", entry["authorshipEvidence"])

    def test_inventory_covers_canonical_sources_and_exclusions(self):
        all_paths = []
        for entry in self.inv["entries"]:
            all_paths.extend(entry["paths"])
        self.assertEqual(len(all_paths), len(set(all_paths)), "duplicate inventory paths")
        canonical = canonical_sources()
        self.assertEqual(len(canonical), 43)
        listed_repo_paths = {p for p in all_paths if not p.startswith("~/")}
        self.assertTrue(canonical.issubset(listed_repo_paths))
        for rel in listed_repo_paths:
            self.assertTrue((REPO / rel).is_file(), f"inventory path does not exist: {rel}")
        self.assertIn(LAUNCHER_PATH, all_paths)
        launcher = next(e for e in self.inv["entries"] if e["id"] == "excluded-launcher-svg")
        self.assertEqual(launcher["paths"], [LAUNCHER_PATH])
        self.assertFalse(list(THEME_PLASMA.rglob("*.svg")), "launcher SVG must remain excluded")
        self.assertFalse(list((REPO / "themes").rglob("*.so")), "generated binary must not be committed")
        self.assertFalse(list((REPO / "themes").rglob("*.moc")), "MOC output must not be committed")

    def test_applet_metadata_and_sources_are_mit(self):
        for applet in ("center", "tray", "workspaces", "showdesktop", "activewindow"):
            metadata = json.loads(
                (THEME_PLASMA / "plasmoids" / f"org.darkforest.topbar.{applet}" / "metadata.json")
                .read_text(encoding="utf-8")
            )
            self.assertEqual(metadata["KPlugin"]["License"], "MIT")
            self.assertEqual(metadata["KPlugin"]["Authors"], [{"Name": "NeonMC23"}])
            self.assertNotIn("GPL", json.dumps(metadata))

        qml_js = sorted(
            p for p in THEME_PLASMA.rglob("*") if p.suffix in {".qml", ".js"} and p.is_file()
        )
        self.assertEqual(len(qml_js), 27)
        requirement_files = list(qml_js)
        requirement_files += [
            THEME_PLASMA / "plasmoids/org.darkforest.topbar.center/contents/ui/audio/dfaudio_plugin.cpp",
            THEME_PLASMA / "plasmoids/org.darkforest.topbar.center/contents/ui/audio/dfaudio_dsp.h",
            THEME_PLASMA / "plasmoids/org.darkforest.topbar.center/contents/ui/audio/build.sh",
            THEME_PLASMA / "plasmoids/org.darkforest.topbar.center/contents/ui/audio/qmldir",
        ]
        requirement_files += sorted(THEME_PLASMA.rglob("contents/config/main.xml"))
        requirement_files += [
            REPO / "desksetup",
            REPO / "tools/topbar/build_stage.py",
            REPO / "tests/topbar/static/test_topbar_sources.py",
            REPO / "tests/topbar/static/test_topbar_licensing.py",
            REPO / "tests/topbar/build/test_topbar_staging.py",
            REPO / "tests/topbar/activewindow/ActiveWindowTests.qml",
            REPO / "tests/topbar/activewindow/test_topbar_activewindow.py",
            REPO / "tests/topbar/center/CenterRefinementTests.qml",
            REPO / "tests/topbar/center/test_topbar_center.py",
            REPO / "tools/topbar/lifecycle.py",
            REPO / "tests/topbar/lifecycle/test_topbar_lifecycle.py",
        ]
        self.assertEqual(len(requirement_files), 47)
        for path in requirement_files:
            text = path.read_text(encoding="utf-8")
            head = "\n".join(text.splitlines()[:6])
            self.assertIn("SPDX-License-Identifier: MIT", head, f"missing SPDX header: {path}")
            self.assertIn("Copyright (c) 2026 NeonMC23", head, f"missing copyright header: {path}")
            self.assertNotIn("SPDX-License-Identifier: " + "GPL", text, f"stale GPL SPDX header: {path}")

        for path in sorted(THEME_PLASMA.rglob("*")):
            if not path.is_file() or path.name == "metadata.json":
                continue
            self.assertNotIn(
                "GPL-2.0+", path.read_text(encoding="utf-8"),
                f"stale license declaration in {path}",
            )
        source_inventory = (REPO / "docs/topbar-source-inventory.json").read_text(encoding="utf-8")
        self.assertNotIn("GPL-2.0+", source_inventory)
        self.assertNotIn("GPL-2.0+", README.read_text(encoding="utf-8"))
        # Historical documents intentionally preserve superseded references.
        self.assertIn("GPL-2.0+", (REPO / "docs/topbar-baseline.md").read_text(encoding="utf-8"))
        self.assertIn("GPL-2.0+", self.doc)
        self.assertNotIn("GPL-2.0+", TOPBAR_DOC.read_text(encoding="utf-8"))

    def test_third_party_dependencies_remain_separate(self):
        deps = self.inv["thirdPartyDependencies"]
        ids = [d["id"] for d in deps]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            set(ids),
            {
                "plasma-runtime", "kde-frameworks", "qt6", "pipewire-stack",
                "open-meteo", "colloid-icon-theme", "external-font-and-plasma-theme",
                "python-runtime", "build-tools", "graphite-dark-forest-cursors",
                "colloid-icon-overlay",
            },
        )
        for dep in deps:
            for key in (
                "id", "name", "category", "packages", "installedLicenseMetadata",
                "usage", "distributedInRepository", "attributionObligations",
            ):
                self.assertIn(key, dep, f"missing {key} in {dep.get('id')}")
            if dep["id"] == "graphite-dark-forest-cursors":
                self.assertTrue(dep["distributedInRepository"])
                self.assertIn("GPL-3.0-only", " ".join(dep["installedLicenseMetadata"]))
                self.assertIn("Graphite-cursors", dep["attributionObligations"])
                self.assertIn("GPL-3.0-only", dep["attributionObligations"])
            elif dep["id"] == "colloid-icon-overlay":
                self.assertTrue(dep["distributedInRepository"])
                self.assertIn("GPL-3.0-or-later", " ".join(dep["installedLicenseMetadata"]))
                self.assertIn("Colloid", dep["attributionObligations"])
            else:
                self.assertFalse(dep["distributedInRepository"])
            self.assertTrue(dep["installedLicenseMetadata"])
            self.assertTrue(dep["attributionObligations"])
        categories = {dep["category"] for dep in deps}
        self.assertIn("system-runtime", categories)
        self.assertIn("build-time", categories)
        self.assertIn("external-service", categories)
        self.assertIn("system-asset-prerequisite", categories)
        open_meteo = next(d for d in deps if d["id"] == "open-meteo")
        self.assertIn("CC BY 4.0", " ".join(open_meteo["installedLicenseMetadata"]))
        self.assertIn("Open-Meteo", open_meteo["attributionObligations"])
        qt = next(d for d in deps if d["id"] == "qt6")
        self.assertIn("LGPL-3.0-only", qt["installedLicenseMetadata"])
        self.assertIn("does not relicense Qt", qt["attributionObligations"])
        self.assertIn("does not cover and does not relicense", self.doc)
        for term in ("System/runtime", "Build-time", "External service", "Distribution status"):
            self.assertIn(term, self.doc)

    def test_owner_decisions_and_documentation(self):
        decisions = self.inv["ownerDecisions"]
        self.assertEqual([d["id"] for d in decisions], [f"OD-{n}" for n in range(1, 8)])
        expected_status = {
            "OD-1": "resolved",
            "OD-2": "resolved",
            "OD-3": "resolved",
            "OD-4": "open",
            "OD-5": "partially-resolved",
            "OD-6": "partially-resolved",
            "OD-7": "resolved",
        }
        for decision in decisions:
            self.assertEqual(decision["status"], expected_status[decision["id"]])
            self.assertTrue(decision["topic"])
            self.assertTrue(decision["resolution"])
            self.assertTrue(decision["missingInformationOrAuthorization"])
            self.assertTrue(decision["implications"])
            self.assertIn(decision["id"], self.doc)
        required_doc_terms = (
            "MIT License",
            "Copyright (c) 2026 NeonMC23",
            "Historical audit findings",
            "superseded",
            "Third-party dependencies",
            "does not cover and does not relicense",
            "Local use",
            "Local staging",
            "Public source publication",
            "Binary redistribution",
            "Owner decisions",
            "OD-4",
            "launcher SVG",
            "Open-Meteo",
            "third-party license texts",
        )
        for term in required_doc_terms:
            self.assertIn(term, self.doc)
        self.assertIn("MIT", README.read_text(encoding="utf-8"))
        self.assertIn("LICENSE", README.read_text(encoding="utf-8"))
        self.assertIn("topbar-licensing.md", TOPBAR_DOC.read_text(encoding="utf-8"))
        self.assertIn("topbar-licensing-inventory.json", TOPBAR_DOC.read_text(encoding="utf-8"))
        self.assertIn("resolved in Milestone 2.2", (REPO / "docs/migration.md").read_text(encoding="utf-8"))
        self.assertIn("Licensing update (Milestone 2.2)", (REPO / "docs/topbar-baseline.md").read_text(encoding="utf-8"))
        self.assertTrue(self.doc.endswith("\n"))
        self.assertTrue(INVENTORY.read_text(encoding="utf-8").endswith("\n"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
