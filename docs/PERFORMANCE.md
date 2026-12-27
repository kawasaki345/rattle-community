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

## Observing a running Linux bootstrap

The resource snapshot estimates capacity. To observe actual compiler processes, start the driver in its own session in a fresh disposable checkout. Keep the driver status separate. On Linux with util-linux, run from the repository root

```sh
# Only in a disposable checkout. The driver replaces build outputs.
status=0
setsid --fork --wait bash -c 'echo "$$" > build.pid && cd rattle && exec ./bootstrap.sh' > build.log 2>&1 || status=$?
echo "$status" > build.exit
```

In another terminal in the same Linux PID namespace and checkout, use the current session leader. Never reuse an old PID file.

```sh
python3 -B -m app.bootstrap_watch --pid "$(cat build.pid)" --samples 30 --interval-ms 2000
```

The observer reads procfs only. It checks the leader's session ID and start tick before and after each scan. The first scan starts immediately. The interval is a delay between scans. JSON includes elapsed milliseconds, the requested count and the number of nonempty samples.

- `max_rss_sum_kib` is the largest sum of observed resident sizes in one scan. Reads are sequential and shared pages can be counted more than once. This differs from cgroup usage.
- `max_hwm_kib` gives the largest lifetime high-water mark observed for one process of each kind. Values can predate the observation. Do not add them.
- `max_processes` counts observed processes at the busiest scan, including helpers under `other`. Command lines, module names and paths are omitted.

Exit 0 means all requested scans returned data without reported skips. Exit 2 means partial or unavailable data, or a usage error. A leader change ends observation. Skips include unreadable or malformed entries even when membership is unknown. Hidden processes, disappearing workers and short peaks may be missed. Use [separate evidence](REGRESSION_TESTS.md#checking-saved-bootstrap-evidence) for build success.

### Check spacing between samples

For a long build, request a maximum gap in addition to the sleep interval.

```sh
python3 -B -m app.bootstrap_watch --pid "$(cat build.pid)" --samples 30 --interval-ms 2000 --max-gap-ms 5000
```

The optional argument selects schema 2 and must be at least the interval.
Allow time for the scan itself and for scheduling. The observer compares
the starts of consecutive nonempty scans using both monotonic and wall
clocks. A gap exceeding `gap_budget_ms` on either clock increments
`gaps_over_budget` once per pair. A negative difference increments
`clock_regressions` once per pair. Either event marks the result partial
and sets exit 2. Memory readings are retained.

`max_monotonic_gap_ms` and `max_wall_gap_ms` round the largest nonnegative
differences up to milliseconds. Each is null without a usable pair.
A clock adjustment can trigger a warning. These measurements alone cannot
distinguish a clock change, a suspended host or a delayed scan. They do
not cover the time before the first scan or after the last scan starts.
Omit the option to retain schema 1 and its count-based status.
