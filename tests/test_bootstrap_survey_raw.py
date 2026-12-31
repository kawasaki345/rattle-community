"""Check retained survey answers against their requests and projected rows."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_survey import check_survey


def raw(*answers):
    return "".join(f'"{answer}" ∷ ' for answer in answers).encode() + b"[]\n"


BATCH = "Survey_1001_aa"
X, Y = "code 1 2 3 0 x", "zeros 2 4 5 0 y"
FILES = {
    "new": b"", "seen": b"private_main\nstatic_item 9\nx\ny\n",
    "SurveyMain": raw("needs private_main;"), "SurveyMain.lines": b"needs private_main\n",
    "SurveyRuntime": raw(), "SurveyRuntime.lines": b"",
    "statics": b"9\n", "SurveyStatics.lines": b"needs static_item 9\n",
    "_1000_aa": b"private_main\nstatic_item 9\n",
    "Survey_1000_aa": raw("code 5 1 1 0 private_main ;needs y;needs x;", "data 6 3 1 0 static_item 9 ;"),
    "Survey_1000_aa.lines": b"code 5 1 1 0 private_main\nneeds y\nneeds x\ndata 6 3 1 0 static_item 9\n",
    "_1001_aa": b"x\ny\n", BATCH: raw(X + " ;", Y + " ;"),
    BATCH + ".lines": f"{X}\n{Y}\n".encode(),
}


class RawSurveyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="private survey ")
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        for name, data in FILES.items():
            (self.work / name).write_bytes(data)

    def reject(self):
        self.assertEqual(check_survey(self.work)["status"], "complete")
        with self.assertRaises((ValueError, OSError)):
            check_survey(self.work, raw_results=True)

    def test_raw_checks_preserve_digest_and_exclude_static_projection(self):
        for settings in ({}, {"jobs": 2, "batch_limit": 40}):
            base = check_survey(self.work, **settings)
            self.assertEqual(check_survey(self.work, raw_results=True, **settings),
                             {**base, "schema": 3, "raw_files": 4})
        self.assertEqual({p.name: p.read_bytes() for p in self.work.iterdir()}, FILES)
        self.pair("SurveyRuntime", X, Y)
        for kind in ("stub", "missing", "constant", "local"):
            self.pair(BATCH, X.replace("code", kind), Y)
            self.assertEqual(check_survey(self.work, raw_results=True)["raw_files"], 4)

    def pair(self, name, *rows):
        # Mutate both files so projection equality alone cannot catch a bad answer.
        answers = [row + (";" if row.startswith("needs ") else " ;") for row in rows]
        (self.work / name).write_bytes(raw(*answers))
        (self.work / (name + ".lines")).write_bytes("".join(row + "\n" for row in rows).encode())

    def test_one_result_per_request_in_order(self):
        for rows in ((), (X,), (X, Y, X), (Y, X), (X, X), (X, Y + "z"),
                     (X, "needs y"), (X, "code 1 bad 3 0 y")):
            with self.subTest(rows=rows):
                self.pair(BATCH, *rows)
                self.reject()
        (self.work / BATCH).write_bytes(raw(X + " ;" + Y + " ;", ""))
        (self.work / (BATCH + ".lines")).write_bytes(FILES[BATCH + ".lines"])
        self.reject()

    def test_seed_roles_are_distinct(self):
        for rows in (("needs private_main",), ("data 1 2 3 0 x",)):
            self.pair("SurveyRuntime", *rows)
            self.reject()
        self.pair("SurveyRuntime", X, "needs private_main")
        (self.work / "SurveyRuntime").write_bytes(raw(X + " ;needs private_main;"))
        self.reject()
        self.pair("SurveyRuntime")
        self.pair("SurveyMain", "needs private_main", "needs private_main")
        self.reject()
        (self.work / "SurveyMain").write_bytes(raw("needs private_main;needs private_main;"))
        self.reject()

    def test_framing_and_exact_projection(self):
        value = FILES[BATCH]
        for bad in (value[:-1], value[:-3], value + b"\n", value + b"\0",
                    value.replace(b"\n", b"\r\n"), value[1:], value.replace("∷".encode(), b","),
                    value.replace(b" ;", b";"), value.replace(b" ;", b"  ;"),
                    value.replace(b" ;", b" "), value.replace(b"1 2", b"1 9")):
            with self.subTest(bad=bad):
                (self.work / BATCH).write_bytes(bad)
                self.reject()
        (self.work / BATCH).write_bytes(value)
        name = "Survey_1000_aa.lines"
        (self.work / name).write_bytes(FILES[name].replace(b"needs y\nneeds x", b"needs x\nneeds y"))
        self.reject()

    def test_inventory_and_missing_projection_rows(self):
        extra = self.work / "Survey_1001_ab"
        extra.write_bytes(raw())
        self.reject()
        extra.unlink()
        for name in ("SurveyMain", "SurveyRuntime", BATCH):
            (self.work / name).unlink()
            self.reject()
            (self.work / name).write_bytes(FILES[name])
        for rows in (b"", FILES[BATCH + ".lines"] + b"needs x\n"):
            (self.work / (BATCH + ".lines")).write_bytes(rows)
            self.reject()

    def test_symlink_to_matching_raw_answer_is_rejected(self):
        batch = self.work / BATCH
        saved = batch.rename(self.work / "saved")
        try:
            batch.symlink_to(saved)
        except (OSError, NotImplementedError):
            self.skipTest("cannot create a local symlink")
        self.reject()

    def test_cli_and_boolean_option(self):
        for value in (1, 0, "yes", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_survey(self.work, raw_results=value)

        def invoke(args, expected=None):
            result = subprocess.run(
                [sys.executable, "-B", "-m", "app.bootstrap_survey", self.work, *args],
                cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=15,
            )
            self.assertEqual((result.returncode, result.stderr), (0 if expected else 2, b""))
            self.assertNotIn(b"private", result.stdout)
            self.assertEqual(json.loads(result.stdout), expected or {"schema": 3, "status": "invalid"})

        flag = "--raw-results"
        plan = ("--jobs", "2", "--batch-limit", "40")
        invoke((flag,), {**check_survey(self.work), "schema": 3, "raw_files": 4})
        invoke((*plan, flag), {**check_survey(self.work, jobs=2, batch_limit=40), "schema": 3, "raw_files": 4})
        invoke((flag, flag))
        invoke((flag, *plan))
        invoke(("--jobs", "2", flag))
        (self.work / BATCH).write_bytes(b"private garbage\n")
        invoke((*plan, flag))
