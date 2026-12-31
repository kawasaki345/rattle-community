# Choosing a memory budget for Rattle

On Linux x86-64, decide what you need to build before choosing a limit. The reference tests build a program and check verdicts. A source bootstrap also builds Rust tools, a compiler image and the later compiler stages. The image build can use more memory than any single reference worker.

## What has run

Each number below is the requested process allowance for **one AnTT checker**. Parallel workers can overlap. The process monitor can sample after a process crosses the allowance.

| Workload | MiB | Evidence |
| --- | ---: | --- |
| [Source bootstrap on an earlier revision](../audits/F194.md) | 3,072 | Resumed once during Stage 1. All 837 files in Stages 4 and 5 matched. The container allowed 12 GiB plus 3 GiB swap. A rustc sample exceeded 5,000,000 KiB. |
| [Source build with fixed-ten](../audits/F240.md) | 2,560 | Time guard stopped the build during typeck after 67 completed crates. The cgroup recorded zero OOM events. No compiler comparison. |
| [First compiler from fresh sources](../audits/F250.md) | 2,560 | Matched all 2,680 MIR ranges, 331 raw survey results, 419 pieces and both omission lists. Stage 2 started. |
| [Reassembly of the F194 Stage 1](../audits/F226.md) | 2,304 | Copied dependencies and existing translation modules. The smaller survey batches and one piece-group retry reproduced all 419 pieces and the executable. |
| [Fresh reference suite](../audits/F206.md) | 2,304 | Fixed import projections and two finish halves. All 257 cases passed. |
| [Fresh reference suite](../audits/F218.md) | 2,176 | Quartered finishes. One grouped MIR request needed individual retries. All 257 cases passed. |
| [Fresh reference suite](../audits/F229.md) | 2,048 | Split the fourth import part in two. All 257 cases passed. |
| Isolated [core](../audits/F236.md) and [std](../audits/F238.md) imports | 1,920 | Ten projections and six joins per import in separate trials with retained dependencies. |
| [Fresh reference suite](../audits/F239.md) | 1,920 | Fixed-ten imports with all three std rounds. All 257 cases passed after one grouped MIR retry. |
| [Compiler mir crate naming](../audits/F244.md) | 1,920 | Two direct attempts exceeded the process limit. Both recovered with import rounds on retained dependencies and reproduced the original bytes. |
| [Reassembly of the F206 reference program](../audits/F225.md) | 1,792 | Warm cache, 27 matching pieces and 109 program selectors. The verdicts and earlier phases were outside this run. |

These are observations on particular inputs. A new checkout may need more memory. The lower settings have yet to be demonstrated across all five compiler stages.

## Choose a worker count

Run `python3 -B -m app.bootstrap_resources` at the checkout root. The Linux estimate reserves 2 GiB and budgets 4 GiB per worker using visible memory and CPU constraints. If the report is partial and `suggested_jobs` is null, check the missing limits before choosing concurrency. Allow for other processes and disk space for caches, stage trees and logs.

- `RATTLE_BOOTSTRAP_JOBS` limits parallel jobs across the source bootstrap. For Cargo alone use `CARGO_BUILD_JOBS`. A lower Cargo setting still applies.
- `JOBS` sets reference concurrency. `JOB_MEMORY` is a GiB allowance for parallel rounds. A failed job may run again with fewer workers. The last serial attempt has no limit from this variable.
- `RATTLE_BOOTSTRAP_ANTT_MIB` covers the Stage 1 reference checker during a source bootstrap. For the standalone suite use `RATTLE_REFERENCE_ANTT_MIB`. Both settings also cover serial retries. Neither constrains rustc, the whole machine or the later compiler stages.

## Run the reference suite first

Use a clean Linux checkout with symbolic links intact. Export `ANTT` as the absolute path to the matching release checker and `RUN_UNDER` as an isolated [runner for unproved programs](../rattle/reference/tests/README.md). Start in the repository root with no inherited build overrides.

```bash
set -euo pipefail
: "${ANTT:?set ANTT}" "${RUN_UNDER:?set RUN_UNDER}"
export ANTT RUN_UNDER
base=$(mktemp -d)
base=$(realpath "$base")
mkdir "$base/cache"
(
  cd rattle
  ANTT_CACHE_DIR="$base/cache" RATTLE_REFERENCE_WORK="$base/suite" \
  JOBS=1 RATTLE_REFERENCE_ANTT_MIB=2048 \
  RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-six RATTLE_BOOTSTRAP_SPLIT_MIR=1 \
  RATTLE_BOOTSTRAP_MIR_GROUP=4 RATTLE_BOOTSTRAP_PIECE_GROUP=4 \
  RATTLE_BOOTSTRAP_SURVEY_BATCH=900 reference/tests/run.sh
)
python3 -B -m app.bootstrap_ranges "$base/suite/work" "$base/suite/crates" --group-width 4
python3 -B -m app.bootstrap_survey "$base/suite/work" --jobs 1 --batch-limit 900 --raw-results
python3 -B -m app.bootstrap_pieces "$base/suite/work" "$base/suite/program"
```

For the [1,920 MiB run](../audits/F239.md), change the two assignments above to `RATTLE_REFERENCE_ANTT_MIB=1920` and `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-ten`. Use new cache and suite directories. The first std round had the largest successful checker peak, so allow for variation across builds.

Check the runner exit and the failures file. The three host checks cover MIR ranges, projected survey rows and piece bytes. They cannot establish proof validity or replace the 109 executions and 148 verdicts. Use a new work directory when changing sources, tools or the [split mode](../rattle/reference/stage0/README.md#fixed-projections-with-import-rounds). The [AnTT equality](../audits/F227.md) concerns projections of the same input. It cannot authenticate saved files.

## Build and inspect the compiler

Follow the [source prerequisites](../rattle/README.md#building-from-source). Use a disposable checkout. **Starting bootstrap.sh clears the old stages** and the source route removes the previous installed compiler. Preserve trusted logs and outputs separately first. Passing a compiler changes the trust assumptions and bypasses the Stage 1 reference path.

For the historical settings, including the offline Cargo cache, use [F194](../audits/F194.md#inputs). To capture a new attempt with your chosen settings exported, run from the repository root.

```bash
log=$(mktemp)
rc=0
(cd rattle && ./bootstrap.sh) >"$log" 2>&1 || rc=$?
python3 -B -m app.bootstrap_evidence "$log" rattle/build --exit-code "$rc" --piece-events
```

Keep the actual driver status. Only use `--stage1-restarts 1` for a trusted combined log with one such restart. The option parses evidence and cannot resume a build. Retry counts are visible announcements. Check each outcome and the final trees independently. If a supervisor directly observed [signal termination](../audits/F242.md), use `--driver-signal` with the positive signal number in place of `--exit-code`. To include [small-crate retries](../audits/F246.md), replace `--piece-events` with `--small-events`.

## Respond to a memory refusal

1. Identify the process, stage and diagnostic. A checker exit of 3 by itself is ambiguous. A killed process or a failed module check needs separate investigation.
2. For a large import or finish, choose a smaller [projection layout](REGRESSION_TESTS.md#choosing-bootstrap-parallelism) in new work. For grouped MIR, inspect the individual retries before adjusting group width.
3. If a survey batch fails again in serial, reduce `RATTLE_BOOTSTRAP_SURVEY_BATCH`. The two-worker Stage 1 trial needed 300 instead of 900. Leave `BATCH` and `BATCH_BYTES` unchanged to preserve the layout.
4. For assembly pieces, `RATTLE_BOOTSTRAP_PIECE_GROUP=auto` can [retry a refused group](../audits/F224.md) one piece at a time under the same allowance. It requires the current process-monitor diagnostic and exit 3. A failed single piece still stops assembly.
5. For a Rust image peak, check Cargo parallelism and the [image experiments](../audits/F210.md). Changing `RATTLE_BOOTSTRAP_SPLIT_ELAB` can change the proof build ID. Rebuild and check matching proof outputs before comparing them.
