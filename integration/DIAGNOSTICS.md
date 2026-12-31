# Offline AnTT diagnostics

Run the adapter from the repository root with Python 3.10+ and a trusted, local
`antt report FILE` JSON document. The adapter uses the standard library. Try a
[public upstream example](../antt/fixtures/surface/report/AHoleUnderUnfolding.report.json).

```sh
python -B -m integration.adapters.diagnostics antt/fixtures/surface/report/AHoleUnderUnfolding.report.json
```

```json
[{"version": "v1", "category": "hole", "line": 24, "column": 14}]
```

Each item follows the [v1 diagnostic schema](schemas/DIAGNOSTIC_SCHEMA.json).
Exit 0 means conversion succeeded. An empty array means the projection found
no diagnostics. Neither outcome establishes a verdict. The adapter never runs
a checker or reads the source path in the report. Keep raw reports private.
See [independent rechecking](COMPATIBILITY.md) for candidate review.

## Input and ordering

Use a regular UTF-8 JSON file up to 8 MiB in a stable, trusted directory.
Duplicate keys and nonfinite numbers are rejected. Imports are outside this
profile because v1 locations have no file identity. Use the single-file
[report format](../antt/crates/antt-cli/src/lib.rs) with a nonempty `file`,
empty `modules`, a `declarations` array and a nullable `stopped` error.

For each declaration in order, the adapter reads three required arrays.

| Array | Category |
| --- | --- |
| `goals` | `hole` for each reported goal, including probes |
| `obligations` | `type` for each unresolved inference obligation |
| `errors` | Mapped by the structured `kind` below |

A non-null `stopped` error comes last. The adapter maps `Parse` and `Layout` to
`parse`, scope errors such as `Scope` to `scope`, `ResourceLimit` to `limit`, and
typing errors such as `TypeMismatch` and `CannotInfer` to `type`. Other nonempty
kinds outside the [mapping](adapters/diagnostics.py) become `other`.
It ignores messages, notes, counters, status, verdict and trust metadata.
It validates the diagnostic structure only. No other report data is exported.

Each diagnostic needs its own `span` for the same file with ordered `start`,
`end` and unsigned 32-bit `bytes` pairs. The adapter preserves repeated locations
and copies AnTT's [one-based line and Unicode code-point column](../antt/crates/antt-bytes/src/span.rs)
from `start`. Both endpoints must have coordinates in 1–1,000,000.
A missing or invalid location rejects the entire input. The Python API
`normalize(report)` raises `ValueError` on invalid diagnostic data.
The CLI exits 2 with a fixed error on stderr and empty stdout.

The [integration tests](tests/test_diagnostics.py) use the public surface
goldens and synthetic malformed inputs. Run the suite with the validator
dependency from the [exchange instructions](INTEGRATION.md).

```sh
python -B -W error -m unittest discover -s integration/tests -v
```

## Main Rattle compiler stderr

Use the [compiler adapter](adapters/compiler_diagnostics.py) for a complete
frontend error report. Try the public fixture from the repository root.

```sh
python -B -m integration.adapters.compiler_diagnostics rattle/tests/errors/bodies.stderr
```

For this fixture, the command prints six [v1 diagnostics](schemas/DIAGNOSTIC_SCHEMA.json) as a
JSON array. The first two are `parse` at line 7, column 11 and `type` at line 11,
column 5. The remaining four are `other`. The Python API `normalize(text: str)`
returns the same list in display order, including repeated primary positions.

Categories depend on exact heading patterns. The placeholders `T`, `U` and
`NAME` stand for nonempty text enclosed in backticks.

| Category | Recognized headings |
| --- | --- |
| `type` | `` expected `T`, found `U` ``, `this needs a type annotation`, inconsistent bindings across alternatives, numbers that do not fit, inapplicable operators, invalid casts, dereferences, indexing, the three slice errors below, calls on non-callable values and unsatisfied trait requirements described below |
| `parse` | Chained comparisons, unclosed braces, unknown token starts, forbidden source characters, missing item terminators, missing or unknown macro fragment specifiers, duplicate macro variable bindings, missing upper bounds in macro range patterns, missing matcher repetition operators, mistyped rule arrows and the exact errors expecting a colon, closing brace or end of body |
| `scope` | `this name could mean more than one thing`, `` `NAME` could mean more than one thing ``, ``nothing named `NAME` is in scope``, ``no macro named `NAME` is in scope`` and missing contract imports for `get_elem?`, `replicate`, `set`, `map`, `none`, `some` and `suc` |
| `limit` | A complete message reporting a definite configurable budget overrun, including any advice |
| `other` | Every other heading in a valid report |

The [slice checks](../audits/F248.md) identify three type checker errors. A
slice pattern can target a value that is neither an array nor a slice. A
pattern can also try to take an unsized rest by value, or an expression can
use a slice value without borrowing it. The similar resolution message about
a reference or `Box` stays `other`. The category change affects existing
reports. The v1 fields and position rules are unchanged.

The compiler adapter recognizes 14 exact [budget messages](../rattle/compiler/limits/src/effort.rt).
For example, [computed_array](../rattle/tests/errors/limits/computed_array.stderr)
exceeds the interpreted element limit and
[copied_static](../rattle/tests/errors/limits/copied_static.stderr) exceeds the static copy budget.
The headings for search depth and nested solvers can also indicate a cycle.
Those and the fixed level offset restriction stay `other`. A `limit` record
alone does not establish that raising a limit would fix the program.

A missing trait implementation counts as `type` for the direct
`` `T` doesn't implement `U` `` heading, optionally followed by one
`, since ` clause of the same form. The adapter also recognizes field
requirements (including the complete advice for `Drop`), supertrait or
associated type bounds, and the resolver's exact `no bound in scope and
no impl shows what this type needs` heading. A missing method or a
different kind of cause stays `other`.

The two [fragment errors](../audits/F54.md) identify invalid matcher syntax.
For directly written module rules in a single source piece, the main compiler
points to the unknown identifier or to the colon missing its specifier.
Local definitions, generated definitions and earlier compilers can still
point to the macro name. The same location policy applies to a duplicate
identifier in one matcher, with the second binding as the primary location.
For a [missing repetition operator](../tests/native_repetition.sh) before a
closing delimiter, the compiler marks the repeated group's closing parenthesis
or its trailing comma. The adapter keeps the reported position, including the
macro name fallback. A malformed repetition in the expansion body still
uses the generic error.

The exact heading `` expected `=>` between a macro matcher and its body ``
identifies `->` or `=` between two groups with a valid rule boundary. The
[span tests](../tests/native_fragment_spans.sh) include earlier arrows, a
multibyte comment and macro name locations for local and generated rules.

The exact heading `an inclusive range pattern needs an upper bound` identifies
a missing endpoint found by the macro fragment reader. It maps to `parse` at
the reported invocation. The adapter preserves this location when a capture
is forwarded. A generic unsupported input or an unmatched rule stays `other`.
See [the comparison in both file modes](../audits/F213.md).

An ambiguous call stays `other`. The matcher can encounter multiple choices
before any of them has matched the full input. A generic malformed rule or a call with no matching
arm still maps to `other`. Use [the position tests](../tests/native_fragment_spans.sh)
to compare primary locations with the original report, including expansion notes.

Use a trusted regular UTF-8 file up to 8 MiB. The adapter uses the same
[report validator](../app/rattle_diagnostics.py) as `app.rattle_diagnostics`.
It checks 1 to 100 errors, their excerpts, any notes or import advice and
the final error count. Columns count characters. Each displayed source line
plus one byte per preceding newline must fit in the compiler's 32-bit file
size limit. Import suggestions must give one to three distinct qualified paths
ending in the missing name, which must start with an ASCII capital letter.
These checks cannot establish that a suggested import actually resolves.
The v1 adapter also requires primary line and column
numbers from 1 through 1,000,000. Invalid reports raise `ValueError`.
On failure, the CLI exits 2 with a fixed error on stderr and empty stdout.

The output omits paths, source, messages and notes. Keep file associations
locally because v1 cannot distinguish identical positions in different files.
Exit 0 confirms conversion only. No compiler or proof checker runs.
