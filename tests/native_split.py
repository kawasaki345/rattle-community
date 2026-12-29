"""Check the Stage 0 name-table equalities with a freshly built Linux AnTT."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("ANTT_BIN_DIR", ROOT / "antt/target/debug")).resolve()
STAGE = ROOT / "rattle/reference/stage0"


class SplitTests(unittest.TestCase):
    def test_split_equalities(self):
        with tempfile.TemporaryDirectory() as cache:
            run = subprocess.run(
                [BIN / "antt", "report", "--no-cache", "--step-limit", "400000000000",
                 "--memory-limit", "256GiB", "--process-memory", "3072MiB", "src/Split.antt"],
                cwd=STAGE, env={**os.environ, "ANTT_CACHE_DIR": cache},
                stdout=subprocess.PIPE, timeout=900,
            )
        self.assertEqual(run.returncode, 0, "Stage 0 split report failed")
        doc = json.loads(run.stdout)
        self.assertEqual(doc["module"], "RattleStage0.Split")
        self.assertEqual(doc["verdict"], "accepted")
        self.assertIsNone(doc["stopped"])
        self.assertEqual(doc["caught"], [])
        self.assertIs(doc["elaborated_this_run"], True)
        self.assertEqual(doc["reused_declarations"], 0)
        self.assertEqual(doc["holes"], {"declarations": 0, "goals": 0})
        trust = doc["trust"]
        self.assertEqual(trust["assumed"], [])
        self.assertEqual(trust["on_trust"], [])
        self.assertEqual(trust["on_trust_elsewhere"], 0)
        self.assertCountEqual(trust["native_extensions"], ["nat", "char", "string"])

        # A successful check of the remaining module would miss a deleted lemma.
        for name in ("join_tables", "join_five", "join_six", "join_first_parts", "join_seven",
                     "join_third_parts", "join_fourth_left_parts", "join_ten"):
            with self.subTest(name=name):
                matches = [d for d in doc["declarations"] if d["name"] == name]
                self.assertEqual(len(matches), 1)
                decl = matches[0]
                self.assertEqual(decl["status"], "admitted")
                self.assertIs(decl["kernel_checked"], True)
                self.assertIs(decl["reused"], False)
                self.assertIs(decl["assumed"], False)
                self.assertEqual(decl["depends_on_holes"], [])
                self.assertEqual(decl["depends_on_unadmitted"], [])


if __name__ == "__main__":
    unittest.main()
