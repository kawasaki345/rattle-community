# Reproducing small compiler experiments

Use a trusted, disposable x86-64 Linux checkout. The examples below use
public inputs from `4264443ac`. Start each experiment at the repository
root. Record the revision, tool versions, cache state and exit status.

## When does a strict MIR shift fail?

Predict the result before opening the [upstream operator examples](../rattle/logic/semantics/language/tests/src/Operators.antt).
For an eight-bit unsigned value, shifting 129 left by one discards a set
bit and returns 2. Shifting 1 right by eight yields `none`. The
[operator definitions](../rattle/logic/semantics/language/src/Operators.antt)
explain the difference. The strict shift checks the count against the
width. Left shift wraps the resulting bits to that width.

With the [Rattle build prerequisites](../rattle/README.md#getting-started),
run the two targets separately.

```sh
(cd rattle && bazel build --jobs=1 //logic/semantics/language/tests:tests)
(cd rattle && bazel test --jobs=1 //compiler/interpreter/tests:interpreter_tests_run)
```

The [first target](../rattle/logic/semantics/language/tests/BUILD.bazel) checks `shl_drops_bits` and `shift_by_the_width` by
reduction in AnTT. The [interpreter cases](../rattle/compiler/interpreter/tests/src/operators.rt)
expect `Ok(2)` and `Err(ShiftOutOfRange)`. The [runtime target](../rattle/compiler/interpreter/tests/BUILD.bazel)
sets `proved = False`. Record any cached results. These examples leave
open whether the front end selects the intended MIR for a source program.

## Can a successful check distinguish two terms?

Use [the Python dependencies](../README.md#try-the-community-tools) and a
[matching AnTT tool pair](REGRESSION_TESTS.md#native-antt-checks).
With the default debug build, run

```sh
export ANTT_BIN_DIR="$PWD/antt/target/debug"
python3 -B -m unittest discover -s tests -p native_antt.py -v
```

The [native regression](../tests/native_antt.py) accepts both `flag` and
`fallback` for `chooseFlag`. It rejects `missingName`, `Type 0` and a hole.
A missing core executable must leave the dual-kernel request unverified.
The [recorded checks](../audits/F56.md) illustrate why displaying a
declaration's type cannot identify which term was supplied. For an example where a compiler edit changed
the proof obligations, see the [loop invariant case study](learning/FORMAL_VERIFICATION.md).

## Does recorded work change with the job count?

Keep `ANTT_BIN_DIR` from the previous experiment.

```sh
python3 -B -m app.check_workload --antt "$ANTT_BIN_DIR/antt"
```

The [workload comparison](PERFORMANCE.md) requests one and four jobs with
separate caches. The [recorded baseline](../audits/F5.md) has 234 entries
and 7,358 steps. A match requires the pinned digest of the ordered
table after omitting only `micros`. On drift, compare the rows before interpreting
timings. An error leaves the comparison unresolved. Would a timing
difference persist across repeated runs? A single pair cannot answer that.
