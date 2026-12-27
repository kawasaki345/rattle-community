# AnTT project cache regression

Run the [native cache test](../tests/native_cache.py) from the repository root
on Linux with Python 3.10+ and a [trusted AnTT build](REGRESSION_TESTS.md#native-antt-checks).
By default it uses `antt/target/debug/antt`. Set `ANTT_BIN_DIR` to use another
directory containing the executable.

```sh
python3 -B -m unittest discover -s tests -p native_cache.py -v
```

The test creates a temporary project and gives its five AnTT processes a
single isolated `ANTT_CACHE_DIR`. It invokes `antt report -j 1 src`, adding
`--no-cache` for the two independent rechecks. Each call checks the exit
status, project and module verdicts, cache provenance and kernel-check flags.
The test removes its files on teardown. A missing checker fails the test.

## What changes

The root module `sample` lists `sample.Pick` and `sample.Client`.
The client returns a value of type `L` where its signature requires
`Choose L R`. Initially the imported abbreviation computes to `L`.
After the third report, the test changes only `Choose a b = a` to
`Choose a b = b`. This preserves the exported signature and source length.
The required type now computes to `R`. Both final reports must accept
`Pick` and reject the unchanged `chosen` declaration with `TypeMismatch`
at line 3, column 20 of the client.

| Report | Project verdict | Exit | Project modules loaded from cache | `trust.clean` |
| --- | --- | --- | --- | --- |
| Empty cache | accepted | 0 | None | true |
| Warm cache | accepted | 0 | All three | false |
| Original with `--no-cache` | accepted | 0 | None | true |
| Edited with cache | rejected:user | 1 | Root only | false |
| Edited with `--no-cache` | rejected:user | 1 | None | true |

A warm acceptance reuses checked files. The report marks those modules
`kernel_checked=false` even when `trust.on_trust_by_module` is empty.
After the edit, both the changed module and its client must pass over the old
checked files. The client fails during checking. A clean trust report can
accompany a refusal, so always inspect the verdict separately.

This case exercises one direct import, whole-module cache reuse and a
body change. It does not cover partial declaration reuse, concurrent writers,
untrusted cache contents, speed or Rattle bootstrap.

## Reference bootstrap work files

Run `bash tests/bootstrap_cuts.sh` on Linux. The harness uses a stand-in
for AnTT and runs the two batch planners through the driver. A translated
batch can survive as a raw evaluation before its module is written. If
both exist, the driver checks the exact bytes that the saved evaluation
would produce, including the imports, removal of source locations and
line joining. A mismatch stops the plan before translation workers start.

This comparison detects inconsistent copies. It cannot establish that a
raw evaluation is genuine, that matching files are current or that a
proof was checked. Reuse WORK only with unchanged trusted inputs. Use
fresh WORK and ANTT_CACHE_DIR directories when the inputs have changed
or files may be damaged.

## Contracts produced with a different AnTT build

Use two trusted Linux compilers built from the same Rattle compiler sources
and distinct AnTT images. Both must support the selected Bazel logic.
Set `RATTLE_ROOT` to a configured Rattle checkout containing `bazel-bin`
and its generated logic hashes. Run from the community repository root

```sh
RATTLE_ROOT=/absolute/path/to/rattle \
  RATTLE_PRIOR=/absolute/path/to/prior/rattle \
  RATTLE=/absolute/path/to/current/rattle \
  bash tests/native_contracts.sh
```

For a tiny function returning 7 the test runs contracts and theorem
with each compiler separately. Each must write nonempty artifacts.
It then passes the prior contracts to the current theorem action.
Only the exact AnTT build mismatch with exit 1 and no theorem output
counts as the expected refusal. A Rattle version mismatch is a different
condition. Each action gets a separate output path and therefore a
different [prover cache](../rattle/compiler/cli/rattle/src/proofs.rt)
beside its output. The script also isolates `ANTT_CACHE_DIR`.

The script exercises one real dependency boundary. The stand-ins in
`tests/test_native_contracts.py` test the script's handling of outputs
and statuses. Neither test establishes that arbitrary caches are safe.
