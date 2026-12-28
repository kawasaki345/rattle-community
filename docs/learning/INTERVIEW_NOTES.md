# Interview exercise — review a planner benchmark

A teammate reports that grouping crates cuts bootstrap memory by 75.5% and
proves the compiler correct. What would you put in the release notes?
Use the public measurements available at `9ebdfc689`.

## Which percentage can you defend?

Each number is the largest peak resident set size (RSS) of any one planner
process, in KiB. The grouped route runs ten groups and one final join.

| Run | Whole | Grouped | Starting import cache |
| --- | ---: | ---: | --- |
| [F8](../../audits/F8.md#f8-planner) | 8,190,780 | 2,006,684 | Whole cold, grouped warm |
| [F9](../../audits/F9.md#planner-measurement) | 7,655,592 | 2,006,396 | Separate copies of one warmed cache |

The first row gives 75.5%, but two things changed at once. In F9 both
routes completed and matched the saved batch boundaries. Report
`100 × (1 − 2,006,396 / 7,655,592) = 73.8%` lower peak planner RSS in
that run. The eleven processes run in sequence, so their peaks do not add up.
Neither row measures peak memory across all bootstrap stages.

## Did the 4 GiB limit work?

In [F17](../../audits/F17.md#native-commands), the whole planner reported
out of room. Its peak exceeded the sampled limit by
`4,195,076 − 4 × 1,048,576 = 772 KiB`. A process can grow between samples.
Record the child status 3 and the driver's 255 together. Exclude this run
from comparisons of completed plans. If warm-up itself exits 2, check the
reference mounts before changing the budget.

## What passed?

F17's grouped run reproduced all 2,679 saved endpoints byte for byte.
That checks where to split translation. A wrong translation could still
use every correct boundary. The [backend theorem](../../rattle/bootstrap/BACKEND.md#the-theorem)
starts from MIR and assumes it cannot fault. The reference front end
remains [trusted](../../rattle/bootstrap/README.md#what-is-trusted).

## Try it on Linux

From the repository root, run `bash tests/bootstrap_replay.sh`. Find the
[fixture](../../tests/bootstrap_replay.sh) that returns 3 in place of the
saved endpoint 2. Even with a successful evaluator, the comparison must fail.

For [native replay](../../tests/bootstrap_batches.sh), use a trusted
bootstrap with retained Stage 1 modules and matching mounts. Run each
command separately and inspect its exit status.

```bash
SOURCE_BYTES=6000 bash tests/bootstrap_batches.sh --planner grouped --process-memory 4GiB
SOURCE_BYTES=6000 bash tests/bootstrap_batches.sh --planner whole --process-memory 4GiB
```

These invocations warm their caches independently. To reproduce the F9
cache setup on a host with enough memory, run `bash tests/bootstrap_batches.sh`
without options.

## Why measure prewarming separately?

AnTT checks the named dependencies before it can use their contents. A
single process loading them all may need more memory than planning the
whole program from a warm cache. In the [seven-crate replay](../../audits/F171.md)
the first check exceeded 2,304 MiB before either planner ran. Loading one
crate per process let both planners finish at that limit. Each process
exits before the next one loads its inputs. The compiled dependencies stay
in a shared seed cache, which is then copied for each planner.

A useful interview exercise is to identify what a smaller planner peak
establishes. With one checker at a time, take the maximum across the loader,
Every and planning rows. With concurrent workers, measure their combined
memory directly. Adding their individual peaks assumes they coincide.

## Why split a step that fits?

A whole std finish can fit during Stage 0 and still cost too much when a later verdict imports it. The checker caches results under the limits that produced them. It must respect the exact step budget because a tactic can use the remaining steps to choose a term. Comparing a successful isolated cache hit with a different limit can be misleading.

[The first verdict trials](../../audits/F175.md) vary the finish layout while preserving the generated crate values and checking the same case. [The seven-crate comparison](../../audits/F182.md) also measures the earlier cost. Ask which process set the peak on each route. A large reduction in the planner alone can turn into a much smaller reduction for the workflow once a different step sets the maximum.
