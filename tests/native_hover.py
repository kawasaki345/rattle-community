"""Regression tests for AnTT info on tuple, action and grouping parentheses."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ANTT = Path(os.environ.get("ANTT_BIN_DIR", ROOT / "antt/target/debug")).resolve() / "antt"
SOURCE = """\
abbrev make : {L R : Type 0} → L → R → L × R
make x y = (x, y)

abbrev nest : {L R : Type 0} → L → R → (L × R) × L
nest x y = ((x, y), x)

abbrev group : {L : Type 0} → L → L
group x = ((x))

data Bit : Type 0 where
  off : Bit

data Job : Type 0 where
  emit : Bit → Job

infixl 20 ◌>>=◌
abbrev ◌>>=◌ : Job → (Bit → Job) → Job
emit v >>= k = k v

abbrev again : Job → Job
again job = do
  emit (← job)
"""


class NativeHoverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.project = Path(temporary.name)
        (cls.project / "antt-project.json").write_text('{"name":"hover"}', encoding="utf-8")
        (cls.project / "src").mkdir()
        (cls.project / "src/Lib.antt").write_bytes(SOURCE.encode())

    def assert_hover(self, position, declared, span):
        result = subprocess.run(
            [ANTT, "info", "--no-cache", "--json", f"src/Lib.antt:{position}"],
            cwd=self.project, capture_output=True, timeout=30, check=True,
        )
        doc = json.loads(result.stdout)
        self.assertEqual(doc["caught"], [])
        self.assertEqual(doc["diagnostics"], [])
        self.assertIsNone(doc["refused"])
        hover = doc["hover"]
        self.assertEqual((hover["declared"], hover["span"]), (declared, span))

    def assert_pair(self, line, left, right, declared, span):
        # CLI columns are one-based code points. JSON spans are half-open UTF-8 bytes.
        for position in (f"{line}:{left}-{line}:{right + 1}", f"{line}:{left}", f"{line}:{right}"):
            with self.subTest(position=position):
                self.assert_hover(position, declared, span)

    def test_tuples(self):
        self.assert_pair(2, 12, 17, "L × R", [63, 69])
        self.assert_pair(5, 12, 22, "(L × R) × L", [141, 152])
        self.assert_pair(5, 13, 18, "L × R", [142, 148])

    def test_nested_action(self):
        self.assert_pair(22, 8, 14, "Bit", [432, 441])

    def test_grouping(self):
        # Ordinary grouping adds no node. Both pairs should find only x.
        self.assert_pair(8, 11, 15, "L", [206, 207])
        self.assert_pair(8, 12, 14, "L", [206, 207])

    def test_inner_names(self):
        self.assert_hover("2:13", "L", [64, 65])
        self.assert_hover("2:16", "R", [67, 68])
        self.assert_hover("22:11", "Job", [437, 440])
