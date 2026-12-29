"""Check saved assembly survey rounds without invoking a compiler."""

from itertools import islice
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_survey import _suffixes, check_survey


ROOT = Path(__file__).resolve().parents[1]
CODE = b"code 1 2 3 0 data\n"
FILES = {
    "new": b"",
    "SurveyRuntime.lines": b"needs alpha\nneeds Z\n",
    "SurveyMain.lines": b"needs alpha\n",
    "statics": b"9\n10\n",
    "SurveyStatics.lines": b"needs static_item 9\nneeds static_item 10\n",
    "_1000_aa": b"Z\nalpha\n",
    "_1000_ab": b"static_item 10\nstatic_item 9\n",
    "Survey_1000_aa.lines": CODE + b"needs shared\n",
    "Survey_1000_ab.lines": b"needs shared\nneeds Z\n",
    "_1001_aa": b"shared\n",
    "Survey_1001_aa.lines": b"needs alpha\n",
    "seen": b"Z\nalpha\nshared\nstatic_item 10\nstatic_item 9\n",
}


class SurveyTests(unittest.TestCase):
    def fixture(self, files):
        tmp = TemporaryDirectory(prefix="private survey ")
        self.addCleanup(tmp.cleanup)
        work = Path(tmp.name)
        for name, data in files.items():
            (work / name).write_bytes(data)
        return work

    def reject(self, files):
        work = self.fixture(files)
        with self.assertRaises((ValueError, OSError)):
            check_survey(work)

    def test_suffix_growth_and_binary_order(self):
        suffixes = list(islice(_suffixes(), 1327))
        self.assertEqual(suffixes[649:652], ["yz", "zaaa", "zaab"])
        self.assertEqual(suffixes[-2:], ["zazz", "zbaa"])
        requests = b"x\nx \xff\n\x80\n"
        work = self.fixture({"SurveyMain.lines": b"needs \x80\nneeds x \xff\nneeds x\n",
                             "SurveyRuntime.lines": b"", "_1000_aa": requests,
                             "Survey_1000_aa.lines": b"", "seen": requests, "new": b""})
        self.assertEqual(check_survey(work)["requests"], 3)

    def test_batch_boundaries_do_not_change_the_round_digest(self):
        work = self.fixture(FILES)
        report = check_survey(work)
        self.assertRegex(report["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(report, {"schema": 1, "status": "complete", "rounds": 2,
                                  "batches": 3, "requests": 5, "sha256": report["sha256"]})
        self.assertEqual({p.name: p.read_bytes() for p in work.iterdir()}, FILES)
        merged = FILES.copy()
        for prefix, ext in (("", ""), ("Survey", ".lines")):
            merged[prefix + "_1000_aa" + ext] += merged.pop(prefix + "_1000_ab" + ext)
        self.assertEqual(check_survey(self.fixture(merged)), {**report, "batches": 2})
        # Same requests and final seen, different response order.
        merged["Survey_1000_aa.lines"] = b"needs shared\nneeds shared\nneeds Z\n" + CODE
        self.assertNotEqual(check_survey(self.fixture(merged))["sha256"], report["sha256"])

    def test_empty_responses_and_no_requests(self):
        files = {"new": b"", "SurveyRuntime.lines": b"", "SurveyMain.lines": CODE, "seen": b""}
        for optional in ({}, {"statics": b"", "SurveyStatics.lines": b""}):
            result = check_survey(self.fixture({**files, **optional}))
            self.assertEqual([result[k] for k in ("rounds", "batches", "requests")], [0, 0, 0])
        empty = {**FILES, "Survey_1001_aa.lines": b""}
        self.assertEqual(check_survey(self.fixture(empty))["requests"], 5)

    def test_missing_or_unexpected_files_and_gaps(self):
        for name in FILES:
            with self.subTest(missing=name):
                self.reject({k: v for k, v in FILES.items() if k != name})
        for name in ("_1000_ac", "Survey_1000_ac.lines"):
            with self.subTest(extra=name):
                self.reject({**FILES, name: b""})
        self.reject({**FILES, "_1002_aa": b"alpha\n", "Survey_1002_aa.lines": b""})
        for old, new in (("1000_ab", "1000_ac"), ("1001_aa", "1002_aa"), ("1000_aa", "01000_aa")):
            with self.subTest(gap=new):
                self.reject({k.replace(old, new): v for k, v in FILES.items()})
        # An empty first batch is invalid even when the combined rows still match.
        self.reject({**FILES, "_1000_aa": b"", "_1000_ab": FILES["_1000_aa"] + FILES["_1000_ab"]})

    def test_requests_and_statics_must_match_in_order(self):
        for name, data in (
            ("_1000_aa", b"alpha\nZ\n"), ("_1000_aa", b"Z\nalpha\nalpha\n"),
            ("_1000_ab", b"static_item 9\n"), ("_1001_aa", b"Z\nshared\n"),
            ("new", b"alpha\n"), ("statics", b"10\n9\n"), ("SurveyStatics.lines", b"needs static_item 9\n"),
            ("seen", FILES["seen"].replace(b"shared\n", b"")),
            ("seen", FILES["seen"] + b"z\n"),
            ("seen", FILES["seen"].replace(b"Z\nalpha", b"alpha\nZ")),
        ):
            with self.subTest(name=name, data=data):
                self.reject({**FILES, name: data})

    def test_row_framing_and_empty_need(self):
        for name in ("SurveyMain.lines", "_1000_aa", "Survey_1000_aa.lines", "seen", "statics"):
            for ending in (b"", b"\r\n", b"\0\n", b"\n\n"):
                with self.subTest(name=name, ending=ending):
                    self.reject({**FILES, name: FILES[name][:-1] + ending})
        for row in (b"needs \n", b"unknown private\n"):
            self.reject({**FILES, "Survey_1001_aa.lines": row})

    def test_linked_files_are_not_standalone_evidence(self):
        work = self.fixture(FILES)
        for name in ("statics", "new", "_1000_ab", "Survey_1001_aa.lines", "seen"):
            source = work / name
            target = source.rename(work / "other")
            try:
                source.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("cannot create a local symlink")
            with self.subTest(name=name), self.assertRaises((ValueError, OSError)):
                check_survey(work)
            source.unlink()
            target.rename(source)

    def test_cli_reports_only_the_result(self):
        work = self.fixture(FILES)
        expected = check_survey(work)
        for status in (0, 2):
            if status:
                (work / "seen").unlink()
                (work / "seen").mkdir()
                expected = {"schema": 1, "status": "invalid"}
            result = subprocess.run([sys.executable, "-B", "-m", "app.bootstrap_survey", work],
                                    cwd=ROOT, capture_output=True, timeout=15)
            self.assertEqual((result.returncode, result.stderr), (status, b""))
            self.assertEqual(json.loads(result.stdout), expected)
