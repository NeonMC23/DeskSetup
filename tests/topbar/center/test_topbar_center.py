#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Repository-only runner for Top Bar center refinement QML tests."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
QML_TEST = REPO / "tests/topbar/center/CenterRefinementTests.qml"
RUNNER_CANDIDATES = (
    "/usr/lib/qt6/bin/qmltestrunner",
    "/usr/lib/qt6/bin/qmltestrunner6",
)


def find_runner() -> str | None:
    for candidate in RUNNER_CANDIDATES:
        if Path(candidate).is_file() and os.access(candidate, os.X_OK):
            return candidate
    for name in ("qmltestrunner", "qmltestrunner6"):
        path = shutil.which(name)
        if path:
            return path
    return None


class TopbarCenterRefinementTests(unittest.TestCase):
    maxDiff = None

    def test_center_refinement_qml_suite(self):
        self.assertTrue(QML_TEST.is_file())
        runner = find_runner()
        if runner is None:
            self.skipTest("qmltestrunner not available")
        env = os.environ.copy()
        env["QT_QPA_PLATFORM"] = "offscreen"
        env["QT_FORCE_STDERR_LOGGING"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run(
            [runner, "-input", str(QML_TEST), "-o", "-,txt"],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        output = proc.stdout + "\n" + proc.stderr
        self.assertEqual(proc.returncode, 0, output[-4000:])
        self.assertNotIn("FAIL:", output, output[-4000:])
        self.assertRegex(output, r"CENTER_REFINEMENT_TESTS passed=\d+ failed=0")
        totals = re.search(r"Totals:\s+(\d+) passed, (\d+) failed", output)
        self.assertIsNotNone(totals, output[-4000:])
        self.assertGreater(int(totals.group(1)), 0)
        self.assertEqual(int(totals.group(2)), 0, output[-4000:])


if __name__ == "__main__":
    unittest.main(verbosity=2)
