# Compare the public core workload

Run on x86-64 Linux in a trusted checkout, after [building AnTT](REGRESSION_TESTS.md#native-antt-checks).

```sh
python -B -m app.check_workload
python -B -m app.check_workload --antt /absolute/path/to/new/antt --baseline /absolute/path/to/previous/antt
```

The first command uses antt/target/debug/antt. The second checks two explicitly selected builds. Supply only trusted local binaries. A binary hash identifies the measured bytes. It cannot certify how they were built. The checker is run directly with the caller's access.

The tool copies the five [workload](../antt/bench/workload/README.md) inputs into temporary storage and runs the upstream assembler and its --check there. Keep symlinks in the Linux tree. For the five exact Git link texts in a Windows checkout the tool can also read the corresponding vendored sources. Assembly uses UTF-8 and the pinned input uses LF. Previously generated All.core.antt files stay untouched.

Each executable runs `antt check --timings -j 1 All.core.antt` and the same command with four requested jobs, each with a separate cache directory. The F4 baseline (414e69a7f) has 234 entries and 7358 steps. The tool hashes ordered arrays of string fields in the original TSV column order, excluding only micros, with compact UTF-8 JSON. It compares **every** run with the same checked-in fingerprint. Two builds can agree with one another and still differ from that baseline. The check includes dependency reads, steps and store accounting. A change in accounting may be legitimate and needs investigation.

| Exit | JSON status | Interpretation |
| --- | --- | --- |
| 0 | match | All runs completed and matched the pinned projection. |
| 1 | drift | At least one complete table differs. Compare rows before considering any baseline update. |
| 2 | error | No usable comparison. Check input identity, binary availability, checker exit and timeout. CLI argument errors use argparse on stderr. |

JSON version 1 includes requested jobs, workload, binary and result SHA-256 digests, item count, steps, process wall time in milliseconds and the checker's peak RSS in MB when present. Missing RSS is null. No raw diagnostics or local paths are included. For a failure use a disposable directory and the upstream [assembly instructions](../antt/bench/workload/README.md) to examine both timing tables. Never update a digest solely to make CI pass.

These single samples include process startup and have no performance threshold. For timing distributions use [measure_parallel.py](../antt/bench/workload/measure_parallel.py) in a disposable checkout. Passing this comparison does not prove equivalence for other inputs, trustworthiness of the binary or Rattle bootstrap equality.
