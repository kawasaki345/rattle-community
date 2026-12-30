# Compiling from source with AnTT

`stage0.sh` takes Rattle source to an x86-64 Linux executable, using only AnTT, Bash and the GNU utilities. The grammar's spec parses, the reference resolves, types and elaborates, the typed body's spec lowers to MIR, and [the backend](../../bootstrap/README.md) writes the machine code.

```sh
cat > crates <<END
core library/core/src/lib.rt
os library/os/src/lib.rt
access library/access/src/lib.rt os
heap library/heap/src/lib.rt os
global library/global/src/lib.rt
alloc library/alloc/src/lib.rt global
std library/std/src/lib.rt os access heap global alloc
app app/main.rt std
END
reference/stage0/stage0.sh --unproved crates ./app
```

Each line of `crates` has a crate's name, its root file relative to that list, and the earlier crates that it uses. The first is `core`. The last has `main`, which returns a `u8` or an `ExitCode`.

`core` alone takes a few minutes, and the compiler about two hours on 12 cores. Resolving `std`'s names takes 17 GB, whatever `JOB_MEMORY` is.

| Variable | Meaning | Default |
|---|---|---|
| `JOBS` | How many copies of AnTT run at once | 8 |
| `JOB_MEMORY` | How many GiB each may take. A batch that needs more is run again, with fewer jobs. | 4 |
| `MAX_TYPE_DEPTH`, `SEARCH_DEPTH`, `MAX_MACRO_DEPTH` | The limits, as the compiler's options of those names give them | The compiler's |
| `SKIPPED`, `UNCOMPILED` | Files that list the items which may be skipped, but for functions' bodies, and the functions which may be left uncompiled | Any may |
| `WORK` | A folder for the steps' results. A run goes on from what is there, so empty it when the source changes. | A new one |

A function, constant or static that the reference refuses is skipped with a note, and is an error only if the program needs it. The program has every static that isn't skipped, so it needs all that those name. So is a function, or any item outside the dialect, whose header is refused. So is an impl, but a function that calls through that overflows as it starts. A look-up passes over a refused header, which can be wrong code with only that note, so give `SKIPPED` where it matters.

A function with over 500 variables isn't checked after elaboration, so a bug of the reference that is an error in a short function can be wrong code in a long one.

Lowering's time and memory grow with the square of a function's length, and elaboration's with the product of a guarded pattern's alternatives. In a generic function, a constant array is built again each time that it is indexed.

It is only for programs that the compiler accepts and that don't panic. It checks no borrows, contracts, impl headers, exhaustiveness, `Send` or `Sync`, and an operator that overflows has no defined result, even in the Rust dialect. `bootstrap/README.md` lists what the backend leaves out.

## Community driver changes

The first syntax batch is numbered 100. This driver passes every batch to name resolution in source order, including 1000 and above. If a previous version created `Syntax1000_*.list`, start with a fresh `WORK`. Old naming results can omit part of the crate even when parsing succeeded. Keep the new driver's `.syntax-wide` directory with the rest of the work files.

Parallel syntax workers use the same process allowance for normalization and the subsequent module check. Each retry halves the worker count (rounding down) and doubles the allowance while workers still run in parallel. A completed normalization can be reused, but the worker checks the module again. The serial attempt, including a run with `JOBS=1`, has no per-round limit from `JOB_MEMORY`. The outer bootstrap driver can still enforce its own [AnTT cap](../../../docs/REGRESSION_TESTS.md).

### Import rounds

With a fresh, trusted work directory, set `RATTLE_BOOTSTRAP_SPLIT_NAMES=rounds` to compute large imports over several AnTT processes. The first manifest entry still uses the automatic route when large. Starting with the second entry, crates whose pieces total at least 400,000 bytes get one process per import round. A separate final import still checks the bindings. The final import and finish can each fall back to [checked projections](../../../audits/F152.md). Small crates keep the original path.

Keep the same source, options, tools, cache, `split-names-rounds/` and `src/.split-names-rounds/` on a retry. The driver recalculates every round even if a raw round file exists. It can reuse the final import and finish. A round does not carry enough information to validate bindings supplied from elsewhere. See the [std comparison](../../../audits/F130.md) and [seven-crate run](../../../audits/F132.md) for measured costs and limits.

Use `RATTLE_BOOTSTRAP_SPLIT_NAMES=rounds4` in a fresh WORK to keep the same import rounds and split **any** large import into an index header and four table quarters if the whole step reaches its process limit. This includes a large first manifest entry, which uses halves on fallback in `rounds`. Neither mode computes rounds for that entry. Finishes still fall back to halves. Keep `split-names-rounds4/` and `src/.split-names-rounds4/` together on restart. The [bounded comparison](../../../audits/F171.md) covers seven crates.

The [reconstruction checks](../../../audits/F227.md) cover halves, a header with four parts, and an extra split of the fourth part. The fixed-six schedule uses the extra split for large imports.

### Fixed projections with import rounds

Set `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-rounds` in a fresh WORK to choose the layout before starting a large crate. Imports use one header and four table quarters. Finishes use two halves. The first entry still skips import rounds. Later large entries keep them. The driver checks every projection and join. It never makes a speculative whole attempt for these steps. A failed projection still fails the build.

Keep `split-names-fixed-rounds/` and `src/.split-names-fixed-rounds/` together. This mode has no per-crate decision directories. Use the same manifest, sources, settings, tools and trusted workspace on restart. The layout adds processes for large steps that would have fit. It can help when a later use of a whole crate needs more memory than producing that crate. See the [first verdict experiment](../../../audits/F175.md) and [layout comparison](../../../audits/F182.md).

For smaller per-process allowances, `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-quarters` uses a header and four quarters for large finishes as well as imports. The planner reads the count from each finish header. Small crates still produce a whole result. This adds three normalizations and three projection checks per large finish compared with fixed-rounds.

Keep the two empty directories `split-names-fixed-quarters/` and `src/.split-names-fixed-quarters/` on restart. Use a new WORK when switching modes. The driver rejects half tables in this layout and conflicting whole results in both fixed layouts. A retry rechecks saved projections and their join. See the [lower allowance comparison](../../../audits/F218.md).

With `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-six`, each large import has a header, three quarters and two projections of the fourth quarter. This replaces one large normalization with two smaller ones. The driver checks each projection, checks the joined fourth quarter and then checks the full import. Both projections use the original import expression. No unsplit fourth import value is required. Large finishes retain the fixed-quarters layout. Import rounds, small crates and the first-entry rule are unchanged.

Start in a fresh WORK. Preserve both `split-names-fixed-six/` and `src/.split-names-fixed-six/`, including their location relative to the project. A previous check log or a partial `.new` file from generating the inner join can remain after a stop. The driver rewrites and rechecks the join on restart. A saved whole fourth import or a step for that whole part conflicts with this layout. Do not substitute files from a different run. The [2,048 MiB reference test](../../../audits/F229.md) includes a grouped translation retry and separate restart controls.

For large imports, `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-ten` evaluates the ten projections of [join_ten](src/Split.antt) directly from the same import expression. The header supplies the indexes. Nine other projections supply the name table. After checking all ten, the driver checks First, Second, Third, LeftFourth, Fourth and the full import, in that order. This adds four normalizations and eight module checks per large import compared with fixed-six. Large finishes and rounds follow the fixed-six schedule.

A small crate still starts with a single name_crate step. In fixed-ten only, if a preceding crate exists and that call returns 3 with the current process-memory diagnostic, the driver reports `names retry:`. It recomputes the import rounds, checks a whole Brought table and then checks the final Crate module before publishing its raw result. The checker allowance stays the same. A failure in recovery stops the run. The first crate and all other modes keep the original small-crate path.

Keep the original Crate log. A refused call can leave partial output with the `.out` extension. A failed final check can leave a rendered source and its registration. Only the raw Crate result marks a completed recovery. Without it, restart retries the direct call and recomputes every recovery step if needed. See the [small-crate comparison](../../../audits/F244.md).

Start in a fresh WORK. Keep `split-names-fixed-ten/` and `src/.split-names-fixed-ten/` together. A retry rechecks saved leaves and rebuilds the joins. In particular, LeftFourth is now a join. A saved LeftFourth raw value from fixed-six cannot be used. To compare results between stopped runs, see [comparing saved name tables](../../../docs/REGRESSION_TESTS.md#comparing-saved-name-tables).
