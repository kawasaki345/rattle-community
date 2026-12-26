"""Synthetic Rattle main compiler diagnostics. No compiler needed."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from app.rattle_diagnostics import parse


ROOT = Path(__file__).resolve().parents[1]
FIRST = """\
error: private message
 --> hidden path/example.rt:7:3
  |
7 | αβsecret
  |   ^^^^^^
"""
SECOND = """\
error: another error
  --> second.rs:31:1
   |
31 |\x20
   | ^
"""
NOTE = """\
note: the borrow is at hidden path/example.rt:5:1
  |
5 | private source
  | ^^^^^^^
"""
SUGGESTION = "note: you may mean `private::Name` or `another::Name`\n"
SINGLE = FIRST + "\nfound 1 error\n"
EXPECTED = {"count": 1, "diagnostics": [{"line": 7, "column": 3}]}


class RattleDiagnosticsTests(unittest.TestCase):
    def test_upstream_golden_locations(self):
        # Run the adapter across the public corpus even on hosts without a compiler.
        errors = ROOT / "rattle/tests/errors"
        goldens = sorted(errors.rglob("*.stderr"))
        self.assertEqual(len(goldens), 286)
        positions = 0
        for path in goldens:
            name = path.relative_to(errors).as_posix()
            with self.subTest(fixture=name):
                text = path.read_bytes().decode("utf-8")
                if name in ("modules/missing_module.stderr", "modules/repeated_module.stderr"):
                    with self.assertRaises(ValueError):
                        parse(text)
                    continue
                expected = [
                    {"line": int(line), "column": int(column)}
                    for line, column in re.findall(r"^ +--> .+:(\d+):(\d+)\r?$", text, re.MULTILINE)
                ]
                self.assertTrue(expected)
                self.assertEqual(parse(text), {"count": len(expected), "diagnostics": expected})
                positions += len(expected)
        self.assertEqual(positions, 999)

    def test_unicode_columns_eof_and_notes(self):
        macro = NOTE.replace("the borrow is", "in the macro call")
        move = NOTE.replace("borrow", "move")
        value = NOTE.replace("borrow", "value")
        report = FIRST + macro * 2 + NOTE + move + SUGGESTION + value + "\n" + SECOND
        report += "\nfound 2 errors\n"
        self.assertEqual(parse(report), {
            "count": 2, "diagnostics": [{"line": 7, "column": 3}, {"line": 31, "column": 1}]
        })
        self.assertEqual(parse(SINGLE.replace("\n", "\r\n")), EXPECTED)
        self.assertEqual(parse(SINGLE.replace("αβsecret", "αβ").replace("^^^^^^", "^")), EXPECTED)

    def test_no_guessing_from_source_or_repeated_positions(self):
        source = FIRST.replace("αβsecret", " --> hidden.rt:11:13 error: found 5 errors")
        text = (source + "\n") * 100 + "found 100 errors\n"
        self.assertEqual(parse(text), {"count": 100, "diagnostics": EXPECTED["diagnostics"] * 100})
        with self.assertRaises(ValueError):
            parse(text.replace("100 errors", "101 errors"))
        with self.assertRaises(ValueError):
            parse(source + "\n" + text.replace("100 errors", "101 errors"))

    def test_require_one_complete_report(self):
        for bad in (None, b"", "", "found 0 errors\n", FIRST, SINGLE[:-1], SINGLE + "\n",
                    "error: load failed\n", "extra\n" + SINGLE, SINGLE * 2,
                    FIRST + "found 1 error\n", SINGLE.replace("1 error", "1 errors"),
                    SINGLE.replace("1 error", "2 errors"), SINGLE.replace("1 error", "01 error"),
                    SINGLE.replace("private message", " "), SINGLE.replace("α", "\x1b"),
                    SINGLE.replace("α", "\x00"), SINGLE.replace("α", "\r"),
                    SINGLE.replace("\n", "\r\n", 1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad)

    def test_invalid_location_or_excerpt(self):
        for old, new in (("7:3", "0:3"), ("7:3", "7:0"), ("7:3", "07:3"),
                         ("7:3", "7:３"), ("7:3", "7:4294967296"),
                         ("hidden path/example.rt", ""), ("example.rt", "x:1:2:example.rt"),
                         (" -->", "-->"), ("7 |", "8 |"), ("  |\n", ""),
                         ("  ^^^^^^", " ^^^^^^"), ("^^^^^^", "^^^^^^^"),
                         ("^^^^^^", ""), ("^^^^^^", "^ ^"), ("αβsecret", "")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                parse(SINGLE.replace(old, new))

    def test_reject_ambiguous_or_truncated_notes(self):
        for extra in (NOTE + NOTE, SUGGESTION * 2, SUGGESTION + NOTE, NOTE.splitlines(True)[0],
                      "note: invented\n", "note: you may mean `unfinished\n",
                      NOTE.replace("5:1", "5:2"), FIRST.split("\n", 1)[1]):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                parse(FIRST + extra + "\nfound 1 error\n")

    def test_cli_redacts_success_and_failure(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", "-m", "app.rattle_diagnostics", *args],
                                  cwd=ROOT, capture_output=True, timeout=15)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "hidden.stderr"
            path.write_bytes(SINGLE.encode())
            success = run(path)
            self.assertEqual((success.returncode, success.stderr), (0, b""))
            self.assertEqual(json.loads(success.stdout), EXPECTED)
            # A complete report at the byte limit is valid. One more byte must fail.
            padding = b"x" * (8 * 1024 * 1024 - len(SINGLE.encode()))
            valid = SINGLE.encode().replace(b"message", b"message" + padding)
            path.write_bytes(valid)
            self.assertEqual(json.loads(run(path).stdout), EXPECTED)
            for bad in (b"\xff", FIRST.encode(), valid.replace(b"message", b"messages")):
                path.write_bytes(bad)
                self.assert_rejected(run(path))
            for args in ((), (path, "hidden"), (directory,), (path.with_name("missing"),)):
                self.assert_rejected(run(*args))

    def assert_rejected(self, result):
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertEqual(json.loads(result.stderr), {"error": "invalid compiler diagnostics"})
