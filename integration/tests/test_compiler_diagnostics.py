"""Project complete Rattle stderr onto public v1 positions without a compiler."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app.rattle_diagnostics import parse
from integration.adapters import compiler_diagnostics, exchange


ROOT = Path(__file__).resolve().parents[2]
ERRORS = ROOT / "rattle/tests/errors"
BODIES = ERRORS / "bodies.stderr"
REJECTED = '{"error": "invalid compiler diagnostics"}\n'


def diagnostic(category, line, column):
    return {"version": "v1", "category": category, "line": line, "column": column}


def block(heading, line=7, column=3):
    margin = " " * len(str(line))
    padding = " " * (column - 1)
    return (
        f"error: {heading}\n"
        f"{margin}--> hidden/module.rt:{line}:{column}\n"
        f"{margin} |\n"
        f"{line} | {padding}hiddenSource\n"
        f"{margin} | {padding}^\n"
    )


def report(*blocks):
    noun = "error" if len(blocks) == 1 else "errors"
    return "\n".join(blocks) + f"\nfound {len(blocks)} {noun}\n"


def cli(*args):
    return subprocess.run(
        [sys.executable, "-B", "-m", "integration.adapters.compiler_diagnostics", *args],
        cwd=ROOT, capture_output=True, encoding="utf-8", timeout=20,
    )


class CompilerDiagnosticTests(unittest.TestCase):
    def assert_projection(self, text, expected):
        result = compiler_diagnostics.normalize(text)
        self.assertEqual(result, expected)
        for item in result:
            exchange.validate("diagnostic", item)

    def assert_rejected(self, *args):
        result = cli(*args)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout, "unexpected partial output")
        self.assertTrue(result.stderr == REJECTED, "expected only the fixed error")

    def test_bodies_primary_errors_in_order_without_notes(self):
        expected = [
            diagnostic("parse", 7, 11), diagnostic("type", 11, 5),
            diagnostic("other", 15, 11), diagnostic("other", 23, 1),
            diagnostic("other", 25, 25), diagnostic("other", 27, 23),
        ]
        self.assert_projection(BODIES.read_text(encoding="utf-8"), expected)
        result = cli(BODIES)
        self.assertEqual(result.returncode, 0)
        self.assertFalse(result.stderr)
        self.assertEqual(json.loads(result.stdout), expected)

    def test_syntax_and_binding_fixtures(self):
        for fixture, expected in (
            ("syntax.stderr", [diagnostic("parse", 6, 18), diagnostic("parse", 10, 15)]),
            ("modules/swallowed_macro.stderr", [diagnostic("parse", 14, 5)]),
            ("tests/swallowed.stderr", [
                diagnostic("parse", 8, 1), diagnostic("other", 15, 14),
                # The two arrows after ⊤ use character columns 50 and 46 (bytes 52 and 48).
                diagnostic("other", 20, 15), diagnostic("parse", 24, 50),
                diagnostic("other", 28, 1), diagnostic("parse", 29, 46),
            ]),
            ("messages/reasons.stderr", [
                diagnostic("type", 10, 5), diagnostic("type", 14, 31),
                diagnostic("other", 18, 5), diagnostic("other", 22, 5),
            ]),
        ):
            with self.subTest(fixture=fixture):
                self.assert_projection((ERRORS / fixture).read_text(encoding="utf-8"), expected)

    def test_contract_advice_including_option_spellings(self):
        for name, module in (
            ("map", "std.List"), ("get_elem?", "native.List"), ("replicate", "native.List"),
            ("set", "native.List"), ("none", "std.Option"), ("some", "std.Option"),
            ("suc", "Prim.Native.Nat"),
        ):
            suffixes = [""]
            if name in ("none", "some"):
                suffixes.append(f"; did you mean `{name.capitalize()}`?")
            for suffix in suffixes:
                with self.subTest(name=name, suggested=bool(suffix)):
                    heading = f"`{name}` is not in scope{suffix}"
                    advice = f"    import it by `from {module} use {name}`, which source puts in `ghost {{ .. }};`\n"
                    text = report(block(heading, 1, 36) + advice)
                    self.assert_projection(text, [diagnostic("scope", 1, 36)])
                    with self.assertRaises(ValueError):
                        compiler_diagnostics.normalize(text.replace("use " + name, "use different"))

    def test_exact_compiler_headings(self):
        for heading, category in (
            ("this brace is never closed", "parse"),
            ("no token starts with this character", "parse"),
            ("a source file can't hold this character", "parse"),
            ("this name could mean more than one thing", "scope"),
            ("`shared` could mean more than one thing", "scope"),
            ("nothing named `missing` is in scope", "scope"),
            ("no macro named `missing` is in scope", "scope"),
            ("this needs a type annotation", "type"),
            ("this number doesn't fit in `u8`", "type"),
            ("this operator doesn't apply to `&[u8]`", "type"),
            ("`u8` can't be cast to `bool`", "type"),
            ("`bool` can't be dereferenced", "type"),
            ("`u8` can't be indexed", "type"),
            ("`Option<u8>` can't be called", "type"),
        ):
            with self.subTest(heading=heading):
                text = report(block(heading), block(heading + " extra"))
                self.assert_projection(text, [diagnostic(category, 7, 3), diagnostic("other", 7, 3)])

    def test_macro_fragment_headings_and_atomic_cli(self):
        missing = block("expected a macro fragment specifier after `:`, such as `expr` or `ty`", 4, 14)
        unknown = block("unknown macro fragment specifier after `:`", 12, 9)
        text = report(missing, unknown)
        expected = [diagnostic("parse", 4, 14), diagnostic("parse", 12, 9)]
        self.assert_projection(text, expected)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hidden.stderr"
            path.write_bytes(text.encode("utf-8"))
            result = cli(path)
            self.assertEqual(result.returncode, 0)
            self.assertFalse(result.stderr)
            self.assertEqual(json.loads(result.stdout), expected)

            damaged = report(missing, unknown.replace("^", ""))
            with self.assertRaises(ValueError):
                compiler_diagnostics.normalize(damaged)
            path.write_bytes(damaged.encode("utf-8"))
            self.assert_rejected(path)

    def test_unknown_and_near_miss_headings(self):
        headings = [
            "expected a macro fragment specifier after `:`",
            "expected a macro fragment specifier after `:`, such as `expr` or `ty` here",
            "unknown macro fragment specifier after :",
            "unknown macro fragment specifier after `:`: hiddenName",
            "these rules are malformed, or have an unsupported fragment",
            "unrecognized diagnostic",
            "expected a type",
            "expected the end of the body here",
            "expected :",
            "unexpected `}`",
            "this item has no `;` or braces at its end here",
            "every alternative has to bind the same names with the same `ref` and `mut` modifier",
            "shared could mean more than one thing",
            "a macro can't be called here yet",
            "this number doesn't fit in 128 bits",
            "`u8` can't be cast to bool",
            "`unknown` is not in scope",
            "nothing named x is in scope",
            "no macro named `` is in scope",
            "nothing named `a` or `b` is in scope",
            "no macro named `x is in scope",
            "comparisons can't be chained here",
            "unexpected `u8`, found `bool`",
            "expected `u8`, found `bool` extra",
            "possibly `map` is not in scope",
        ]
        text = report(*(block(h) for h in headings))
        self.assert_projection(text, [diagnostic("other", 7, 3)] * len(headings))

    def test_repeated_locations_and_redacted_cli(self):
        first = block("hiddenMessage").replace("  hiddenSource", "αβexpected `u8`, found `bool`")
        text = report(first, block("comparisons can't be chained"), first).replace("\n", "\r\n")
        expected = [diagnostic(category, 7, 3) for category in ("other", "parse", "other")]
        self.assert_projection(text, expected)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hidden.stderr"
            path.write_bytes(text.encode("utf-8"))
            result = cli(path)
            self.assertEqual(result.returncode, 0)
            self.assertFalse(result.stderr)
            self.assertEqual(json.loads(result.stdout), expected)

    def test_v1_coordinate_boundary(self):
        limit = 1_000_000
        self.assert_projection(report(block("x", limit, limit)), [diagnostic("other", limit, limit)])
        for line, column in ((limit + 1, 1), (1, limit + 1)):
            with self.subTest(line=line, column=column):
                text = report(block("first"), block("x", line, column))
                # A valid host location can exceed the v1 schema's range.
                self.assertEqual(parse(text)["diagnostics"][-1], {"line": line, "column": column})
                with self.assertRaises(ValueError):
                    compiler_diagnostics.normalize(text)

    def test_reject_invalid_or_incomplete_report(self):
        first = block("first")
        valid = report(first)
        for index, bad in enumerate((
            None, b"", "", first, "found 0 errors\n", valid[:-1], valid + valid,
            valid.replace("1 error", "2 errors"), valid.replace(":7:3", ":7:0"),
            valid.replace("hiddenSource", "\x00"), valid.replace("\n", "\r\n", 1),
            report(first, block("last").replace("^", "")),
            report(first + "note: the borrow is at hidden.rt:1:1\n"),
        )):
            with self.subTest(case=index), self.assertRaises(ValueError):
                compiler_diagnostics.normalize(bad)

    def test_cli_error_is_generic_and_atomic(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hidden.stderr"
            self.assert_rejected(path)
            self.assert_rejected(folder)
            self.assert_rejected()
            for data in (
                b"\xff", block("hiddenMessage").encode(),
                report(block("first"), block("last", 1_000_001)).encode(),
            ):
                path.write_bytes(data)
                self.assert_rejected(path)

    def test_cli_rejects_link_to_valid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.stderr"
            source.write_bytes(BODIES.read_bytes())
            link = source.with_name("link.stderr")
            try:
                link.symlink_to(source.name)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation unavailable")
            self.assert_rejected(link)
