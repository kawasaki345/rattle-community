"""Project trusted Rattle compiler stderr to v1 locations and coarse categories."""

import re
import sys

from app import rattle_diagnostics as compiler


# Exact spellings from compiler/cli/src/messages/compile.rt (syntax_error).
_SYNTAX = {
    "comparisons can't be chained",
    "this brace is never closed",
    "this item has no `;` or braces at its end",
    "expected the end of the body",
    "expected `:`",
    "expected `}`",
    "no token starts with this character",
    "a source file can't hold this character",
    # compiler/syntax/expand/src/lib.rt reports these in macro definitions and calls.
    "an inclusive range pattern needs an upper bound",
    "expected a macro fragment specifier after `:`, such as `expr` or `ty`",
    "unknown macro fragment specifier after `:`",
    "this macro variable is already bound in this rule",
    "expected `*`, `+` or `?` after a macro repetition",
    "expected `=>` between a macro matcher and its body",
}
# Only definite, configurable budget errors from compiler/limits/src/effort.rt.
# Some messages also allow a cycle as the cause. Keep those in "other".
_LIMIT = {
    "macros here nest more deeply, or take more rounds to expand, than `--max-macro-depth` allows",
    "expanding this item's macros takes more steps than `--max-macro-steps` allows",
    "this crate's macros write more than `--max-expanded-bytes` allows",
    "this implies more bounds than `--max-implied-bounds` allows, counting each way to reach one",
    "telling impls apart by their bounds goes deeper here than `--max-nested-screenings` allows",
    "this pattern has a guard, and more alternatives than `--max-guarded-alternatives` allows",
    "the values that cross to C here contain more types than `--max-foreign-types` allows",
    "this value copies more of its variables than `--max-copied-static-bytes` allows"
    "; `[value; length]` stores the value once",
    "computing this takes more steps than `--max-constant-steps` allows",
    "interpreting this takes more steps than `--max-interpreted-steps` allows",
    "interpreting this nests calls more deeply than `--max-interpreted-call-depth` allows",
    "interpreting this asks for a larger block of memory than `--max-interpreted-block-bytes` allows",
    "interpreting this needs more room for the parts of one value than `--max-interpreted-elements` allows",
    "interpreting this needs a type that is made from more types than `--max-type-depth` allows",
}
# compiler/resolve/src/error.rt uses these complete messages for named errors.
_SCOPE = re.compile(
    r"(?:nothing|no macro) named `[^`]+` is in scope"
    r"|(?:this name|`[^`]+`) could mean more than one thing"
)
# compiler/typeck/src/message.rt can add a single cause to an unmet requirement.
_UNSATISFIED = r"`[^`]+` doesn't implement `[^`]+`"
_TYPE = re.compile(
    r"expected `[^`]+`, found `[^`]+`"
    r"|this needs a type annotation"
    r"|every alternative has to bind the same names with the same `ref` and `mut` modifiers"
    r"|this number doesn't fit in `[^`]+`"
    r"|this operator doesn't apply to `[^`]+`"
    r"|`[^`]+` can't be (?:cast to `[^`]+`|dereferenced|indexed|called)"
    r"|`[^`]+` isn't an array or a slice"
    r"|a slice's elements can be matched one by one, or borrowed with `name @ \.\.`"
    r"|this has no size, so it has to be borrowed"
    rf"|{_UNSATISFIED}(?:, since {_UNSATISFIED})?"
    # compiler/cli/src/messages/compile.rt always adds advice for a field lacking Drop.
    r"|the field `[^`]+` of `[^`]+` doesn't implement "
    r"(?:`(?!Drop`)[^`]+`|`Drop`; give its type that by a derive or a bound, even if it derives `Copy`)"
    r"|a supertrait, or the bound of an associated type, needs an impl of `[^`]+`"
    # compiler/resolve/src/error.rt reports UnmetBound during resolution.
    r"|no bound in scope and no impl shows what this type needs"
)


def _category(heading):
    message = heading.removeprefix("error: ")
    if message in _SYNTAX:
        return "parse"
    if message in _LIMIT:
        return "limit"
    if _SCOPE.fullmatch(message) or compiler.is_import_heading(heading):
        return "scope"
    if _TYPE.fullmatch(message):
        return "type"
    return "other"


def _record(heading, position):
    if max(position.values()) > 1_000_000:
        raise ValueError("position outside v1 range")
    return {"version": "v1", "category": _category(heading), **position}


def normalize(text: str) -> list[dict]:
    """Reject an incomplete report or any primary location outside the v1 range."""
    return compiler.project(text, _record)


if __name__ == "__main__":
    sys.exit(compiler.main(normalize))
