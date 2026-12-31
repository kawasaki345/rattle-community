# Reproduce the checks

Use the root README commands from a trusted checkout. A normal doctor invocation emits local JSON without invoking toolchain installers. Add `--strict` to exit 1 for missing tools, revision, platform or checkout prerequisites. The Rust and Bazel versions are repository pins. The PATH checks report presence only. Inspect memory, disk, system dependencies and the installed versions separately before starting native work.

## Incremental checks

```sh
python -B -m unittest discover -s tests -p test_summary.py -v
python -B -m unittest discover -s integration/tests -v
python -B -m app.recheck_demo integration/examples/result.json
```

The last command is an optional **native** check for the trusted bundled fixture only. It expects antt/target/release/antt or an explicit `--antt /absolute/path/to/antt`. The task's example pins are synthetic. Check the executable's provenance yourself. For each input, the project check and standalone file report must agree with caching disabled. Exit 0 requires clean kernel admission of `flagdemo.chooseFlag` and a separate rejection of the deliberate hole at line 2, column 29. A confirmed user rejection of a candidate yields 1. Exit 2 means no usable verdict, including missing, malformed or inconsistent evidence. The command does not authenticate tools, edit the response or check arbitrary projects. Never use it to run untrusted code.

For a second check of the accepted demo term, supply a matching trusted core executable.

```sh
python3 -B -m app.recheck_demo integration/examples/result.json \
  --antt /absolute/path/to/antt --antt-core /absolute/path/to/antt-core
```

The optional mode requires both no-cache checks first. It rebuilds the candidate in a third temporary project with a private cache and copies only `flagdemo.oantt` into a separate directory. It calls `antt-core --kernel both --show flagdemo.chooseFlag objects` there from the project root. A successful run returns `demo_checked_both`. Missing objects, failed processes and changes to the expected clean transcript produce exit 2. Keep the executable pair pinned. A new printer format or a different number of kernel items requires review. The protocol reply remains unverified.

## Linux bootstrap checks

For the call table generator, run `bash tests/bootstrap_call_table.sh`.
The fixture uses a temporary model and checks its header file, body
checksums, generated indexes and behavior after failed reads. See
[F129](../audits/F129.md) for the real model and logic hash comparison.

```sh
python3 -B tests/bootstrap_graph.py -v
python3 -B tests/bootstrap_jobs.py -v
python3 -B tests/bootstrap_reference.py -v
python3 -B antt/tools/par-tests/par_tests.py --cases
python3 -B tests/bootstrap_recheck.py -v
bash tests/bootstrap_cuts.sh
bash tests/bootstrap_starts.sh
python3 -B tests/bootstrap_mir_groups.py
bash tests/bootstrap_replay.sh
```

The [reference harness](../audits/F179.md) uses substitute tools to check runner failures, valid high return bytes, omissions, checker diagnostics, and optional retention. A checker exit or runner failure must stop the harness even if the output matches. The tests never build a compiler.

The graph test runs Bash against temporary manifests and the two real compiler dependency graphs. The jobs test checks bootstrap concurrency, error propagation and Cargo and AnTT arguments using stand-ins. The parallel tests check the upstream test scheduler. The recheck suite exercises cache, listing and MIR dispatch with substitutes. It verifies that [invalid Stage 0 options](../audits/F219.md) leave an earlier listing and its work files intact. None builds AnTT. The bootstrap preflight checks the edges recognized by the existing manifest reader at startup. It does not parse general Starlark or guard against edits during a build.

The checker and static image both need `bootstrap/image/allocator.rs` and
`bootstrap/image/memory.rs`. Before replacing build outputs the driver checks
for readable, nonempty source files. Preserve the latter symlink and its target
under `third_party/llvm-libc`, or materialize the actual Rust source. Some
checkouts store only a relative path. The preflight rejects that placeholder.
It does not compile the files or validate all other links.

### Choosing bootstrap parallelism

Run `python3 -B -m app.bootstrap_resources` inside the target Linux environment. Read the JSON status before choosing a value. An estimate uses CPU affinity, visible cgroup v2 quotas, MemAvailable and room below each visible memory.high and memory.max. It reserves 2 GiB and budgets another 4 GiB per parallel worker. The estimate is advisory. Missing data, hidden ancestors, unsupported systems or insufficient capacity give a null suggestion. OOM counters are cumulative and may overlap.

On a complete, disposable Linux checkout with the [upstream prerequisites](../rattle/README.md#building-from-source), the following example requests at most two concurrent work items. A fresh run removes old stage directories and the previously installed compiler.

```sh
cd rattle
RATTLE_BOOTSTRAP_JOBS=2 ./bootstrap.sh
```

The optional setting caps both Cargo builds, reference batches, source compilation and optimization. In this mode each AnTT invocation requests one worker. Smaller JOBS and CARGO_BUILD_JOBS values still apply to their respective steps. Set each override to a decimal integer from 1 through 9999 without leading zeros. Invalid settings in this mode stop the run before cleanup.

For a Cargo-only limit, use `CARGO_BUILD_JOBS=1 ./bootstrap.sh` without RATTLE_BOOTSTRAP_JOBS. The standalone build reads the environment. The static image build clears it and receives the same job setting as one command-line argument. Cargo interprets the value in both steps, including relative counts such as `-1`. With neither setting, each Cargo build uses its own configuration. A Cargo-only limit leaves reference scheduling and later Rattle compilation unchanged.

This controls scheduling only. Threads inside rustc, LTO and a single large evaluation can still exceed the available memory. In particular the [reference driver](../rattle/reference/stage0/README.md) reports 17 GB to resolve std names even with one worker. The upstream full build calls for 32 GiB. An unfinished build or resource refusal gives no evidence of stage equality. Check the final recursive comparison and the installed file's digest. The resulting executable has the [upstream trust limitations](../rattle/bootstrap/README.md#what-is-trusted).

### Following a long reference build

During a source bootstrap the driver prints the selected number of reference jobs to stderr. Automatic selection starts with the smaller of the available processor count and the estimate from MemAvailable. A missing estimate defaults to one worker. An explicit `JOBS` replaces automatic selection. `RATTLE_BOOTSTRAP_JOBS` caps either choice.

For automatic Stage 1 jobs, the community checkout can also lower the count using `python3 -I -B app/bootstrap_resources.py --reference-ceiling` (run from the repository root). The smallest visible finite cgroup v2 `memory.max` sets a ceiling of one worker per 4 GiB by default after reserving 2 GiB, clamped to 1 through 9999. A hidden parent can still impose a lower limit. The static ceiling ignores current usage, including filesystem caches, so one worker may still run out of memory. Use the full JSON report to inspect current headroom and `memory.high`.

When `JOB_MEMORY` exceeds 4 GiB, automatic scheduling uses the larger budget
for both the host estimate and the cgroup ceiling. On a 12 GiB cgroup,
the ceiling is two workers with the default and one with `JOB_MEMORY=8`.
To inspect that budget manually, pass `--worker-gib 8` to the Python tool
with or without `--reference-ceiling`. Use a positive integer of up to nine
decimal digits without a leading zero. The standalone tool takes its budget
from the option. Smaller budgets never increase the estimated job count.
An unrecognized nonempty `JOB_MEMORY` gives a host estimate of one and
may still fail during evaluation.

The estimate concerns initial parallel evaluations. Retries can use more
memory with fewer jobs. The final serial retry and other checks can have
different limits. Direct calls to `stage0.sh` bypass automatic selection.

With no readable finite limit the helper prints nothing. Missing Python, an absent helper or a failed probe leaves the original CPU and memory estimate in effect. This adjustment does not control Cargo jobs, later compiler stages or AnTT proof limits.

The MIR translation log reports the first completed batch, every hundredth and the final total. For example, `MIR progress: 1000/2679 mir 9s` means 1,000 distinct calls returned successfully in that dispatch, including cached results. The last one to report belonged to the mir crate. The seconds count starts at dispatch and can include scheduling delays. Parallel results can arrive out of order. Retries count only once. The final line requires a successful pipeline. Assembly and subsequent stages still have to run.

### Splitting large name tables

For a source bootstrap on Linux, opt in from rattle with

```sh
RATTLE_BOOTSTRAP_JOBS=2 RATTLE_BOOTSTRAP_SPLIT_NAMES=1 RATTLE_BOOTSTRAP_SPLIT_MIR=1 ./bootstrap.sh
```

The setting also works directly with reference/stage0/stage0.sh. Unset or
0 retains the single normal form per step. Invalid values fail before
cleanup. A supplied compiler bypasses reference naming.

In mode 1, for crates with at least 400000 bytes of pieces, the import and header
steps each compute two normal forms in series. Both preserve the failures,
count and indexes. The first keeps the root and its even subtree. The
second keeps the odd subtree. The driver checks the failures and starting
IDs, checks the two modules and checks the AnTT definition joining them.
The [identity proof](../rattle/reference/stage0/src/Split.antt) assumes
the two projections come from the same input. Each evaluation has its
own resource limits. Expect more CPU time and disk use.

If a later large import still runs out of memory, try
`RATTLE_BOOTSTRAP_SPLIT_NAMES=4` in a fresh project. The number counts
tree parts. Each large import after the first manifest entry now needs
five sequential evaluations. The first stores the indexes and an empty
tree. Each of the next four stores part of the tree with empty indexes.
All five carry failures and the starting ID. The driver checks all five
modules and their join. The first manifest entry and all finish steps
follow mode 1. Small crates stay on the ordinary route in both modes.
See [the seven-crate test](../audits/F110.md) and the
[resolve import and finish](../audits/F118.md) for costs and scope.

To try the full evaluation before splitting a large step, use
`RATTLE_BOOTSTRAP_SPLIT_NAMES=auto`. For example, in a disposable
checkout under rattle/ with the prerequisites above, run

```sh
RATTLE_BOOTSTRAP_JOBS=2 RATTLE_BOOTSTRAP_ANTT_MIB=3072 RATTLE_BOOTSTRAP_SPLIT_NAMES=auto RATTLE_BOOTSTRAP_SPLIT_MIR=1 ./bootstrap.sh
```

The import and finish make independent decisions. A whole normalization
or a check of the rendered whole module can select mode 4 for that step.
Both require exit 3 and the AnTT process memory diagnostic from that call.
The retry keeps the same process budget. An invalid result, another limit,
a killed worker or a failed projection or join check still stops the step.
Automatic splitting by itself sets no limit.
For a direct Stage 0 run use a checker that supplies the intended cap.
The [measurements](../audits/F125.md) include the cost of a refused
attempt. If most steps need splitting, selecting mode 4 directly can
avoid those attempts.

Use `RATTLE_BOOTSTRAP_SPLIT_NAMES=rounds` to compute [import rounds](../rattle/reference/stage0/README.md) for large crates after the first entry. With `RATTLE_BOOTSTRAP_SPLIT_NAMES=rounds4`, a refused large import can use a header and four table quarters even for the first manifest entry. Other large imports keep their round steps. A refused finish still uses two halves. Use a fresh WORK when changing modes. The [seven-crate trial](../audits/F171.md) compares the first import with the two-way fallback. The number 4 describes the table split only.

Select `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-rounds` to use the same import rounds with fixed projections for all large imports and finishes. Use a fresh WORK. Keep the pair of [mode markers](../rattle/reference/stage0/README.md#fixed-projections-with-import-rounds) on restart. This setting neither changes the checker limits nor guarantees that every later process fits. The [layout trial](../audits/F182.md) measures the cost of splitting both finishes up front. See [F206](../audits/F206.md) for a complete 257-case reference run with `RATTLE_REFERENCE_ANTT_MIB=2304` and [F155](../audits/F155.md) for automatic recovery after separate normalization and module check refusals.

To split large finishes further, use `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-quarters` in a new WORK. This keeps the same import rounds and checks the finish header, all four table parts and the join. It leaves small crates whole. Keep the matching pair of mode directories. [F218](../audits/F218.md) compares the resulting program and verdicts at 2,176 MiB per checker with the 2,304 MiB run.

For a large fourth import part, use `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-six` with a fresh WORK. This keeps the quartered finishes and splits the fourth import part into two checked projections. Preserve the [mode directories](../rattle/reference/stage0/README.md#fixed-projections-with-import-rounds) and the original inputs together. The [2,048 MiB trial](../audits/F229.md) covers the reference suite only.

To test finer projections throughout a large import, select `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-ten` in a fresh WORK. See the [join order and restart requirements](../rattle/reference/stage0/README.md#fixed-projections-with-import-rounds). Run `bash tests/bootstrap_rounds.sh` for controlled restart and refusal cases.

In automatic mode keep both `split-names-auto/` and
`src/.split-names-auto/` in WORK. The former contains a directory for
each step that must stay split. When a whole module check triggers the
split, its directory also holds the retired raw result in `whole` and
the refusal in `check.log`. The driver recalculates the projections from
the original expression. See the [recovery test](../audits/F152.md)
and the [dependency cache comparison](../audits/F149.md).
Keep the whole project, including hidden directories. A direct Stage 0
restart checks [projection steps and split decisions](../audits/F168.md)
before touching the output. A retry checks saved results and regenerates
their modules.
As with other modes the cache must be trusted and belong to the same inputs.

Use a fresh WORK when changing modes and keep inputs, compiler, options
and cache fixed on a retry. A completed raw part can be reused. Keep
the `split-names-4` directory in WORK in mode 4. If a saved part is
malformed or counts disagree, use a fresh WORK. Split finish steps have
two raw files such as `LeftCrate_core` and `RightCrate_core`.
The joined module still lives in `src/Crate_core.antt`. Copy its two
dependencies too when moving a project. The [planner comparison](../tests/bootstrap_batches.sh)
does this automatically.

Use `bash tests/bootstrap_names.sh`, `bash tests/bootstrap_quarters.sh`,
`bash tests/bootstrap_auto_names.sh`, `bash tests/bootstrap_rounds.sh`
and `bash tests/bootstrap_replay.sh`
for the synthetic drivers. See the [native comparison](../audits/F98.md)
for the per-process measurements. Other steps can have higher peaks.

### Compare reloaded name tables

Use two trusted, idle Linux work directories with working mounts and
separate caches. Each project must register the requested modules
exactly once. Pass absolute paths for the matching checker and caches.
For example, after naming core and std on both sides, run

```sh
python3 -B tests/bootstrap_named.py "$BEFORE" "$AFTER" \
  Crate_core Imported_core Crate_std Imported_std \
  --antt "$PWD/rattle/build/cargo/release/antt" --process-mib 4608 \
  --before-cache "$CACHE_A" --after-cache "$CACHE_B"
```

The tool checks each generated module and normalizes its local value
with one checker job. It compares complete bytes in chunks using disk
space for two normal forms. A checker refusal, unsuccessful header or
mismatch stops the comparison without printing any matches. On a
checker failure stderr may include local paths. The byte count and
digest refer to the reloaded value, which can differ in spelling from
the original raw evaluation. See [the native replay](../audits/F112.md).

### Comparing saved name tables

For a [bounded comparison](../audits/F204.md), use the raw normal forms of
one name table and its two projections from trusted, stationary builds.

```bash
python3 -B -m app.bootstrap_join "$BASE/Crate_core" \
  "$WORK/LeftCrate_core" "$WORK/RightCrate_core"
```

Use the same inputs for all three files. The reader expects regular files
with the single-line AnTT spelling of Named, an empty failure list, a header
ending in `own = λ x. ` within 128 bytes, one indexes field and a final LF.
Avoid rendered modules and partial checker output.

For the [five-part layout](../audits/F217.md), use the same input criteria
with a whole result, the header and the four matching quarters in order.

```bash
python3 -B -m app.bootstrap_join --parts "$BASE/Imported_std" \
  "$WORK/HeaderImported_std" "$WORK/FirstImported_std" "$WORK/SecondImported_std" \
  "$WORK/ThirdImported_std" "$WORK/FourthImported_std"
```

Only the header carries the original indexes. The other four records
must have the current empty index format with the same settings.

When the fourth part is split in two, use the [six-part comparison](../audits/F231.md). The last two files come from applying `left_table` and `right_table` to the same `fourth_part`. No saved unsplit fourth part is needed.

```bash
python3 -B -m app.bootstrap_join --six "$BASE/Imported_std" \
  "$WORK/HeaderImported_std" "$WORK/FirstImported_std" "$WORK/SecondImported_std" \
  "$WORK/ThirdImported_std" "$WORK/LeftFourthImported_std" "$WORK/RightFourthImported_std"
```

To check the [extra split of the first quarter](../audits/F234.md), replace the first projection with its head and tail. This offline comparison expects seven saved projections and one trusted whole.

```bash
python3 -B -m app.bootstrap_join --seven "$BASE/Imported_core" \
  "$WORK/HeaderImported_core" "$WORK/HeadFirstImported_core" "$WORK/TailFirstImported_core" \
  "$WORK/SecondImported_core" "$WORK/ThirdImported_core" \
  "$WORK/LeftFourthImported_core" "$WORK/RightFourthImported_core"
```

For the [ten-part comparison](../audits/F236.md), the second quarter, third quarter and left side of the fourth each have two files. Read the ten projections directly in the order used by `join_ten`.

```bash
python3 -B -m app.bootstrap_join --ten "$BASE/Imported_core" \
  "$WORK/HeaderImported_core" "$WORK/HeadFirstImported_core" "$WORK/TailFirstImported_core" \
  "$WORK/LeftSecondImported_core" "$WORK/RightSecondImported_core" \
  "$WORK/HeadThirdImported_core" "$WORK/TailThirdImported_core" \
  "$WORK/HeadLeftFourthImported_core" "$WORK/TailLeftFourthImported_core" "$WORK/RightFourthImported_core"
```

The driver can generate the ten-part layout with fixed-ten. The seven-part comparison is for saved experiments.

Exit 0 returns schema 1 with status `equal`, the byte count and SHA-256 of
the matching result. A mismatch, unsupported format or read failure returns
2 with status `invalid`. Keep the original checker verdicts. This command
cannot reconstruct missing evaluations or validate a cache.

When neither run saved the whole result, compare two trusted, stationary WORK directories. For example, use two reference runs with identical inputs and different split schedules.

```bash
python3 -B -m app.bootstrap_tables "$LEFT_WORK" "$RIGHT_WORK" Imported_core
python3 -B -m app.bootstrap_tables "$LEFT_WORK" "$RIGHT_WORK" Crate_std
```

Use `Imported_NAME` for the import or `Crate_NAME` for the finish. Each directory must have one complete set of raw files with matching case. The reader recognizes a whole file or 2, 5, 6, 7 or 10 projections by name. It compares the reconstructed streams directly, including indexes and final bytes. The success report adds `left_parts` and `right_parts` to the schema above. A mixture of layouts, a missing file or different bytes returns 2. Check that both manifests use the same crate and dependency order before interpreting a difference. See [the cross-layout tests](../audits/F241.md).

### Grouping consecutive MIR translations

The experimental `RATTLE_BOOTSTRAP_MIR_GROUP` accepts 1 (default), 2 or 4.
For example, in a disposable Linux checkout with room for the larger
processes, run from rattle

```sh
RATTLE_BOOTSTRAP_JOBS=2 RATTLE_BOOTSTRAP_SPLIT_MIR=1 RATTLE_BOOTSTRAP_MIR_GROUP=2 ./bootstrap.sh
```

Widths 2 and 4 require Python 3.10+ on PATH as python3. They apply to
the reference front end, independently of the MIR planner. A supplied
compiler bypasses translation. Direct stage0.sh calls also accept this
option. One AnTT process evaluates up to that many original ranges as
a list. All use the same Seen module. A cached result ends the current
group. A lone range uses the ordinary call.

Only when AnTT exits 3 with its specific process memory diagnostic, the
worker discards the combined output and by default [retries each original range](../audits/F117.md)
in order with the same settings. Check TogetherN.log for the refusal.
A successful retry can still cost more than starting with width 1.
Individual failures follow the usual worker retry policy. This fallback
does not cap the final serial job. Set RATTLE_BOOTSTRAP_ANTT_MIB in
bootstrap.sh for a ceiling across attempts.

With width 4, set `RATTLE_BOOTSTRAP_MIR_RETRY=pairs` to try two pairs
after a four-way memory refusal. A refused pair still falls back to
its individual ranges. Smaller initial groups go directly to singles.
The [measured retries](../audits/F207.md) saved CPU when both pairs fit
and used more memory per attempt than individual ranges. At [2,304 MiB](../audits/F211.md)
half the pairs also needed retries, increasing total recovery CPU. Leave the
option unset or use `single` for the original behavior.

Grouping can reduce repeated imports and **increase peak memory per process**.
The group shares one normalization budget. The initial parallel process
budget, retry policy and final serial retry still apply. The progress
counter measures original ranges. The optional reader checks each record
for empty failures and preserves skipped items. It assumes trusted AnTT
output in the current single-line format. It does not check semantics.
The original StepMir, raw Mir and generated module files remain the
units of reuse. Follow the same cache restrictions on any restart.

Use `python3 -B tests/bootstrap_mir_groups.py` for scheduling and retry
tests with a substitute and `python3 -B -m unittest discover -s tests -p test_translated.py`
for the reader. The [native sample](../audits/F87.md) does not establish
full bootstrap equality for this option.

### Choosing a Stage 1 AnTT process limit

For the reference compilation launched by `rattle/bootstrap.sh` without a supplied compiler, set `RATTLE_BOOTSTRAP_ANTT_MIB` to a positive decimal MiB value from 1 to 999999 without leading zeros. Invalid values stop the driver before cleanup. For example, on a machine with room for two workers plus overhead, from rattle run

```sh
RATTLE_BOOTSTRAP_JOBS=2 RATTLE_BOOTSTRAP_SPLIT_MIR=1 RATTLE_BOOTSTRAP_ANTT_MIB=4096 ./bootstrap.sh
```

This sets `--process-memory` for each reference and assembly check and evaluation, including the last serial retry. A smaller explicit parallel evaluation limit still wins. Each AnTT process uses one worker. The memory option alone leaves the number of concurrent processes and Cargo jobs unchanged. It does not apply to a direct stage0.sh invocation, the Rust builds or subsequent Rattle stages.

An explicit size replaces AnTT's automatic estimate and can raise it. Choose a value below the available memory per process and leave headroom for other workloads. AnTT samples resident memory on Linux, so short peaks can exceed the setting. It exits 3 on an observed overrun. The driver can retry the job or report another nonzero status. No verdict follows. The per-task memory and step limits are unchanged.

For a measured combination of worker counts, naming and translation splits,
image settings and process limits, see [the F120 continuation](../audits/F194.md).
It reached equal final trees with two workers at 3,072 MiB each, after one
Stage 1 restart. Leave additional space for the separate Rust builds and
other jobs. Use an isolated checkout because bootstrap.sh cleans the stages.

### Assembly batch limits

The reference backend uses `BATCH` for the number of items and `BATCH_BYTES` for the byte threshold when forming layout batches. A single item can cross the threshold. Neither setting caps process memory. Empty and unset values default to 300 and 300000 respectively. Use positive decimal integers without leading zeros, at most 9223372036854775807.

A zero or negative limit could leave an item pending while the layout loop wrote empty batches indefinitely. The reference bootstrap, standalone stage0.sh, assembly and executable recheck paths reject invalid values before removing outputs. A bootstrap with a given compiler and a check-only recheck with output `-` skip assembly.

### Survey requests per batch

To change only the survey, set `RATTLE_BOOTSTRAP_SURVEY_BATCH` to a decimal
integer from 40 through 9223372036854775807 without leading zeros. An empty
value is invalid. Unset keeps the existing use of `BATCH`, including its
behavior with small values. The new option leaves the layout settings alone.

For example, with `JOBS=2` and `RATTLE_BOOTSTRAP_SURVEY_BATCH=1200`, a round
of 2,500 new requests splits into 1,200, 1,200 and 100. With an explicit cap,
each round divides its requests across the initial workers, rounding up,
with a minimum split size of 40 and the selected cap. The final batch may
be shorter. Each batch shares a single normalization budget. Larger batches
may save process starts but raise the peak memory of a single worker.
Retries reduce parallelism without subdividing the failed batch. If it
still exceeds the limits, retry with fewer requests in a fresh work directory.

Each round reads just the last completed batch results to find new
dependencies. Earlier requests are already recorded in `seen`. The final
layout merge reads every expected result, including empty files. A missing
result must stop assembly. Run `python3 -B tests/bootstrap_survey.py` to
check the [multi-round discovery cases](../audits/F195.md).

### Checking the saved survey

From the repository root, use a trusted assembly directory after the driver has stopped. For a retained reference suite, replace the directory below with its `work` subdirectory.

```bash
python3 -B -m app.bootstrap_survey rattle/build/stage1/bootstrap.work
```

The [survey reader](../audits/F233.md) checks each round of requests against the previous response files. It requires the original seed projections, numbered request files and corresponding `.lines` files, an empty `new` and an exact final `seen`. Compare the SHA-256 field across runs with the same inputs and different batch sizes. The number of batches may change. The report excludes paths and source rows. Status `complete` refers only to coverage of these saved requests. It cannot confirm a successful assembly, execution of a particular checker or proof of a result.

To also check the [batch plan](../audits/F247.md), supply the effective reference worker count and the survey limit in this order. For example, a source bootstrap with two reference workers and a 300-request limit uses

```bash
python3 -B -m app.bootstrap_survey rattle/build/stage1/bootstrap.work --jobs 2 --batch-limit 300
```

Use the count from `reference jobs` in the source build log. For a standalone reference suite use the effective `JOBS` passed to assembly. Pass the value of `RATTLE_BOOTSTRAP_SURVEY_BATCH`, or the effective `BATCH` if that override was absent. This mode accepts 1–9,999 jobs and limits from 40 to 9,223,372,036,854,775,807, in decimal without leading zeros. For a smaller inherited `BATCH`, use the coverage-only mode.

Schema 2 includes `jobs`, `batch_limit` and `max_batch` (largest observed file in rows, zero for no requests). It checks the exact partition of each round and keeps the original digest. Different settings can produce identical partitions. The report checks compatibility with supplied settings and cannot identify the original environment.

### Comparing raw answers with survey requests

Append `--raw-results` to either survey command above, or pass `raw_results=True` in Python. Keep the raw `SurveyMain`, `SurveyRuntime` and numbered `Survey_*` results as well as their projections. This [optional comparison](../audits/F249.md) checks the current unescaped AnTT list format, the answer for each request and every line of the saved projection. A different printer format requires separate review. The reader loads one raw evaluation at a time in addition to the request sets.

Schema 3 adds `raw_files` (the numbered results plus the two seeds) and keeps any supplied batch plan. Invalid input returns exit 2 and only the schema and status. The digest still describes the ordered projected rows and requests. A well-formed `missing` item can pass the comparison and still prevent assembly.

### Serial groups of backend pieces

For a source bootstrap in a disposable checkout, try

```sh
cd rattle
RATTLE_BOOTSTRAP_JOBS=2 RATTLE_BOOTSTRAP_SPLIT_MIR=1 RATTLE_BOOTSTRAP_PIECE_GROUP=4 ./bootstrap.sh
```

Unset or 1 keeps the original scheduling. With 2 or 4, the assembly step requests that many consecutive pieces from one AnTT process at a time. The last group can be smaller. Each normal form includes the original terms in order, starting with piece zero. The process limit is `JOB_MEMORY` GiB (default 4), subject to a smaller configured AnTT cap from the bootstrap driver. A group shares the step and value limits of one normalization. With a numeric setting, a failed group stops the build. Retry with smaller groups or the default in a clean work directory.

The option trades higher memory per invocation for fewer simultaneous loads of the backend. It affects the final piece evaluations in reference assembly and executable rechecks. It does not change layout batches, the theorem check or the Cargo image build. A supplied compiler skips this step. A check-only recheck bypasses it too.

With `RATTLE_BOOTSTRAP_PIECE_GROUP=auto`, assembly first tries groups of four. Only exit 3 with the process monitor message in the current group log triggers a [serial retry](../audits/F224.md) of that group's individual pieces. The process allowance stays the same. Each evaluation gets its own step and value budget. The group log is kept. Other failures and failed individual retries stop the build.

All schedules require a single positive piece count in canonical decimal form with a final newline and within the signed 64-bit shell range. A zero count would bypass the completeness check in piece zero.

Run `python3 -B tests/bootstrap_pieces.py -v` at the repository root for a small Linux assembly fixture with an AnTT stand-in. This tests word order, exact group boundaries and failure handling. Both grouped and single pieces must use [complete decimal word lists](../audits/F196.md) with a final LF. Even a failed read or an overflowing word in a middle piece must prevent publication. It cannot establish proof or bootstrap success.

Run `python3 -B tests/bootstrap_survey.py -v` to exercise the survey phase.
A batch read that fails after returning a prefix must be retried from the
original file or stop assembly. Only a successful projection with no matching
rows counts as an empty result. These tests use a stand-in for AnTT.

Run `bash tests/bootstrap_evaluate.sh` for the reference evaluator and retry
loop. A fresh or cached result must be a nonempty regular file. A failure
record or an error scanning for one stops that attempt. The empty list
`[]` is a valid value. Use a fresh WORK directory if a saved result fails
these checks. Passing this scan does not establish cache provenance or
detect every truncated term.

Run `bash tests/bootstrap_sources.sh` for reference syntax input checks.
The fixture injects failed byte reads and conversions before parsing. It
checks that a retry receives all source bytes and that a persistent failure
stops the batch before normalization.

Run `bash tests/bootstrap_names.sh` to check the reference frontend's
choice of naming jobs. A macro scan selects expansion in parts. At 400,000
source bytes the driver switches from direct naming to separate import and
finish steps. A read error in either decision or in a continuation check
must stop the driver.

Run `bash tests/bootstrap_omissions.sh` to exercise the last checks before
the reference driver publishes a program. A supplied list must cover every
observed line with its multiplicity. Leaving a list unset disables that
comparison. An empty file permits no entries. A failure to extract stubs or
read either side of a comparison must stop the driver. The driver also
[requires one complete path for every stub](../audits/F202.md) before
deduplicating paths. This check still runs with no supplied list.

### Comparing grouped pieces with retained Stage 1 results

On Linux, keep a trusted completed Stage 1 with its original checker, source
tree, cache, project mounts and individual piece files. Leave these inputs
unchanged during the comparison. From the community repository root run

```sh
export RATTLE_ROOT=/absolute/path/to/retained/rattle
bash tests/bootstrap_piece_replay.sh --first-group 4
bash tests/bootstrap_piece_replay.sh --all 4
```

Widths 2 and 4 use the production grouping code. The first command checks
piece zero through the end of the first group. The second compares every
piece, including any short final group. The script copies the project file,
source and warm cache into a temporary directory outside Stage 1. Allow
several GiB of free space there. Keep every absolute project mount available,
including dependencies outside the Rattle directory.

Select one group with `--group START WIDTH`. START must be a nonnegative
decimal index aligned to WIDTH and smaller than Count. A partial final
group ends at Count. For example, `--group 36 4` checks pieces 36 through
39 when available and reports an exclusive end. The optional trailing
`--process-memory NMiB` or `--process-memory NGiB` applies to every checker
call in any mode. Use 1 through 999999 without leading zeros. See the
[retained comparison](../audits/F222.md) for examples including a refusal.
A nonzero start skips the completeness check in piece zero.

The replay checks Target and Compiled, recomputes Count and evaluates each
requested group with one worker and a default 4 GiB process limit. It compares Count
and the unpacked normal forms byte for byte. A successful run prints one TSV
row per checker invocation (module, status, peak RSS in KiB and elapsed seconds)
and finishes with `MATCH` and the coverage. The timings exclude setup and
comparison. This measures reuse of a trusted cache. It does not assemble or
execute a compiler, establish a fixed point or recheck proofs from scratch.

Run `python3 -B tests/bootstrap_piece_replay.py -v` for the small Linux
fixture with a stand-in checker.

### Choosing a compiler before bootstrap cleanup

Run the driver with no arguments for the reference route. A faster rebuild
can use `./bootstrap.sh build/rattle` from the rattle directory with a trusted
compiler. A supplied compiler changes the trust assumptions. Neither route
preserves existing stage directories on a valid invocation.

Before starting, keep a separate copy of any compiler under `build/stage1`
through `build/stage5`. The driver rejects a compiler resolving inside those
directories or inside the generated call-table, mounts and x86-model trees,
including their .new directories. It also checks the fixed Stage 0 outputs
in build/cargo and build/compiler. Supply one nonempty executable file or omit
the argument entirely. A valid path can still be the wrong compiler. See
[the preflight tests](../audits/F221.md) for the limits.

### Building the standalone checker with less compiler memory

Stage 0 links the original AnTT workspace inputs and the local allocator under `build/cargo/standalone`. Cargo can then name the allocator relative to the workspace. The resolver writes its patched lock separately in `build/cargo/antt`. Cargo still runs from the AnTT checkout to select its toolchain. When comparing two clean builds, compare `build/cargo/release/antt` and the resolver lock. Intermediate Rust metadata can contain absolute paths. Use fresh checker caches after a binary change.

In a fresh disposable checkout with no prebuilt compiler, use

```sh
cd rattle
RATTLE_BOOTSTRAP_LIGHT_ANTT=1 RATTLE_BOOTSTRAP_SPLIT_MIR=1 RATTLE_BOOTSTRAP_JOBS=2 ./bootstrap.sh
```

The optional light setting selects the same two Cargo release overrides already used for the standalone Stage 0 checker when a compiler is supplied. It sets `lto=false` and `codegen-units=16`. Stage 1 still uses AnTT when no compiler argument is given. The later static image uses the original release settings. Omit the variable for the original behavior. Any set value other than `1` is rejected before cleanup.

The largest sampled rustc process used less memory in one comparison. The settings can affect checker runtime. They set no hard memory limit, and a single evaluation or the image build may still exceed the available memory. Keep a separate log and exit status for each build.

### Reducing memory retained while building the static image

The image build after the Stage 2 compilation can have a large single rustc process even with one Cargo job. On the pinned Linux toolchain, try the following in a clean disposable checkout from rattle

```sh
RATTLE_BOOTSTRAP_TRIM_IMAGE=1 RATTLE_BOOTSTRAP_JOBS=2 CARGO_BUILD_JOBS=1 RATTLE_BOOTSTRAP_SPLIT_MIR=1 ./bootstrap.sh
```

The optional setting passes `MALLOC_CONF=narenas:1,dirty_decay_ms:0,muzzy_decay_ms:0` through Cargo to the image build's children. It asks jemalloc to use one arena and release unused pages promptly. Other allocators may ignore it. This can increase build time and does not enforce a memory limit. It changes neither the release profile nor the choice of allocator linked into the generated program. Stage 0 uses its original environment. Omit the setting for the original image build. A value other than `1` fails before cleanup.

### Splitting code generation for the Stage 2 elaborator

To try the [measured combination](../audits/F57.md) from a separate Linux checkout, enter rattle and run

```sh
RATTLE_BOOTSTRAP_JOBS=1 CARGO_BUILD_JOBS=1 RATTLE_BOOTSTRAP_TRIM_IMAGE=1 \
  RATTLE_BOOTSTRAP_SPLIT_ELAB=1 ./bootstrap.sh
```

The new setting passes `--config profile.release.package.antt-elab.codegen-units=16` only to the image build. It works with either entry point and independently of the allocator setting. Omit it to retain the original profile. Other values, including an empty string, fail before cleanup. The standalone checker, overflow checks, appendvec assertions and fat LTO on the final image keep their existing settings.

Smaller code generation units can lower the peak for the elaborator and shift work to the final link. The measurement covers a single Cargo job with trimming and fixed image inputs. It gives no bound on total memory or elapsed time. Keep Cargo configuration fixed and use separate build directories for comparisons. The driver retains `build/cargo` across runs.

**Rebuild proof artifacts when changing this option.** The measured compiler changed its AnTT build ID without changing its source stamp. Use separate output directories and fresh AnTT caches. Keep matching contracts, theorems and interfaces with each compiler. Run `python3 -B tests/bootstrap_jobs.py` from the repository root to check driver argument ordering and invalid settings without building the image.

### Checking the compiler's file version

After generating the bootstrap sources in a complete Linux checkout, compare both source lists from rattle. Use a fresh build after changing the compiler or its Rust facade.

```sh
bazel build --jobs=1 //compiler/cli:source_hash
(
  set -euo pipefail
  source bootstrap/steps.sh
  stamp=$(hash_compiler)
  test -n "$stamp"
  printf %s "$stamp" | cmp - bazel-bin/compiler/cli/source.hash
)
```

The version in generated file headers now also covers the Rust files under compiler/antt-facade/src. It excludes facade tests and the generated compiler_source constant itself. Rebuild old interfaces, objects and proof artifacts together. Files written with the earlier stamp will be rejected even when their contents would otherwise be compatible.

The stamp is a compatibility check. It does not identify the entire toolchain, the AnTT source tree, build flags or the final executable. AnTT has independent checks for the parts it reads. Keep the executable digest and the source revision with each result.

### Checking saved bootstrap evidence

Keep a separate log per invocation and save the driver's actual exit code immediately. In an empty disposable checkout on Linux, with the dependencies already installed, run from the repository root

```sh
status=0
(cd rattle && RATTLE_BOOTSTRAP_JOBS=2 RATTLE_BOOTSTRAP_SPLIT_MIR=1 ./bootstrap.sh) > build.log 2>&1 || status=$?
python3 -B -m app.bootstrap_evidence build.log rattle/build --exit-code "$status"
```

During the build omit `--exit-code` to read the last complete stage marker and reference workload counts. Exit 2 with status incomplete is expected until a driver status is supplied. Never infer the exit code from saved artifacts.

For a Linux driver that a process supervisor directly observed terminating by signal, supply the positive signal number once with `--driver-signal`. For example, a Python subprocess return code of `-15` for the driver itself gives the following command.

```bash
python3 -B -m app.bootstrap_evidence build.log rattle/build --driver-signal 15 --piece-events
```

Use only one outcome option. Keep a shell status such as 143 as `--exit-code 143`. The status of a wrapper or checker cannot establish how the driver exited. With `--driver-signal` the [schema 5 report](../audits/F242.md) carries the signal, a null `driver_exit` and status `failed` for a readable, consistent log. The reader returns 1 and never checks the installed compiler in this case. All existing restart and event options still apply.

The reader accepts one trusted driver log with lines up to 1 MiB. It ignores unrelated diagnostics. A nonzero driver status produces failed and exit 1 for a readable, consistent log. A zero status requires the six ordered stage markers, the final equality message and the installed binary's digest. The tool compares stages 4 and 5 recursively, including empty directories, then checks the installed compiler. It never runs the binaries. Only matching artifacts and a matching log yield equal and exit 0. Invalid evidence yields exit 2. Use stable, trusted local paths and no links in the compared trees. The result does not identify the source revision, validate the log's provenance or certify any theorem.

#### Inspecting a resumed Stage 1 log

The default reader rejects repeated stage markers. For a trusted append-only log of the same source build interrupted after MIR planning, count the extra `Stage 1` markers. For example, after two restarts use

```sh
python3 -B -m app.bootstrap_evidence build.log rattle/build --stage1-restarts 2
```

This reads evidence only. It does not resume the driver. Running bootstrap.sh again removes previous stage directories. Keep the original logs and verify the inputs and workspace separately.

The count must be positive and exact. Only Stage 1 can repeat. Each completed attempt must report the same positive syntax batch count, the same nonempty sequence of crate names and the same positive MIR batch count. The last attempt may still be running. Schema 2 reports the restart count and the latest workload counters. Crate names stay private.

Pass `--exit-code` only with the actual final continuation status. The same ordered stages, trailer, installed compiler and recursive comparisons still apply. Success reports `resumed_equal`, distinct from an uninterrupted `equal` record. Matching workload markers cannot certify unchanged source bytes, cached evaluations, driver provenance or proof validity.

#### Counting memory fallback messages

```sh
python3 -B -m app.bootstrap_evidence build.log rattle/build --memory-events
```

This option selects schema 3 and adds `memory_events` to a readable report. Its `imports` and `finishes` fields count automatic split messages for the current crate after the syntax count and before the MIR plan. The `mir_groups` field counts messages announcing a retry of grouped translations in pairs or as individual batches after planning. Each refused pair that triggers another retry contributes its own event. Counts span all attempts when used with `--stage1-restarts`. Workload counters still describe the latest attempt.

Use `--piece-events` to select schema 4 with those three counters plus `memory_events.piece_groups`. This counts [auto assembly retry announcements](../audits/F230.md) in Stage 1. The group must start at a multiple of four below the current positive piece count, after this attempt's MIR plan. A short tail counts as one group. The counter accumulates across Stage 1 restarts. The current piece count does not carry over. Passing `--memory-events` as well still selects schema 4.

Use `--small-events` for schema 6 with all four counters and `memory_events.small_crates`. The corresponding API keyword is `small_events=True`. This option takes precedence over the earlier event schemas and also preserves a supplied driver signal. The count covers [small-crate recovery announcements](../audits/F246.md) in Stage 1 after a positive syntax batch count and before the MIR plan. At most one exact retry counts per matching crate announcement. Repeated announcements can count again, including across declared restarts. The reader counts messages visible in the log. It cannot establish whether the crate was eligible or whether recovery succeeded.

These are [messages in the supplied log](../audits/F174.md). A previously selected split can be reused silently. [Parallel MIR retries](../audits/F192.md) now reach the main log through the progress pipe. Older drivers can leave them only in the worker log. A message cannot establish which check hit the limit, whether recovery succeeded or whether the operating system killed a process. Omitting all event options and `--driver-signal` keeps schema 1 or 2.

#### Checking program bytes against saved pieces

On a trusted local tree after all writers stop, run

```bash
python3 -B -m app.bootstrap_pieces rattle/build/stage1/bootstrap.work rattle/build/stage1/bootstrap
```

For a retained reference run, supply its `work` and `program` paths instead. The command reads the program as data. Exit 0 reports schema 1, status `equal`, the piece and byte counts and the SHA-256 digest. Exit 2 reports schema 1 and status `invalid` for missing inputs, malformed pieces or different bytes. Numeric piece names must cover exactly zero through Count minus one. Logs are ignored. See [F214](../audits/F214.md) for format rules and memory measurements.

#### Checking a saved MIR plan

After the driver stops, use a trusted local project and its matching crate manifest. For example, run

```bash
python3 -B -m app.bootstrap_ranges rattle/build/stage1/bootstrap.work rattle/build/stage1/bootstrap.crates
```

For a [retained reference test](../rattle/reference/tests/README.md#keeping-a-run), use its `work` and `crates` paths. Keep the matching Stage 0 imports in the checkout. The command reads one range at a time and never runs a generated program. It ignores `calls`, which later stages can overwrite.

Exit 0 reports `consistent` with the crate count, range count and exclusive final endpoint. An unreadable, incomplete or inconsistent inventory returns 2 and reports `invalid`. Both JSON results use schema 1. The [inventory](../audits/F185.md) checks module structure. It cannot recover retries, identify the original compiler or tell whether verification succeeded.

To check the structure of a fresh dispatch as well, append `--group-width 1`, `--group-width 2` or `--group-width 4` after both paths. Schema 2 adds `group_width` and `groups` on success. Only multi-range StepTogether modules count as groups. Width one requires none. A cache hit can split a group, so a mixed restart can fail this stricter check with valid leaves. See [the retained comparisons](../audits/F199.md). For a fresh dispatch with pair retries, use `--group-width 4 --retry-pairs`. Schema 3 adds `pair_groups` and checks both child definitions against the four-way refusal logs. See [F207](../audits/F207.md) for the limits of this check.

### Planning MIR batches in smaller groups

Before starting MIR translation, Stage 0 matches each crate's starting
ID to a batch start in manifest order. The first must be zero. The last
endpoint cannot start a batch. If this fails, check the crate counts
and the saved Ends in a fresh WORK. Matching these boundaries cannot
detect a stale count that happens to match a different valid start.
See [the missing boundary regression](../audits/F113.md).

The batch test exercises both stage 0 paths with a stand-in evaluator through generation of the lookup tree. A small SOURCE_BYTES budget can put zero at the head of the planner's list. Both paths use zero only once, as the first start, and reject missing or non-increasing endpoints.

Before dispatching translations the driver compares each retained MIR invocation with the expected imports, crate and range. A raw result with its matching step can supply a missing module. An orphan module, empty result or module, inconsistent step, or extra module matching the later MIR scans requires a fresh WORK.

If interruption left a completed MIR module without its `pub mod MirN` line, the planner restores the line only after comparing the retained files. It checks the generated index for duplicate MIR registrations and requires complete declaration lines.

For an existing syntax, part or ordinary naming module missing its registration, Stage 0 [renders it again](../audits/F115.md) from the retained evaluation. It also covers BuiltIn and Definers. The index must end in a complete line before the first append. Use a trusted, single-writer directory with unchanged inputs. A lost index, other damaged entries or changed inputs require a fresh WORK. These checks cannot authenticate results.

For a new build in a disposable Linux checkout, set `RATTLE_BOOTSTRAP_SPLIT_MIR=1` alongside the job cap. Leave it unset or set it to 0 for the original planner. Both bootstrap entry points reject any other value before cleanup. With standalone stage0.sh, use fresh WORK and ANTT_CACHE_DIR directories after changing inputs or settings. Never combine outputs from unrelated runs.

The reference front end normally evaluates the weights of every item in one process. Grouped planning passes up to eight complete crates at a time to the same cut calculation. Each noninitial root has a nonzero ID equal to its crate ID. This forces a cut and resets the weight, so a group can start without any previous group's weight. Only the final group appends the total item count. AnTT concatenates the cuts before the original MIR translation loop. Proof checks, the item weights and the skipped and uncompiled item checks remain unchanged.

On a trusted Linux bootstrap that retained stage 1, run the replay from the repository root. Set SOURCE_BYTES to the original value if it was overridden. With little memory, start with just the grouped planner.

```sh
bash tests/bootstrap_batches.sh --planner grouped --process-memory 4GiB
```

Use `--planner whole` for the original planner. Omitting `--planner` runs both in order, stopping on failure. The optional process limit takes a positive whole number followed by MiB or GiB, without a leading zero. AnTT monitors each invocation, including prewarming. This is a sampled process limit and can be exceeded between checks. Omit it to keep the usual AnTT defaults. It does not constrain the entire build.

Use `--group-width 1`, `2`, `4` or `8` to limit the number of crates per group in the replay. The default is eight. You can compare both planners or select `--planner grouped`. A width does not apply to `--planner whole`. Normal bootstrap groups still contain up to eight crates.

The [replay](../audits/F171.md) measures prewarming separately. With `--prewarm all` (the default) it checks Every in a fresh cache. Use `--prewarm crate` to import each named crate in its own checker process before checking Every. More processes can help when loading dependencies together reaches the limit. Each selected planner gets an independent copy of the common project and cache. Each must run the expected number of calls and reproduce the original Ends file byte for byte.

```sh
bash tests/bootstrap_batches.sh --prewarm crate --group-width 4 --process-memory 2304MiB
```

Read the exit status, Linux child peak RSS and wall time for each invocation. Compare the maximum within each section. A prewarm failure leaves both planners unmeasured. The OS page cache can affect timings. CI uses `bash tests/bootstrap_replay.sh` with a stand-in to check generated expressions, dependencies, argument forwarding, cache isolation and failures.

## Limiting workers inside Bazel proof actions

Bazel's `--jobs` sets the number of concurrent actions. A single proof action normally requests at least 12 workers. A large theorem outside the compiler and standard library normally requests four. To cap each action's `--threads` argument at two, use

```sh
cd rattle
bazel test --jobs=1 --define checked=off --define rattle_proof_threads=2 //tests/runner/stack:stack_test
```

Omit the define to keep the original counts. The value must be a positive decimal integer with no leading zero. Higher settings cannot raise the original count. The ceiling applies to proof actions created by [proofs.bzl](../rattle/bazel/proofs.bzl). It leaves CPU and memory reservations, proof limits, compilation flags and bootstrap settings unchanged. The runtime may use auxiliary threads or reduce parallelism further. A large proof can still exhaust memory.

Changing the arguments can invalidate cached results. Recorded release results are keyed by the arguments too. Keep `checked=off` for fresh proof measurements. To inspect actions in a disposable Linux checkout with the pinned Bazel and cached dependencies, run `python3 -B tests/proof_threads.py -v` from the repository root. Set BAZEL to the absolute local Bazel executable if needed. The test uses aquery and does not run proofs. See [measurements](../audits/F13.md) for the separate native runs.

## Main compiler diagnostics

From the repository root run

```sh
python3 -B -m app.rattle_diagnostics rattle/tests/errors/bodies.stderr
python3 -B -m unittest discover -s tests -p native_rattle.py -v
```

The converter accepts one trusted, complete main frontend stderr file in UTF-8, up to 8 MiB. It checks the final count, locations, excerpts, underlines and known notes. Output contains only the count and one-based line and character column of each primary arrow. Duplicates stay in display order. Exit 0 means conversion succeeded. No compilation or proof verdict is inferred. Exit 2 covers missing locations, truncated reports, unsupported layouts, ambiguous paths containing colons and invalid input.

The native test requires the Linux build/rattle and matching core and std interface pairs from build/stage5. Set RATTLE_ROOT to the trusted rattle/ tree when it is outside this checkout. The test compiles the linked low fixture and checks each of the 286 frontend refusals against upstream stderr, including two unlocated module errors. A Windows checkout under WSL may contain five Git link placeholders. For those exact relative links the test reads the corresponding tracked files in third_party/rust. This accommodation applies only to the fixture run. Full builds require actual symlinks.

### Run the parser and expansion libraries' unit tests

Use a trusted Linux checkout with intact symbolic links and a trusted compiler.
By default `tests/native_syntax.sh` runs the full parser suite. To run only
the expansion crate's tests or only the smaller parser cases, choose one
of the following commands from the project root.

```bash
bash tests/native_syntax.sh expansion
bash tests/native_syntax.sh short
```

These compile and execute unproved test harnesses. The short selection lists
every excluded parser case. See [the expansion results](../audits/F220.md)
and [the full parser's memory requirements](../audits/F148.md).

### Check slice diagnostics

From the repository root with a trusted Linux compiler and matching Stage 5 interfaces, run `bash tests/native_slices.sh`. This checks the [three slice type errors](../audits/F248.md), their primary spans and the [v1 categories](../integration/DIAGNOSTICS.md) in both file modes. Accepted controls must produce nonempty objects. The test uses the same compiler overrides as the fragment tests.

### Check macro fragment diagnostics

From the repository root, use a trusted Linux build and its matching interfaces.

```sh
bash tests/native_fragments.sh
bash tests/native_fragment_spans.sh
```

The first script checks arm selection and refusals in both dialects,
including mistyped rule arrows and malformed bodies. The second
checks complete errors, expansion notes and the [v1 location](../integration/DIAGNOSTICS.md)
on multiline and repeated matchers, comments with multibyte characters and
definitions outside the direct source case. Both scripts use RATTLE_ROOT,
RATTLE and RATTLE_STAGE for an alternative source tree, compiler and interface
directory. A compiler used to build its successor writes interfaces for its
own version. Generate the next set with the successor before testing it.

### Check contract patterns and import diagnostics

On Linux, use a trusted compiler with the F23 facade and matching Bazel logic. From the rattle directory run `bazel build --jobs=1 --output_groups=hashes //bazel:logic` to generate the hashes. From the repository root run

```sh
bash tests/native_patterns.sh
```

Set RATTLE_ROOT to the trusted rattle directory and RATTLE to its matching executable if they are elsewhere. The test uses separate temporary directories and runs the contracts step untracked with one thread. It checks four successful outputs and seven refusals with no output, the expected error and a single primary location. Columns count characters. The macro example points to the invocation. No proof verdict is requested.

The location converter also recognizes missing contract imports for get_elem?, replicate, set, map, none, some and suc. It pairs the exact error heading with the expected module and name in a single advice line, including the observed None and Some spelling hints. Unsupported continuation layouts still fail conversion.

### Read theorem goal diagnostics

For [issue 1746](https://github.com/anthropics/rattle/issues/1746), add `--goals-json` to a direct `rattle theorem` invocation. Keep all existing inputs, including `--output`. Capture stdout separately from stderr. When the theorem checker returns errors, stdout contains one JSON object. The ordinary diagnostic remains on stderr. A failed proof still exits with an error.

```json
{
  "schema": 1,
  "error_count": 1,
  "groups": [
    {
      "kind": "tactic_failed",
      "function": "f",
      "goals": [{"name": "overflow_add-result", "line": 3}]
    }
  ]
}
```

* `error_count` counts all errors from the checker, including those without goal groups. The text renderer shows up to 100 errors. The JSON includes groups beyond that cutoff.
* A `tactic_failed` group lists only refused goals. An `unanswered` group lists the goals displayed for the function, which can include some already answered. An empty group list does not indicate success.
* `line` is the goal's one-based source line when known, otherwise null. It can differ from the function header. Names can change across edits. Treat names and locations as local to that run.
* Success and failures before theorem checking produce no goal report. Always check exit status and keep stderr. A trial can succeed without writing a theorem. Keep reports for private code local.

The [version 1 schema](../app/schemas/theorem-goals-v1.json) describes the compiler report. To get counts without printing names or source locations, run the reader from the repository root on a trusted local capture.

```sh
python -B -m app.goal_reports goals.json
```

The reader returns 0 for a well-formed error report and 2 for invalid or missing input. A valid error report still describes a failed check. The output gives the schema version, error_count, number of groups, unanswered_listed, tactic_failed and without_line. The last three count entries in unanswered groups, entries in failed tactic groups and entries with null lines across both kinds. Repeated entries count separately. Do not add these counts to estimate outstanding proof obligations.

The Python API `app.goal_reports.summarize(raw_bytes)` accepts a single UTF-8 JSON document up to 8 MiB. The CLI reads a regular file and rejects a final symbolic link. The reader additionally rejects duplicate keys, isolated Unicode surrogates, noninteger number spellings, values outside unsigned 64-bit range and more groups than errors. The size limit applies to this tool only. This format is separate from the Proof Lab exchange schema.

From a complete Linux checkout with the matching compiler and Bazel dependencies, run

```sh
(cd rattle && bazel test --jobs=2 //tests/runner/stack:stack_test)
bash tests/native_goals.sh
```

The native test checks both diagnostic kinds, macro locations, the text cutoff, a checker refusal without goals, a successful theorem, a frontend error and an invalid step. It compares the default stderr with the flagged run and checks a trial. Linux systems with /dev/full also exercise an output failure.

### Missing contracts in the typing step

Use a disposable Linux checkout with a trusted, matching compiler in rattle/build/rattle and the pinned Bazel. Build the checked library outputs before running the test. From the repository root run

```sh
(cd rattle && bazel test --jobs=2 //tests/runner/stack:stack_test)
bash tests/native_typing.sh
```

The test uses the default Bazel output layout and local call table. Set RATTLE_ROOT to the absolute rattle/ directory if needed. Changing the compiler can invalidate all generated files. Rebuild them together. The test creates a small total function returning an empty Vec. It produces a tracked theorem and an untracked one and checks each with all contracts, then without alloc. All typing outputs have separate cache paths. A duplicate input must retain the original duplicate diagnostic.

For [issue 1471](https://github.com/anthropics/rattle/issues/1471), the tracked case must identify the absent input, and the untracked case must advise checking transitive inputs. Both refusals must preserve AnTT's PartPasses error without advice about function size or a compiler bug. See [how the hint is selected](learning/COMPILER_INTERNALS.md#diagnosing-missing-contracts).

## Native AnTT checks

See also the [cache invalidation test](CACHE_TESTS.md) for the distinction between a warm report and a fresh kernel check.

Use a full clone on an x86-64 Linux filesystem with executable bits and symlinks. Windows cannot represent four upstream names including con.rs, Con.antt and two paths containing an asterisk. The Windows workspace intentionally omits these four paths with sparse checkout. A Linux shell over that same working tree is insufficient.

Use the Python dependencies in the README, a C compiler and rustup. The preflight checks representative source files and symlinks. It does not run installers or verify the actual installed versions. Cargo may download the pinned toolchain and dependencies.

```sh
python -B app/doctor.py --profile antt-build --strict
(cd antt && rustc -Vv && cargo build --locked -j 4 -p antt -p antt-core)
(cd antt && cargo test --locked -j 4 -p antt-terms)
(cd antt && cargo test --locked -j 4 -p antt --test omega --test search_omega)
python -B -m unittest discover -s tests -p native_antt.py -v
python -B -m unittest discover -s tests -p native_hover.py -v
(cd antt && cargo test --locked -j 4 -p antt --test antt_report --test cli_report_project)
```

By default the native suite uses antt/target/debug. To reuse trusted binaries built from matching sources, set ANTT_BIN_DIR to the absolute directory containing both tools. Missing executables fail the suite. Run only on trusted inputs in a disposable environment. The [native job](../.github/workflows/native-antt.yml) runs on relevant main pushes or manual dispatch.

The test compares no-cache project checks with standalone file reports. It verifies trust, declaration state, [diagnostics](../integration/DIAGNOSTICS.md) and a named term in fresh cached output. See [the checking boundary](learning/FORMAL_VERIFICATION.md). The checker tests do not run the Rattle bootstrap.

Run `python -B -m app.check_workload` for the [pinned core workload comparison](PERFORMANCE.md). It uses the debug executable by default and supports a second binary for before/after checks.

### Reproduce zero divisors in products

For [issue 1756](https://github.com/anthropics/rattle/issues/1756), run `cd antt && cargo test --locked -p antt --test omega zero_divisors`. Applying only the omega.rs test change to 14ce720f8 reproduces the refusal. The first test checks each positive declaration for admission and kernel work. It requires the arithmetic tactic to refuse both an incorrect bound and an identity with an unknown divisor. The second checks power and quotient equalities with sums at and just above the 64-term expansion limit.

For natural numbers the quotient by zero is zero and the remainder is the dividend. In a product the solver can use the corresponding equality for one factor at a time, including when the dividend is symbolic. The proof uses the existing native library lemma multiplied by the other factors. The usual product expansion limits still apply.

### Reproduce diagnostic read order

For [issue 1454](https://github.com/anthropics/rattle/issues/1454), run `cd antt && cargo test --locked -p antt-terms --lib refusal_reads`. In a disposable checkout, applying only the changes to src/tests.rs and src/tests/refusal_reads.rs under antt/crates/antt-terms to 5483b5599 reproduces all four failing cases. Reapply the changes to src/error.rs and src/trace.rs and run the full commands above. A correct result preserves the replacement diagnostic and lists each distinct dependency read at its first position.

### Reproduce hover selection

[Issue 377](https://github.com/anthropics/rattle/issues/377) describes the disagreement between a cursor on a delimiter and a selection covering the tuple. Run tests/native_hover.py via the discovery command above. Set ANTT_BIN_DIR to the directory of an earlier build to see the failures. For the editor library's own tests run `cd antt && cargo test --locked -j 4 -p antt-elab --lib tests::ide::`.

The editor records byte ranges with an exclusive upper bound. A tuple or nested action can occupy the entire pair of parentheses. Pure grouping has no node of its own. The search now includes nodes starting on the opening parenthesis if they end just past the closing one. The largest eligible range wins. The inner expression still wins for ordinary grouping. This changes which type and span the editor displays, with no change to elaboration or kernel judgments.

## Full compiler and proof suites

Follow [upstream requirements](../rattle/README.md#building-from-source), including AVX2, 32 GiB memory for bootstrap, gcc, Bash, GNU tools, rustup and Bazelisk as bazel. Allow 100 GB for full tests. From a fresh, disposable Linux clone run

```sh
(cd antt && rustup target add x86_64-unknown-linux-musl && cargo build --locked --release -p antt -p antt-core)
cd rattle
./bootstrap.sh
bazel test //tests/runner/stack:stack_test
bazel test --define checked=off //...
bazel test //compiler:proved //compiler:verdicts
```

Keep the last proof targets separate and mandatory. Recheck affected backend claims via [AnTT](../rattle/bootstrap/recheck/README.md). Record the revision, tool versions, stage comparison, binary digest, elapsed time, peak RSS and failures. The bootstrap script replaces build outputs. Never run it on a workspace containing irreplaceable build artifacts.

### Boolean values in inert attributes

Run `bash tests/native_attributes.sh` from the repository root with a matching main compiler and core and std interfaces. The script accepts the same RATTLE_ROOT, RATTLE and RATTLE_STAGE overrides as the fragment tests. It checks 32 object builds and 56 exact refusals across .rs and .rt. It also checks attributes emitted by a macro and which field documentation a derive receives. The [F123 comparison](../audits/F123.md) covers literal recognition and malformed tails. Erasing a well-formed inert attribute does not validate its meaning in rustc.

### Constant cycles inside expressions

From the repository root run `bash tests/native_cycles.sh` with the matching compiler and interfaces. The same RATTLE_ROOT, RATTLE and RATTLE_STAGE overrides apply. For a comparison using the [F123 compiler](../audits/F123.md) and its interfaces, use `bash tests/native_cycles.sh old`.

The [F131 checks](../audits/F131.md) compare complete diagnostics in both .rt and .rs, including the highlighted item. Some expressions such as a return or await in a constant would fail a later check as well. The test checks which error is reported first. Successful controls require a nonempty object. The walk still excludes closures and blocks containing items, and does not traverse types or generic arguments.

### Inclusive ranges in let statements and decimal suffixes in concat!

Use a matching Linux compiler and stage directory. The [F135 comparison](../audits/F135.md) uses the same RATTLE_ROOT, RATTLE and RATTLE_STAGE overrides as the other native scripts.

```bash
bash tests/native_statement_ranges.sh
bash tests/native_concat.sh
```

The first script exercises [324 main-compiler cases](../audits/F213.md), including [incomplete inclusive patterns](../audits/F201.md) in discarded fragments. It distinguishes the chosen arm by its return type and checks exact refusals, including the missing upper bound message. A deferred body must parse before the reader can inspect its patterns. The second needs the core, os, access, heap, global, alloc and std object files in the stage directory in addition to both interfaces and codegen interfaces for core and std. It links 16 trusted examples with `--unproved`, runs them with a timeout and compares the output bytes. It also checks 24 exact refusals. Both scripts cover .rt and .rs. They exercise the main compiler.

### Token boundaries in syntax diagnostics

Run `bash tests/native_token_boundaries.sh new` with the matching compiler and stage directory. Use `old` with the [F135 compiler](../audits/F135.md) for comparison. The 78 checks cover Rust and Rattle input, comments and gaps on both sides of the hash, lifetimes, raw names, contract words, dots and macro examples. Each refusal must have the expected full report and leave no object. The [F153 audit](../audits/F153.md) describes the original raw_names.rs regression and the lexer lookahead that fixed it.

Run `bash tests/native_union.sh new` for missing punctuation after a field called `union`. Use `old` on F153. The [diagnostic comparison](../audits/F189.md) includes both file modes and real unsupported items.

### Reference statement fragments

Run `bash tests/reference_receivers.sh` with the native checker, then the [reference suite](../rattle/reference/tests/README.md) in an isolated workspace. The `reference_statements.antt` fixture checks the selected arm or exact expansion for 115 inputs. These include direct pattern captures, nested ranges, repetitions and delimiters. [F166](../audits/F166.md) distinguishes falling through to another rule from a hard syntax error. The `macros/stmt.rt` program expects 115, including the effect of a binding shared across three repeated statements. The [F156 audit](../audits/F156.md) lists known differences between reference matching and the main compiler.
