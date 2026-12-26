"""Synthetic theorem goal reports for the host reader. No compiler needed."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app.goal_reports import summarize


ROOT = Path(__file__).resolve().parents[1]
LIMIT = 8 * 1024 * 1024
GOAL = {"name": "hidden_goal", "line": 98765}
GROUP = {"kind": "unanswered", "function": "hidden_fn", "goals": [GOAL]}
REPORT = {"schema": 1, "error_count": 1, "groups": [GROUP]}
MIXED = {
    "schema": 1,
    "error_count": 5,
    "groups": [
        {**GROUP, "goals": [
            GOAL, GOAL, GOAL, {"name": "macro!β", "line": None}, {"name": "second", "line": None},
        ]},
        {"kind": "tactic_failed", "function": 'hidden_λ"\\\n\x00', "goals": [
            {"name": "hidden_refusal", "line": None}, {"name": "step", "line": 1},
        ]},
        {**GROUP, "goals": []},
        GROUP,
    ],
}
EXPECTED = {
    "schema": 1, "error_count": 5, "groups": 4,
    "unanswered_listed": 6, "tactic_failed": 2, "without_line": 3,
}


def encode(report):
    return json.dumps(report, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def cli(*args):
    return subprocess.run([sys.executable, "-B", "-m", "app.goal_reports", *args],
                          cwd=ROOT, capture_output=True, timeout=15)


class GoalReportTests(unittest.TestCase):
    def test_count_listed_entries_in_any_order(self):
        reverse = [{**g, "goals": g["goals"][::-1]} for g in reversed(MIXED["groups"])]
        for groups in (MIXED["groups"], reverse):
            counts = summarize(encode({**MIXED, "groups": groups}) + b"\n")
            self.assertEqual(counts, EXPECTED)
            self.assertTrue(all(type(value) is int for value in counts.values()))

    def test_checker_errors_can_have_no_goals(self):
        for groups in ([], [{**GROUP, "goals": []}]):
            self.assertEqual(summarize(encode({**REPORT, "groups": groups})), {
                "schema": 1, "error_count": 1, "groups": len(groups),
                "unanswered_listed": 0, "tactic_failed": 0, "without_line": 0,
            })

    def test_count_past_human_cutoff(self):
        groups = [{**GROUP, "function": f"f{i}"} for i in range(101)]
        self.assertEqual(summarize(encode({"schema": 1, "error_count": 101, "groups": groups})), {
            "schema": 1, "error_count": 101, "groups": 101,
            "unanswered_listed": 101, "tactic_failed": 0, "without_line": 0,
        })
        with self.assertRaises(ValueError):
            summarize(encode({"schema": 1, "error_count": 100, "groups": groups}))

    def test_require_one_utf8_document_in_bytes(self):
        raw = encode(REPORT)
        for bad in (None, REPORT, bytearray(raw), raw.decode(), b"", raw[:-1], raw * 2,
                    raw.decode().encode("utf-16"), raw.replace(b"hidden_fn", b"\xff"),
                    b"[]", b"null", b"[" * 2000 + b"]" * 2000):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                summarize(bad)

    def test_duplicate_fields_even_after_decoding(self):
        raw = encode(REPORT)
        for key, duplicate in (
            (b'"schema"', b'"schema":1,"schema"'),
            (b'"kind"', b'"kind":"tactic_failed","kind"'),
            (b'"line"', br'"li\u006ee":null,"line"'),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                summarize(raw.replace(key, duplicate))

    def test_numeric_fields_require_positive_integers(self):
        raw = encode(REPORT)
        for field, value in ((b"schema", b"1"), (b"error_count", b"1"), (b"line", b"98765")):
            key = b'"' + field + b'":'
            for bad in (b"true", b"false", b"0", b"-1", b'"1"', b"1.0", b"1e0", b"1.5",
                        b"NaN", b"Infinity", b"-Infinity", b"1e999"):
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                    summarize(raw.replace(key + value, key + bad))

    def test_unsigned_64_bit_count_and_line(self):
        maximum = (1 << 64) - 1
        raw = encode({**REPORT, "error_count": maximum})
        boundary = raw.replace(b"98765", str(maximum).encode())
        self.assertEqual(summarize(boundary)["error_count"], maximum)
        for excess in (maximum + 1, 10**20):
            value = str(excess).encode()
            for bad in (raw.replace(str(maximum).encode(), value), raw.replace(b"98765", value)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    summarize(bad)

    def test_unicode_surrogates_in_names(self):
        raw = encode(REPORT)
        for name in (b"hidden_fn", b"hidden_goal"):
            paired = raw.replace(name, br"\ud83d\ude80")
            self.assertEqual(summarize(paired), summarize(raw))
            for lone in (br"\ud83d", br"\ude80"):
                with self.subTest(name=name, lone=lone), self.assertRaises(ValueError):
                    summarize(raw.replace(name, lone))

    def test_closed_required_records(self):
        def invalid_records(record):
            yield {**record, "extra": "hidden_value"}
            for field in record:
                yield {k: v for k, v in record.items() if k != field}

        reports = list(invalid_records(REPORT))
        groups = list(invalid_records(GROUP))
        groups.extend({**GROUP, "goals": [bad]} for bad in invalid_records(GOAL))
        reports.extend({**REPORT, "groups": [bad]} for bad in groups)
        for bad in reports:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                summarize(encode(bad))

    def test_unknown_version_kind_and_wrong_types(self):
        for bad in ({"schema": 2}, {"schema": None}, {"error_count": None},
                    {"error_count": 0, "groups": []},
                    {"groups": None}, {"groups": {}}, {"groups": [None]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                summarize(encode({**REPORT, **bad}))
        for bad in ({"kind": "unknown"}, {"function": 1}, {"goals": {}}, {"goals": [None]},
                    {"goals": [{**GOAL, "name": False}]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                summarize(encode({**REPORT, "groups": [{**GROUP, **bad}]}))

    def test_size_limit_counts_bytes_before_decoding(self):
        raw = encode(MIXED).ljust(LIMIT)
        self.assertEqual(summarize(raw), EXPECTED)
        with self.assertRaises(ValueError):
            summarize(raw + b" ")

    def test_cli_counts_and_rejects_without_echoing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample report.json"
            raw = encode(MIXED)
            for valid in (raw, raw.ljust(LIMIT)):
                path.write_bytes(valid)
                result = cli(path)
                self.assertEqual((result.returncode, result.stderr), (0, b""))
                self.assertEqual(json.loads(result.stdout), EXPECTED)
            self.assert_cli_rejected(cli(path, "extra"))
            self.assert_cli_rejected(cli(directory))
            if os.name == "posix":
                link = path.with_name("link")
                link.symlink_to(path)
                self.assert_cli_rejected(cli(link))
            for bad in (raw.replace(b"unanswered", b"hidden_kind"), raw[:-1],
                        raw.replace(b"hidden_fn", br"hidden_\ud800"),
                        raw.ljust(LIMIT + 1), b"\xffhidden_data"):
                path.write_bytes(bad)
                self.assert_cli_rejected(cli(path))
            self.assert_cli_rejected(cli(path.with_name("missing")))
            self.assert_cli_rejected(cli())

    def assert_cli_rejected(self, result):
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        for marker in (b"hidden_", b"98765", b"Traceback"):
            self.assertNotIn(marker, result.stderr)
