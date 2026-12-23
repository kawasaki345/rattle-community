import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from app import doctor


class DoctorTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", Path(doctor.__file__), *args],
            env={**os.environ, "PATH": ""}, capture_output=True, text=True, timeout=15,
        )

    def test_inventory(self):
        run = self.cli()
        self.assertEqual(run.returncode, 0, run.stderr)
        data = json.loads(run.stdout)
        self.assertEqual(data["schema"], 1)
        self.assertEqual(data["pins"], {"rust": "nightly-2026-08-15", "bazel": "9.3.1"})
        self.assertFalse(data["tools_found"]["cargo"])
        self.assertIsNone(data["revision"])
        self.assertGreaterEqual(data["free_disk_gib"], 0)

    def test_missing_tools_in_strict_mode(self):
        run = self.cli("--strict")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn("cargo", json.loads(run.stdout)["missing"])

    def test_invalid_argument(self):
        run = self.cli("--install")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")


if __name__ == "__main__":
    unittest.main()
