#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-isolated tests for theme composition, apply, rollback, and restore."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
THEMES_TEST_DIR = Path(__file__).resolve().parent
if str(THEMES_TEST_DIR) not in sys.path:
    sys.path.insert(0, str(THEMES_TEST_DIR))

from theme_test_support import (  # noqa: E402
    DOLPHIN_RESOURCE,
    GHOSTTY_RESOURCE,
    KDE_APPEARANCE_RESOURCE,
    KDE_PLASMA_RESOURCE,
    TOPBAR_INVENTORY,
    TOPBAR_SOURCE,
    domain_ref,
    make_registry,
    make_roots,
    read_transition,
    write_theme,
)
from tools.desksetup.theme_manager import ThemeManager  # noqa: E402
from tools.desksetup.themes import ThemeError, load_theme, load_theme_definitions  # noqa: E402


class ThemeTransitionTests(unittest.TestCase):
    maxDiff = None

    def make_manager(
        self,
        themes_root: Path,
        *,
        only: tuple[str, ...] | None = None,
        events: list[tuple] | None = None,
        faults: dict[str, dict] | None = None,
        repo_root: Path | None = None,
    ) -> ThemeManager:
        return ThemeManager(
            make_registry(only=only, events=events, faults=faults),
            themes_root=themes_root,
            repo_root=repo_root or REPO,
        )

    def test_01_theme_definition_validation_and_dark_forest_composition(self):
        themes = load_theme_definitions()
        self.assertEqual([theme.id for theme in themes], ["dark-forest"])
        dark = load_theme("dark-forest")
        self.assertEqual(
            [ref.id for ref in dark.domains],
            [
                "kde-appearance",
                "kde-plasma",
                "topbar",
                "dock",
                "dolphin",
                "ghostty",
            ],
        )
        by_id = {ref.id: ref for ref in dark.domains}
        self.assertEqual(by_id["kde-appearance"].resource_dir, (REPO / KDE_APPEARANCE_RESOURCE).resolve())
        self.assertEqual(by_id["kde-plasma"].resource_dir, (REPO / KDE_PLASMA_RESOURCE).resolve())
        self.assertEqual(by_id["dolphin"].resource_dir, (REPO / DOLPHIN_RESOURCE).resolve())
        self.assertEqual(by_id["ghostty"].resource_dir, (REPO / GHOSTTY_RESOURCE).resolve())
        self.assertEqual(by_id["topbar"].source_dir, (REPO / TOPBAR_SOURCE).resolve())
        self.assertEqual(by_id["topbar"].inventory, (REPO / TOPBAR_INVENTORY).resolve())
        self.assertEqual(by_id["dock"].resource_dir, (REPO / "configurations/dock/resources").resolve())
        raw = json.loads((REPO / "themes/dark-forest/theme.json").read_text(encoding="utf-8"))
        self.assertIn("domains", raw)
        self.assertEqual(len(raw["domains"]), 6)
        self.assertNotIn("/home/", json.dumps(raw))
        self.assertNotIn("activityId", json.dumps(raw))

        with tempfile.TemporaryDirectory(prefix="theme-def-errors-") as tmp:
            base = Path(tmp)
            # Missing domains list.
            write_theme(base / "a", "bad-theme", "Bad", [])
            with self.assertRaises(ThemeError):
                load_theme_definitions(base / "a", repo_root=REPO)
            # Duplicate domain entry.
            write_theme(
                base / "b",
                "dup-theme",
                "Dup",
                [domain_ref("kde-plasma"), domain_ref("kde-plasma")],
            )
            with self.assertRaises(ThemeError):
                load_theme_definitions(base / "b", repo_root=REPO)
            # Unsafe or unsupported paths/options.
            write_theme(
                base / "c",
                "unsafe-theme",
                "Unsafe",
                [{"id": "kde-plasma", "resourceDir": "../../outside"}],
            )
            with self.assertRaises(ThemeError):
                load_theme_definitions(base / "c", repo_root=REPO)
            write_theme(
                base / "d",
                "opt-theme",
                "Opt",
                [{"id": "kde-plasma", "unexpected": "value"}],
            )
            with self.assertRaises(ThemeError):
                load_theme_definitions(base / "d", repo_root=REPO)
            # Identifier must match directory name.
            directory = base / "e" / "mismatch"
            directory.mkdir(parents=True)
            (directory / "theme.json").write_text(
                json.dumps({"id": "other", "name": "Mismatch", "domains": [domain_ref("kde-plasma")]}),
                encoding="utf-8",
            )
            with self.assertRaises(ThemeError):
                load_theme_definitions(base / "e", repo_root=REPO)

            roots = make_roots(base / "runtime")
            valid_themes = base / "valid-themes"
            write_theme(valid_themes, "valid", "Valid", [domain_ref("kde-plasma")])
            manager = self.make_manager(valid_themes)
            unknown = manager.plan_theme("missing-theme", roots)
            self.assertEqual(unknown["status"], "blocked")
            self.assertIn("unknown theme", unknown["error"])
            # Unknown domain in a valid-looking theme is rejected at composition time.
            themes = base / "unknown-domain-themes"
            write_theme(
                themes,
                "unknown-domains",
                "Unknown Domain",
                [{"id": "not-a-domain"}],
            )
            manager2 = self.make_manager(themes)
            plan = manager2.plan_theme("unknown-domains", roots)
            self.assertEqual(plan["status"], "blocked")
            self.assertIn("unknown domain", plan["error"])
            self.assertFalse((base / "runtime" / "state root with spaces").exists())

    def test_02_deterministic_order_conflicts_and_unmanaged_identification(self):
        with tempfile.TemporaryDirectory(prefix="theme-order-") as tmp:
            base = Path(tmp)
            events: list[tuple] = []
            themes = base / "themes"
            write_theme(
                themes,
                "ordered",
                "Ordered Theme",
                [domain_ref("kde-plasma"), domain_ref("dolphin")],
            )
            roots = make_roots(base / "runtime")
            manager = self.make_manager(themes, events=events)

            # Unmanaged conflicting key and file must block before any target changes.
            config = roots.config_root
            config.mkdir(parents=True)
            kwinrc = config / "kwinrc"
            kwin_original = b"[Plugins]\nglideEnabled=true\nCustomKey=keep\n"
            kwinrc.write_bytes(kwin_original)
            os.chmod(kwinrc, 0o640)
            dolphin_qss = config / "dolphin/forest.qss"
            dolphin_qss.parent.mkdir(parents=True)
            qss_original = b"/* custom user qss */\n"
            dolphin_qss.write_bytes(qss_original)
            os.chmod(dolphin_qss, 0o600)
            share = roots.target_root
            share.mkdir(parents=True)
            unmanaged_topbar_like = share / "icons/hicolor/scalable/apps/dark-forest-dolphin.svg"
            unmanaged_topbar_like.parent.mkdir(parents=True)
            unmanaged_topbar_like.write_bytes(b"custom icon\n")

            plan = manager.plan_theme("ordered", roots)
            self.assertEqual(plan["status"], "conflicts")
            self.assertEqual(plan["order"], ["kde-plasma", "dolphin"])
            self.assertEqual([item["id"] for item in plan["domains"]], ["kde-plasma", "dolphin"])
            conflict_domains = {item["domain"] for item in plan["conflicts"]}
            self.assertIn("kde-plasma", conflict_domains)
            self.assertIn("dolphin", conflict_domains)
            self.assertTrue(plan["requiresAdoption"])
            unmanaged_paths = {item["path"] for item in plan["unmanagedResources"]}
            self.assertIn("kwinrc [Plugins] glideEnabled", unmanaged_paths)
            self.assertIn("dolphin/forest.qss", unmanaged_paths)
            # Planning/build staging is read-only for target/config/state records.
            self.assertEqual(kwinrc.read_bytes(), kwin_original)
            self.assertEqual(dolphin_qss.read_bytes(), qss_original)
            self.assertEqual(unmanaged_topbar_like.read_bytes(), b"custom icon\n")
            self.assertFalse((roots.state_root / "theme-manager/state.json").exists())
            self.assertFalse((roots.state_root / "theme-manager/transitions").exists())

            blocked = manager.apply_theme("ordered", roots)
            self.assertFalse(blocked["ok"])
            self.assertEqual(blocked["status"], "conflict")
            self.assertTrue(blocked["requiresAdoption"])
            self.assertEqual(kwinrc.read_bytes(), kwin_original)
            self.assertEqual(dolphin_qss.read_bytes(), qss_original)
            self.assertEqual(kwinrc.stat().st_mode & 0o777, 0o640)
            self.assertEqual(dolphin_qss.stat().st_mode & 0o777, 0o600)
            self.assertFalse((roots.state_root / "theme-manager/state.json").exists())

            # Adopted planning still reports the unmanaged resources explicitly.
            adopted_plan = manager.plan_theme("ordered", roots, adopt_existing=True, reuse_stages=True)
            self.assertEqual(adopted_plan["status"], "ready")
            self.assertFalse(adopted_plan["conflicts"])
            self.assertIn(
                "dolphin/forest.qss",
                {item["path"] for item in adopted_plan["unmanagedResources"]},
            )

    def test_03_clean_apply_snapshot_verification_and_one_way_restore(self):
        with tempfile.TemporaryDirectory(prefix="theme-clean-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(
                themes,
                "clean-theme",
                "Clean Theme",
                [domain_ref("kde-appearance"), domain_ref("kde-plasma"), domain_ref("dolphin")],
            )
            roots = make_roots(base / "runtime")
            roots.target_root.mkdir(parents=True)
            unrelated = roots.target_root / "unrelated-file.txt"
            unrelated.write_bytes(b"leave me\n")
            manager = self.make_manager(themes)

            applied = manager.apply_theme("clean-theme", roots)
            self.assertTrue(applied["ok"], applied)
            self.assertEqual(applied["status"], "applied")
            self.assertEqual(applied["activeTheme"], "clean-theme")
            self.assertIsNone(applied["previousActiveTheme"])
            transition_id = applied["transitionId"]
            transition = read_transition(roots, transition_id)
            self.assertEqual(transition["status"], "applied")
            self.assertEqual(transition["order"], ["kde-appearance", "kde-plasma", "dolphin"])
            self.assertEqual(transition["previousActiveTheme"], None)
            self.assertTrue((Path(transition["recoveryPoint"]) / "TRANSITION.json").is_file())
            self.assertEqual(transition["contentDigest"], manager._transition_digest(transition))
            for record in transition["domains"]:
                self.assertTrue(Path(record["backupDir"]).is_dir())
                self.assertTrue(record["applied"])
                self.assertTrue(record["verified"])
                self.assertTrue(record["backup"]["contentDigest"])
                # Initial clean state: every pre-change entry was absent.
                manifest_path = Path(record["backupDir"]) / "BACKUP_MANIFEST.json"
                backup_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                self.assertTrue(
                    all(not entry["existed"] for entry in backup_manifest["entries"])
                )

            # Files, settings, and modes are applied.
            color_scheme = roots.target_root / "color-schemes/Forest.colors"
            self.assertTrue(color_scheme.is_file())
            self.assertEqual(color_scheme.stat().st_mode & 0o777, 0o644)
            self.assertEqual(
                (roots.config_root / "kdeglobals").read_text(encoding="utf-8").count(
                    "ColorScheme=Forest"
                ),
                1,
            )
            self.assertIn(
                "ButtonsOnRight=IAX",
                (roots.config_root / "kwinrc").read_text(encoding="utf-8"),
            )
            self.assertTrue((roots.config_root / "dolphin/forest.qss").is_file())
            self.assertTrue((roots.config_root / "dolphinrc").is_file())
            active = manager.theme_status(roots)
            self.assertEqual(active["activeTheme"], "clean-theme")
            self.assertTrue(active["restoreAvailable"])
            self.assertEqual(active["restorableTransition"]["transitionId"], transition_id)

            preview = manager.restore_previous(roots, dry_run=True)
            self.assertTrue(preview["ok"])
            self.assertEqual(preview["status"], "would-restore")
            self.assertEqual(
                preview["order"], ["dolphin", "kde-plasma", "kde-appearance"]
            )
            # Dry-run restore changed nothing.
            self.assertTrue(color_scheme.is_file())
            self.assertEqual(manager.theme_status(roots)["activeTheme"], "clean-theme")

            restored = manager.restore_previous(roots)
            self.assertTrue(restored["ok"], restored)
            self.assertEqual(restored["status"], "restored")
            self.assertIsNone(restored["activeTheme"])
            self.assertEqual(restored["domains"][0]["id"], "dolphin")
            self.assertEqual(restored["domains"][-1]["id"], "kde-appearance")
            self.assertFalse(color_scheme.exists())
            self.assertFalse((roots.config_root / "kdeglobals").exists())
            self.assertFalse((roots.config_root / "kwinrc").exists())
            self.assertFalse((roots.config_root / "dolphinrc").exists())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            self.assertFalse((roots.state_root / "kde-appearance/installation.json").exists())
            self.assertFalse((roots.state_root / "kde-plasma/installation.json").exists())
            self.assertFalse((roots.state_root / "dolphin/installation.json").exists())
            self.assertEqual(unrelated.read_bytes(), b"leave me\n")
            after = manager.theme_status(roots)
            self.assertIsNone(after["activeTheme"])
            self.assertFalse(after["restoreAvailable"])
            stored = read_transition(roots, transition_id)
            self.assertEqual(stored["status"], "restored")
            self.assertTrue(stored["restoreVerified"])
            self.assertTrue((Path(stored["recoveryPoint"]) / "TRANSITION.json").is_file())

            # One-way return: repeated restore does not toggle back to the theme.
            again = manager.restore_previous(roots)
            self.assertTrue(again["ok"])
            self.assertEqual(again["status"], "nothing-to-restore")
            self.assertFalse(color_scheme.exists())

    def test_04_adoption_preserves_bytes_modes_keys_and_unrelated_data(self):
        with tempfile.TemporaryDirectory(prefix="theme-adopt-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "adopt-theme", "Adopt Theme", [domain_ref("kde-appearance")])
            roots = make_roots(base / "runtime")
            managed_color = roots.target_root / "color-schemes/Forest.colors"
            managed_color.parent.mkdir(parents=True)
            original_color = b"[General]\nName=Custom\n"
            managed_color.write_bytes(original_color)
            os.chmod(managed_color, 0o640)
            managed_dir = roots.target_root / "aurorae/themes/DarkForest"
            managed_dir.mkdir(parents=True)
            unrelated = managed_dir / "user-note.txt"
            unrelated.write_bytes(b"keep this unmanaged note\n")
            os.chmod(unrelated, 0o604)
            config = roots.config_root
            config.mkdir(parents=True)
            kdeglobals = config / "kdeglobals"
            original_globals = (
                b"[General]\nColorScheme=Other\nCustomKey=keep\n"
                b"[Other]\nUnrelated=value\n"
            )
            kdeglobals.write_bytes(original_globals)
            os.chmod(kdeglobals, 0o600)
            kcminputrc = config / "kcminputrc"
            original_mouse = b"[Mouse]\ncursorTheme=OtherCursors\ncursorSize=32\n"
            kcminputrc.write_bytes(original_mouse)
            os.chmod(kcminputrc, 0o640)
            kwinrc = config / "kwinrc"
            kwinrc.write_text("[Other]\nKeepMe=yes\n", encoding="utf-8")

            manager = self.make_manager(themes)
            applied = manager.apply_theme("adopt-theme", roots, adopt_existing=True)
            self.assertTrue(applied["ok"], applied)
            self.assertEqual(applied["status"], "applied")
            self.assertIn(b"ColorScheme=Forest", kdeglobals.read_bytes())
            self.assertIn(b"CustomKey=keep", kdeglobals.read_bytes())
            self.assertIn(b"[Other]\nUnrelated=value", kdeglobals.read_bytes())
            kwin_applied = kwinrc.read_text(encoding="utf-8")
            self.assertIn("[Other]\nKeepMe=yes\n", kwin_applied)
            self.assertIn("library=org.kde.kwin.aurorae.v2", kwin_applied)
            self.assertIn("theme=__aurorae__svg__DarkForest", kwin_applied)
            # The adopted target had no explicit manifest mode, so its existing
            # mode is preserved during apply and restoration.
            self.assertEqual(managed_color.stat().st_mode & 0o777, 0o640)
            self.assertEqual(unrelated.read_bytes(), b"keep this unmanaged note\n")
            self.assertEqual(unrelated.stat().st_mode & 0o777, 0o604)
            transition = read_transition(roots, applied["transitionId"])
            record = transition["domains"][0]
            backup_manifest = json.loads(
                (Path(record["backupDir"]) / "BACKUP_MANIFEST.json").read_text(encoding="utf-8")
            )
            by_id = {entry["id"]: entry for entry in backup_manifest["entries"]}
            self.assertEqual(by_id["color-schemes/Forest.colors"]["mode"], "0640")
            self.assertEqual(by_id["kdeglobals [General] ColorScheme"]["value"], "Other")
            self.assertEqual(by_id["kcminputrc [Mouse] cursorTheme"]["value"], "OtherCursors")
            self.assertTrue(by_id["aurorae/themes/DarkForest/close.svg"]["existed"] is False)

            restored = manager.restore_previous(roots)
            self.assertTrue(restored["ok"], restored)
            self.assertEqual(managed_color.read_bytes(), original_color)
            self.assertEqual(managed_color.stat().st_mode & 0o777, 0o640)
            self.assertEqual(kdeglobals.read_bytes(), original_globals)
            self.assertEqual(kdeglobals.stat().st_mode & 0o777, 0o600)
            self.assertEqual(kcminputrc.read_bytes(), original_mouse)
            self.assertEqual(kcminputrc.stat().st_mode & 0o777, 0o640)
            self.assertEqual(kwinrc.read_text(encoding="utf-8"), "[Other]\nKeepMe=yes\n")
            self.assertTrue(unrelated.is_file())
            self.assertEqual(unrelated.read_bytes(), b"keep this unmanaged note\n")
            self.assertFalse((managed_dir / "close.svg").exists())
            self.assertFalse((roots.state_root / "kde-appearance/installation.json").exists())

    def test_05_apply_failure_rolls_back_all_domains(self):
        with tempfile.TemporaryDirectory(prefix="theme-fail-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(
                themes,
                "fail-theme",
                "Fail Theme",
                [domain_ref("kde-plasma"), domain_ref("dolphin")],
            )
            roots = make_roots(base / "runtime")
            events: list[tuple] = []
            manager = self.make_manager(
                themes,
                only=("kde-plasma", "dolphin"),
                events=events,
                faults={
                    "dolphin": {
                        "fail_command": "install",
                        "fail_after": True,
                        "message": "injected dolphin install failure",
                    }
                },
            )
            result = manager.apply_theme("fail-theme", roots)
            self.assertFalse(result["ok"])
            self.assertEqual(result["status"], "rolled-back")
            self.assertEqual(result["activeTheme"], None)
            self.assertIn("injected dolphin install failure", result["error"])
            self.assertTrue(result["rollback"]["ok"])
            self.assertEqual(
                [item["id"] for item in result["rollback"]["domains"]],
                ["dolphin", "kde-plasma"],
            )
            self.assertFalse((roots.config_root / "kwinrc").exists())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            self.assertFalse((roots.config_root / "dolphinrc").exists())
            self.assertFalse((roots.state_root / "kde-plasma/installation.json").exists())
            self.assertFalse((roots.state_root / "dolphin/installation.json").exists())
            transition = read_transition(roots, result["transitionId"])
            self.assertEqual(transition["status"], "rolled-back")
            self.assertTrue(Path(transition["recoveryPoint"]).is_dir())
            status = manager.theme_status(roots)
            self.assertIsNone(status["activeTheme"])
            self.assertFalse(status["restoreAvailable"])
            again = manager.restore_previous(roots)
            self.assertTrue(again["ok"])
            self.assertEqual(again["status"], "nothing-to-restore")

    def test_06_interrupted_apply_recovery_and_pending_guard(self):
        with tempfile.TemporaryDirectory(prefix="theme-crash-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(
                themes,
                "crash-theme",
                "Crash Theme",
                [domain_ref("kde-plasma"), domain_ref("dolphin")],
            )
            roots = make_roots(base / "runtime")
            events: list[tuple] = []
            manager = self.make_manager(
                themes,
                only=("kde-plasma", "dolphin"),
                events=events,
                faults={
                    "dolphin": {
                        "fail_command": "install",
                        "fail_after": False,
                        "exception_class": SystemExit,
                    }
                },
            )
            # Hard-interruption simulation: SystemExit escapes without automatic rollback.
            with self.assertRaises(SystemExit):
                manager.apply_theme("crash-theme", roots)
            # First domain was applied before the interruption; second was not.
            self.assertTrue((roots.config_root / "kwinrc").exists())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            state_path = roots.state_root / "theme-manager/state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            pending_id = state["pendingTransitionId"]
            self.assertTrue(pending_id)
            transition = read_transition(roots, pending_id)
            self.assertEqual(transition["status"], "applying")
            self.assertEqual(transition["domains"][0]["status"], "applied")
            self.assertEqual(transition["domains"][1]["status"], "pending")

            # A new theme cannot start while recovery is pending.
            other_themes = base / "other-themes"
            write_theme(other_themes, "other", "Other", [domain_ref("kde-plasma")])
            manager_other = self.make_manager(other_themes)
            blocked = manager_other.plan_theme("other", roots)
            self.assertEqual(blocked["status"], "pending-recovery")
            self.assertIn("restore previous state", blocked["error"])

            recovered = manager.restore_previous(roots)
            self.assertTrue(recovered["ok"], recovered)
            self.assertEqual(recovered["status"], "reverted")
            self.assertIsNone(recovered["activeTheme"])
            self.assertFalse((roots.config_root / "kwinrc").exists())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            self.assertFalse(state_path.exists() and json.loads(state_path.read_text(encoding="utf-8")).get("pendingTransitionId"))
            stored = read_transition(roots, pending_id)
            self.assertEqual(stored["status"], "reverted")
            self.assertTrue((Path(stored["recoveryPoint"]) / "TRANSITION.json").is_file())
            self.assertEqual(manager.theme_status(roots)["restoreAvailable"], False)
            again = manager.restore_previous(roots)
            self.assertTrue(again["ok"])
            self.assertEqual(again["status"], "nothing-to-restore")

    def test_07_restore_failure_is_incomplete_and_retry_resumes(self):
        with tempfile.TemporaryDirectory(prefix="theme-restore-fail-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(
                themes,
                "retry-theme",
                "Retry Theme",
                [domain_ref("kde-plasma"), domain_ref("dolphin")],
            )
            roots = make_roots(base / "runtime")
            events: list[tuple] = []
            manager = self.make_manager(
                themes,
                only=("kde-plasma", "dolphin"),
                events=events,
                faults={
                    "dolphin": {
                        "fail_command": "restore",
                        "failures": 1,
                        "message": "injected dolphin restore failure",
                    }
                },
            )
            applied = manager.apply_theme("retry-theme", roots)
            self.assertTrue(applied["ok"], applied)
            transition_id = applied["transitionId"]
            first = manager.restore_previous(roots)
            self.assertFalse(first["ok"])
            self.assertEqual(first["status"], "restore-failed")
            self.assertEqual(first.get("exitCode"), 1)
            self.assertIn("restoration is incomplete", first["error"])
            self.assertIn("injected dolphin restore failure", first["error"])
            self.assertTrue(Path(first["recoveryPoint"]).is_dir())
            by_id = {item["id"]: item for item in first["domains"]}
            self.assertEqual(by_id["dolphin"]["status"], "failed")
            self.assertTrue((roots.config_root / "dolphin/forest.qss").exists())
            # kde-plasma was attempted too, but active state remains the applied theme
            # until restoration is fully verified.
            self.assertEqual(manager.theme_status(roots)["activeTheme"], "retry-theme")
            failed_transition = read_transition(roots, transition_id)
            self.assertEqual(failed_transition["status"], "restore-failed")
            self.assertEqual(failed_transition["contentDigest"], manager._transition_digest(failed_transition))
            state = json.loads(
                (roots.state_root / "theme-manager/state.json").read_text(encoding="utf-8")
            )
            self.assertEqual(state["pendingTransitionId"], transition_id)

            second = manager.restore_previous(roots)
            self.assertTrue(second["ok"], second)
            self.assertEqual(second["status"], "restored")
            self.assertIsNone(second["activeTheme"])
            self.assertFalse((roots.config_root / "kwinrc").exists())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            stored = read_transition(roots, transition_id)
            self.assertEqual(stored["status"], "restored")
            self.assertTrue(stored["restoreVerified"])
            self.assertEqual(manager.theme_status(roots)["restoreAvailable"], False)
            third = manager.restore_previous(roots)
            self.assertTrue(third["ok"])
            self.assertEqual(third["status"], "nothing-to-restore")

    def test_08_snapshot_tamper_blocks_restore_and_preserves_evidence(self):
        with tempfile.TemporaryDirectory(prefix="theme-tamper-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "tamper-theme", "Tamper Theme", [domain_ref("kde-plasma")])
            roots = make_roots(base / "runtime")
            manager = self.make_manager(themes)
            applied = manager.apply_theme("tamper-theme", roots)
            self.assertTrue(applied["ok"])
            transition = read_transition(roots, applied["transitionId"])
            record = transition["domains"][0]
            backup_dir = Path(record["backupDir"])
            manifest = json.loads(
                (backup_dir / "BACKUP_MANIFEST.json").read_text(encoding="utf-8")
            )
            payload_rel = None
            for entry in manifest["entries"]:
                if entry["kind"] == "file" and entry["existed"] and (backup_dir / "payload" / entry["path"]).is_file():
                    payload_rel = entry["path"]
                    break
            # A clean pre-state has no payload files; tamper the manifest instead.
            if payload_rel is None:
                manifest["label"] = "tampered"
                (backup_dir / "BACKUP_MANIFEST.json").write_text(
                    json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
                )
            else:
                payload = backup_dir / "payload" / payload_rel
                payload.write_bytes(payload.read_bytes() + b"tamper\n")
            kwinrc_before = (roots.config_root / "kwinrc").read_bytes()
            result = manager.restore_previous(roots)
            self.assertFalse(result["ok"])
            self.assertEqual(result["status"], "restore-unavailable")
            self.assertIn("recovery point verification failed", result["error"])
            self.assertEqual((roots.config_root / "kwinrc").read_bytes(), kwinrc_before)
            self.assertEqual(manager.theme_status(roots)["activeTheme"], "tamper-theme")
            self.assertTrue(Path(transition["recoveryPoint"]).is_dir())
            self.assertEqual(read_transition(roots, applied["transitionId"])["status"], "applied")

    def test_09_theme_isolation_order_and_one_way_semantics(self):
        with tempfile.TemporaryDirectory(prefix="theme-isolation-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "alpha", "Alpha", [domain_ref("kde-plasma")])
            write_theme(
                themes,
                "beta",
                "Beta",
                [domain_ref("dolphin"), domain_ref("kde-plasma")],
            )
            roots = make_roots(base / "runtime")
            events: list[tuple] = []
            manager = self.make_manager(
                themes,
                only=("kde-plasma", "dolphin"),
                events=events,
            )
            alpha = manager.apply_theme("alpha", roots)
            self.assertTrue(alpha["ok"], alpha)
            self.assertEqual(manager.theme_status(roots)["activeTheme"], "alpha")
            self.assertTrue((roots.config_root / "kwinrc").is_file())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            self.assertFalse((roots.state_root / "dolphin/installation.json").exists())

            events.clear()
            plan = manager.plan_theme("beta", roots)
            self.assertEqual(plan["status"], "ready")
            self.assertEqual(plan["order"], ["dolphin", "kde-plasma"])
            beta = manager.apply_theme("beta", roots, reuse_stages=True)
            self.assertTrue(beta["ok"], beta)
            self.assertEqual(beta["previousActiveTheme"], "alpha")
            self.assertEqual(manager.theme_status(roots)["activeTheme"], "beta")
            self.assertTrue((roots.config_root / "dolphin/forest.qss").is_file())
            snapshot_ids = [domain for domain, cmd, _, _ in events if cmd == "snapshot"]
            self.assertEqual(snapshot_ids, ["dolphin", "kde-plasma"])
            transition = read_transition(roots, beta["transitionId"])
            self.assertEqual(transition["order"], ["dolphin", "kde-plasma"])
            old_alpha = read_transition(roots, alpha["transitionId"])
            self.assertEqual(old_alpha["status"], "superseded")
            self.assertEqual(old_alpha["supersededBy"], beta["transitionId"])

            restored = manager.restore_previous(roots)
            self.assertTrue(restored["ok"], restored)
            self.assertEqual(restored["status"], "restored")
            self.assertEqual(restored["activeTheme"], "alpha")
            self.assertEqual(
                [item["id"] for item in restored["domains"]], ["kde-plasma", "dolphin"]
            )
            # Returns to state before beta: alpha's kde-plasma remains, dolphin removed.
            self.assertTrue((roots.config_root / "kwinrc").is_file())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            self.assertFalse((roots.state_root / "dolphin/installation.json").exists())
            status = manager.theme_status(roots)
            self.assertEqual(status["activeTheme"], "alpha")
            self.assertFalse(status["restoreAvailable"])
            # One-way: no recursive restore to pre-alpha state.
            again = manager.restore_previous(roots)
            self.assertTrue(again["ok"])
            self.assertEqual(again["status"], "nothing-to-restore")
            self.assertTrue((roots.config_root / "kwinrc").is_file())

    def test_10_theme_resource_override_and_real_topbar_ghostty_roundtrip(self):
        with tempfile.TemporaryDirectory(prefix="theme-resource-") as tmp:
            base = Path(tmp)
            repo_copy = base / "repo-copy"
            resource_dir = repo_copy / "resources/override/kde-plasma"
            shutil.copytree(REPO / KDE_PLASMA_RESOURCE, resource_dir)
            themes = repo_copy / "themes"
            write_theme(
                themes,
                "override",
                "Override",
                [{"id": "kde-plasma", "resourceDir": "resources/override/kde-plasma"}],
            )
            roots = make_roots(base / "runtime")
            manager = ThemeManager(
                make_registry(only=("kde-plasma",)),
                themes_root=themes,
                repo_root=repo_copy,
            )
            applied = manager.apply_theme("override", roots)
            self.assertTrue(applied["ok"], applied)
            applied_kwinrc = (roots.config_root / "kwinrc").read_text(encoding="utf-8")
            self.assertIn("glideEnabled=false", applied_kwinrc)
            self.assertIn("scaleEnabled=true", applied_kwinrc)
            self.assertIn("magiclampEnabled=false", applied_kwinrc)
            self.assertIn("darkforestgeometryEnabled=true", applied_kwinrc)
            self.assertIn("Duration=200", applied_kwinrc)
            self.assertIn("CloseDuration=180", applied_kwinrc)
            self.assertIn("InScale=0.94", applied_kwinrc)
            self.assertIn("OutScale=0.975", applied_kwinrc)
            self.assertIn("Duration=220", applied_kwinrc)
            effect_file = (
                roots.target_root
                / "kwin/effects/darkforestgeometry/contents/code/main.js"
            )
            self.assertTrue(effect_file.is_file())
            scale_file = roots.target_root / "kwin/effects/scale/contents/code/main.js"
            self.assertTrue(scale_file.is_file())
            self.assertTrue((roots.target_root / "kwin/effects/scale/LICENSE").is_file())
            self.assertIn("QEasingCurve.OutQuad", scale_file.read_text(encoding="utf-8"))
            restored = manager.restore_previous(roots)
            self.assertTrue(restored["ok"], restored)
            self.assertFalse((roots.config_root / "kwinrc").exists())
            self.assertFalse(effect_file.exists())
            self.assertFalse(scale_file.exists())
            self.assertFalse((roots.target_root / "kwin/effects/scale/LICENSE").exists())

            # Real Top Bar + Ghostty adapter round-trip with isolated roots.
            theme_dir2 = base / "real-themes"
            domains = [domain_ref("topbar")]
            ghostty_available = shutil.which("ghostty") is not None
            if ghostty_available:
                domains.append(domain_ref("ghostty"))
            write_theme(theme_dir2, "real", "Real", domains)
            roots2 = make_roots(base / "runtime2")
            manager2 = self.make_manager(
                theme_dir2, only=("topbar", "ghostty") if ghostty_available else ("topbar",)
            )
            plan2 = manager2.plan_theme("real", roots2)
            self.assertEqual(plan2["status"], "ready", plan2.get("error"))
            applied2 = manager2.apply_theme("real", roots2, reuse_stages=True)
            self.assertTrue(applied2["ok"], applied2)
            self.assertTrue(
                (roots2.target_root / "plasma/topbar/TopBarStyle.qml").is_file()
            )
            if ghostty_available:
                self.assertTrue((roots2.config_root / "ghostty/config").is_file())
            restored2 = manager2.restore_previous(roots2)
            self.assertTrue(restored2["ok"], restored2)
            self.assertFalse((roots2.target_root / "plasma/topbar/TopBarStyle.qml").exists())
            self.assertFalse((roots2.state_root / "topbar/installation.json").exists())
            if ghostty_available:
                self.assertFalse((roots2.config_root / "ghostty/config").exists())

    def test_11_public_manifest_privacy_and_portability_boundaries(self):
        forbidden = {
            "personal path": r"/(?:home|Users)/[A-Za-z0-9._-]+",
            "opencode temp": "/tmp/" + "opencode",
            "containment id": r"\[Containments\]\[\d+\]",
            "applet id": r"\[Applets\]\[\d+\]",
            "uuid": r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
            "weather coordinate": r"weather(?:Latitude|Longitude)\s*=\s*-?\d",
        }
        import re

        theme_files = list((REPO / "themes").rglob("*.json"))
        self.assertTrue(theme_files)
        for path in theme_files:
            text = path.read_text(encoding="utf-8")
            if path.name == "metadata.json":
                continue  # applet metadata checked by Top Bar tests
            for label, pattern in forbidden.items():
                self.assertIsNone(
                    re.search(pattern, text),
                    f"forbidden {label} in {path}",
                )
        dark = (REPO / "themes/dark-forest/theme.json").read_text(encoding="utf-8")
        for token in (
            "kde-appearance",
            "kde-plasma",
            "topbar",
            "dock",
            "dolphin",
            "ghostty",
            "resources",
        ):
            self.assertIn(token, dark)
        self.assertNotIn("gtk", dark.lower())
        self.assertNotIn("weather", dark.lower())

    def test_14_interrupted_restore_resumes_safely(self):
        with tempfile.TemporaryDirectory(prefix="theme-restore-interrupt-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(
                themes,
                "interrupt-restore",
                "Interrupt Restore",
                [domain_ref("kde-plasma"), domain_ref("dolphin")],
            )
            roots = make_roots(base / "runtime")
            events: list[tuple] = []
            manager = self.make_manager(
                themes,
                only=("kde-plasma", "dolphin"),
                events=events,
                faults={
                    "dolphin": {
                        "fail_command": "restore",
                        "failures": 1,
                        "exception_class": SystemExit,
                    }
                },
            )
            applied = manager.apply_theme("interrupt-restore", roots)
            self.assertTrue(applied["ok"], applied)
            transition_id = applied["transitionId"]
            with self.assertRaises(SystemExit):
                manager.restore_previous(roots)
            transition = read_transition(roots, transition_id)
            self.assertEqual(transition["status"], "restoring")
            state_path = roots.state_root / "theme-manager/state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(state["pendingTransitionId"], transition_id)
            self.assertEqual(state["activeTheme"], "interrupt-restore")
            self.assertTrue((roots.config_root / "kwinrc").is_file())
            self.assertTrue((roots.config_root / "dolphin/forest.qss").is_file())

            resumed = manager.restore_previous(roots)
            self.assertTrue(resumed["ok"], resumed)
            self.assertEqual(resumed["status"], "restored")
            self.assertIsNone(resumed["activeTheme"])
            self.assertFalse((roots.config_root / "kwinrc").exists())
            self.assertFalse((roots.config_root / "dolphin/forest.qss").exists())
            stored = read_transition(roots, transition_id)
            self.assertEqual(stored["status"], "restored")
            self.assertTrue(stored["restoreVerified"])
            again = manager.restore_previous(roots)
            self.assertTrue(again["ok"])
            self.assertEqual(again["status"], "nothing-to-restore")


    def test_15_already_active_reapplication_is_noop_and_drift_repairs(self):
        with tempfile.TemporaryDirectory(prefix="theme-active-noop-") as tmp:
            base = Path(tmp)
            themes = base / "themes"
            write_theme(themes, "stable", "Stable", [domain_ref("kde-plasma")])
            roots = make_roots(base / "runtime")
            events: list[tuple] = []
            manager = self.make_manager(
                themes, only=("kde-plasma",), events=events
            )
            first = manager.apply_theme("stable", roots)
            self.assertTrue(first["ok"], first)
            self.assertEqual(first["status"], "applied")
            transition_id = first["transitionId"]
            state_file = roots.state_root / "theme-manager/state.json"
            state_before = state_file.read_bytes()
            transitions_dir = roots.state_root / "theme-manager/transitions"
            transitions_before = sorted(path.name for path in transitions_dir.iterdir())
            kwinrc = roots.config_root / "kwinrc"
            kwin_before = kwinrc.read_bytes()
            kwin_stat_before = kwinrc.stat()

            events.clear()
            plan = manager.plan_theme("stable", roots, reuse_stages=True)
            self.assertEqual(plan["status"], "already-active")
            self.assertTrue(plan["alreadyActive"])
            self.assertFalse(plan["canApply"])
            self.assertEqual(plan["activeTheme"], "stable")
            for domain in plan["domains"]:
                self.assertFalse(domain["updateRequired"])

            again = manager.apply_theme("stable", roots, reuse_stages=True)
            self.assertTrue(again["ok"], again)
            self.assertEqual(again["status"], "already-active")
            self.assertEqual(again["activeTheme"], "stable")
            self.assertEqual(again["previousActiveTheme"], "stable")
            self.assertIsNone(again.get("transitionId"))
            self.assertIsNone(again["recoveryPoint"])
            self.assertIsNone(again["changes"])
            self.assertIn("already active and verified", again["message"])
            destructive = [
                event
                for event in events
                if event[1] == "snapshot"
                or (event[1] in {"install", "update"} and not event[2])
            ]
            self.assertEqual(destructive, [])
            self.assertEqual(state_file.read_bytes(), state_before)
            self.assertEqual(kwinrc.read_bytes(), kwin_before)
            self.assertEqual(kwinrc.stat().st_ino, kwin_stat_before.st_ino)
            self.assertEqual(kwinrc.stat().st_mtime_ns, kwin_stat_before.st_mtime_ns)
            self.assertEqual(
                sorted(path.name for path in transitions_dir.iterdir()), transitions_before
            )
            self.assertEqual(read_transition(roots, transition_id)["status"], "applied")
            stored_state = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(stored_state["restorableTransitionId"], transition_id)

            # Drift is not "already active": it repairs with a new coherent
            # recovery point while preserving the same active theme identity.
            kwinrc.write_text("[Plugins]\nglideEnabled=false\n", encoding="utf-8")
            drift_plan = manager.plan_theme("stable", roots, reuse_stages=True)
            self.assertEqual(drift_plan["status"], "ready")
            self.assertFalse(drift_plan["alreadyActive"])
            self.assertTrue(drift_plan["canApply"])
            events.clear()
            repaired = manager.apply_theme("stable", roots, reuse_stages=True)
            self.assertTrue(repaired["ok"], repaired)
            self.assertEqual(repaired["status"], "applied")
            self.assertEqual(repaired["activeTheme"], "stable")
            self.assertEqual(repaired["previousActiveTheme"], "stable")
            self.assertTrue(Path(repaired["recoveryPoint"]).is_dir())
            repaired_kwinrc = kwinrc.read_text(encoding="utf-8")
            self.assertIn("glideEnabled=false", repaired_kwinrc)
            self.assertIn("scaleEnabled=true", repaired_kwinrc)
            self.assertTrue(any(event[1] == "snapshot" for event in events))
            self.assertEqual(
                len(list(transitions_dir.glob("*/TRANSITION.json"))),
                len(transitions_before) + 1,
            )


if __name__ == "__main__":
    unittest.main()
