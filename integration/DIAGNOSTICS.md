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
