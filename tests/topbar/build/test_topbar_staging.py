#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only tests for Milestone 2 Top Bar build and staging."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TOOL = REPO / "tools/topbar/build_stage.py"
SOURCE_DIR = REPO / "themes/dark-forest/plasma"
INVENTORY = REPO / "docs/topbar-source-inventory.json"
MANIFEST_NAME = "STAGE_MANIFEST.json"
APPLET_IDS = (
    "org.darkforest.topbar.center",
    "org.darkforest.topbar.tray",
    "org.darkforest.topbar.workspaces",
    "org.darkforest.topbar.showdesktop",
    "org.darkforest.topbar.activewindow",
)
XML_NS = "{http://www.kde.org/standards/kcfg/1.0}"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_tool(args: list[str]) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        cwd=str(REPO),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )


def source_snapshot() -> dict[str, str]:
    return {
        p.relative_to(SOURCE_DIR).as_posix(): sha256(p)
        for p in sorted(SOURCE_DIR.rglob("*"))
        if p.is_file()
    }


class TopbarStagingTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="desksetup-topbar-stage-")
        cls.base_tmp = Path(cls._tmp.name)
        cls.stage_dir = cls.base_tmp / "stage"
        cls.stage_proc = run_tool(["stage", "--stage-dir", str(cls.stage_dir)])
        if cls.stage_proc.returncode != 0:
            raise RuntimeError(
                "baseline staging failed:\n" + cls.stage_proc.stdout + cls.stage_proc.stderr
            )
        cls.manifest_path = cls.stage_dir / MANIFEST_NAME
        cls.manifest = json.loads(cls.manifest_path.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_clean_source_to_staging_completeness(self):
        self.assertEqual(self.stage_proc.returncode, 0)
        self.assertIn("STAGED files=45 generated=2", self.stage_proc.stdout)
        self.assertTrue(self.manifest_path.is_file())
        self.assertEqual(self.manifest["schemaVersion"], 1)
        self.assertEqual(self.manifest["id"], "dark-forest-topbar-stage-manifest")
        self.assertEqual(self.manifest["milestone"], "milestone-2")
        self.assertEqual(self.manifest["sourceRoot"], "themes/dark-forest/plasma")
        self.assertEqual(self.manifest["stageLayout"], "plasma/")
        self.assertEqual(self.manifest["sourceInventory"]["candidateFiles"], 42)
        self.assertEqual(self.manifest["sourceInventory"]["path"], "docs/topbar-source-inventory.json")
        self.assertEqual(self.manifest["sourceInventory"]["sha256"], sha256(INVENTORY))
        self.assertEqual(len(self.manifest["files"]), 45)
        self.assertEqual(len(self.manifest["generatedFiles"]), 2)
        self.assertEqual(len(self.manifest["buildInputs"]), 4)
        paths = [entry["path"] for entry in self.manifest["files"]]
        self.assertEqual(paths, sorted(paths))
        for applet_id in APPLET_IDS:
            self.assertTrue((self.stage_dir / "plasma/plasmoids" / applet_id / "metadata.json").is_file())
        active_ui = self.stage_dir / "plasma/plasmoids/org.darkforest.topbar.activewindow/contents/ui"
        for name in ("ActiveWindowIndicator.qml", "ActiveWindowModel.qml", "ActiveWindowFormat.js", "main.qml"):
            self.assertTrue((active_ui / name).is_file())
        self.assertEqual(
            sorted(p.name for p in (self.stage_dir / "plasma/topbar").iterdir()),
            ["TopBarStyle.qml", "TrayStyle.qml"],
        )
        for generated in (
            "plasma/plasmoids/org.darkforest.topbar.center/contents/ui/audio/dfaudio_plugin.moc",
            "plasma/plasmoids/org.darkforest.topbar.center/contents/ui/audio/libdfaudio.so",
        ):
            self.assertIn(generated, paths)

    def test_package_structure_metadata_config_and_imports(self):
        plasma_root = self.stage_dir / "plasma"
        applet_dirs = sorted((plasma_root / "plasmoids").glob("org.darkforest.topbar.*"))
        self.assertEqual(
            {p.name for p in applet_dirs},
            set(APPLET_IDS),
        )
        shared = (plasma_root / "topbar").resolve()
        for applet_id in APPLET_IDS:
            applet_dir = plasma_root / "plasmoids" / applet_id
            meta = json.loads((applet_dir / "metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["KPackageStructure"], "Plasma/Applet")
            self.assertEqual(meta["KPlugin"]["Id"], applet_id)
            if applet_id.endswith(".tray"):
                self.assertEqual(meta["X-Plasma-ContainmentType"], "CustomEmbedded")
            config = ET.parse(applet_dir / "contents/config/main.xml").getroot()
            self.assertEqual(config.tag, f"{XML_NS}kcfg")
            entries = config.find(f"{XML_NS}group").findall(f"{XML_NS}entry")
            self.assertTrue(entries)
            for entry in entries:
                self.assertIsNotNone(entry.find(f"{XML_NS}default"))
            main_qml = applet_dir / "contents/ui/main.qml"
            text = main_qml.read_text(encoding="utf-8")
            self.assertIn('import "../../../../topbar" as TopBarShared', text)
            self.assertEqual((main_qml.parent / "../../../../topbar").resolve(), shared)
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith('import "'):
                    imported = stripped.split('"')[1]
                    if imported.endswith(".js"):
                        self.assertTrue((main_qml.parent / imported).resolve().is_file())
                    elif imported != ".":
                        self.assertTrue((main_qml.parent / imported).resolve().is_dir())

        weather = (
            plasma_root
            / "plasmoids/org.darkforest.topbar.center/contents/ui/WeatherREADME.md"
        ).read_text(encoding="utf-8")
        self.assertNotRegex(weather, r"\[(?:Containments|Applets)\]\[\d+\]")
        self.assertIn("Weather data and place search by Open-Meteo.com", weather)

    def test_dfa_audio_build_success_and_outputs(self):
        audio_dir = (
            self.stage_dir
            / "plasma/plasmoids/org.darkforest.topbar.center/contents/ui/audio"
        )
        moc_path = audio_dir / "dfaudio_plugin.moc"
        so_path = audio_dir / "libdfaudio.so"
        self.assertTrue(moc_path.is_file())
        self.assertTrue(so_path.is_file())
        moc_text = moc_path.read_text(encoding="utf-8")
        self.assertGreater(len(moc_text), 100)
        self.assertIn("DFAudioPlugin", moc_text)
        self.assertIn("DFAudioMonitor", moc_text)
        data = so_path.read_bytes()
        self.assertEqual(data[:4], b"\x7fELF")
        self.assertEqual(struct.unpack_from("<H", data, 16)[0], 3)
        self.assertIn(b"DFAudioPlugin", data)
        qmldir = (audio_dir / "qmldir").read_text(encoding="utf-8")
        self.assertIn("module DFAudio", qmldir)
        self.assertIn("plugin dfaudio", qmldir)
        self.assertIn("classname DFAudioPlugin", qmldir)
        generated = {entry["path"]: entry for entry in self.manifest["generatedFiles"]}
        self.assertEqual(generated[f"plasma/plasmoids/org.darkforest.topbar.center/contents/ui/audio/dfaudio_plugin.moc"]["sha256"], sha256(moc_path))
        self.assertEqual(generated[f"plasma/plasmoids/org.darkforest.topbar.center/contents/ui/audio/libdfaudio.so"]["sha256"], sha256(so_path))

    def test_missing_source_detection(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-topbar-missing-") as tmp:
            root = Path(tmp)
            source_copy = root / "plasma"
            shutil.copytree(SOURCE_DIR, source_copy)
            removed = source_copy / "plasmoids/org.darkforest.topbar.center/contents/ui/ClockModule.qml"
            removed.unlink()
            stage_dir = root / "stage"
            proc = run_tool([
                "stage", "--source-dir", str(source_copy),
                "--stage-dir", str(stage_dir),
            ])
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("missing source file", proc.stderr)
            self.assertIn("ClockModule.qml", proc.stderr)
            self.assertFalse((stage_dir / MANIFEST_NAME).exists())

    def test_corrupt_source_detection(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-topbar-corrupt-") as tmp:
            root = Path(tmp)
            source_copy = root / "plasma"
            shutil.copytree(SOURCE_DIR, source_copy)
            target = source_copy / "plasmoids/org.darkforest.topbar.center/contents/ui/MediaModule.qml"
            target.write_bytes(target.read_bytes() + b"\n// corruption test\n")
            stage_dir = root / "stage"
            proc = run_tool([
                "stage", "--source-dir", str(source_copy),
                "--stage-dir", str(stage_dir),
            ])
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("checksum mismatch", proc.stderr)
            self.assertIn("MediaModule.qml", proc.stderr)
            self.assertFalse((stage_dir / MANIFEST_NAME).exists())

    def test_manifest_integrity_and_checksum_verification(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-topbar-validate-") as tmp:
            root = Path(tmp)
            stage_copy = root / "stage"
            shutil.copytree(self.stage_dir, stage_copy)
            proc = run_tool(["validate", "--stage-dir", str(stage_copy)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("VALIDATED files=45 generated=2", proc.stdout)

            # Tamper with a staged file (same size) while leaving the manifest unchanged.
            target = stage_copy / "plasma/topbar/TopBarStyle.qml"
            data = bytearray(target.read_bytes())
            data[0] ^= 0xFF
            target.write_bytes(data)
            bad_file = run_tool(["validate", "--stage-dir", str(stage_copy)])
            self.assertNotEqual(bad_file.returncode, 0)
            self.assertIn("checksum mismatch", bad_file.stderr)

            # Tamper with the manifest checksum itself.
            shutil.rmtree(stage_copy)
            shutil.copytree(self.stage_dir, stage_copy)
            manifest_path = stage_copy / MANIFEST_NAME
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files"][0]["sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            bad_manifest = run_tool(["validate", "--stage-dir", str(stage_copy)])
            self.assertNotEqual(bad_manifest.returncode, 0)
            self.assertIn("checksum mismatch", bad_manifest.stderr)

            # Extra staged file not listed in the manifest must fail completeness.
            shutil.rmtree(stage_copy)
            shutil.copytree(self.stage_dir, stage_copy)
            (stage_copy / "plasma/unexpected.txt").write_text("unexpected\n", encoding="utf-8")
            extra = run_tool(["validate", "--stage-dir", str(stage_copy)])
            self.assertNotEqual(extra.returncode, 0)
            self.assertIn("does not match manifest", extra.stderr)

    def test_repeated_staging_builds_equivalent_manifests(self):
        with tempfile.TemporaryDirectory(prefix="desksetup-topbar-repeat-") as tmp:
            root = Path(tmp)
            stage_a = root / "stage-a"
            stage_b = root / "stage-b"
            proc_a = run_tool(["stage", "--stage-dir", str(stage_a)])
            proc_b = run_tool(["stage", "--stage-dir", str(stage_b)])
            self.assertEqual(proc_a.returncode, 0, proc_a.stderr)
            self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
            manifest_a_text = (stage_a / MANIFEST_NAME).read_text(encoding="utf-8")
            manifest_b_text = (stage_b / MANIFEST_NAME).read_text(encoding="utf-8")
            self.assertNotIn(str(stage_a), manifest_a_text)
            self.assertNotIn(str(stage_b), manifest_b_text)
            manifest_a = json.loads(manifest_a_text)
            manifest_b = json.loads(manifest_b_text)
            self.assertIn("toolchain", manifest_a)
            self.assertIn("toolchain", manifest_b)
            self.assertEqual(manifest_a["toolchain"], manifest_b["toolchain"])
            manifest_a.pop("toolchain")
            manifest_b.pop("toolchain")
            self.assertEqual(manifest_a, manifest_b)

    def test_clean_removes_generated_stage_without_touching_sources(self):
        before = source_snapshot()
        with tempfile.TemporaryDirectory(prefix="desksetup-topbar-clean-") as tmp:
            root = Path(tmp)
            stage_dir = root / "stage"
            proc_stage = run_tool(["stage", "--stage-dir", str(stage_dir)])
            self.assertEqual(proc_stage.returncode, 0, proc_stage.stderr)
            self.assertTrue((stage_dir / MANIFEST_NAME).is_file())
            proc_clean = run_tool(["clean", "--stage-dir", str(stage_dir)])
            self.assertEqual(proc_clean.returncode, 0, proc_clean.stderr)
            self.assertIn("CLEANED", proc_clean.stdout)
            self.assertFalse(stage_dir.exists())
            proc_noop = run_tool(["clean", "--stage-dir", str(stage_dir)])
            self.assertEqual(proc_noop.returncode, 0)
            self.assertIn("CLEAN_NOOP", proc_noop.stdout)

            # A non-staging directory must not be deleted.
            non_stage = root / "not-a-stage"
            non_stage.mkdir()
            (non_stage / "sentinel.txt").write_text("keep\n", encoding="utf-8")
            proc_refuse = run_tool(["clean", "--stage-dir", str(non_stage)])
            self.assertNotEqual(proc_refuse.returncode, 0)
            self.assertTrue((non_stage / "sentinel.txt").is_file())

        self.assertEqual(source_snapshot(), before)
        audio = SOURCE_DIR / "plasmoids/org.darkforest.topbar.center/contents/ui/audio"
        self.assertFalse((audio / "dfaudio_plugin.moc").exists())
        self.assertFalse((audio / "libdfaudio.so").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
