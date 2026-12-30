#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only static validation for the imported Dark Forest Top Bar."""

from __future__ import annotations

import hashlib
import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DOCS = REPO / "docs"
THEME = REPO / "themes" / "dark-forest"
PLASMA = THEME / "plasma"
PLASMOIDS = PLASMA / "plasmoids"
SHARED = PLASMA / "topbar"
INVENTORY_PATH = DOCS / "topbar-source-inventory.json"
BASELINE_DOC = DOCS / "topbar-baseline.md"
TOPBAR_DOC = DOCS / "topbar.md"

APPLET_NAMES = ("center", "tray", "workspaces", "showdesktop", "activewindow")
PACKAGE_DIRS = tuple(PLASMOIDS / f"org.darkforest.topbar.{name}" for name in APPLET_NAMES)
WEATHER_README = PLASMOIDS / "org.darkforest.topbar.center/contents/ui/WeatherREADME.md"

EXPECTED_CONFIG_KEYS = {
    "center": {
        "surfaceIntensity", "showMedia", "showProgress", "mediaMaxWidth",
        "clockShowDate", "clockShowUtc", "weatherEnabled", "weatherLocationName",
        "weatherLatitude", "weatherLongitude", "weatherUnits",
        "weatherRefreshMinutes", "weatherLegacyMigrated",
    },
    "tray": {
        "extraItems", "disabledStatusNotifiers", "hiddenItems", "shownItems",
        "showAllItems", "knownItems", "reverseIconOrder", "scaleIconsToFit",
        "iconSpacing", "pin", "surfaceIntensity", "weatherEnabled",
        "weatherLocationName", "weatherLatitude", "weatherLongitude",
        "weatherUnits", "weatherRefreshMinutes",
    },
    "workspaces": {"surfaceIntensity", "showDesktopName"},
    "showdesktop": {"icon", "surfaceIntensity"},
    "activewindow": {"surfaceIntensity", "maxWidth"},
}

XML_NS = "{http://www.kde.org/standards/kcfg/1.0}"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_inventory() -> dict:
    return json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))


def inventory_repo_path(entry: dict) -> Path:
    rel = entry["path"]
    if not rel.startswith("plasma/"):
        raise AssertionError(f"unexpected inventory path outside plasma/: {rel}")
    return THEME / rel


def repo_text_files() -> list[Path]:
    files = []
    for path in sorted(REPO.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(REPO).parts
        if ".git" in rel_parts or "__pycache__" in rel_parts or rel_parts[0] == "build":
            continue
        if path.suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico"}:
            continue
        files.append(path)
    return files


class TopbarSourceTests(unittest.TestCase):
    maxDiff = None

    def test_inventory_metadata_and_counts(self):
        inv = load_inventory()
        self.assertEqual(inv["schemaVersion"], 1)
        self.assertEqual(inv["id"], "dark-forest-topbar-source-inventory")
        self.assertEqual(inv["hashAlgorithm"], "sha256")
        files = inv["files"]
        self.assertEqual(len(files), inv["summary"]["inventoriedFiles"])
        self.assertEqual(len(files), 44)
        self.assertEqual(
            sum(1 for f in files if f["publicInclusion"] == "candidate"),
            inv["summary"]["candidateFiles"],
        )
        self.assertEqual(inv["summary"]["candidateFiles"], 42)
        self.assertEqual(
            sum(1 for f in files if f["publicInclusion"] == "conditional"),
            inv["summary"]["conditionalFiles"],
        )
        self.assertEqual(inv["summary"]["conditionalFiles"], 2)
        self.assertEqual(inv["summary"]["generatedArtifactsExcluded"], 2)
        self.assertEqual(len({f["path"] for f in files}), len(files))
        for entry in files:
            for key in (
                "path", "component", "type", "role", "kind",
                "publicInclusion", "publicInclusionNote",
                "licenseProvenance", "sha256",
            ):
                self.assertIn(key, entry)
            self.assertIn(entry["publicInclusion"], {"candidate", "conditional"})
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
            self.assertFalse(entry["path"].endswith((".so", ".moc")))

    def test_candidate_sources_match_inventory_checksums(self):
        inv = load_inventory()
        candidates = [f for f in inv["files"] if f["publicInclusion"] == "candidate"]
        self.assertEqual(len(candidates), 42)
        for entry in candidates:
            path = inventory_repo_path(entry)
            self.assertTrue(path.is_file(), f"missing imported source: {path}")
            self.assertEqual(sha256(path), entry["sha256"], f"checksum drift: {path}")

    def test_repository_tree_matches_approved_inventory(self):
        inv = load_inventory()
        candidates = {inventory_repo_path(f) for f in inv["files"] if f["publicInclusion"] == "candidate"}
        expected = candidates | {WEATHER_README}
        actual = {p for p in PLASMA.rglob("*") if p.is_file()}
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 43)
        for name in APPLET_NAMES:
            self.assertTrue((PLASMOIDS / f"org.darkforest.topbar.{name}").is_dir())
        self.assertTrue((PLASMOIDS / "org.darkforest.topbar.activewindow/contents/ui/ActiveWindowIndicator.qml").is_file())
        self.assertEqual(
            {p.name for p in SHARED.iterdir() if p.is_file()},
            {"TopBarStyle.qml", "TrayStyle.qml"},
        )

    def test_exclusions_not_imported(self):
        forbidden_names = {"libdfaudio.so", "dfaudio_plugin.moc"}
        for path in REPO.rglob("*"):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(REPO).parts
            if ".git" in rel_parts or "__pycache__" in rel_parts or rel_parts[0] == "build":
                continue
            self.assertNotIn(path.name, forbidden_names, f"generated artifact imported: {path}")
            self.assertNotIn(path.suffix, {".so", ".moc", ".o", ".a", ".dll", ".dylib"}, f"binary artifact: {path}")
            if ".git" not in rel_parts and "tests" not in rel_parts:
                self.assertFalse(path.read_bytes().startswith(b"\x7fELF"), f"ELF artifact: {path}")
        self.assertFalse(
            list((THEME / "plasma").rglob("*.svg")),
            "launcher/conditional SVG must not be imported in the Top Bar tree",
        )
        self.assertFalse(
            list(THEME.rglob("dark-forest-launcher-symbolic.svg")),
            "excluded launcher SVG must not be imported",
        )
        inv = load_inventory()
        launcher = next(f for f in inv["files"] if f["component"] == "icon-asset")
        self.assertEqual(launcher["publicInclusion"], "conditional")
        self.assertFalse((THEME / launcher["path"]).exists())

    def test_applet_metadata_json_valid(self):
        found = list(PLASMOIDS.glob("org.darkforest.topbar.*"))
        self.assertEqual({p.name for p in found}, {p.name for p in PACKAGE_DIRS})
        for applet_dir in PACKAGE_DIRS:
            meta_path = applet_dir / "metadata.json"
            self.assertTrue(meta_path.is_file())
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            self.assertEqual(meta["KPackageStructure"], "Plasma/Applet")
            self.assertEqual(meta["KPlugin"]["Id"], applet_dir.name)
            self.assertEqual(meta["KPlugin"]["License"], "MIT")
            self.assertEqual(meta["KPlugin"]["Authors"], [{"Name": "NeonMC23"}])
            self.assertIn("Name", meta["KPlugin"])
            self.assertIn("Version", meta["KPlugin"])
            self.assertEqual(meta["X-Plasma-API-Minimum-Version"], "6.0")
            if applet_dir.name.endswith(".tray"):
                self.assertEqual(meta["X-Plasma-ContainmentType"], "CustomEmbedded")

    def test_applet_config_xml_valid_and_defaults_safe(self):
        for name, applet_dir in zip(APPLET_NAMES, PACKAGE_DIRS):
            config_path = applet_dir / "contents/config/main.xml"
            self.assertTrue(config_path.is_file())
            root = ET.parse(config_path).getroot()
            self.assertEqual(root.tag, f"{XML_NS}kcfg")
            groups = root.findall(f"{XML_NS}group")
            self.assertEqual([g.attrib.get("name") for g in groups], ["General"])
            entries = groups[0].findall(f"{XML_NS}entry")
            keys = [e.attrib["name"] for e in entries]
            self.assertEqual(len(keys), len(set(keys)), f"duplicate config key in {name}")
            self.assertEqual(set(keys), EXPECTED_CONFIG_KEYS[name])
            defaults = {}
            for entry in entries:
                self.assertIn("type", entry.attrib)
                default = entry.find(f"{XML_NS}default")
                self.assertIsNotNone(default, f"missing default for {name}.{entry.attrib['name']}")
                defaults[entry.attrib["name"]] = (default.text or "").strip()
            if name in {"center", "tray"}:
                self.assertEqual(defaults["weatherLatitude"], "")
                self.assertEqual(defaults["weatherLongitude"], "")
                self.assertEqual(defaults["weatherLocationName"], "")
                self.assertEqual(defaults["weatherUnits"], "metric")
                self.assertEqual(defaults["weatherRefreshMinutes"], "15")
                self.assertEqual(defaults["weatherEnabled"], "true")

    def test_package_structure_and_audio_module(self):
        audio = PLASMOIDS / "org.darkforest.topbar.center/contents/ui/audio"
        expected_audio = {
            "README.md", "build.sh", "dfaudio_dsp.h",
            "dfaudio_plugin.cpp", "qmldir",
        }
        self.assertEqual({p.name for p in audio.iterdir() if p.is_file()}, expected_audio)
        qmldir = (audio / "qmldir").read_text(encoding="utf-8")
        self.assertIn("module DFAudio", qmldir)
        self.assertIn("plugin dfaudio", qmldir)
        self.assertIn("classname DFAudioPlugin", qmldir)
        build = (audio / "build.sh").read_text(encoding="utf-8")
        self.assertIn("dfaudio_plugin.cpp", build)
        self.assertIn("libpipewire-0.3", build)
        for applet_dir in PACKAGE_DIRS:
            self.assertTrue((applet_dir / "contents/ui/main.qml").is_file())

    def test_qml_and_js_imports_resolve(self):
        import_re = re.compile(r'^\s*import\s+(".*?"|\S+)')
        shared_target = SHARED.resolve()
        main_files = {applet_dir / "contents/ui/main.qml" for applet_dir in PACKAGE_DIRS}
        for main in main_files:
            self.assertTrue(main.is_file())
            self.assertIn('import "../../../../topbar" as TopBarShared', main.read_text(encoding="utf-8"))

        for path in sorted(PLASMA.rglob("*")):
            if path.suffix not in {".qml", ".js"}:
                continue
            text = path.read_text(encoding="utf-8")
            for line in text.splitlines():
                match = import_re.match(line)
                if not match:
                    continue
                spec = match.group(1)
                if spec.startswith('"'):
                    imported = spec.strip('"')
                    candidate = (path.parent / imported).resolve()
                    if imported == ".":
                        self.assertTrue(candidate.is_dir(), f"invalid relative import in {path}: {line}")
                    elif imported.endswith(".js"):
                        self.assertTrue(candidate.is_file(), f"missing JS import in {path}: {line}")
                    else:
                        self.assertTrue(candidate.is_dir(), f"missing directory import in {path}: {line}")
                    if imported == "../../../../topbar":
                        self.assertEqual(candidate, shared_target, f"shared style path drift in {path}")
                else:
                    self.assertTrue(
                        spec.startswith(("Qt", "org.kde.")),
                        f"unexpected non-relative QML import in {path}: {spec}",
                    )

        for style_name in ("TopBarStyle.qml", "TrayStyle.qml"):
            self.assertTrue((SHARED / style_name).is_file())

    def test_shared_styles_single_source_and_theme_aware(self):
        topbar_named = sorted(
            p for p in REPO.rglob("TopBarStyle.qml")
            if p.is_file() and p.relative_to(REPO).parts[0] != "build"
        )
        tray_named = sorted(
            p for p in REPO.rglob("TrayStyle.qml")
            if p.is_file() and p.relative_to(REPO).parts[0] != "build"
        )
        self.assertEqual(topbar_named, [SHARED / "TopBarStyle.qml"])
        self.assertEqual(tray_named, [SHARED / "TrayStyle.qml"])
        topbar = (SHARED / "TopBarStyle.qml").read_text(encoding="utf-8")
        tray = (SHARED / "TrayStyle.qml").read_text(encoding="utf-8")
        self.assertIn("Kirigami.Theme", topbar)
        self.assertIn("TopBarStyle", tray)
        self.assertNotIn("palettes/", topbar)
        self.assertNotIn("palettes/", tray)

        palette_values = set()
        for palette_path in (REPO / "palettes").glob("*/palette.json"):
            palette = json.loads(palette_path.read_text(encoding="utf-8"))
            for value in palette.get("tokens", {}).values():
                if isinstance(value, str):
                    palette_values.add(value.lower())
        hex_re = re.compile(r"#[0-9a-fA-F]{3,8}\b")
        for path in sorted(PLASMA.rglob("*")):
            if path.suffix not in {".qml", ".js"}:
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(hex_re.search(text), f"hardcoded hex color in {path}")
            lower = text.lower()
            for value in palette_values:
                self.assertNotIn(value, lower, f"hardcoded palette token {value} in {path}")

    def test_weather_readme_sanitized_and_attribution_preserved(self):
        self.assertTrue(WEATHER_README.is_file())
        text = WEATHER_README.read_text(encoding="utf-8")
        inv = load_inventory()
        original = next(f for f in inv["files"] if f["path"].endswith("WeatherREADME.md"))
        self.assertEqual(original["publicInclusion"], "conditional")
        self.assertEqual(sha256(WEATHER_README), original["sha256"])
        self.assertIn("MIT", original["licenseProvenance"])
        self.assertIn("Open-Meteo", original["licenseProvenance"])
        self.assertNotRegex(text, r"\[Containments\]\[\d+\]")
        self.assertNotRegex(text, r"\[Applets\]\[\d+\]")
        self.assertNotIn("[Containments]", text)
        for required in (
            "weatherEnabled=true",
            "weatherLocationName=Your label",
            "weatherLatitude=00.000",
            "weatherLongitude=00.000",
            "weatherUnits=metric",
            "weatherRefreshMinutes=15",
            "Open-Meteo",
            "CC BY 4.0",
            "Weather data and place search by Open-Meteo.com",
        ):
            self.assertIn(required, text)

        weather_module = (PLASMOIDS / "org.darkforest.topbar.center/contents/ui/WeatherModule.qml").read_text(encoding="utf-8")
        weather_popup = (PLASMOIDS / "org.darkforest.topbar.center/contents/ui/WeatherPopup.qml").read_text(encoding="utf-8")
        weather_api = (PLASMOIDS / "org.darkforest.topbar.center/contents/ui/WeatherApi.js").read_text(encoding="utf-8")
        self.assertIn("Weather data by Open-Meteo.com", weather_module)
        self.assertIn("Weather data and place search by", weather_popup)
        self.assertIn("https://open-meteo.com/", weather_popup)
        self.assertIn("https://api.open-meteo.com/v1/forecast", weather_api)
        self.assertIn("https://geocoding-api.open-meteo.com/v1/search", weather_api)

    def test_targeted_topbar_refinements(self):
        center_ui = PLASMOIDS / "org.darkforest.topbar.center/contents/ui"
        weather = (center_ui / "WeatherModule.qml").read_text(encoding="utf-8")
        self.assertIn("readonly property real contentGap: 2", weather)
        self.assertIn("readonly property real temperatureWidth: 24", weather)
        self.assertIn("readonly property real iconSize: style.iconSize", weather)
        self.assertIn("implicitHeight: style.moduleHeight", weather)
        self.assertIn("spacing: module.contentGap", weather)
        self.assertIn("horizontalAlignment: Text.AlignRight", weather)
        self.assertIn("anchors.verticalCenter: parent.verticalCenter", weather)
        self.assertIn("font.pixelSize: module.style.bodyPixelSize", weather)

        visualizer = (center_ui / "MediaVisualizer.qml").read_text(encoding="utf-8")
        self.assertIn("readonly property int bandsPerChannel: 8", visualizer)
        self.assertIn("readonly property int barCount: bandsPerChannel + 2", visualizer)
        self.assertIn("readonly property real barWidth: 3", visualizer)
        self.assertIn("readonly property real barGap: 1", visualizer)
        self.assertIn("readonly property real maxHeight: 19", visualizer)
        self.assertIn("readonly property real idleHeight: 2", visualizer)
        self.assertIn("implicitHeight: 22", visualizer)
        self.assertIn("height: visualizer.implicitHeight", visualizer)
        self.assertIn("function bandForBar(index)", visualizer)
        self.assertIn("function bandLevel(index)", visualizer)
        self.assertIn("return leftChannel ? position : (bandsPerChannel - 1) - position;", visualizer)
        self.assertIn("var fraction = band - lower;", visualizer)

        center_main = (center_ui / "main.qml").read_text(encoding="utf-8")
        self.assertEqual(center_main.count("MediaVisualizer {"), 2)
        self.assertIn("leftChannel: true", center_main)
        self.assertIn("leftChannel: false", center_main)

        indicator = (
            PLASMOIDS
            / "org.darkforest.topbar.activewindow/contents/ui/ActiveWindowIndicator.qml"
        ).read_text(encoding="utf-8")
        self.assertIn("property real maxWidth: 480", indicator)
        self.assertIn("Math.max(120, Math.min(480, Math.round(value))) : 480", indicator)
        self.assertIn("readonly property bool fullContentFits", indicator)
        self.assertIn("naturalWidth <= width + 1.5", indicator)
        self.assertIn("fullContentFits || bothAvailable >= (minimumTextWidth + minimumSecondaryWidth)", indicator)
        active_main = (
            PLASMOIDS
            / "org.darkforest.topbar.activewindow/contents/ui/main.qml"
        ).read_text(encoding="utf-8")
        self.assertIn("Math.max(120, Math.min(480, Math.round(value))) : 480", active_main)
        active_xml = ET.parse(
            PLASMOIDS
            / "org.darkforest.topbar.activewindow/contents/config/main.xml"
        ).getroot()
        entries = active_xml.find(f"{XML_NS}group").findall(f"{XML_NS}entry")
        max_width = next(e for e in entries if e.attrib["name"] == "maxWidth")
        self.assertEqual((max_width.find(f"{XML_NS}default").text or "").strip(), "480")
        for path in (
            REPO / "tests/topbar/center/CenterRefinementTests.qml",
            REPO / "tests/topbar/center/test_topbar_center.py",
        ):
            self.assertTrue(path.is_file(), f"missing targeted center test: {path}")
        topbar_doc = TOPBAR_DOC.read_text(encoding="utf-8")
        for term in (
            "Targeted visual refinements (2026-12-30)",
            "10 bars per side",
            "contentGap",
            "temperatureWidth",
            "default 480",
            "fullContentFits",
            "20261230T230305Z-d5432524",
            "516b5f88e70292eedaeac9343e371349f5d2578fa54bc64bd0665993398e102d",
            "18ade91e02c31a394648bb3467701aab886430e6741bddfc9ca7fcb09e3ba23f",
            "45/45",
            "updateAvailable: false",
            "Waveform amplitude refinement (2026-12-31)",
            "maxHeight === 19",
            "20261230T232023Z-c7f42417",
            "1f43d65d8c40802dd9a409b4978cd0d19f2c9eec5e9594a5e7c7dea3f5687c11",
            "4eb363f7ce892dc34b1a573b22af00ff44325672a99c2944fbf8f3639d050149",
        ):
            self.assertIn(term, topbar_doc)

    def test_motion_language_tokens_and_transitions(self):
        style = (SHARED / "TopBarStyle.qml").read_text(encoding="utf-8")
        for term in (
            "property bool reduceMotion:",
            "motionPreference === Qt.ReducedMotion",
            "readonly property int duration: reduceMotion ? 0 : 150",
            "readonly property int motionFast: reduceMotion ? 0 : 110",
            "readonly property int motionContent: reduceMotion ? 0 : 190",
            "readonly property int motionSpatial: reduceMotion ? 0 : 220",
            "readonly property int motionProgress: reduceMotion ? 0 : 240",
            "readonly property int motionWaveHeight: reduceMotion ? 0 : 70",
            "readonly property int motionWaveOpacity: reduceMotion ? 0 : 120",
            "readonly property int motionEaseOut: Easing.OutCubic",
            "readonly property int motionEaseInOut: Easing.InOutCubic",
            "readonly property int popupStateDuration: reduceMotion ? 0 : 180",
        ):
            self.assertIn(term, style)

        center_ui = PLASMOIDS / "org.darkforest.topbar.center/contents/ui"
        workspaces = (
            PLASMOIDS / "org.darkforest.topbar.workspaces/contents/ui/main.qml"
        ).read_text(encoding="utf-8")
        for term in (
            "property real nameReveal: 1",
            "onActiveDesktopNameChanged",
            "nameRevealAnimation",
            "duration: tokens.motionSpatial",
            "opacity: root.nameReveal",
        ):
            self.assertIn(term, workspaces)

        clock = (center_ui / "ClockModule.qml").read_text(encoding="utf-8")
        for term in (
            "property real dateReveal: 1",
            "onDateTextChanged",
            "dateRevealAnimation",
            "Time/seconds update immediately",
            "opacity: module.dateReveal",
        ):
            self.assertIn(term, clock)

        weather = (center_ui / "WeatherModule.qml").read_text(encoding="utf-8")
        for term in (
            "weatherSignature",
            "lastWeatherSignature",
            "refreshContentMotion",
            "onDataRevisionChanged(): void",
            "dataFadeIn",
            "motionContent",
        ):
            self.assertIn(term, weather)

        center_main = (center_ui / "main.qml").read_text(encoding="utf-8")
        for term in (
            "media.animatedWidth",
            "Layout.preferredWidth: media.animatedWidth",
            "media.hasSession || media.animatedWidth > 0.5",
        ):
            self.assertIn(term, center_main)

        media = (center_ui / "MediaModule.qml").read_text(encoding="utf-8")
        for term in (
            "trackKey",
            "pulseTrackChange",
            "contentReveal",
            "contentShift",
            "animatedWidth",
            "trackRevealAnimation",
            "trackShiftAnimation",
            "duration: module.progressMotionDuration",
            "easing.type: module.motionEaseOut",
        ):
            self.assertIn(term, media)

        media_button = (center_ui / "MediaButton.qml").read_text(encoding="utf-8")
        for term in ("iconReveal", "iconRevealAnimation", "fastMotionDuration"):
            self.assertIn(term, media_button)

        visualizer = (center_ui / "MediaVisualizer.qml").read_text(encoding="utf-8")
        for term in (
            "waveHeightDuration",
            "waveOpacityDuration",
            "motionWaveHeight",
            "motionWaveOpacity",
            "enabled: visualizer.waveHeightDuration > 0",
        ):
            self.assertIn(term, visualizer)

        calendar = (center_ui / "CalendarPopup.qml").read_text(encoding="utf-8")
        for term in ("motionEnabled", "animated: motionEnabled", "transitionProgress", "motionEaseOut"):
            self.assertIn(term, calendar)

        weather_popup = (center_ui / "WeatherPopup.qml").read_text(encoding="utf-8")
        for term in (
            "contentSignature",
            "lastContentSignature",
            "refreshDataMotion",
            "animated: motionEnabled",
            "onDataRevisionChanged",
            "pulseContent",
        ):
            self.assertIn(term, weather_popup)

        active_indicator = (
            PLASMOIDS
            / "org.darkforest.topbar.activewindow/contents/ui/ActiveWindowIndicator.qml"
        ).read_text(encoding="utf-8")
        for term in (
            "contentReveal",
            "pulseContent",
            "animatedPreferredWidth",
            "contentRevealAnimation",
            "spatialMotionDuration",
        ):
            self.assertIn(term, active_indicator)
        active_main = (
            PLASMOIDS
            / "org.darkforest.topbar.activewindow/contents/ui/main.qml"
        ).read_text(encoding="utf-8")
        self.assertIn("indicator.animatedPreferredWidth", active_main)

        tray = PLASMOIDS / "org.darkforest.topbar.tray/contents/ui"
        tray_main = (tray / "main.qml").read_text(encoding="utf-8")
        for term in ("overflowReveal", "overflowRevealAnimation", "animated: tokens.reduceMotion !== true"):
            self.assertIn(term, tray_main)
        monitor = (tray / "MonitorModule.qml").read_text(encoding="utf-8")
        for term in ("style.motionSpatial", "motionEaseOut", "enabled: cell.transitionDuration > 0"):
            self.assertIn(term, monitor)
        for name in ("SystemAppletTile.qml", "SniTile.qml"):
            tile = (tray / name).read_text(encoding="utf-8")
            self.assertIn("motionFast", tile)
            self.assertIn("opacity: tile.attention ? 1 : 0", tile)
        tray_tile = (tray / "SniTile.qml").read_text(encoding="utf-8")
        self.assertIn("iconReveal", tray_tile)

        show_desktop = (
            PLASMOIDS / "org.darkforest.topbar.showdesktop/contents/ui/main.qml"
        ).read_text(encoding="utf-8")
        self.assertIn("tokens.motionEaseOut", show_desktop)

        center_tests = (REPO / "tests/topbar/center/CenterRefinementTests.qml").read_text(encoding="utf-8")
        for term in (
            "test_03_motion_tokens_and_reduced_motion",
            "test_04_weather_refresh_does_not_animate_unchanged_data",
            "test_05_clock_time_updates_stable_date_motion",
            "reduceMotion = true",
        ):
            self.assertIn(term, center_tests)
        for term in (
            "cancelMonthTransition",
            "contentRevealAnimation.stop()",
            "contentRevealAnimation.stop();",
            "trackRevealAnimation.stop();",
            "overflowRevealAnimation.stop();",
        ):
            source_bundle = "\n".join(
                path.read_text(encoding="utf-8")
                for path in sorted(PLASMA.rglob("*.qml"))
            )
            self.assertIn(term, source_bundle)
        self.assertIn("onHasActiveWindowChanged", active_indicator)
        self.assertIn("onHasSessionChanged", media)
        active_tests = (REPO / "tests/topbar/activewindow/ActiveWindowTests.qml").read_text(encoding="utf-8")
        self.assertIn("test_08_active_window_motion_and_reduced_motion", active_tests)
        topbar_doc = TOPBAR_DOC.read_text(encoding="utf-8")
        for term in (
            "Cohesive motion and transition system (2026-12-31)",
            "motionFast",
            "motionContent",
            "motionSpatial",
            "motionProgress",
            "Qt.styleHints.accessibility.motionPreference",
            "20261230T233322Z-13e2709a",
            "d9ac312974e8bfaa42e80159a22bf73b6a3ec0969564ee3300b2bc19c3751d3a",
            "d52c01a52f7bfffb4379558bea84525c36421b6e86c1156f891b87993d9007a9",
            "45/45",
            "Deliberately non-animated updates",
        ):
            self.assertIn(term, topbar_doc)

    def test_no_forbidden_private_runtime_or_generated_content(self):
        forbidden = {
            "personal absolute path": re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+"),
            "transient harness path": re.compile("/tmp/" + "opencode"),
            "containment identifier": re.compile(r"\[Containments\]\[\d+\]"),
            "applet identifier": re.compile(r"\[Applets\]\[\d+\]"),
            "applet order with identifiers": re.compile(r"^\s*AppletOrder\s*=\s*\d", re.M),
            "activity UUID": re.compile(
                r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
            ),
            "screen mapping assignment": re.compile(r"^\s*screenMapping\s*=", re.M),
            "runtime activity assignment": re.compile(r"^\s*activityId\s*=", re.M),
            "screen mapping section": re.compile(r"^\s*\[ScreenMapping\]", re.M),
            "runtime geometry state": re.compile(r"^\s*(?:ItemGeometries|positions|changedPositions|lastResolution)\s*=", re.M),
        }
        coordinate_assign = re.compile(r"weather(?:Latitude|Longitude)\s*=\s*([^\s`\"',;)\]]*)")
        label_assign = re.compile(r"weatherLocationName\s*=\s*([^\n`\"';]*)")

        for path in repo_text_files():
            if path.suffix in {".pyc"}:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for label, pattern in forbidden.items():
                for match in pattern.finditer(text):
                    if (
                        label == "activity UUID"
                        and match.group(0).lower() == "00000000-0000-0000-0000-000000000000"
                    ):
                        continue
                    self.fail(f"forbidden {label} in {path}: {match.group(0)!r}")
            if path.suffix in {".md", ".xml", ".ini", ".conf", ".json"}:
                for match in coordinate_assign.finditer(text):
                    value = match.group(1).strip().strip("'\"")
                    self.assertIn(value, {"", "00.000"}, f"private weather coordinate in {path}")
                for match in label_assign.finditer(text):
                    value = match.group(1).strip().strip("'\"")
                    self.assertIn(value, {"", "Your label"}, f"private weather label in {path}")

    def test_governance_docs_present_and_import_not_deployed(self):
        self.assertTrue(BASELINE_DOC.is_file())
        self.assertTrue(TOPBAR_DOC.is_file())
        license_text = (REPO / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 NeonMC23", license_text)
        self.assertIn("Permission is hereby granted, free of charge", license_text)
        self.assertTrue((REPO / "tools/desksetup").is_dir(), "global CLI package missing")
        self.assertTrue((REPO / "docs/cli.md").is_file(), "global CLI documentation missing")
        self.assertIn("docs/cli.md", (REPO / "README.md").read_text(encoding="utf-8"))
        self.assertFalse((REPO / "scripts").exists(), "ad-hoc deployment scripts are not allowed")
        self.assertIn("/build/", (REPO / ".gitignore").read_text(encoding="utf-8").splitlines())
        import_doc = TOPBAR_DOC.read_text(encoding="utf-8")
        self.assertIn("tests/topbar/static/test_topbar_sources.py", import_doc)
        self.assertIn("themes/dark-forest/plasma/", import_doc)

    def test_topbar_lifecycle_and_manual_acceptance_documentation(self):
        lifecycle_doc = (REPO / "docs/topbar-lifecycle.md").read_text(encoding="utf-8")
        topbar_doc = TOPBAR_DOC.read_text(encoding="utf-8")
        licensing_doc = (REPO / "docs/topbar-licensing.md").read_text(encoding="utf-8")
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        migration_doc = (REPO / "docs/migration.md").read_text(encoding="utf-8")
        required_lifecycle_terms = (
            "Manual visual acceptance (user-confirmed)",
            "manual acceptance evidence only",
            "not produced by an automated test",
            "Launcher → Workspaces → Active Window Indicator",
            "MONOL → MPRIS → Clock / Date → Weather",
            "lifecycle.py build",
            "lifecycle.py validate",
            "lifecycle.py status",
            "lifecycle.py install",
            "lifecycle.py update",
            "lifecycle.py backup",
            "lifecycle.py verify",
            "lifecycle.py restore",
            "lifecycle.py recover",
            "Automatic panel editing is intentionally",
        )
        for term in required_lifecycle_terms:
            self.assertIn(term, lifecycle_doc)
        stale_claims = (
            "live Plasma environment remains unchanged pending",
            "live Plasma environment has not been deployed",
            "deployment has not been executed",
            "not installed or enabled in the live panel by this repository milestone",
            "Installation, deployment, backup/restore commands, layout application, "
            "and live Plasma changes are not implemented",
            "with no DeskSetup CLI/deployment scripts yet",
        )
        for text, label in (
            (topbar_doc, "docs/topbar.md"),
            (lifecycle_doc, "docs/topbar-lifecycle.md"),
            (readme, "README.md"),
        ):
            for stale in stale_claims:
                self.assertNotIn(
                    stale, text, f"stale documentation claim in {label}: {stale}"
                )
        self.assertIn("docs/topbar-lifecycle.md", readme)
        self.assertIn("Top Bar-specific lifecycle tooling", readme)
        self.assertIn("five applets", readme)
        self.assertIn("docs/topbar-lifecycle.md", topbar_doc)
        self.assertIn("manual acceptance record", topbar_doc)
        self.assertIn("all five applets", topbar_doc)
        self.assertNotIn("future deployment prefix", topbar_doc)
        staging_section = topbar_doc.split("build/topbar-stage/", 1)[1].split(
            "`STAGE_MANIFEST.json` records", 1
        )[0]
        for applet in ("center", "tray", "workspaces", "showdesktop", "activewindow"):
            self.assertIn(f"org.darkforest.topbar.{applet}/", staging_section)
        self.assertIn("docs/topbar-lifecycle.md", migration_doc)
        self.assertIn("Top Bar applets", migration_doc)
        self.assertIn("Five applet `metadata.json` files", licensing_doc)
        self.assertIn("All five applet metadata files", licensing_doc)
        self.assertNotIn("four applet", topbar_doc.lower())
        for stale in (
            "Four applet `metadata.json` files now declare",
            "All four applet metadata files declare MIT",
        ):
            self.assertNotIn(stale, licensing_doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
