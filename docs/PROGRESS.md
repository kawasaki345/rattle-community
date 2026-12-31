# Progress

2026-12-23 · F1 · community/foundation · upstream 3237c1496bb7566637d2bacf51c67d8c984d4e56

The public fork initially matches upstream. Windows requires a sparse working tree. Native AnTT, Bazel, Rust and Rattle were unavailable in the inspected environment. No compiler bootstrap or proof result is claimed. F1 covers host tools and file compatibility.

## F1 integration

[Independent review and test record](../audits/F1.md) covers the staged implementation. Both reviewers passed the prototype. No review rework. Windows and WSL each passed 23 tests. Linux passed another five bootstrap graph checks and the AnTT scheduler self-test. See [handoff](AGENT_HANDOFF.md) for baseline failures, environment limits and next commands.

Run native tests in a disposable sandbox as [upstream recommends](../rattle/README.md#testing). They can execute unverified programs. No real proof or compiler build is certified by this increment.

## F1 revision 2

One correction after publication. The first workflow failed during YAML parsing. Quoting the pip command resolved the parser error. The [review record](../audits/F1.md) preserves the failure, retests and follow-up reviews. Inspect the [workflow runs](https://github.com/kawasaki345/rattle-community/actions/workflows/community.yml) for the latest hosted result.

## F2 · 2026-12-23

The two F1 revision 2 jobs passed ([run 1](https://github.com/kawasaki345/rattle-community/actions/runs/51377508285), [run 2](https://github.com/kawasaki345/rattle-community/actions/runs/51377511063)). F2 adds Linux native tests, a narrower prerequisite check and location-only diagnostics. See the [F2 review](../audits/F2.md), [handoff](AGENT_HANDOFF.md) and [local exchange](PROOF_LAB_INTEGRATION.md). The native workflow is new. Check its hosted outcome independently.

## F3 · 2026-12-23

All F2 jobs passed at 5483b5599, including [native Linux](https://github.com/kawasaki345/rattle-community/actions/runs/51393327722). F3 reproduces and fixes [issue 1454](https://github.com/anthropics/rattle/issues/1454) in this fork. The [F3 audit](../audits/F3.md) covers local tests, review and memory limits.

## F4 · 2026-12-23

All F3 jobs passed at d4d6fdfbb, including [native Linux](https://github.com/kawasaki345/rattle-community/actions/runs/51395367953). F4 corrects AnTT hover ranges for tuples and nested actions. The [F4 review](../audits/F4.md) distinguishes the command-line regression, manual language server check and upstream editor suite.

## F5 · 2026-12-23 UTC

The three F4 jobs passed at 414e69a7f, including [native Linux](https://github.com/kawasaki345/rattle-community/actions/runs/51399040285). F5 adds a [core workload comparison](PERFORMANCE.md) to native CI. The [review](../audits/F5.md) documents results, failed cases and limitations.

## F7 · 2026-12-24 UTC

All three F5 jobs passed at 51dbd5bf6, including [native Linux](https://github.com/kawasaki345/rattle-community/actions/runs/51401420921). F7 bounds bootstrap scheduling on request and adds a Linux resource snapshot and a native import invalidation regression. The [review](../audits/F7.md) separates test results from the live source build. A single evaluation may still exceed available memory.

## 2026-12-26 · F8

F7 [native Linux](https://github.com/kawasaki345/rattle-community/actions/runs/51516120762) passed. The separate local bootstrap finished through identical stage 4 and 5 trees under a 12 GiB container cap. F8 adds optional grouped MIR planning, native negative tests and a location-only stderr converter. The grouped planner reproduced all 2,679 boundaries under a 4 GiB per-process cap that stopped whole planning. See [evidence and reviews](../audits/F8.md) for the cache control, native checks and limits. No full grouped bootstrap or full compiler proof claim. Unreleased.

## F9 · 2026-12-26 UTC

Both F8 hosted tests passed ([run 1](https://github.com/kawasaki345/rattle-community/actions/runs/51906198512), [run 2](https://github.com/kawasaki345/rattle-community/actions/runs/51906198633)). The grouped projection example returned 0. With independent copies of a warmed cache, both MIR plans matched all saved boundaries. The largest planning process used 73.8% less RSS with grouping. See [measurement and limits](../audits/F9.md).

For [issue 1471](https://github.com/anthropics/rattle/issues/1471), a rejected typing step can now identify a recorded interface with no corresponding contract. The untracked path gives general advice. Both retain the AnTT reason. The optimized executable reproduced itself, two new 837-file trees matched and all 291 selected Bazel tests and the new native regression passed. This incremental comparison used an existing compiler. Full compiler verification remains open. Unreleased.

## F10 · 2026-12-26 UTC

Both F9 hosted checks passed ([first](https://github.com/kawasaki345/rattle-community/actions/runs/51917154214), [second](https://github.com/kawasaki345/rattle-community/actions/runs/51917153848)). The F9 compiler prover test also passed. The full compiler proof remains open.

The [zero divisor fix](../audits/F10.md) derives factor equalities for omega. All seven reported declarations and 256 generated true equalities passed. All 256 false controls were rejected. Review caught a power regression beyond the product limit. The corrected tactic passed the boundary cases, 190 integration tests and 144 package tests. Unreleased.

## F11 · 2026-12-26 UTC

The environment report now distinguishes a Rattle executable on PATH from Bazel's default compiler input. A [disposable Linux reproduction](../audits/F11.md) confirmed the missing input and byte-identical output after supplying the file. The strict inventory and AnTT profiles keep their original semantics. No release.

## F12 · 2026-12-26 UTC

Both community jobs and the native workflow passed on c1a8586e8. The main compiler now offers [goal diagnostics](REGRESSION_TESTS.md#read-theorem-goal-diagnostics) on theorem errors. A new loop required [two hand proof edits](../audits/F12.md). The original proof was rejected, then the actual prover test passed. The CLI test, 292 selected Bazel regressions and 286 desktop negative fixtures passed. Two optimized 837-file trees matched. This compiler still links the earlier AnTT image. No release.

## F13 and F15 · 2026-12-26 UTC

[Proof worker limits](../audits/F13.md) reduced individual alloc and core theorem peaks by 15.5% and 18.0% in the sample. All six outputs were byte-identical to baseline. The two-worker stack test completed, including core and std. Competing independent build commands can still exhaust headroom. [MIR endpoint validation](../audits/F15.md) prevents a duplicate first translation at small budgets. It preserved all 2,679 saved default intervals. No change to the kernel or proof limits.

## F16 · 2026-12-26 UTC

Both [first](https://github.com/kawasaki345/rattle-community/actions/runs/51930082046) and [second](https://github.com/kawasaki345/rattle-community/actions/runs/51930082074) community jobs passed on 64c21ca81. AnTT [retains a known cgroup bound](../audits/F16.md) when cache statistics cannot be read. The failing synthetic case went from 700 to 100 bytes of headroom. The combined meter and term regressions passed on Linux. This is separate from the earlier bootstrap measurements.

## F17 · 2026-12-26 UTC

The F16 [native workflow](https://github.com/kawasaki345/rattle-community/actions/runs/51930319479) and both community workflows passed. The [F12 proof_terms theorem](../audits/F12.md#single-worker-follow-up) finished with a single worker in 1,269.96 seconds at a peak RSS of 8,900,984 KiB. This was the direct theorem action only. An additional local scheduler probe with a zero-headroom callback timed out building antt-elab after ten minutes, before executing the probe.

The [planner replay](../audits/F17.md) can now select a single path and apply a per-process memory limit to AnTT prewarming and measurement. This lets a small builder check grouped planning without running the larger whole planner first.

## F18 · 2026-12-26 UTC

The [theorem report reader](../audits/F18.md) validates local F12 captures and counts entries without printing names or locations. All five native fixture reports matched, including a 101-error report and a checker refusal without goals. This host tool is independent of Proof Lab exchange and checker decisions.

## F19 · 2026-12-26 UTC

The [MIR batch example](learning/COMPILER_INTERNALS.md) and [proof maintenance example](learning/FORMAL_VERIFICATION.md) explain the F15 and F12 regressions. Acceptance and risk passed the updated wording in 4f18ccafd. It distinguishes the stand-in test from the native reproduction. The independent [F14 build](../audits/F14.md) passed preflight and entered Stage 0. No stage equality result yet.

## F20 · 2026-12-26 UTC

Integrated [Md. Jehadur Rahman Emran's Linux RSS reader](https://github.com/JehadurRE/rattle/commit/91e2342d10851cb5694d8710a933a5f48abec9f3) in 0714f0f79 with the original authorship. Our [checks](../audits/F20.md) reproduced a truncated value and an absent value with synthetic files. All nine lengths, thirteen Rust tests, formatting and Clippy passed. The existing F16 cgroup fallback is retained. No release.

## F22 · 2026-12-26 UTC

[Bootstrap evidence checks](../audits/F22.md) verified the saved F7 result and rejected stale success when the driver status indicated failure. All three push jobs on e5b311277 passed. F14 entered Stage 1 after the standalone checker built in 28m 59s. No F14 equality claim.

## F24 · 2026-12-26 UTC

[Paired local replies](../audits/F24.md) now distinguish even tasks with identical manifests and different diagnostic lines. The v1 files and commands remain compatible. F14 standalone AnTT accepted the demo and rejected both the hole and a missing name.

## F25 · 2026-12-26 UTC

The [F21 comparison and F25 opt-in](../audits/F25.md) reduced the highest observed Stage 0 rustc high-water mark by 16.7% in a single comparison. Backend reports and grouped plans matched. The light checker used slightly more peak RSS in the grouped replay. F14 passed the 76-crate planning step. The [zero-headroom scheduler probe](../audits/F16.md) agreed with the single-worker cache after an import changed. All three push jobs on b1fa95bd1 passed.

## F26 · 2026-12-26 UTC

The [Linux session observer](../audits/F26.md) measured F14 without collecting command lines. A 31-sample window matched the independent AnTT high-water mark. Earlier samples differed, as separate scans can miss peaks. Both hosted push checks on 22ccb042d passed.

## F28 · MIR resume validation

Both planners now check retained translation steps before starting any translation. All 16 negative cases reached mock assembly on 78bfd81d0 and failed before dispatch on the revision. The [F7 plan replay](../audits/F28.md) accepted all 2,679 retained invocations. WSL passed 97 host, 27 exchange, five graph and nine job tests plus the cuts, replay and parallel harness cases. Windows passed the host suite with six skips and all 27 exchange tests. Both workflow files parsed.

## F23 · Contract patterns

Integrated two attributed changes and fixed nested field labels and large imports. The [native comparison](../audits/F23.md) covers 13 facade targets, the upstream refusals target, eleven paired contracts and the 286 frontend fixtures. The final assertion formatting rerun executed check_test and reused twelve cached passes. These results use a relinked compiler. F14 remains a separate source build.

## F30 and F31 · Contract diagnostic coverage

The native pattern script distinguishes the two compiler builds. Primary location extraction now handles seven known contract import hints, including the actual optional spelling suggestions. [Tests and limits](../audits/F30-F31.md) cover both compiler outcomes and converter refusals. The full source bootstrap and image memory experiment remain independent.

## F32 · Stage 1 memory

An explicit per-process setting covers checks and serial retries, preserving any smaller parallel limit. Real evaluation failed at 32 MiB and reproduced Mir0 at 4096. The backend check used some cached imports. See [the regression and limitations](../audits/F32.md). WSL also passed the native frontend suite after local F23 installation.

## F33 · Located Rattle diagnostics for v1

A separate local adapter classified 78 of 999 upstream primary errors with explicit heading rules and marked the rest other. All 999 locations and their order were preserved. Both unlocated reports failed. See [F33](../audits/F33.md) for schema and native checks. No remote consumer or checker was invoked by the adapter.

## F34 · File compatibility across facade changes

Both source generators now cover the production Rust facade and agree on fd1e1f7953b2f5a5. Two complete optimized trees matched across 837 files. Old interfaces fail explicitly. The proof example previously failed a separate AnTT check, and now rejects the older file version first. See [F34](../audits/F34.md). The [F32 cold run](../audits/F32.md) elaborated all 1,712 imports without cache hits.

## F35 · Long reference runs

The reference build now reports worker selection and completed translations, including cache hits. Both planner fixtures preserved failure behavior and avoided duplicate counts. A two-worker [replay](../audits/F35.md) emitted 28 progress records for 2,679 retained calls with no evaluation. The separate F14 run predates this display.

## F29 · 2026-12-26 UTC

[Static image comparison](../audits/F29.md) found a 5.34% lower largest rustc peak in one pair. The image and relinked compiler matched byte for byte. The trimmed run took longer. RATTLE_BOOTSTRAP_TRIM_IMAGE=1 is optional and only affects image construction.

## F37 · 2026-12-26 UTC

[AnTT core text](../audits/F37.md) now retains numeric level parameters in copied terms. Both numerical counterexamples failed the original independent read-back comparison. The revised package passed 510 checks.

## F38 · 2026-12-26 UTC

[Pattern binding check](../audits/F38.md) closes a documented Rust compatibility gap. The previous main compiler accepted 20 invalid examples. The revised compiler matched all 32 expectations, including inferred borrows. The crate's contracts, theorem and typing actions passed.

## F39 · 2026-12-26 UTC

[Diagnostic validation](../audits/F39.md) rejects impossible source sizes and inconsistent import suggestions. Exact compiler headings now classify six more positions. A long-path regression covers the memory issue found during review.

## F41 · 2026-12-26 UTC

[Local proof recheck](../audits/F41.md) now requires fresh declaration and hole evidence alongside both process statuses. Two native tool pairs passed the demonstration. The F37 cross-package printer suite also passed all 16 tests.

## F42 · 2026-12-26 UTC

[Shared allocator preflight](../audits/F42.md) protects existing build outputs on damaged checkouts and read errors. The prior driver cleared the old stage before reaching the compiler.

## F36 and F44 · 2026-12-26 UTC

[Stage 0 allocator measurements](../audits/F36.md) did not justify a second memory option. Changing only the local patch path restored the baseline executable. The [binding guide](learning/TYPE_SYSTEM.md) traces three F38 patterns through the type checker.

## F45 · 2026-12-26 UTC

[Backend batch validation](../audits/F45.md) prevents non-progressing layout loops and preserves outputs on invalid input. Six controlled layout comparisons matched the old results.

## F46 · 2026-12-27 UTC

[MIR resume validation](../audits/F46.md) now compares completed modules to the rendered raw results before dispatch. Both planners rejected all six new corruption cases.

## F47 · 2026-12-27 UTC

[Resumed bootstrap evidence](../audits/F47.md) uses explicit restart counts and a separate success status. Default duplicate-stage rejection remains intact. The real F14 log is incomplete.

## F40 and F48 · 2026-12-27 UTC

[F40](../audits/F40.md) matched all 839 files after rebuilding with the revised static image. The ignored local compiler and four interfaces were replaced after backup. [F48](../audits/F48.md) requires an exact cross-build rejection and two same-build controls.

## F43 · 2026-12-27 UTC

The standalone checker now resolves the allocator under a common workspace. Two clean light builds from different paths matched byte for byte, including their separate resolver locks. See [the experiment and limits](../audits/F43.md).

## F51 · 2026-12-27 UTC

The bootstrap driver now checks dependency reads before consuming their output. On an interface failure it drains started tasks and propagates failure through conditional callers. See [F51](../audits/F51.md).

## F52 · 2026-12-27 UTC

Automatic Stage 1 parallelism now respects visible finite cgroup v2 memory ceilings where the helper is available. Empty host estimates no longer select zero. See [the real and simulated inputs](../audits/F52.md).

## F53 · 2026-12-27 UTC

Bootstrap and recheck now reject missing or ambiguous roots before the affected invocation. Recheck validates graphs and preserves old listing work on invalid input. [F53](../audits/F53.md) compares real MIR outputs.

## F50 · 2026-12-27 UTC

Adapted explicit expr_2021 macro matching in the main compiler. Both dialects pass the focused cases and the expansion contracts, theorem and typing actions passed. [F50](../audits/F50.md) separates compatibility observations from proof evidence.

## F56 · 2026-12-27 UTC

The demo rechecker can require both kernels for a fresh object of the reviewed candidate. The exchange reply remains unverified. See [F56](../audits/F56.md).

## F54 · 2026-12-27 UTC

The main compiler now distinguishes missing and unknown macro fragment specifiers. F50 failed 10 of 48 cases on wording. All 48 now pass. The three existing expansion checks passed and 839 files matched on repeated optimized builds. See [F54](../audits/F54.md) for the comparison, limits and test commands.

## F59 and F49/F55 · 2026-12-27 UTC

The v1 adapter recognizes the two [F54 fragment errors](../audits/F59.md) as parse. All 16 refusal projections passed with the local compiler. Separate [standalone checker trials](../audits/F49.md) observed 0.53% and 3.51% lower peak RSS in antt_elab. F55 also took longer in the timed planner calls. We retained the existing driver settings.

## F66 · 2026-12-27 UTC

The static image build honors a standalone CARGO_BUILD_JOBS setting while retaining its clean environment. In a [native probe](../audits/F66.md), one requested job now gives one instead of six. Both reviewers also passed the isolated candidate 51d0c04c5. Its Linux export passed 19 scheduling, 15 graph and 8 recheck tests plus MIR cuts and replay. This is a scheduling correction. We did not measure a new whole-build peak.

## F62 and F67 · 2026-12-27 UTC

The main compiler locates unknown fragment names and missing specifiers in directly written module rules. All 68 focused cases passed. Expansion and resolution each passed contracts, theorem and typing checks. See [F62](../audits/F62.md) for the build, proof scope and installation. The [v1 adapter](../audits/F67.md) now identifies 92 more unsatisfied trait requirements in the corpus, preserving all 999 primary positions.

## F63 · 2026-12-27 UTC

Added source-linked semantics and language notes, maintenance priorities, measurement gaps and interview exercises. The two documented native targets passed on the retained F12 checkout with cached dependencies. See [F63](../audits/F63.md) for the limits. The prior F62/F67 push passed both community workflows and the native AnTT workflow.

## F75 · 2026-12-27 UTC

Updated the unreleased changelog and linked three [public experiments](RESEARCH.md) from the README. Both standalone checker pairs passed the native suite and workload comparison in WSL. See [F75](../audits/F75.md).

## F14 · 2026-12-27 UTC

The [recovered F12 source bootstrap](../audits/F14.md) exited 0 after two Stage 1 continuations. All 837 files agreed across stages 4 and 5. The cgroup recorded zero OOM kills. The final frontend regression passed. Risk and acceptance requested clearer replay counts, build mode and test provenance, then approved evidence tree 5fcb05881. This run used trusted caches and predates the later driver changes.

## F70 and F79 · 2026-12-27 UTC

The [main compiler](../audits/F70.md) now locates a repeated matcher binding and distinguishes a local choice from multiple complete matches. Expansion and resolution passed the seven recorded checks. Optimized rebuilds matched across 839 files. The [v1 adapter](../audits/F79.md) recognizes 14 definite resource overruns, changing two of 999 upstream projections without moving any position.

## F61, F68, F71–F74, F77 and F78 · 2026-12-27 UTC

The [serial groups](../audits/F61.md) trial reproduced 418 piece results and the Stage 1 executable. The highest group peak was 2,859,940 KiB. A [replay tool](../audits/F68.md) compares against retained values. [Survey batching](../audits/F74.md) can now be adjusted independently of layout. The default settings remain unchanged. The reference driver propagates errors from [survey input](../audits/F71.md), [byte conversion](../audits/F72.md), [omission lists](../audits/F73.md), [evaluation results](../audits/F77.md) and [naming decisions](../audits/F78.md).

## F84 · 2026-12-27 UTC

[Sample coverage](../audits/F84.md) adds optional gap checks to the Linux memory observer. Pausing a disposable observer retained all ten samples and exposed a gap only in the budgeted run. WSL passed 128 host and 48 integration tests in the working tree. Windows ran the same suites with 11 and one skipped respectively. The integration suite included pending diagnostic work.

## F85 and F86 · 2026-12-27 UTC

[Reference assembly and scheduling](../audits/F85.md) stops after failed item checks and explicit static list reads. Replaying the F14 layout reproduced 828 files. With an 8 GiB job budget, the automatic count fell from two to one on the 12 GiB builder. WSL passed 131 host and 48 integration tests in the working tree including pending diagnostics. Windows ran the same suites with 11 and one skipped respectively.

## F69 · 2026-12-27 UTC

[Proof terms](../audits/F69.md) passed the full Bazel target on the retained F12 compiler and its inputs with one thread per proof action. The theorem and typing actions ran in the sandbox. The theorem matched the prior direct replay. No cgroup OOM event was recorded. The compiler verdict remains separate.

## F87 and F88 · 2026-12-27 UTC

[Grouped MIR translations](../audits/F87.md) preserved the native prints in four pilot groups and the 8,037 files in a separate recorded replay. Grouping raised the observed peak per process. The default remains one range. WSL passed 136 host and 48 integration tests with pending diagnostics. Windows ran the same suites with 11 and one skipped respectively.

## F57, F76 and F90 · 2026-12-27 UTC

[Image comparison](../audits/F57.md) measured 8,213,572 versus 5,095,052 KiB for the largest recorded rustc child on two fresh one-job targets with trimming. The second build splits antt-elab. Its image matched a separate warm build of that configuration. Proof readers rejected cross-build artifacts in both directions. Added RATTLE_BOOTSTRAP_SPLIT_ELAB as an opt-in driver setting. All 22 scheduling and 15 graph tests passed.

## F80 and F81 · 2026-12-27 UTC

[Matcher diagnostics](../audits/F80.md) now identify missing repetition operators at the closing group or separator for direct rules and report the new heading as v1 parse. All 42 native cases, 48 Linux integration tests and seven selected compiler actions passed. Three optimized builds agreed. No statement or proof obligation was removed.

## F93 · 2026-12-27 UTC

[Reference harness](../audits/F93.md) now propagates checker and input read failures. The new Linux regression passed ten scenarios. The previous harness reported success in four failure cases.

## F94 · 2026-12-27 UTC

[MIR cache recovery](../audits/F94.md) restores missing registrations for validated modules before dispatch. A native import that failed on the incomplete index passed after repair. The full retained 2,679-call plan matched twice.

## F95–F98 · 2026-12-27 UTC

The [large name table experiment](../audits/F98.md) reproduced a 3072 MiB refusal in the core import. Splitting its trie reduced the higher of the two normalization peaks by 31.58% in a paired 4608 MiB run, at a 41.57% CPU increase for those calls. The opt-in driver kept each of 74 native calls below 3072 MiB, including the first MIR batch. The separate empty-scope shortcut had no measured benefit. No change to the default schedule.

## F99 and F100 · 2026-12-27 UTC

[Rendering and entry reads](../audits/F99.md) now stop before publishing a module on producer failure. WSL passed seven rendering fault cases, a Translated control, three failed reads of Main and the normal entry case. Linux replay reproduced 11 original modules and the 2679-range Whole module byte for byte. The rendering path needs temporary disk space.

## F101 and F102 · 2026-12-27 UTC

The [seven-crate replay](../audits/F98.md#f101--seven-crates-including-std) reproduced 938 MIR ranges and two selected bodies. The split std import still exceeded 3072 MiB. Only the retry at 4608 MiB for std completed the comparison. [F102](../audits/F102.md) propagates a failed nested write and reduced median shell replay time from 3.581 s to 0.204 s for 2679 ranges.

## F91 and F92 · 2026-12-27 UTC

[Negative literal receivers](../audits/F92.md) now preserve the operand in a leading body substitution before a dot. The original reference normalized the regression to false. The candidate normalized to true and passed the reference and bootstrap proof checks. A resumed Stage 0 run passed 106 programs and 147 verdict cases. The later template positions remain limited.

## F106 · 2026-12-27 UTC

[Reference verdict errors](../audits/F106.md) now include the test path, checker status and diagnostic. An intentional 64 MiB refusal returned 3 and identified the case. A 4608 MiB replay passed 253 cases using the saved F92 program. All six Linux harness tests passed.

## F109 · 2026-12-27 UTC

The [native workflow](../audits/F109.md) now runs the reference receiver fixture against its debug checker. The local debug replay passed in about seven seconds using a fresh fixture cache.

## F103–F105, F107, F108 and F110 · 2026-12-27 UTC

[Four-way imports](../audits/F110.md) store indexes separately for later large crates. The integrated seven-crate replay completed all 164 measured checker calls under 3072 MiB with a peak of 3046808 KiB. Repeating the indexes in every part had exceeded the limit. All 938 ranges and the selected core and std MIR results matched F14. Mode 4 costs extra CPU and remains opt-in.

## F113 · 2026-12-27 UTC

[MIR crate starts](../audits/F113.md) are checked before dispatch. Eight inconsistent inputs previously reached MIR and a long count could silently select the wrong crate. The new fixture passed. The 2679-call F14 plan and both 938-call F107 and F110 lists matched.

## F111 and F112 · 2026-12-28 UTC

[Cold seven-crate naming](../audits/F112.md) reproduced all 171 syntax and part results with an empty AnTT cache. The highest of 335 checker peaks was 3,047,156 KiB. Nine reloaded name tables matched across two projects. The original unsplit core import check needed a higher ceiling.

## F114 · 2026-12-28 UTC

The reference matcher recognizes explicit expr_2021 captures. The [focused comparisons](../audits/F114.md) cover 19 assertions and seven executable arm choices. Both main compiler extensions and Rust 2024 returned 117. The reference, bootstrap proof and Stage 0 checks passed. The full reference test run is separate.

## F115 · 2026-12-28 UTC

An interrupted Stage 0 module write left a source file without its registration. The [native reproduction](../audits/F115.md) returned NoModule twice. Rebuilding from the retained syntax result restored the original bytes, with one registration on both attempts.

## F116 · 2026-12-28 UTC

The reference ident matcher now captures keywords without changing ordinary names. [F116](../audits/F116.md) records the failed original keyword and repetition probes, the new matches, three executable controls returning 107 and the separate proof checks.

## F117 · 2026-12-28 UTC

A grouped MIR process that reaches its memory limit can now retry the original ranges in the same worker. [F117](../audits/F117.md) reproduced exit 3 at 3072 MiB and compared 24 files from the recovered cli ranges and an unsplit core group.

## F118 · 2026-12-28 UTC

The original resolve import exceeded 3072 MiB in an isolated replay. The [split replay](../audits/F118.md) completed all 18 measured calls under that setting. Both reloaded results matched F14. The F82 run completed 2,679 MIR batches with the same 146 skipped lines as F14 and reached backend surveys.

## F122 · 2026-12-28 UTC

The reference now rejects a mistyped arrow when visiting a macro rule. The [same program](../audits/F122.md) changed from valid to the expected invalid verdict. Fresh-cache probe checks, the reference check and the separate bootstrap proof check passed.

## F124 · 2026-12-28 UTC

The strict restart reader rejected the [F117 worker notice](../audits/F124.md) as a second plan marker. The exact message is now recognized only after planning. Failed builds stay failed and mismatched attempts still fail validation.

## F121 · 2026-12-28 UTC

The main expander now marks `->` or `=` between otherwise well-delimited rule groups. The v1 adapter recognizes the exact parse heading. Three optimized builds agreed. Linux passed 62 fragment and 28 span cases and seven expansion and resolve checks. See [F121](../audits/F121.md) for the baseline, further tests and proof scope.

## F123 · 2026-12-28 UTC

The main compiler now accepts boolean literal values in inert attributes and rejects incomplete or prefixed literals. The [Open Rattle port](../audits/F123.md) passed 88 object tests, three direct examples, three matching optimized builds and seven expansion and resolve checks. The earlier compiler failed 35 of the 88 cases.

## F123 installation and F82 recovery · 2026-12-28 UTC

After d41e97b4d we backed up the F80 compiler and four interfaces, verified the replacement digests and ran all six object scripts and 286 upstream error fixtures on the installed files in WSL. The separate F82 build resumed Stage 1 on f2fa3e0ec after an interruption with 2,519 complete MIR pairs. It generated 419 code pieces and entered Stage 2. Sorted skipped paths and raw uncompiled paths matched their respective lists. The builder clock jumped during Stage 2. No uninterrupted timing or final equality is claimed.

## F125, F126 and F128 · 2026-12-28 UTC

Under the same 3072 MiB process setting, automatic naming kept both elaborate steps whole. Only the resolve import needed splitting. Both retries repeated checks with no normalization. Reloaded results matched the retained F14 inputs. See [costs and limits](../audits/F125.md). A [failed module lookup](../audits/F128.md) now stops registration. The Target and Compiled checks passed twice with trusted dependency caches.

## F129 · 2026-12-28 UTC

A partial second read of the call table lock generated 23 of 27 source files and changed the library digest without failing. The generator now builds the index in order from a single read and checks an unterminated final entry. [F129](../audits/F129.md) compares the full mount trees and all 37 lines of logic hashes on d41e97b4d.

## F127 · 2026-12-28 UTC

[Seven-library replay](../audits/F127.md) of the F126 and F128 driver under 3072 MiB per process. The core and std imports retried as projections. All finished crate values, the 938 planned ranges and both selected translations matched F14. A second run performed 140 checks with no new normalization. The peak successful check used 3,091,056 KiB.

## F114 full suite · 2026-12-28 UTC

The [F114 program and verdict suite](../audits/F114.md) passed 254 cases under a 3072 MiB cap on every checker process. Independent replay matched all 107 programs, including expr_2021 at index 34. All 147 verdict sources, registrations and process statuses matched. The largest individual RSS was 3,048,060 KiB. No Stage 0 restart or higher verdict cap was needed.

## F136 · 2026-12-28 UTC

[Reference run retention](../audits/F136.md) adds an opt-in new directory and corrects relative TMPDIR cleanup. Eleven harness tests passed on two Linux environments. An actual 32 MiB checker refusal retained its project and log, refused reuse and cleaned up in default mode. No proof limits or comparisons changed.

## F139 · 2026-12-28 UTC

After an invalid naming projection, the automatic retry could reuse a malformed record indefinitely. Validate new counts before publication. The failed two-way retry recovered, the five-piece retry kept its valid prefix and an existing corrupt record was refused. Real AnTT reassembled the same 838,941 bytes four times. See [F139](../audits/F139.md).

## F130 · 2026-12-28 UTC

The std import trial used three rounds. Its highest successful child RSS fell from 3,040,124 to 2,673,388 KiB and the two routes reloaded byte-identical import and finish records. All three separate reference checker calls passed. [F130](../audits/F130.md) gives the inputs, output checks and limits of this comparison.

## F140 · 2026-12-28 UTC

An unrelated cgroup v2 mount could hide the automatic Stage 1 worker ceiling. Match the process by path components and reject ambiguous or overlapping views. With an injected 14 GiB parent the driver selected three workers instead of seven. An explicit count was unchanged. See [F140](../audits/F140.md).

## F131 · 2026-12-28 UTC

The resolver now finds constant references in additional expression children, including assignment places and repeat counts. The new expectations reproduced 30 failures with the prior compiler. The candidate passed all 72 cases and three unfiltered resolver actions. See [F131](../audits/F131.md) for the scope and build comparison.

## F82 · 2026-12-28 UTC

The recovered source build at f2fa3e0ec finished. Stages 4 and 5 matched across 837 files and the compiler passed 286 upstream refusal cases. The largest sampled worker high-water mark was 8,136,692 KiB in Stage 2 rustc. The build had one Stage 1 restart and large wall-clock gaps. See [F82](../audits/F82.md).

## F142 and F143 · 2026-12-28 UTC

[F142 and F143](../audits/F142.md) corrected a missing syntax import at batch 1000 and applied the parallel normalization budget to each syntax check. A real core replay reproduced 60 manifests and byte-matched one raw syntax result and both generated modules. Both new driver tests passed on Linux and WSL. The two tests now run in CI.

## F148 and F150 · 2026-12-28 UTC

Added the native parser test runner and four host protocol regressions. On Linux and WSL the short selection passed 36 of 48 with 12 explicit exclusions. On WSL the full suite passed 47 of 48 at a 2 GiB per-process address space limit and 48 of 48 at 4 GiB. See [F148](../audits/F148.md) for the large input measurement and reproduction commands.

## F151 · 2026-12-28 UTC

Added opt-in process swap sampling and same-scan RSS plus swap maxima. Six regression tests and two Linux sessions cover zero and nonzero swap. Default and gap-only formats remain unchanged. See [F151](../audits/F151.md).

## F149 and F152 · 2026-12-28 UTC

In automatic mode the Stage 0 driver now retries a whole-module check refused by AnTT's process memory monitor with checked projections. At 2,944 MiB the original core finish normalized successfully but its check failed. The revised retry split the finish, checked both halves and the join, reproduced core and os byte for byte and rechecked on restart. See [the cache comparison](../audits/F149.md) and [the recovery run](../audits/F152.md).

## F89 · 2026-12-28 UTC

The one-worker Linux Bazel whole_file verdict test passed and the names.proved build completed with its declared antt axiom. Both verdict actions executed with the queried arguments and produced byte-identical published files. The full compiler verdict was queried only. See [F89](../audits/F89.md) for inputs, memory observations and limits.

## F132 · 2026-12-28 UTC

[F132 and F154](../audits/F132.md) add opt-in import rounds and a checked replay fixture. At 3,072 MiB per AnTT process a seven-crate trial completed naming with one split and three std rounds. Its restart, 938 planned ranges and two sampled MIR outputs matched. The additional dump of the joined core import needed a larger cap. This experiment stops before a complete MIR build.

## F135 · 2026-12-28 UTC

[F134 and F135](../audits/F135.md) preserve leading zeroes on decimal f32 and f64 tokens in concat and require an upper bound for a leading inclusive range in a let statement fragment. Both input modes passed 40 concat and 48 statement cases combined. Rebuilt expansion and resolve actions succeeded. The last two builds matched across 839 files.

## F153 · 2026-12-28 UTC

[F145 and F153](../audits/F153.md) preserve syntax error spans and check adjacency before diagnosing an ellipsis or raw name. The first raw-name change failed an existing Rust dialect test. Looking ahead across input pieces restored the report and passed all 78 boundary cases, 286 original reports and three syntax proof actions.

## F119 · 2026-12-28 UTC

[F119](../audits/F116.md#f119--complete-reference-run-with-grouped-translation) passed all 255 reference cases on bb45ac3cf. Independent replay confirmed all 108 program outputs including the keyword fixture. All 147 verdict modules matched the source bytes and ran once. Grouping covered 1,024 contiguous MIR ranges in 261 calls at 3,072 MiB per process.

## F156 · 2026-12-28 UTC

[F156](../audits/F156.md) adds reference statement captures and a 42-input fixture. Six native AnTT fixtures and the reference checks passed. Rust and two main compiler versions returned 115. A separate reference definition check returned valid. The new program's Stage 0 execution is pending. WSL passed 160 host and 49 integration tests. Windows skipped 24 and one.

## F158 · 2026-12-28 UTC

[F137, F158 and F161](../audits/F158.md) compare a bounded seven-crate replay with isolated 2,560 MiB calls. The larger core import projection and both ways of splitting the final std import matched the earlier results. Both std finishes and all four extra output comparisons succeeded. Two projections saved six launches but used more peak memory during splitting. The default is unchanged.

## F166 · 2026-12-28 UTC

[F166](../audits/F166.md) validates inclusive range bounds in reference pattern fragments and let statements. The reader checks the start of each direct capture separately. All 115 statement assertions, six native fixtures and the reference project checks passed. The main compiler and Rust comparison distinguishes fallback selection from a syntax error.

## F168 · 2026-12-28 UTC

[F168](../audits/F168.md) reproduced loss of output on a direct Stage 0 replay with a split finish and two missing markers. The driver now checks projection steps and their decisions before changing an existing output or project. Fault injection and the fixed-layout and automatic replay suites passed.

## F163 · 2026-12-28 UTC

[F163, F167 and F170](../audits/F163.md) checked a seven-crate replay and restart at 2,560 MiB per process, five projections of each core operation at 2,304 MiB and three planner widths on identical inputs. Both core joins passed and their separate higher-budget dumps matched F14. All three planners produced the same 938 ranges. No change to defaults.

## F174 · 2026-12-28 UTC

[F174](../audits/F174.md) adds opt-in counts of visible Stage 1 memory fallback messages. A bounded seven-crate log yielded two import and one finish message. Its restart selected the same partitions without additional messages. Existing report formats and the compiler comparison are unchanged when the flag is absent.

## F171 · 2026-12-28 UTC

[F169 and F171](../audits/F171.md) add `rounds4` for lower-memory import fallback. The seven-crate layout trial at 2,304 MiB reproduced all 938 ranges, both sampled MIR outputs and the restart. F173 and F176 expose prewarm costs and allow smaller planner groups in the replay tool. Loading one crate per process let both planners reproduce the saved result at 2,304 MiB. The production defaults are unchanged.

## F179 · 2026-12-28 UTC

[F175, F177, F178 and F180](../audits/F175.md) retain the failed F157 first verdict. The retry on a copy passed 109 programs and 148 verdicts. Replacing both large finishes with checked halves let the first verdict run at 2,304 MiB. A separate core-only split still hit that limit. [F179](../audits/F179.md) distinguishes direct runner failures from normal return bytes. The revised loop passed all 109 retained program inputs.

## F185 · 2026-12-28 UTC

[F184](../audits/F184.md) groups a captured negative literal before a dot inside leading parentheses, arrays and blocks. The reference checks, bootstrap proof and six probes passed. [F185](../audits/F185.md) checks a retained MIR plan independently of the dispatch file. Three inventories matched, including 2,679 ranges from F82.

## F182 · 2026-12-28 UTC

[F182](../audits/F182.md) adds the opt-in `fixed-rounds` naming mode. The isolated layout trial at 2,304 MiB matched 938 ranges with 175 successful calls before the deliberate stop. The first group peak fell from 2,354,772 to 1,221,876 KiB. The peak across successful children fell to 2,263,284 KiB. No default or proof setting changed.

## F186 and F187 · 2026-12-28 UTC

The [full-size translation](../audits/F186.md) completed 2,679 intervals at 3,072 MiB per checker. Five groups needed individual retries. The frozen inventory and saved dispatch agree. Later bootstrap stages are separate. The [reference arithmetic fix](../audits/F187.md) groups negative literal receivers after literal arithmetic while leaving nested macro input intact. Six fixtures, the reference, bootstrap proof and Stage 0 checks passed. The Rust and main compiler controls returned 127.

## F189 and F192 · 2026-12-28 UTC

The [union field correction](../audits/F189.md) passed 26 focused cases, 78 token checks, 286 upstream error reports and three checked syntax actions. Three profiled binaries agreed. The [parallel retry change](../audits/F192.md) makes the driver log count actual grouped refusals across attempts. Nine grouping tests and seventeen evidence tests passed. The [F181 restart](../audits/F182.md#f181--restart-and-std-control) matched its original plan and modules. WSL passed 170 host and 49 integration tests. Windows ran those totals with 25 and one skipped.

## F195 and F196 · 2026-12-29 UTC

[Survey discovery](../audits/F195.md) now reads the most recent round and checks all expected files at merge. Two replays cut discovery input by 96.12% and 93.76%. An independent native reassembly matched the recovered reference binary and all 109 program outcomes. The control stopped on the first separate verdict. [Single pieces](../audits/F196.md) now reject octal-looking words, missing LF and terminal NUL. Replaying 419 and 27 saved pieces reproduced both executables. WSL passed seven piece, 16 survey and 22 job tests and the bootstrap step checks.

## F198 · 2026-12-29 UTC

[Reference worker limits](../audits/F198.md) now cover serial and parallel calls, including verdicts, when requested. The harness and scheduling tests passed, as did the graph, recheck, native syntax fixtures, call table and bootstrap step checks. WSL also passed 170 host and 49 integration tests. Direct and wrapped AnTT agreed on the receiver probe and an unknown name. A 1 MiB negative control returned 3 with no value.

## F199 · 2026-12-29 UTC

[Optional group inventory](../audits/F199.md) checks exact lists and registrations against the requested fresh layout. F120 matched 671 group modules and 36 singletons. F82 and the recovered nine-crate suite also matched their original widths. All three rejected width two. WSL passed ten inventory and nine driver tests. Windows skipped one symlink fixture.

## F120 and F194 · 2026-12-29 UTC

The [continued bootstrap](../audits/F194.md) from bb45ac3cf passed the 286 native diagnostic cases after matching all 837 files and the installed compiler. The final driver and monitor both returned zero. Five MIR groups had recovered individually under the same 3,072 MiB checker limit. The peak observed Stage 2 rustc VmHWM was 5,094,804 KiB. Shared load, other settings and source changes preclude a causal comparison with F82.

## F202 · 2026-12-29 UTC

Fixed silent omissions in the [stub and path projections](../audits/F202.md). The prior driver published a simulated program in 25 negative cases. All are now refused. Five retained request and output pairs still match byte for byte. The full bootstrap in F194 predates this change.

## F133 and F204 · 2026-12-29 UTC

Added [streaming comparison of two-way Named projections](../audits/F204.md). The F133 restart passed all 143 checker calls but an additional whole import print exceeded the process setting. With the existing F14 results, all eleven byte comparisons passed under a 64 MiB Python address limit. Production checks and budgets are unchanged.

## F155, F190 and F197 · 2026-12-29 UTC

[F197](../audits/F197.md) passed 109 programs and 148 verdicts from empty evaluation state using fixed projections, one worker and an external 2,304 MiB per-process setting. All 818 checker calls succeeded. Corrected a post-run file inventory that counted seven group logs as pieces. The executable and answers matched the earlier separate recoveries. [F155](../audits/F155.md) showed automatic fallback in two different phases at 2,944 MiB.

## F209 · 2026-12-29 UTC

[Fixed missing MIR registrations](../audits/F209.md) after a worker fails between a rename and an index append. The old driver reached assembly without Mir1 in both reproductions. Both are covered by the 11 passing scheduling tests. The cuts script, 10 range tests and two saved index comparisons also passed.

## F201 · 2026-12-29 UTC

[Checked inclusive patterns before expansion](../audits/F201.md) even inside parsed deferred items. The earlier compiler accepted 118 unwanted inputs across both source modes. All 312 range cases and 286 diagnostic fixtures passed on the candidate. Two consecutive optimized trees matched across 839 files. Seven targeted actions completed after resuming at resolve typing. A deferred body that fails parsing still limits this check.

## F207 and F208 · 2026-12-29 UTC

[Optional pair retries](../audits/F207.md) recovered five four-way process refusals in ten calls at 3,072 MiB. All 32 sampled leaves matched, including three successful four-way controls. Kept the direct fallback by default because the paired retries used more memory. Added strict child checks and preserved the old reader modes. WSL passed 22 scheduling, 15 graph, 17 grouping, 184 host and 49 integration tests, plus the cuts, names, omissions, sources and step checks. Windows ran the host and integration suites with 26 and one skips respectively.

## F214 · 2026-12-29 UTC

Added a read-only [piece comparison](../audits/F214.md). Four saved programs and a single 72 MiB list matched under a 64 MiB virtual address limit. Two wrong-program comparisons and a last-byte mutation failed as expected. Linux passed 192 + 49 tests. Windows skipped 27 + 1 of the same totals.

## F217 · 2026-12-29 UTC

Extended the saved table comparison to [a header and four quarters](../audits/F217.md). All 13 matched comparisons passed under a 64 MiB address limit. Both mismatched std comparisons returned invalid. Linux passed 199 + 49 tests. Windows skipped 28 + 1.

## F219 · 2026-12-29 UTC

Fixed [early cleanup in the listing driver](../audits/F219.md). Thirteen invalid configurations lost prior work in the old test fixture. The updated driver preserved it in each case. Linux passed 11 recheck, 15 graph and 22 job tests.

## F220 · 2026-12-29 UTC

Added [native expansion tests](../audits/F220.md) and stricter test list validation. Two compiler builds each passed 31 expansion tests. F201 passed all 48 parser tests and its 36-test short selection. Linux passed 204 + 49 tests, Windows skipped 33 + 1.

## F221 · 2026-12-29 UTC

[Guarded the bootstrap compiler](../audits/F221.md) before replacing the previous stages. The new tests passed 44 scenarios including links, invalid inputs and caller-relative paths. The 22 job and 15 graph tests passed. Linux passed 211 + 49 tests, Windows skipped 40 + 1.

## F206 · 2026-12-29 UTC

[Verified the reference worker at 2,304 MiB](../audits/F206.md) without an external argument override. All 257 cases and 818 checker calls passed. All program pieces and verdicts matched F197. The highest child RSS was 2,347,304 KiB.

## F213 · 2026-12-29 UTC

[Diagnosed missing inclusive range bounds](../audits/F213.md) in macro patterns and classified that exact title in the v1 adapter. The candidate passed all 324 range cases, 286 frontend diagnostics and seven fresh targeted actions. Linux passed 211 + 50 host and integration tests, Windows skipped 40 + 1.

## F210–F212 and F215 · 2026-12-29 UTC

[Three image builds](../audits/F210.md) moved the largest rustc peak from the final image to the elaborator. Both adjacent build pairs refused each other's contracts. At 2,304 MiB [paired recovery](../audits/F211.md) used 10.57% more CPU than individual retries on the selected groups. Kept both defaults. Installed the [F213](../audits/F213.md) compiler and libraries locally with verified backups and reran the 826 WSL cases, 286 diagnostic fixtures and both link controls.

## F222 and F223 · 2026-12-29 UTC

Added a [targeted assembly replay](../audits/F222.md). The group starting at 36 reached the 2,304 MiB process monitor. Two pairs and all four scalar evaluations matched the original bytes at that same setting. Both Linux environments passed 13 replay and seven assembly tests.

## F224 · 2026-12-29 UTC

The [assembly retry](../audits/F224.md) is opt-in. The F120 replay of 36–39 retained the refusal and matched four scalar outputs under 2,304 MiB. The final three pieces matched without retries. Linux fixtures passed 10 + 13 + 22 + 11 + 16 plus evaluator checks. No default or theorem changed.

## F225 · 2026-12-29 UTC

[The full reference assembly](../audits/F225.md) passed at 1,792 MiB per checker on copied F206 inputs. Recovered one refused group, matched all 27 raw pieces and the program, and reran 109 selectors. The real worker now runs in the 11-piece refusal fixture. F226 separately stopped in the Stage 1 survey at 2,304 MiB after a 900-request batch and its serial retry hit the same limit.

## F227 and F228 · 2026-12-29 UTC

[An extra import split](../audits/F227.md) recovered the core fourth part in isolation at 2,048 MiB. The first attempt stopped at the process limit. The halves matched 17,841,899 bytes. Added the checked `join_six` composition and an uncached Stage 0 native regression. The old file failed the named check, a duplicated left half failed the proof, and the candidate passed with 29 declarations. The driver is unchanged.

## F218 · 2026-12-29 UTC

[The fresh reference suite](../audits/F218.md) passed 257 cases at 2,176 MiB per checker using fixed-quarters. One of 834 calls hit the process monitor and the four original requests succeeded individually. All 1,024 MIR results, program bytes and verdicts matched. Windows and Linux regressions are recorded separately. This changes no default.

## F230 · 2026-12-29 UTC

[Schema 4](../audits/F230.md) counts visible Stage 1 assembly group retries. The real worker fixture recorded two announcements, then three across two attempts. The old resumed build retained the same 837-file comparison and unchanged schema 2 and 3 reports. Linux passed 216 host and 50 integration tests. Windows skipped 40 and one.

## F231 · 2026-12-29 UTC

[Direct six-part comparison](../audits/F231.md) matched the same 70,543,232 core bytes and 47,382,752 std bytes as the previous two-step comparison. Swapped halves and the unrelated std whole failed. The Python reader ran under a 64 MiB address-space limit. A repeat initially stopped at the harness's old directory check. We corrected the expected directory before repeating the measurements.

## F233 · 2026-12-29 UTC

Added a host check for [saved survey rounds](../audits/F233.md). Verified 89,119 requests from the retained Stage 1 and 4,831 from F218. The interrupted assembly returned status 2. Eight Linux cases exercise partition changes and failure controls.

## F229 · 2026-12-29 UTC

Added opt-in [fixed-six imports](../audits/F229.md) with checked inner and outer joins. The fresh suite at 2,048 MiB per checker passed all 257 cases after one grouped MIR refusal. Both imports matched the trusted whole results. The published preflight corrects a separate restart failure and rejects linked halves.

## F226 · 2026-12-29 UTC

The [complete Stage 1 reassembly](../audits/F226.md) at 2,304 MiB per checker matched all 419 pieces and the F194 executable. The 900-request survey failed twice in round 1011. Using 300 requests and auto piece recovery completed all 443 checker calls including one refusal.

## F234–F237 · 2026-12-29 UTC

Proved [first-quarter reconstruction](../audits/F234.md) and the [ten-part composition](../audits/F236.md). The first projection alone was refused at 1,920 MiB. All ten import normalizations and sixteen module checks then succeeded at that setting on retained syntax dependencies. Direct seven- and ten-part readers reproduced the 70,543,232-byte core import.

## F232 and F238 · 2026-12-29 UTC

Published a [memory guide](BOOTSTRAP_MEMORY.md) and refreshed the community changelog. Verified 94 relative links and anchors and syntax-checked nine shell blocks across the guide, root pages and related audits. A scratch copy initially lacked the Stage 0 imports file. With the matching file, the three inspection commands passed on F229 and the historical F194 comparison reproduced 837 matching files. The [retained std import](../audits/F238.md) at 1,920 MiB matched the full table after aligning project mounts.

## F239 and F241 · 2026-12-30 UTC

Integrated [fixed-ten imports](../audits/F239.md) and [cross-layout comparison](../audits/F241.md). A fresh reference run at 1,920 MiB passed 257 cases after one grouped MIR refusal. All 11 name tables and the executable matched F229. Linux passed 418 Python tests, 15 shell suites and the parallel runner self-test. Windows ran 246 host and 50 integration tests with 42 and one skipped respectively. F240 is a separate source build.

## F242 · 2026-12-30 UTC

The [signal-aware evidence reader](../audits/F242.md) records a directly observed terminating signal without treating it as a shell exit code. Linux self-signaling fixtures and all 24 log tests passed. The historical F194 comparison still returned schema 4 with one restart and 837 files per stage.

## F243 and F244 · 2026-12-30 UTC

Reproduced a [small crate refusal](../audits/F243.md) below the source size threshold. Added [fixed-ten recovery](../audits/F244.md) for this path. Two independent replays at 1,920 MiB matched the original mir result after two import rounds. The 2,560 MiB control succeeded directly. Linux passed 421 Python tests, 15 shell suites and the parallel runner self-test. The concurrent F240 source build used the earlier driver.

## F240 · 2026-12-30 UTC

The [source build](../audits/F240.md) reached typeck before the time guard stopped it. The two checker limits in F239 and F240 apply to different workloads. In a separate copy, the interrupted typeck import matched a whole control across 19,830,516 bytes. The original stage inventory was unchanged. A full uninterrupted compiler build remains open.

## F246 · 2026-12-31 UTC

Added [small-crate retry counts](../audits/F246.md) as an opt-in report. Linux passed 425 Python tests, 15 shell suites and the parallel runner self-test. Windows ran 253 host and 50 integration tests with 42 and one skipped. The historical signal report still identified the interrupted stage and the older resumed build still matched 837 files. F245 is a separate source run using the preceding reader.

## F247 · 2026-12-31 UTC

The [optional survey plan check](../audits/F247.md) distinguished two partitions of 89,119 requests with matching digests. Four complete inputs passed. Five controls returned invalid status. Linux passed 429 Python tests, 15 shell suites and the parallel runner self-test. Windows ran 257 host and 50 integration tests with 42 and one skipped. F245 has entered Stage 1. Its result is still open.

## F248 · 2026-12-31 UTC

The [slice type projection](../audits/F248.md) now recognizes three complete compiler messages. The installed F213 compiler passed the 12 new cases, 826 earlier cases and all 286 diagnostic fixtures. Only three of 999 primary records in the fixtures changed category. Linux passed 431 Python tests, 15 shell suites and the parallel runner self-test. Windows ran 257 host and 52 integration tests with 42 and one skipped.

## F249 · 2026-12-31 UTC

The [raw survey check](../audits/F249.md) matched 524 saved AnTT results across four complete workspaces. In a disposable copy, changing the first answer and its projection preserved coverage but failed the new check. Linux passed 438 Python tests, 15 shell suites and the parallel runner self-test. Windows ran 264 host and 52 integration tests with 43 and one skipped.

## F250 · 2026-12-31 UTC

[Stage 1](../audits/F250.md) of F245 produced a 111,112,192-byte compiler at 2,560 MiB per reference checker. Rechecked the recovered typeck import, all 2,680 MIR ranges, 329 raw survey batch files and two raw seeds, 419 pieces and both omission inventories. The driver entered Stage 2. One wall-clock jump occurred during assembly. Final equality and compiler tests remain separate checks.
