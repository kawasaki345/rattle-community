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

    def assert_atomic_projection(self, text, expected, damaged):
        self.assert_projection(text, expected)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hidden.stderr"
            path.write_bytes(text.encode("utf-8"))
            result = cli(path)
            self.assertEqual(result.returncode, 0)
            self.assertFalse(result.stderr)
            self.assertEqual(json.loads(result.stdout), expected)
            with self.assertRaises(ValueError):
                compiler_diagnostics.normalize(damaged)
            path.write_bytes(damaged.encode("utf-8"))
            self.assert_rejected(path)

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

    def test_slice_type_fixtures(self):
        for fixture, typed_lines, positions in (
            ("indices.stderr", {26, 27, 43, 51}, [
                (26, 15), (27, 16), (31, 16), (35, 5), (39, 5),
                (43, 6), (47, 18), (51, 8), (54, 1),
            ]),
            ("patterns.stderr", {13}, [
                (7, 11), (13, 17), (17, 14), (22, 9), (29, 27), (37, 22),
                (44, 33), (51, 24), (57, 12), (64, 9), (71, 9), (78, 41),
                (85, 9), (101, 12), (104, 49), (110, 5),
            ]),
        ):
            with self.subTest(fixture=fixture):
                expected = [diagnostic("type" if line in typed_lines else "other", line, column)
                            for line, column in positions]
                self.assert_projection((ERRORS / fixture).read_text(encoding="utf-8"), expected)

    def test_slice_type_headings_and_atomic_cli(self):
        elements = "`HiddenType<u8>` isn't an array or a slice"
        pattern = "a slice's elements can be matched one by one, or borrowed with `name @ ..`"
        size = "this has no size, so it has to be borrowed"
        text = report(block(elements, 4, 9), block(pattern, 13, 17), block(size, 26, 15))
        expected = [diagnostic("type", 4, 9), diagnostic("type", 13, 17), diagnostic("type", 26, 15)]
        self.assert_atomic_projection(text, expected, text.replace(":26:15", ":26:0"))
        nearby = (
            "`` isn't an array or a slice", "u8 isn't an array or a slice",
            "`u8` or `bool` isn't an array or a slice", elements + " here",
            pattern.replace("..", "ab"), pattern[:-1], pattern + " here",
            size[:-1], size + " here",
            "this has no size, so it has to be behind a reference, or in a type such as `Box`",
        )
        self.assert_projection(report(*(block(h) for h in nearby)), [diagnostic("other", 7, 3)] * len(nearby))

    def test_trait_requirement_fixtures(self):
        for fixture, expected in (
            ("dialect/causes.stderr", [
                diagnostic("type", 13, 12), diagnostic("type", 20, 14),
                diagnostic("type", 28, 5), diagnostic("type", 35, 5),
                diagnostic("type", 39, 5), diagnostic("other", 43, 8),
                diagnostic("type", 63, 19), diagnostic("other", 77, 5),
                diagnostic("other", 82, 5), diagnostic("other", 86, 34),
                diagnostic("other", 92, 39),
            ]),
            ("derives/drop_over_copy.stderr", [diagnostic("other", 7, 1), diagnostic("type", 9, 16)]),
            ("markers/marker_rules.stderr", [
                diagnostic("type", 37, 5), diagnostic("other", 41, 5), diagnostic("other", 60, 1),
                diagnostic("type", 93, 5), diagnostic("type", 94, 5),
            ]),
            ("bindings/projected.stderr", [
                diagnostic("type", 36, 35), diagnostic("type", 38, 44), diagnostic("type", 40, 22),
            ]),
            ("messages/unmet_arguments.stderr", [diagnostic("type", 12, 1), diagnostic("type", 14, 1)]),
        ):
            with self.subTest(fixture=fixture):
                self.assert_projection((ERRORS / fixture).read_text(encoding="utf-8"), expected)

    def test_trait_requirement_near_misses(self):
        plain = "`Box<T>` doesn't implement `Send`"
        cause = ", since `T` doesn't implement `Sync`"
        field = "the field `inner` of `Outer` doesn't implement "
        advice = "; give its type that by a derive or a bound, even if it derives `Copy`"
        bound = "a supertrait, or the bound of an associated type, needs an impl of "
        for heading in (
            plain + " here", plain[:-1], plain + cause + cause, plain + cause + " here",
            plain + ", since `T` could have two ids", plain + ", since `T` doesn't implement ``",
            "`` doesn't implement `Send`", "`T` doesn't implement ``",
            field + "`Drop`", field + "`Drop`" + advice[:-1], field + "`Drop`" + advice + " here",
            field + "`Clone`" + advice, field + "``", field + "`Clone`" + cause,
            "the field `` of `Outer` doesn't implement `Clone`",
            "the field `x` of `` doesn't implement `Drop`" + advice,
            bound + "``", bound + "Clone", bound + "`Clone` here",
            "no bound in scope has an associated type `Item`",
            "no bound in scope and no impl shows what this type needs here",
        ):
            with self.subTest(heading=heading):
                self.assert_projection(report(block(heading)), [diagnostic("other", 7, 3)])

    def test_trait_requirement_cli_privacy_and_atomicity(self):
        first = block("`HiddenType` doesn't implement `Drop`", 3, 10)
        last = block("`HiddenType` doesn't implement `Send`, since `*mut u8` doesn't implement `Send`")
        text = report(first, last)
        expected = [diagnostic("type", 3, 10), diagnostic("type", 7, 3)]
        self.assert_atomic_projection(text, expected, report(first, last.replace(":7:3", ":7:0")))

    def test_limit_fixtures(self):
        for fixture, line in (("computed_array.stderr", 15), ("copied_static.stderr", 4)):
            with self.subTest(fixture=fixture):
                text = (ERRORS / "limits" / fixture).read_text(encoding="utf-8")
                self.assert_projection(text, [diagnostic("limit", line, 1)])

    def test_limit_headings(self):
        # The other twelve unambiguous budgets in compiler/limits/src/effort.rt.
        for heading in (
            "macros here nest more deeply, or take more rounds to expand, than `--max-macro-depth` allows",
            "expanding this item's macros takes more steps than `--max-macro-steps` allows",
            "this crate's macros write more than `--max-expanded-bytes` allows",
            "this implies more bounds than `--max-implied-bounds` allows, counting each way to reach one",
            "telling impls apart by their bounds goes deeper here than `--max-nested-screenings` allows",
            "this pattern has a guard, and more alternatives than `--max-guarded-alternatives` allows",
            "the values that cross to C here contain more types than `--max-foreign-types` allows",
            "computing this takes more steps than `--max-constant-steps` allows",
            "interpreting this takes more steps than `--max-interpreted-steps` allows",
            "interpreting this nests calls more deeply than `--max-interpreted-call-depth` allows",
            "interpreting this asks for a larger block of memory than `--max-interpreted-block-bytes` allows",
            "interpreting this needs a type that is made from more types than `--max-type-depth` allows",
        ):
            with self.subTest(heading=heading):
                text = report(block(heading), block(heading + " extra"), block(heading[:-1]))
                self.assert_projection(text, [
                    diagnostic("limit", 7, 3), diagnostic("other", 7, 3), diagnostic("other", 7, 3),
                ])

    def test_limit_exclusions_and_cli(self):
        copied = "this value copies more of its variables than `--max-copied-static-bytes` allows"
        advice = "; `[value; length]` stores the value once"
        first = block(copied + advice, 4, 1)
        last = block(copied, 6, 2)
        expected = [diagnostic("limit", 4, 1), diagnostic("other", 6, 2)]
        self.assert_atomic_projection(report(first, last), expected, report(first, last.replace("^", "")))

    def test_limit_near_misses(self):
        headings = (
            "a level here has too much added to it",
            "a type or a bound here is circular, or too large or deep for `--search-depth`",
            "impls here need each other's supertraits in a circle, or in a longer chain "
            "than `--max-nested-solvers` allows",
            "this uses a type that is too large, nests too deeply or holds too many others",
            "this implies more bounds than `--max-implied-bounds` allows",
            "interpreting this takes more steps than `--max-constant-steps` allows",
            "computing this takes more steps than `--max-constant-steps` allows; raise the limit",
            "interpreting this needs more room for the parts of one value than `--max-interpreted-elements`",
            "this value copies more of its variables than `--max-copied-static-bytes` allows; "
            "`[value; length]` stores the value once here",
        )
        self.assert_projection(report(*(block(h) for h in headings)), [diagnostic("other", 7, 3)] * len(headings))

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
        self.assert_atomic_projection(text, expected, report(missing, unknown.replace("^", "")))

    def test_incomplete_range_in_a_macro_call(self):
        heading = "an inclusive range pattern needs an upper bound"
        error = block(heading, 1, 11).replace("hiddenSource", 'pick!(let 1..= = "猫")')
        error = error.replace("^", "^" * len('pick!(let 1..= = "猫")'))
        previous = block("a macro can't handle these tokens yet")
        self.assert_atomic_projection(
            report(error, previous), [diagnostic("parse", 1, 11), diagnostic("other", 7, 3)],
            report(error.replace("^", "^^"), previous),
        )
        nearby = (heading + " here", heading.replace("inclusive", "exclusive"),
                  "a range with `..=` needs an end", "this range is empty",
                  "no rule of the macro matches these arguments")
        self.assert_projection(report(*(block(h) for h in nearby)), [diagnostic("other", 7, 3)] * len(nearby))

    def test_duplicate_macro_binding_and_matching_ambiguity(self):
        duplicate = block("this macro variable is already bound in this rule", 3, 18)
        conflict = block("the macro matcher has more than one choice in this rule", 8, 5)
        text = report(duplicate, conflict)
        expected = [diagnostic("parse", 3, 18), diagnostic("other", 8, 5)]
        self.assert_atomic_projection(text, expected, report(duplicate, conflict.replace("^", "")))

    def test_mistyped_macro_rule_arrow(self):
        heading = "expected `=>` between a macro matcher and its body"
        equal = block(heading, 1, 31).replace(
            " " * 30 + "hiddenSource", "macro_rules! pick { ($x:expr) = { 7u8 }; }",
        )
        arrow = equal.replace(" = ", " -> ").replace("^", "^^")
        self.assert_atomic_projection(
            report(arrow, equal), [diagnostic("parse", 1, 31)] * 2,
            report(arrow, equal.replace("^", "")),
        )

    def test_missing_macro_repetition_operator(self):
        heading = "expected `*`, `+` or `?` after a macro repetition"
        direct = block(heading, 1, 31)
        local = block(heading, 1, 33)
        generated = block(heading, 1, 47) + (
            "note: in the macro call at hidden/module.rt:2:1\n"
            "  |\n2 | make!($);\n  | ^^^^^^^^^\n"
        )
        text = report(direct, local, generated)
        expected = [diagnostic("parse", 1, column) for column in (31, 33, 47)]
        self.assert_atomic_projection(text, expected, text.replace(":2:1", ":2:0"))

    def test_macro_repetition_near_misses(self):
        headings = (
            "expected `*`, `+` or `?` after a macro",
            "expected `*`, `+` or `?` after a macro repetition here",
            "expected `*`, `+` or ? after a macro repetition",
            "expected `*`, `+` or `?` after a macro transcription",
            "the macro's variables don't repeat as its body needs",
            "these rules are malformed, or have an unsupported fragment",
        )
        self.assert_projection(report(*(block(h) for h in headings)), [diagnostic("other", 7, 3)] * len(headings))

    def test_unknown_and_near_miss_headings(self):
        headings = [
            "expected a macro fragment specifier after `:`",
            "expected a macro fragment specifier after `:`, such as `expr` or `ty` here",
            "expected `=>` between a macro matcher and its",
            "expected `=>` between a macro matcher and its body here",
            "expected => between a macro matcher and its body",
            "expected `->` between a macro matcher and its body",
            "unknown macro fragment specifier after :",
            "unknown macro fragment specifier after `:`: hiddenName",
            "these rules are malformed, or have an unsupported fragment",
            "this macro variable is already bound in this rule here",
            "this macro variable is already bound",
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
