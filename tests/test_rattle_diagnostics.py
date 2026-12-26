"""Rattle main compiler diagnostics. No compiler needed."""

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
UNRESOLVED = FIRST.replace("private message", "nothing named `Name` is in scope")
SUGGESTION = "note: you may mean `private::Name` or `another::Name`\n"
SINGLE = FIRST + "\nfound 1 error\n"
EXPECTED = {"count": 1, "diagnostics": [{"line": 7, "column": 3}]}

IMPORT_ERROR = """\
error: `map` is not in scope
 --> main.rt:1:36
  |
1 | fn main() -> u8 ensures { result ≡ map } { 7 }
  |                                    ^^^
"""
IMPORT_ADVICE = "    import it by `from std.List use map`, which source puts in `ghost { .. };`\n"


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
        report = UNRESOLVED + macro * 2 + NOTE + move + SUGGESTION + value + "\n" + SECOND
        report += "\nfound 2 errors\n"
        self.assertEqual(parse(report), {
            "count": 2, "diagnostics": [{"line": 7, "column": 3}, {"line": 31, "column": 1}]
        })
        self.assertEqual(parse(SINGLE.replace("\n", "\r\n")), EXPECTED)
        self.assertEqual(parse(SINGLE.replace("αβsecret", "αβ").replace("^^^^^^", "^")), EXPECTED)

    def test_excerpt_byte_budget(self):
        # Each preceding newline costs at least one byte. The excerpt itself is UTF-8.
        last = 2**32

        def report(line, body, note):
            indent = " " * len(str(line))
            lead = FIRST + "note: the borrow is at" if note else "error: example\n" + indent + "-->"
            return (f"{lead} example.rt:{line}:1\n{indent} |\n"
                    f"{line} | {body}\n{indent} | ^\n\nfound 1 error\n")

        for note in (False, True):
            for line, body in ((last, ""), (last - 1, "a"), (last - 2, "\u03b1")):
                with self.subTest(note=note, line=line, body=body):
                    expected = EXPECTED if note else {"count": 1, "diagnostics": [{"line": line, "column": 1}]}
                    self.assertEqual(parse(report(line, body, note)), expected)
            for line, body in ((last + 1, ""), (last, "a"), (last - 1, "\u03b1")):
                with self.subTest(note=note, line=line, body=body), self.assertRaises(ValueError):
                    parse(report(line, body, note))

    def test_import_suggestions(self):
        fixture = ROOT / "rattle/tests/errors/bindings/unimported.stderr"
        self.assertEqual(parse(fixture.read_text(encoding="utf-8")), {
            "count": 4, "diagnostics": [{"line": n, "column": 13} for n in range(11, 15)]
        })
        three = SUGGESTION.rstrip("\n") + " or `third::Name`\n"
        self.assertEqual(parse(UNRESOLVED + three + "\nfound 1 error\n"), EXPECTED)

    def test_long_import_path(self):
        report = UNRESOLVED + SUGGESTION + "\nfound 1 error\n"
        prefix = "a::" * 100_000
        self.assertEqual(parse(report.replace("private::", prefix)), EXPECTED)
        with self.assertRaises(ValueError):
            parse(report.replace("private::", prefix + "b:c::"))

    def test_reject_inconsistent_import_suggestions(self):
        block = UNRESOLVED + SUGGESTION
        for bad in (
            FIRST + SUGGESTION,
            block.replace("nothing named", "no macro named"),
            block.replace("in scope", "in scope here"),
            block.replace("another::Name", "another::Other"),
            block.replace("Name", "name"),
            block.replace("Name", "\u0391lpha"),
            block.rstrip("\n") + " or `third::Name` or `fourth::Name`\n",
            block.replace("another::", "private::"),
            block.replace("private::", "::"),
            block.replace("private::", "a:b::"),
            block.replace("private::", "a:::b::"),
            block.replace("private::", "private::::"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad + "\nfound 1 error\n")

    def test_missing_contract_imports(self):
        expected = {"count": 1, "diagnostics": [{"line": 1, "column": 36}]}
        for name, module in (
            ("map", "std.List"), ("get_elem?", "native.List"), ("replicate", "native.List"),
            ("set", "native.List"), ("none", "std.Option"), ("some", "std.Option"),
            ("suc", "Prim.Native.Nat"),
        ):
            with self.subTest(name=name):
                error = IMPORT_ERROR.replace("map", name).replace("^^^", "^" * len(name))
                advice = IMPORT_ADVICE.replace("std.List", module).replace("map", name)
                self.assertEqual(parse(error + "\nfound 1 error\n"), expected)
                self.assertEqual(parse(error + advice + "\nfound 1 error\n"), expected)

    def test_option_import_spelling_suggestions(self):
        expected = {"count": 1, "diagnostics": [{"line": 1, "column": 36}]}
        for name, suggestion, other in (("none", "None", "Some"), ("some", "Some", "None")):
            error = IMPORT_ERROR.replace("map", name).replace("^^^", "^^^^")
            advice = IMPORT_ADVICE.replace("std.List use map", f"std.Option use {name}")
            suffix = f"; did you mean `{suggestion}`?"
            report = error.replace("scope", "scope" + suffix) + advice + "\nfound 1 error\n"
            with self.subTest(name=name):
                self.assertEqual(parse(report), expected)
            for bad in (report.replace(suggestion, name), report.replace(suggestion, suggestion.upper()),
                        report.replace(suggestion, other), report.replace(suffix, suffix * 2),
                        report.replace(f"use {name}", f"use {other.lower()}")):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    parse(bad)

    def test_reject_malformed_import_advice(self):
        error, advice = IMPORT_ERROR, IMPORT_ADVICE
        for bad in (
            error.replace("map", "set") + advice.replace("std.List use map", "native.List use replicate"),
            error + advice.replace("std.List", "native.List"),
            (error + advice).replace("map", "bad"),
            error.replace("error: ", "error: extra ") + advice,
            error.replace("scope", "scope here") + advice,
            error.replace("scope", "scope; did you mean `Map`?") + advice,
            error + advice[1:], error + " " + advice,
            error + advice.replace("import it by", "import by"),
            error + advice.replace("..", "extra"),
            error + advice * 2, error + advice + "    extra\n",
            error + NOTE + advice, error + advice + NOTE,
            error + SUGGESTION + advice, error + advice + SUGGESTION,
            error.replace(" -->", advice + " -->"),
            FIRST + advice,
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad + "\nfound 1 error\n")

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
                parse(UNRESOLVED + extra + "\nfound 1 error\n")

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
