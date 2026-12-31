# F1 handoff · 2026-12-23

Unreleased community/foundation on upstream 3237c1496bb7566637d2bacf51c67d8c984d4e56. Run `git log -1 --oneline` for the current commit and `git diff --stat upstream/main...HEAD` for the full file list. No releases or upstream submissions.

- F1-G changes rattle/bootstrap.sh and bootstrap/steps.sh. The old dependency walker returned success for a missing manifest and cycles. Three of five cases failed before the fix. The new preflight stops before cleanup. Both original order digests still match (76 and 209 labels).
- F1-B changes antt/bench/cross/summarize.py. Four of six tests failed before the fix. A failed or absent baseline cannot support a difference. Zero controls remain valid. RSS and raw real cases are separate.
- F1-H adds app/doctor.py and .github/workflows/community.yml. The host check reported missing tools as expected (strict exit 1). No compiler performance measurement is available. Added traversal time is unmeasured.
- F1-X adds integration/ and a synthetic task. A local consumer parsed the export, bound the template and queried empty in-memory storage. No private source, memory or raw trial was imported. F1-R adds app/recheck_demo.py. Its process tests are simulations. The actual invocation returned unverified (2) without AnTT.
- See tests/, integration/tests/, [progress](PROGRESS.md), [upstream tracking](UPSTREAM_TRACKING.md), [learning notes](learning/COMPILER_INTERNALS.md) and [test instructions](REGRESSION_TESTS.md). AI-assisted implementation and regression checks are community work. The original toolchain and formal results are upstream work.

## Resume

From an isolated Python environment with jsonschema 4.25.1 run

```sh
python -B app/doctor.py
python -B -m unittest discover -s tests -v
python -B -m unittest discover -s integration/tests -v
python3 -B tests/bootstrap_graph.py -v  # Linux
```

Host and exchange tests passed on Windows (12 + 11) and Linux (12 + 11). Five additional Linux graph tests and the upstream parallel test runner self-test passed. The Linux cross-install initially lacked typing-extensions. Adding 4.15.0 to the temporary environment resolved the import failure.

Next, use a full Linux checkout and build AnTT per the test guide. Run the demo with the real checker and capture the control result. The observed Linux guest has 15.32 GiB RAM and lacks the native toolchain. Provision a suitable host before a full bootstrap. Do not infer compiler, performance or formal guarantees from these tests. No paid model calls. Token use unknown.

## Revision 2

Both public refs received the first increment at 10fe0b809. The CI syntax correction in .github/workflows/community.yml passed local YAML validation and both test suites. See [F1 review](../audits/F1.md) and check the latest push in GitHub Actions. No native proof job is configured.

# F2 handoff · 2026-12-23

Unreleased, same upstream and branch as F1. Start with `git status -sb` and `git diff --stat 3346deeb6..HEAD`. F2 updates AGENTS.md, doctor and tests, adds the diagnostic adapter, tests/native_antt.py and native CI. Use [the commands](REGRESSION_TESTS.md#native-antt-checks) to build and rerun on full Linux sources. Check the [audit](../audits/F2.md) for exact scope. The machine here can run the binaries under Linux, but its Windows checkout cannot build them directly.

F2 supersedes the earlier missing-checker result for the public fixture. Both local suites passed (17 + 19 per platform), as did 5 graph tests, the scheduler self-test, 41 Rust tests and 5 native tests. An isolated local consumer accepted the supplied term and refused the type and scope errors. Community replay checked the positive case and hole control. No automatic repair or private memory transfer. No full bootstrap, main-compiler or reference-frontend result. No paid model calls. Token count unavailable.

Next, check the hosted native job, then reproduce [issue 1454](https://github.com/anthropics/rattle/issues/1454) against the pinned source. Inspect `git grep -n as_found -- antt/crates`. Add a focused regression before changing trace combination and run `cd antt && cargo test --locked -p antt-terms`. Preserve all distinct dependency kinds and the replacement error. Rebuild and check both kernels.

# F3 handoff · 2026-12-23

Unreleased, same upstream and branch. Use `git diff --stat 5483b5599..HEAD`. F3 changes antt-terms error and trace handling, adds four private unit tests and includes the crate suite in native CI. A later explanation used to reverse trace order and duplicate reads. All four tests failed on the original code. See [reproduction](REGRESSION_TESTS.md#reproduce-diagnostic-read-order) and [evidence](../audits/F3.md). After the fix, the terms suite, 41 Rust report checks, 5 native cases and both host suites passed. The extra set on the refusal path costs memory. No successful check or proof obligation changed. Proof Lab protocol unchanged. No bootstrap result.

Next, check F3 Actions. Investigate [issue 377](https://github.com/anthropics/rattle/issues/377) with a minimal project. Compare `antt info --no-cache src/Lib.antt:2:12` against the exact range for a line reading `make x y = (x, y)`. Also test grouping, nested tuples and actions. Never infer main-compiler behavior from the editor.

# F4 handoff · 2026-12-23

Unreleased, community/foundation, upstream 3237c1496. Use `git status -sb` and `git diff --stat d4d6fdfbb..HEAD`. F4 changes surface analysis in antt-elab/src/ide.rs and adds tests/native_hover.py to native CI. Exact-pair nodes now compete with strict interior nodes. The baseline missed eight of 21 CLI questions. All 21 passed after the fix. See [tests](REGRESSION_TESTS.md#reproduce-hover-selection) and [evidence](../audits/F4.md) for the editor suite, LSP and proof checks. F4 leaves the exchange format unchanged. No Rattle bootstrap, automatic proof repair or release.

Next, inspect hosted runs for the latest push. Automate the four-way core comparison in the audit, keeping timing separate from correctness. Use a full Linux checkout in an isolated workspace. Begin with `cd antt && python3 -B bench/workload/assemble.py --check`. Never use flattened Windows symlink files as benchmark inputs. Existing upstream measure_parallel.py collects timings. Reuse its CLI conventions.

# F5 handoff · 2026-12-23 UTC

Unreleased, community/foundation, same upstream. Use `git status -sb` and `git diff --stat 414e69a7f..HEAD`. F5 adds app/check_workload.py, tests/test_workload.py, docs/PERFORMANCE.md and a step in the native job. The F3 and F4 binaries agreed on 234 items and 7358 steps at one and four requested jobs. See the [audit](../audits/F5.md) for failures and retests. A changed digest requires inspecting the table and the underlying checker before any update. No speedup conclusion.

A separate local compatibility probe used only synthetic projects and ephemeral memory. A proposal rejected by the consumer adapter led to a checked candidate. A second, distinct identity task recalled and checked the candidate. The public exchange kept the returned term unverified until local replay. The first probe expected a bare name instead of the returned parenthesized term. A second wrongly expected same-project recall. Correcting those expectations and using a distinct task verified the actual boundaries. No model call or automatic source edit. This is a toy workflow, with no evidence of general proof repair.

Next, verify hosted checks and review the [test instructions](REGRESSION_TESTS.md). From a full Linux checkout run `python -B -m app.check_workload` after building. Compare real cold and warm project reports in isolated caches and verify that changing an imported definition invalidates its dependents. Keep the first run, clean recheck and warm report separate. Full Rattle bootstrap still needs a suitable host.

# F7 handoff · 2026-12-24 UTC

Unreleased, community/foundation, same upstream. Run `git status -sb` and `git diff --stat 51dbd5bf6..HEAD`. The changes cover rattle/bootstrap.sh and bootstrap/steps.sh, app/bootstrap_resources.py, host and native regressions, CI and documentation. See [results and review](../audits/F7.md) and [cache semantics](CACHE_TESTS.md). The exchange format and local integration boundary are unchanged.

Check hosted runs for the new revision. Inspect the current isolated build before starting any other build. On Linux run `python3 -B -m app.bootstrap_resources` and `python3 -B tests/bootstrap_jobs.py -v`. To reproduce from a disposable full checkout with prerequisites installed, use `cd rattle && RATTLE_BOOTSTRAP_JOBS=2 JOBS=2 CARGO_BUILD_JOBS=2 ./bootstrap.sh`. The initial checkpoint covers only a partial Cargo build. Record the driver exit, last completed stage, memory.peak and memory.events. For reference failures distinguish macro parts, imports and final headers by the failing Step module. Keep the original proof checks and final recursive comparison.

# F8 handoff · 2026-12-26 UTC

Unreleased on community/foundation, same upstream. Check `git status -sb`, `git diff --stat a7c0cb1ba..HEAD` and hosted runs. See [F8](../audits/F8.md) and [commands](REGRESSION_TESTS.md). The prior bounded bootstrap completed. Keep the local executable and caches out of Git. The CLI, proof rules and exchange protocol were unchanged in F8.

Check the ongoing grouped header_projection reference run and Bazel error suite. Continue with issue 1471 on an isolated compiler copy. Run the same theorem with complete and incomplete inputs in separate fresh typing caches. Preserve the rejection and underlying AnTT reason. Verify successful proof inputs still work.

# F9 handoff · 2026-12-26 UTC

Unreleased on community/foundation. Base 6300d60d6, upstream 3237c1496. Inspect `git status -sb`, `git diff --stat 6300d60d6..HEAD` and hosted checks. The [audit](../audits/F9.md) covers the CLI, prover diagnostics, tests/native_typing.sh, tests/bootstrap_batches.sh, documentation and independent reviews. No exchange protocol changes.

The local Linux executable and matching interfaces are in ignored build storage. From a full Linux tree with matching Bazel outputs run `bash tests/native_typing.sh` and `python3 -B -m unittest discover -s tests -p native_rattle.py -v`. Inspect the existing compiler prover run before starting another. Keep full compiler verdicts separate from prebuilt-compiler equality. [Issue 1756](https://github.com/anthropics/rattle/issues/1756) reproduced four omega refusals involving division or remainder by zero on Linux. Check antt-tactics/src/omega and antt/tests/omega.rs with true and false controls. Keep proof construction and kernel checking mandatory.

# F10 handoff · 2026-12-26 UTC

Unreleased on community/foundation, base 14ce720f8, upstream 3237c1496. Check `git status -sb`, `git diff --stat 14ce720f8..HEAD` and the hosted native job. See [the audit](../audits/F10.md) for forms.rs, omega.rs, native CI, review findings and reproduction. Rerun `cd antt && cargo test --locked -p antt --test omega --test search_omega` on a complete Linux tree. The change has no effect on the exchange schema. The F9 compiler binary still contains the earlier AnTT.

Continue [issue 1746](https://github.com/anthropics/rattle/issues/1746). The default Bazel compiler target was checked in isolation. Validate the inventory report separately from the theorem goal diagnostics. Use `python -B -m unittest discover -s tests -p test_doctor.py` and compare `bazel build //:bootstrapped` with PATH alone and with a trusted matching build/rattle in a disposable module.

# F11 handoff · 2026-12-26 UTC

Unreleased on community/foundation, based on f250c2374. Inspect `git status -sb`, `git diff --stat f250c2374..HEAD` and hosted jobs. See [F11](../audits/F11.md) for the README, app/doctor.py and tests/test_doctor.py. Run `python -B app/doctor.py` from the root. The inventory leaves tool trust and binary compatibility to the caller. No proof or exchange format changes.

Continue isolated compiler tests for issue 1746. Compare the original human-readable message and new structured output for both failure modes. Keep checking status, theorem output and truncation independently. The original compiler passed `cd rattle && bazel test --jobs=1 //tests/prover:printing_test //tests/prover:advice_test`.

# F12 handoff · 2026-12-26 UTC

Based on c1a8586e8, upstream 3237c1496. Check `git status -sb`, `git diff --stat c1a8586e8..HEAD` and hosted jobs. [F12](../audits/F12.md) covers the CLI, goal data, two proof files and tests/native_goals.sh. Use `bash tests/native_goals.sh` with a matching Linux compiler and Bazel library outputs. The desktop Linux compiler and four interfaces are local only. Run `python3 -B -m unittest discover -s tests -p native_rattle.py -v` from the root. Keep the paired proof case private. The single-marker exchange protocol is unchanged.

Do not overlap a compiler theorem with a separate large library proof on the 12 GiB builder. Inspect the single-worker proof_terms action and the independent bootstrap before scheduling more heavy jobs. The final compiler verdict is still open.

# F13 and F15 handoff · 2026-12-26 UTC

Based on 3672b33e4. Check `git status -sb` and `git diff --stat 3672b33e4..HEAD`. [F13](../audits/F13.md) covers proofs.bzl and tests/proof_threads.py. [F15](../audits/F15.md) covers reference/stage0, the new CI test and its limited cache check. Run `bash tests/bootstrap_cuts.sh` from the root. From rattle on Linux use `bazel test --jobs=1 --define checked=off --define rattle_proof_threads=2 //tests/runner/stack:stack_test` with cached dependencies. No release or change to external exchange.

F14 uses the clean 54a957f28 source export with F10 AnTT, F12 compiler and original 6,000-byte budget. It predates the F15 reader change. Check for a running build first. In a separate fresh Linux checkout reproduce with `cd rattle && RATTLE_BOOTSTRAP_SPLIT_MIR=1 RATTLE_BOOTSTRAP_JOBS=2 JOBS=2 CARGO_BUILD_JOBS=2 ./bootstrap.sh`. Inspect the driver status and compare stages 4 and 5 before reporting equality.

# F16 handoff · 2026-12-26 UTC

Based on 64c21ca81. Inspect `git diff --stat 64c21ca81..HEAD`, `git status -sb` and the native workflow. [F16](../audits/F16.md) covers antt-meter and CI. Run `cd antt && cargo test --locked -p antt-terms -p antt-meter`. The desktop compiler and the F14 bootstrap export predate this meter change. The exchange schema is unchanged.

Continue the constrained replay of each planner on the retained stage 1 outputs. Compare the measured normal form and process status with the original. Check the independent single-worker theorem and bootstrap separately.

# F17 handoff · 2026-12-26 UTC

Based on 5787bd63d. Inspect `git diff --stat 5787bd63d..HEAD` and hosted jobs. [F17](../audits/F17.md) covers the independent replay, test and workflow. From the root run `bash tests/bootstrap_replay.sh` or on a complete Linux build `bash tests/bootstrap_batches.sh --planner grouped --process-memory 4GiB`. Keep the stage 1 modules and reference mounts intact. The grouped replay matched, while the whole planner hit the process cap. The F12 theorem replay passed separately. No exchange changes or release.

Inspect the F14 bootstrap log and memory samples before another large process. The optional zero-headroom scheduler test needs a longer compile window.

# F18 handoff · 2026-12-26 UTC

Based on 9d4604ca1. Check `git status -sb` and the [F18 audit](../audits/F18.md) for app/goal_reports.py, its schema, documentation and tests. Run `python -B -m unittest discover -s tests -p test_goal_reports.py -v` or `python -B -m app.goal_reports goals.json` on a trusted local F12 capture. A valid report still describes a rejection. Keep private captures local. Inspect F14 before further build activity.

# F19 handoff · 2026-12-26 UTC

Based on 2b22b73ed. Inspect `git diff --stat 2b22b73ed..HEAD`, both learning notes and the [F14 method](../audits/F14.md). Run `bash tests/bootstrap_cuts.sh` to exercise the mock regression. Native evidence and proof limitations remain in the F12 and F15 audits. The F14 driver is independent of the installed desktop compiler and uses the earlier AnTT sources. Check the active session before starting a build.

# F20 handoff · 2026-12-26 UTC

Public community/foundation and main, upstream 3237c1496. Inspect `git status -sb` and `git diff --stat c6eb659c6..HEAD`. Check hosted runs on both refs, including the native main workflow. [F20](../audits/F20.md) records the source, limitations and tests for 0714f0f79. Run `cd antt && cargo test --locked -p antt-meter` on a complete Linux checkout. The original F16 regression and the imported reader tests run together. No exchange change or external Proof Lab run.

Check the existing [F14](../audits/F14.md) isolated build before further compilation. Follow its build.log and metrics.tsv, record the driver exit, and require `diff -qr build/stage4 build/stage5` from rattle plus `sha256sum build/rattle` after a successful driver. Check the separate scheduler probe when it runs. The current desktop installation uses the F12 executable and older AnTT image, with a verified F9 backup. Do not infer F20 integration from that compiler or the F14 run.

# F22 handoff · 2026-12-26 UTC

Base e5b311277, upstream 3237c1496. Check `git status -sb` and `git diff --stat e5b311277..HEAD`. See [F22](../audits/F22.md) for the two app modules, tests, usage and real checks. No change to Proof Lab exchange. Check the active F14 driver before starting another build. From a root with the corresponding saved log run `python3 -B -m app.bootstrap_evidence build.log rattle/build`. Only add `--exit-code "$status"` with the actual driver status. After success also run `cd rattle && diff -qr build/stage4 build/stage5 && cmp build/rattle build/stage5/rattle`. Keep F16 scheduler and F21 release profile comparisons separate.

# F24 handoff · 2026-12-26 UTC

Based on 66e07081e, upstream 3237c1496. See [F24](../audits/F24.md) for integration/adapters/exchange.py, tests and guide. Use `python -B -m unittest discover -s integration/tests` and the [request and receive commands](../integration/INTEGRATION.md). No external consumer support is assumed. F14 entered std name resolution. Check its driver log and the separate F16 probe before scheduling other work. F23 facade tests use a separate tree and will require a new compiler image for end-to-end evidence.

# F25 handoff · 2026-12-26 UTC

Based on b1fa95bd1, upstream 3237c1496. The driver, scheduling tests and [reproduction guide](REGRESSION_TESTS.md#building-the-standalone-checker-with-less-compiler-memory) cover RATTLE_BOOTSTRAP_LIGHT_ANTT=1. Run `python3 -B tests/bootstrap_jobs.py -v` and inspect [F25](../audits/F25.md) before using the setting on a new build. No exchange changes. Never restart the ongoing F14 run in its existing directory. It uses the original Stage 0 configuration. Check the final driver exit and F22 comparison separately. F23 native image tests and F26 monitoring are independent.

# F26 handoff · 2026-12-26 UTC

Based on 22ccb042d, upstream 3237c1496. See [F26](../audits/F26.md) for app/bootstrap_proc.py, app/bootstrap_watch.py, two test modules and the [Linux procedure](PERFORMANCE.md#observing-a-running-linux-bootstrap). Use `python3 -B -m app.bootstrap_watch --pid "$leader" --samples 3` with a known live session leader only. The F14 driver remains separate from F23, whose revised facade passed 13 native Bazel targets before image relinking. Check both runs before scheduling large proofs. Paired exchange remains at F24.

# F28 handoff · 2026-12-26 UTC

Based on 78bfd81d0, upstream 3237c1496. See [F28](../audits/F28.md) for stage0.sh, group-ends.sh, tests/bootstrap_cuts.sh and the [resume guidance](REGRESSION_TESTS.md). Run `bash tests/bootstrap_cuts.sh` on Linux. Only the plan was replayed against retained native outputs. F14 continues in its original checkout. Check its driver exit before stage comparison. F23 image verification is separate. Exchange remains at F24.

# F23 handoff · 2026-12-26 UTC

Based on 47c72232c plus 71289ffb0 and 288d45706, upstream 3237c1496. [F23](../audits/F23.md) records the facade, tests, threat model, skill and attribution changes. Run `bazel test --jobs=1 //compiler/antt-facade:all` from rattle. Rebuild the static image before testing contracts. F14 uses earlier sources and must finish independently. F29 compares image memory in separate copies. F30 packages the contract cases. Exchange remains at F24.

# F30 and F31 handoff · 2026-12-26 UTC

Based on 079a500cd, upstream 3237c1496. Run `bash tests/native_patterns.sh` with the [stated prerequisites](REGRESSION_TESTS.md#check-contract-patterns-and-import-diagnostics). See [F30 and F31](../audits/F30-F31.md) for app/rattle_diagnostics.py, host tests and native results. F14 is still in stage 1. F29 uses fresh copies of F23 with one Cargo job. Check image and relink equality separately before considering any new setting. No changes to F24 exchange.

# F32 handoff · 2026-12-26 UTC

Based on a03722882, upstream 3237c1496. See [F32](../audits/F32.md) for steps.sh, bootstrap_jobs.py, the memory guide and WSL installation check. Run `python3 -B tests/bootstrap_jobs.py -v`. F14 still uses its original settings. Check the independent fresh-cache backend run and the two F29 image builds. F33 will add an optional compiler projection to the v1 diagnostic format. The paired exchange remains at F24.

# F33 handoff · 2026-12-26 UTC

Based on 84faff2c1, upstream 3237c1496. See [F33](../audits/F33.md) for the shared validator, adapter, guide and tests. Try `python -B -m integration.adapters.compiler_diagnostics rattle/tests/errors/bodies.stderr`. F24 pairing and the v1 schema remain unchanged. Check the F32 cold backend result and F29 image comparisons independently of F14. The compiler source stamp currently omits facade Rust inputs. Compare the shell and Bazel generators before changing that boundary.

# F34 handoff · 2026-12-26 UTC

Based on 96c57883e, upstream 3237c1496. See [F34](../audits/F34.md) for both bootstrap scripts, two Bazel manifests and tests, and the [comparison](REGRESSION_TESTS.md#checking-the-compilers-file-version). The installed F23 binary and four interfaces were backed up before installation of the five matching F34 files. All digests were verified. WSL passed `python3 -B -m unittest discover -s tests -p native_rattle.py -v`. Rebuild old intermediate files. Do not install F14 outputs over this version. Monitor the independent F29 experiment and F14 driver. F33 compiler projection and F24 pairing remain local.

# F35 handoff · 2026-12-26 UTC

Based on 6111aa8aa, upstream 3237c1496. The [F35 check](../audits/F35.md) covers steps.sh, stage0.sh and the cuts and jobs tests. Run `bash tests/bootstrap_cuts.sh` and `python3 -B tests/bootstrap_jobs.py -v`. Progress is local display only. Use bootstrap_evidence after the actual driver exits. Check F29 allocator and F14 logs independently. F34 remains the local compiler. File exchange stays at F24 and F33.

## F29 handoff · 2026-12-26 UTC

Based on 3d0277f73, upstream 3237c1496. See [F29](../audits/F29.md) for rattle/bootstrap.sh and tests/bootstrap_jobs.py. Run `python3 -B tests/bootstrap_jobs.py -v`. F14 continues on its initial source tree. F36 will measure standalone allocation separately. The local compiler remains F34. F24 and F33 exchange are unchanged.

## F37 handoff · 2026-12-26 UTC

Based on 160c3f30b, upstream 3237c1496. Run `cd antt && cargo test --locked -p antt-text`. Check the native workflow for the separate printer comparison. See [F37](../audits/F37.md) for the two Rust files and workflow change. F14 continues separately, F36 is queued and F38 is checking an or-pattern regression against the main compiler. The installed compiler remains F34 and predates the new core printer. Exchange stays at F24 and F33.

## F38 handoff · 2026-12-26 UTC

Based on 5553bd7b2, upstream 3237c1496. See [F38](../audits/F38.md) for the three type checker files, updated dialect notes, stderr and tests/native_bindings.sh. Run `bash tests/native_bindings.sh` with the matching compiler and interfaces. This experiment used the prior static image. Rebuild the F37 image for the combined candidate before replacing the F34 installation. F14 uses its original driver. F37 native CI 51966916125 passed, including both printer tests. F39 will update the compiler diagnostic projection.

## F39 handoff · 2026-12-26 UTC

Based on 3a1b4be6f, upstream 3237c1496. Run `python -B -m integration.adapters.compiler_diagnostics rattle/tests/errors/messages/reasons.stderr`. See [F39](../audits/F39.md) for the shared parser, v1 adapter, tests and [usage](../integration/DIAGNOSTICS.md). Check F36 memory and F40 generated inputs and image first. Keep F34 installed until the combined candidate passes. Continue the separate F14 source driver and retain its actual exit status. Local file pairing remains at F24.

## F41 handoff · 2026-12-26 UTC

Based on 13ca9a3e0, upstream 3237c1496. See [F41](../audits/F41.md) for app/recheck_demo.py, the shared report reader and the two tests. Run `python -B -m app.recheck_demo integration/examples/result.json --antt /path/to/antt`. The pairing schema remains unchanged. F39 workflows passed. F42 protects old artifacts on missing allocator inputs. F14 and the separate F40 image build continue.

## F42 handoff · 2026-12-26 UTC

Based on d569c0386, upstream 3237c1496. Run `python3 -B tests/bootstrap_graph.py -v` on Linux. See [F42](../audits/F42.md) for driver, steps, graph and scheduling changes. F36 did not establish a lower standalone peak. Compare allocator source paths for the binary difference. F40 matched generated inputs and imports and is rebuilding the image. F14 remains separate. F41 keeps the exchange schema unchanged.

## F36 and F44 handoff · 2026-12-26 UTC

Based on ae4c106d6, upstream 3237c1496. All three prior workflows passed. See [F36](../audits/F36.md) and run `bash tests/native_bindings.sh` with the matching F38 compiler. After a container exit 255, F14 resumed from the original Stage 1 WORK following source and 2,628 module checks. Its two logs and preserved snapshot are private. F40 restarted the incomplete image build. Compare the two F43 checkouts after F40. F45 addresses non-progress on invalid backend budgets. Exchange remains at F24 and F33.

## F45 handoff · 2026-12-26 UTC

Based on 51fc68960, upstream 3237c1496. Run `python3 -B tests/bootstrap_jobs.py -v`. F14 suffered another container exit 255. Two zero-length final results and their modules were isolated. We compared 2,652 remaining modules and resumed with the saved cache. Inspect new outputs and the final stage comparisons. F40 restarted the incomplete image compilation. F43 awaits two clean checkers. No exchange changes.

## F46 handoff · 2026-12-27 UTC

Based on 7eca77d8d, upstream 3237c1496. Both F45 workflows passed. Run `bash tests/bootstrap_cuts.sh`. The new check in group-ends.sh was replayed on a private F14 snapshot. F14 itself is unchanged and uses a resumed Stage 1 driver. Its repeated Stage 1 markers must stay visible in the log. F40 and F43 use independent build trees. Proof Lab exchange remains at F24 and F33.

## F47 handoff · 2026-12-27 UTC

Based on 53962fbc9, upstream 3237c1496. Both F46 workflows passed. Run `python3 -B -m app.bootstrap_evidence build.log rattle/build --stage1-restarts 2` on the F14 continuation. Only add the actual final exit code once available. All 2,679 saved MIR modules and calls matched the F46 replay. Continue F40 image and compiler checks and F43 path comparisons. Exchange stays at F24 and F33.

## F40 and F48 handoff · 2026-12-27 UTC

Based on 7ef79d9c9, upstream 3237c1496. Both F47 workflows passed. Run `bash tests/native_bindings.sh` with installed F40 and see docs/CACHE_TESTS.md for tests/native_contracts.sh. Use fresh contract files with this compiler. Continue the F14 surveys, F43 clean checker comparison and F49 isolated measurements. Exchange remains local at F24 and F33.

## F43 handoff · 2026-12-27 UTC

On top of 595a9a265, run `python3 -B tests/bootstrap_jobs.py` and follow [F43](../audits/F43.md) for two fresh builds. Keep F14 on its original driver. Use the stable checkout layout for the F49 memory comparison. Proof Lab exchange is unchanged.

## F51 handoff · 2026-12-27 UTC

From af46894af run `python3 -B tests/bootstrap_graph.py` and `python3 -B tests/bootstrap_jobs.py` with this change. F14 uses the unchanged earlier driver. Check F52 automatic worker limits separately from explicit scheduling. The Proof Lab protocol is unchanged.

## F52 handoff · 2026-12-27 UTC

On ab7e98b0e plus F52 compare `python3 -I -B app/bootstrap_resources.py --reference-ceiling` with `python3 -B -m app.bootstrap_resources` in the build container. Explicit JOBS still wins before the global cap. F14 remains on its earlier driver. No Proof Lab exchange changes.

## F53 handoff · 2026-12-27 UTC

From c2fdcf4dc plus F53 run `python3 -B tests/bootstrap_recheck.py -v`. Listing shares the automatic sizing helper. For verdict rechecks retain both kernels where required by the recheck guide. F14 and the private Proof Lab boundary remain unchanged.

## F50 handoff · 2026-12-27 UTC

On e0fccc00f plus F50 run `bash tests/native_fragments.sh`, `bash tests/native_bindings.sh` and `python3 -B -m unittest discover -s tests -p native_rattle.py -v`. WSL passed all three after the five local files were backed up and replaced together. The older edition policy and reference matcher remain unchanged. No Proof Lab data was exchanged.

## F56 handoff · 2026-12-27 UTC

On aeb791e8a plus F56 run `python3 -B -m app.recheck_demo integration/examples/result.json --antt /path/to/antt --antt-core /path/to/antt-core`. Keep default and dual-kernel evidence distinct. Synthetic exchange only. No private memory or external model call is involved.

## F54 handoff · 2026-12-27 UTC

The reviewed changes affect expand/src/{lib,rules,token}.rt and tests/native_fragments.sh. Run `bash tests/native_fragments.sh` from the checkout with a matching build. The installed compiler and four matching interfaces were backed up and replaced locally. Error locations still point to the macro definition. Check the span mapping before making a finer location change. F14 runs an older tree. Proof Lab files and verification boundaries are unchanged.

## F59 and F49/F55 handoff · 2026-12-27 UTC

Run `bash tests/native_fragments.sh` and `python3 -B -m unittest discover -s integration/tests` from the checkout root. F59 changes the adapter, its descriptions and tests. Proof Lab retains the same v1 fields. No private data was exchanged. F49 and F55 are evidence only. Continue monitoring the earlier F14 bootstrap, verify its uncompiled list and recursive stage comparison, then evaluate image memory separately under F57.

## F66 handoff · 2026-12-27 UTC

Base 9ebdfc689, upstream 3237c1496. Run `python3 -B tests/bootstrap_jobs.py -v` to check the changes in bootstrap/steps.sh and tests/bootstrap_jobs.py. See [Cargo-only scheduling](REGRESSION_TESTS.md#choosing-bootstrap-parallelism). The F14 continuation retains the old driver. Verify its final log with `python3 -B -m app.bootstrap_evidence build.log rattle/build --stage1-restarts 2` and supply the actual exit status when available. F61, F62 and the separate measurements in TASKS are independent work. No exchange protocol or proof changes.

## F62 and F67 handoff · 2026-12-27 UTC

On d69d0decc plus these changes, run `bash tests/native_fragment_spans.sh`, `bash tests/native_fragments.sh` and `python3 -B -m unittest discover -s integration/tests`. The installed compiler and interfaces match the F62 optimized rebuild. See [F62](../audits/F62.md) for the expansion and resolver edits and [F67](../audits/F67.md) for the adapter and tests. The v1 shape is unchanged. Both F66 workflows passed. Continue the older F14 image build and F61 replay, preserving the two Stage 1 restart markers. No private task or result was exchanged.

## F63 handoff · 2026-12-27 UTC

Base 4264443ac, upstream 3237c1496. Start at [compiler priorities](COMPILER_ROADMAP.md) and repeat the Bazel commands in [F63](../audits/F63.md). This documentation change leaves the compiler and Proof Lab protocol unchanged. The recovered F14 run reached Stage 3 with no final comparison yet. Continue with the existing run and check the actual exit code and both Stage 1 restarts. The serial piece experiment and new macro checks are separate.

## F75 handoff · 2026-12-27 UTC

Base 507abfa10, upstream 3237c1496. Both community workflows passed for F63. Set ANTT_BIN_DIR to a matching tool pair, then run `python3 -B -m unittest discover -s tests -p native_antt.py -v` and `python3 -B -m app.check_workload --antt "$ANTT_BIN_DIR/antt"`. The proof exchange stays unchanged. F14 is in the third stage. Check the final stage comparison after the recovered driver exits. Separate memory and diagnostic experiments are still under review.

## F14 handoff · 2026-12-27 UTC

Base 7143d441b, upstream 3237c1496. Both F75 workflows passed. In the F12 export follow [F14](../audits/F14.md). For this retained log run `python3 -B -m app.bootstrap_evidence "$LOG" "$RATTLE_ROOT/build" --stage1-restarts 2 --exit-code 0` from the community root. Expect `resumed_equal`. Keep the separate installed compiler. Continue checking grouped piece outputs and the alternate image build. No proof exchange change.

## F70 and F79 handoff · 2026-12-27 UTC

Base 9f37f5134, upstream 3237c1496. Both F14 workflows passed. Run `bash tests/native_macro_bindings.sh` and `python3 -B -W error -m unittest discover -s integration/tests` from the checkout root. WSL passed 34 and 46 cases respectively. The local compiler and four interfaces match F70. Keep the separate image and reference trials isolated. No proof exchange or schema change.

## F61, F68, F71–F74, F77 and F78 handoff · 2026-12-27 UTC

Base c175a8a60, upstream 3237c1496. In the checkout run `bash tests/bootstrap_evaluate.sh`, `bash tests/bootstrap_names.sh`, `python3 -B tests/bootstrap_pieces.py` and the other [Linux regression steps](REGRESSION_TESTS.md). For a trusted saved source build set RATTLE_ROOT and run `bash tests/bootstrap_piece_replay.sh --first-group 4`. That check passed with the revised evaluation scans. The complete native width-four trial used the earlier code described in F61. No release or proof protocol change. Keep the image profile trial and full Bazel action separate.

## F84 handoff · 2026-12-27 UTC

Base f2fa3e0ec, upstream 3237c1496. Both preceding community workflows passed. Use `python3 -B -m unittest discover -s tests -p test_bootstrap_watch.py` and the [live command](PERFORMANCE.md#check-spacing-between-samples). Schema 1 remains the default. Proof exchange is unchanged. Continue the unfiltered Bazel target, fresh image comparison and downstream diagnostic checks before a new source run.

## F85 and F86 handoff · 2026-12-27 UTC

Base 61479c0ea, upstream 3237c1496. Both F84 workflows passed. Run `python3 -B tests/bootstrap_survey.py`, `python3 -B tests/bootstrap_jobs.py` and `python3 -I -B app/bootstrap_resources.py --reference-ceiling --worker-gib 8` on Linux. Current proof and image controls use isolated earlier trees. The queued source build uses explicit jobs. None validates a fresh run of this automatic selection. Proof exchange stays unchanged.

## F69 handoff · 2026-12-27 UTC

Base 222b5e6aa, upstream 3237c1496. Both preceding workflows passed. Reproduce with the exact inputs and [Bazel commands](../audits/F69.md#inputs-and-commands), including `--define rattle_proof_threads=1` and `--jobs=1`. The result covers the tested target. Continue the independent reference MIR pilot, then the fresh image and downstream proof controls. Proof exchange is unchanged.

## F87 and F88 handoff · 2026-12-27 UTC

Base 3ccf0e81b, upstream 3237c1496. Both preceding workflows passed. Run `python3 -B tests/bootstrap_mir_groups.py` and the [reader and scheduling checks](../audits/F87.md#scheduler-and-reader). Keep the queued source control on its pinned inputs without MIR grouping. Compare new groups separately using clean work directories and matched caches. Finish the image reproduction and downstream compiler checks. Proof exchange is unchanged.

## F57, F76 and F90 handoff · 2026-12-27 UTC

Base 7e1c7392f, upstream 3237c1496. Both F88 workflows passed. Run `python3 -B tests/bootstrap_jobs.py` on Linux and follow the [image guide](REGRESSION_TESTS.md#splitting-code-generation-for-the-stage-2-elaborator). Rebuild contracts and theorems for a changed build ID. No proof exchange change. Keep the separate source run on f2fa3e0ec without this override. Finish the matcher proof checks, then inspect the isolated source run before starting either queued Bazel verdict.

## F80 and F81 handoff · 2026-12-27 UTC

Base e31a40392, upstream 3237c1496. Both preceding workflows passed. The local compiler and its four interfaces match the [F80 installation](../audits/F80.md#local-installation). Run `bash tests/native_repetition.sh` and `python3 -B -W error -m unittest discover -s integration/tests`. The v1 schema and proof exchange are unchanged. The clean f2fa3e0ec source run is separate. Check its stage log, exit status and memory samples before starting competing workloads.

## F93 handoff · 2026-12-27 UTC

Base 1dc415a81, upstream 3237c1496. Both preceding community workflows and the native AnTT workflow passed. Run `python3 -B -W error tests/bootstrap_reference.py -v`. The parallel F92 native run still uses the earlier harness. Recheck its saved results separately. Observe the clean pinned source bootstrap before scheduling high-memory work. No proof exchange or checker change.

## F94 handoff · 2026-12-27 UTC

Base 30bb4e1be, upstream 3237c1496. Both preceding workflows passed. Run `bash tests/bootstrap_cuts.sh` and `python3 -B tests/bootstrap_mir_groups.py`. The clean source run and the separate reference suite use earlier planners. The latter hit a 3 GiB process cap importing core. Its new attempt uses an isolated persistent work directory and more room for large name jobs. No proof exchange change.

## F95–F98 handoff · 2026-12-27 UTC

Base 862bd02a1. Use `bash tests/bootstrap_names.sh`, `bash tests/bootstrap_replay.sh` and `python3 -B tests/bootstrap_jobs.py` from the repository root. See [F98](../audits/F98.md) for the Linux check and controlled stop. The join proof is in rattle/reference/stage0/src/Split.antt. Keep the same inputs and mode on restart. The isolated core replay does not establish a machine memory floor. The independent F82 bootstrap and F92 reference suite do not include these changes. F89 awaits the full bootstrap. Next reproduce the original rendering failure before a same-directory retry. Proof Lab exchange is unchanged.

## F99 and F100 handoff · 2026-12-27 UTC

Base 436ce2046. Run `bash tests/bootstrap_render.sh` and `bash tests/bootstrap_omissions.sh` on Linux. Stage 0 and community CI cover renderer failures, cached raw retries and the entry read. Previously damaged modules need a fresh WORK. No change to Proof Lab exchange. The isolated F82 build and F92 suite remain on their original inputs. Next check a later split table with no root items and mixed earlier crates before extending the 3072 MiB claim.

## F101 and F102 handoff · 2026-12-27 UTC

Base 2fec9c5c5. Run `bash tests/bootstrap_search.sh` and `bash tests/bootstrap_cuts.sh`. The single-stream lookup preserves the full F14 module. The new test exercises unequal partitions, wide endpoints and a failed nested write. F103 compares std projections and prior crate representations. Keep F82, F92 and F89 separate. No new proof or Proof Lab exchange.

## F91 and F92 handoff · 2026-12-27 UTC

Base 2b836d8e3. Run `bash tests/reference_receivers.sh` with the matching standalone AnTT. The fixture, CLI controls, dependency checks and earlier resumed suite are recorded in [F92](../audits/F92.md). A first verdict exited 3 without diagnostics. F106 is testing the error path. F107 is replaying the seven-crate prefix on the pre-F92 inputs. F82 continues independently on f2fa3e0ec. Proof Lab exchange is unchanged.

## F106 handoff · 2026-12-27 UTC

Base 8ad9be335. Run `python3 -B tests/bootstrap_reference.py`. The new stderr path in rattle/reference/tests/run.sh retains serial statuses and worker context. The first F92 refusal remains unexplained. F107 reproduced a 3072 MiB refusal in the integrated four-way import. F108 measures the effect of storing the indexes separately. F82 continues independently. No Proof Lab changes.

## F109 handoff · 2026-12-27 UTC

Base 2a5bf5a41. Run `ANTT="$PWD/antt/target/debug/antt" bash tests/reference_receivers.sh` after the locked debug build. Verify both host runs and the native run on the main push. The receiver test does not compile a program. Continue F110 on the separate seven-crate project. No change to Proof Lab.

## F103–F105, F107, F108 and F110 handoff · 2026-12-27 UTC

Base 2d4677320. Run `bash tests/bootstrap_quarters.sh`, `python3 -B tests/bootstrap_jobs.py` and `rattle/reference/check.sh` with a matching AnTT on a full Linux checkout. Mode 4 requires a fresh WORK. The warm seven-crate replay retained syntax and parts from F14. F111 separately starts with the current reference and an empty cache. F112 will compare rendered modules and F113 tests invalid crate boundaries. F82 runs on f2fa3e0ec without these changes. No change to Proof Lab.

## F113 handoff · 2026-12-27 UTC

Base c7a27dada. Run `bash tests/bootstrap_starts.sh` and `bash tests/bootstrap_cuts.sh`. The driver matches counts before writing Seen modules. Inputs must stay fixed between retries. The F111 and F112 experiments use the earlier driver and separate projects. Follow the F82 build independently. Proof Lab exchange unchanged.

## F111 and F112 handoff · 2026-12-28 UTC

Base d843105e8. Run `python3 -B tests/test_bootstrap_named.py` and follow [F112](../audits/F112.md) for the comparison. Use separate trusted work directories and caches. The F82 container stopped after 2519 MIR modules. The same source and workload resumed with a separate log and one recorded Stage 1 restart. F89 waits on this resumed build. F114 checks explicit macro expression fragments. Proof Lab exchange is unchanged.

## F114 handoff · 2026-12-28 UTC

Base c4869f0c4. Run `ANTT="$PWD/rattle/build/cargo/release/antt" bash tests/reference_receivers.sh` and `rattle/reference/check.sh` with ANTT set. The full reference run is underway on the isolated F114 sources. F82 resumed its Stage 1 workload separately. Follow the interrupted module reproduction and grouped MIR limit test. The final F112 replay matched all nine previous outputs. Proof Lab exchange unchanged.

## F115 handoff · 2026-12-28 UTC

Base a0849721e. Run `bash tests/bootstrap_names.sh` and `bash tests/bootstrap_render.sh`. Keep all inputs fixed when resuming. The recovery covers existing step results outside MIR, with a separate check for a partial final line. F116 concerns macro identifiers. F117 compares grouped translations under an explicit memory cap. F82 and the full F114 suite are separate runs. No Proof Lab change.

## F116 handoff · 2026-12-28 UTC

Base 3903efeda. Run `bash tests/reference_receivers.sh` with ANTT set and `rattle/reference/check.sh`. The full F114 program run lacks the new ident case. Exercise that case separately on updated sources. Continue F117 on grouped memory refusals. No Proof Lab changes.

## F117 handoff · 2026-12-28 UTC

Base 75ea47454. Run `python3 -B tests/bootstrap_mir_groups.py` and `python3 -B tests/bootstrap_jobs.py`. The fallback requires the explicit process memory message and status 3. Full bootstrap behavior with grouped MIR remains open. Continue measuring the later resolve import under a 3072 MiB cap and monitor the independent Stage 1 run. No Proof Lab changes.

## F118 handoff · 2026-12-28 UTC

Base bb45ac3cf. Follow the reproduction in [F118](../audits/F118.md) and run `bash tests/bootstrap_quarters.sh`. F114 and F119 are separate reference suites. F120 passed preflight for a fresh source build and is queued behind the active experiments. F121 tests rule arrow locations, F122 tests visited rules. No Proof Lab exchange change.

## F122 handoff · 2026-12-28 UTC

Base 3e81ec969. Run `bash tests/reference_receivers.sh` with ANTT set and follow the F122 verdict procedure. F119 has the earlier 255 cases. The current tree adds one verdict. The F121 compiler candidate passed the initial 62 fragment and 28 position tests with matching interfaces. Repeated builds and proof checks remain separate. F123 begins with a compiler comparison for inert attributes. Proof Lab exchange unchanged.

## F124 handoff · 2026-12-28 UTC

Base 779b463f4. Run `python3 -B -W error -m unittest discover -s tests -p test_bootstrap_evidence.py`. F82 is in backend assembly and its MIR skip list matches F14. The separate F121 and F123 compiler builds use trusted inputs and still require their proof checks. Keep the F120 source run separate. No Proof Lab exchange change.

## F121 handoff · 2026-12-28 UTC

From 698541dc9 the main changes cover expansion rules and errors, the diagnostic adapter and both script and host fixtures. With matching interfaces run `bash tests/native_fragments.sh` and `bash tests/native_fragment_spans.sh`. The trusted rebuild and F12 action replay passed. No exchange schema or Proof Lab data changed. Keep the [F122](../audits/F122.md) reference verdict separate. Complete the inert attribute checks before replacing the local compiler. The F82 and F120 source trials use older trees.

## F123 handoff · 2026-12-28 UTC

From dd54fd38c the production changes are in the attribute eraser and the shared fragment predicate. Run `bash tests/native_attributes.sh` with matching compiler and interfaces. Linux and WSL passed all 88 cases. The F12 action replay and trusted rebuild are separate from bootstrap. The v1 projection and Proof Lab exchange are unchanged. Verify the local compiler and interfaces together after installation. Continue the isolated comparison of large name resolution steps under a 3072 MiB process setting.

## F123 installation and F82 recovery handoff · 2026-12-28 UTC

Use `bash tests/native_attributes.sh` and `python3 -B -W error -m unittest discover -s tests -p native_rattle.py -v` to check the local installation. Keep the F82 source job separate. Record its actual status using `python3 -B -m app.bootstrap_evidence "$LOG" rattle/build --stage1-restarts 1 --exit-code "$RC"` after the driver exits, then verify final files and native diagnostics. The F120 build is queued on an earlier tree. Neither build includes the new attribute fix. No Proof Lab exchange changed.

## F125, F126 and F128 handoff · 2026-12-28 UTC

On d41e97b4d the driver, assembly, option tests and CI cover optional automatic naming and registration errors. Run `bash tests/bootstrap_auto_names.sh`, `bash tests/bootstrap_evaluate.sh` and `python3 -B tests/bootstrap_pieces.py` on Linux. Keep the default until complete source measurements exist. The next check compares the seven-crate plan against F14 in a fresh project with the revised registration helper. The F82 job uses an earlier driver. No proof statements or exchange metadata changed.

## F129 handoff · 2026-12-28 UTC

From ae047c7f9 the call table change affects bootstrap/steps.sh, the new Bash fixture and Linux CI. Run `bash tests/bootstrap_call_table.sh` from the root. The mount generator and hash_logic produced matching normal outputs. Keep this evidence separate from the F82 and F120 builds of earlier revisions. No compiler proof or Proof Lab protocol changed. Continue the seven-crate driver check with the F128 registration helper and record retries separately.

## F127 handoff · 2026-12-28 UTC

From 88a1e775c, run `bash tests/bootstrap_auto_names.sh` for driver controls and follow [F127](../audits/F127.md) for the prepared seven-library replay. Both runs stopped deliberately before Mir78. The F130 isolated comparison changes only the import strategy between its two std runs. Validate its remaining checks before integrating F132. F131 is testing expression traversal separately. No Proof Lab protocol changed.

## F114 full suite handoff · 2026-12-28 UTC

From 7a8d6ac74, follow the Bash command in [F114](../audits/F114.md) at a0849721e to test the 254-case revision. F119 adds the keyword program and grouped MIR checks on a different tree. In the paired F130 comparison both std routes reloaded byte-identical results. Its reference proof checks and F132 integrated run are separate gates. F133 tests a lower cap after that replay. No change to Proof Lab exchange.

## F136 handoff · 2026-12-28 UTC

From c7381cf54, run `python3 -B -W error tests/bootstrap_reference.py -v` and see the reference tests README for RATTLE_REFERENCE_WORK. Existing projects cannot be supplied for reuse. F131 still needs the separate resolver proof replay. F134 and F135 are isolated compiler trials. F132 and F133 measure reference memory independently of this change. No Proof Lab artifact was exchanged.

## F139 handoff · 2026-12-28 UTC

From 1028a1484 run `bash tests/bootstrap_auto_names.sh` and `bash tests/bootstrap_quarters.sh`. For the separate real check see [F139](../audits/F139.md). F132 and F133 were prepared with the prior projection publication order. Recheck their combined driver on integration. F131 needs its resolver proof actions before publication. No Proof Lab exchange changed.

## F130 handoff · 2026-12-28 UTC

From 2204ef33e see [F130](../audits/F130.md) for the isolated adaptation and use `bash rattle/reference/check.sh` with that tree. This evidence adds no driver option. F132 still needs its integrated replay and restart. F133 tests a lower cap separately. No Proof Lab exchange changed.

## F140 handoff · 2026-12-28 UTC

From 2475ee994 run `python3 -B -W error -m unittest tests.test_bootstrap_resources` and `python3 -B -W error tests/bootstrap_jobs.py`. A visible limit can bound the driver even with a partial advisory report. The F82 build uses explicit jobs. Its restored Stage 1 and later clock gap still preclude an uninterrupted timing comparison. F138 has separate image inputs prepared. No Proof Lab exchange changed.

## F131 handoff · 2026-12-28 UTC

From c7de8dfa6 use `bash tests/native_cycles.sh old` with F123 and `bash tests/native_cycles.sh` with the F131 compiler and matching interfaces. The change leaves generic arguments, types, blocks with items and closure bodies outside the walk. Keep the F135 macro build and its seven proof actions separate. F82 tests an earlier source revision. No Proof Lab exchange changed.

## F82 handoff · 2026-12-28 UTC

From 33630e0a0 see [F82](../audits/F82.md) for the earlier build, including the exact options and comparison commands. Use `python3 -B -m app.bootstrap_evidence build.log rattle/build --stage1-restarts 1` with the combined log and append `--exit-code 0` only for an observed zero status. F89 can now run its separate Bazel checks. The clean F120 trial still depends on the other runs. F131 is installed locally with matching interfaces and its previous installation backed up. No Proof Lab exchange changed.

## F142 and F143 handoff · 2026-12-28 UTC

From `4f5f65f3b`, the reference Stage 0 script, its README, two Bash tests and the community workflow changed. Run `bash tests/bootstrap_syntax_batches.sh`, `bash tests/bootstrap_syntax_limits.sh` and `python3 -B tests/bootstrap_jobs.py`. Both fixtures and 22 job tests passed on WSL. See [F142](../audits/F142.md) for migration and the real one-job check. No Proof Lab protocol change. Use fresh work for older four-digit batches. Keep the F132 replay on its recorded sources and reapply these fixes during integration. F135 still needs proof replay. F144 is a separate parser investigation.

## F148 and F150 handoff · 2026-12-28 UTC

Run `bash tests/native_syntax.sh` from a Linux checkout with a trusted local compiler and working symlinks. Use `bash tests/native_syntax.sh short` for the smaller selection. This harness uses an unproved link. WSL discovery passed 154 host and 49 integration tests. Windows discovery ran the same totals with 24 and 1 skipped respectively. Both workflows parsed. The bootstrap, syntax proofs and isolated Proof Lab work remain separate. Continue with `python3 -B -m unittest discover -s tests -p 'test_bootstrap*.py'` for the memory observer.

## F151 handoff · 2026-12-28 UTC

Use `python3 -B -m app.bootstrap_watch --pid "$(cat build.pid)" --samples 30 --interval-ms 2000 --swap --max-gap-ms 5000` only with a current Linux build session. WSL passed 160 host and 49 integration tests. Windows skipped 24 and 1 respectively. This change affects observation only. Proof Lab remains separate. Next compare the checker and normalization peaks for the same core result under one limit. Run `bash tests/bootstrap_auto_names.sh` before changing recovery.

## F149 and F152 handoff · 2026-12-28 UTC

Run `bash tests/bootstrap_auto_names.sh` for the fresh, saved and interrupted cases. WSL passed the naming, planning and worker regressions and 160 host plus 49 integration tests. Windows skipped 24 and 1 respectively. The default remains unchanged. This result covers a core finish and a dependent step. Keep new work separate from earlier runs and use `bash tests/bootstrap_quarters.sh` before testing the lower budget on additional crates. The full lower-budget bootstrap remains open. Proof Lab remains independent.

## F89 handoff · 2026-12-28 UTC

Use the pinned F80 inputs and [Bazel commands](../audits/F89.md#reproduction). Run the whole_file verdict test before building names.proved. Neither verdict runs the program. The compiler query reserves 21,500 MB, above the current container's 12 GiB. Keep the reservation and assumptions intact. Continue the lower-memory frontend work with `bash tests/bootstrap_auto_names.sh` and compare the integrated import rounds independently. Proof Lab remains separate.

## F132 handoff · 2026-12-28 UTC

Use `bash tests/bootstrap_rounds.sh` and, with AnTT available on Linux, `bash tests/reference_receivers.sh`. For a new run start with a fresh work directory and `RATTLE_BOOTSTRAP_SPLIT_NAMES=rounds`. Verify the ordered import lists, split markers, final checks and MIR outputs as in [F132](../audits/F132.md). The 2,944 MiB integrated trial and the earlier reference suite have separate workspaces. Neither is a result of the seven-crate comparison. No Proof Lab interface or checker setting changed.

## F135 handoff · 2026-12-28 UTC

Use a compiler with its matching interface pairs and seven library objects. Run `bash tests/native_statement_ranges.sh` and `bash tests/native_concat.sh`. See [F135](../audits/F135.md) for the independent compiler checks, diagnostic controls and remaining limitations. Retain the original raw_names.rs report when testing the separate lexer change. The seven proof actions leave the compiler verdict open. The Proof Lab exchange is unchanged.

## F153 handoff · 2026-12-28 UTC

Run `bash tests/native_token_boundaries.sh new` and `python3 -B -m unittest discover -s tests -p native_rattle.py -v` with matching Linux artifacts. See [F153](../audits/F153.md) for the two diagnostic builds and the original regression. The separate grammar experiment has no role in this change. For the next reference suite check the 109 programs, 148 verdicts and the new statement example independently. Proof Lab inputs and verification rules are unchanged.

## F119 handoff · 2026-12-28 UTC

To repeat the F116 suite use the [F114 procedure](../audits/F114.md#full-program-and-verdict-run-at-3072-mib) at bb45ac3cf with `export RATTLE_BOOTSTRAP_MIR_GROUP=4` before `bash reference/tests/run.sh`. Keep this evidence separate from the F120 compiler bootstrap and F157 suite with newer reference sources. Check each process status, skipped items and actual translation ranges before using those results. No Proof Lab data was exchanged.

## F156 handoff · 2026-12-28 UTC

Use `bash tests/reference_receivers.sh` for exact expansions. For the full [reference run](../audits/F156.md), verify the status of case 47 and all 257 expectations independently. The initial F157 scheduler counted clean active cache against the budget and was retired before its first checker launch. The second workspace keeps the same 3,072 MiB process cap and checks memory twice per launch. Keep the F120 bootstrap inputs and Proof Lab exchange separate. The F153 compiler and its matching artifacts passed the installed WSL regressions including all 286 reports.

## F158 handoff · 2026-12-28 UTC

For a fresh low-memory comparison use the [F158 input procedure](../audits/F158.md) and `bash tests/bootstrap_rounds.sh`. Keep the per-process budget separate from aggregate memory. Check the larger seven-crate replay with restart and both sampled MIR ranges before extending the claim. The F120 compiler run, F157 program suite and private parser comparisons have separate inputs. No new Proof Lab exchange or change of proof policy.

## F166 handoff · 2026-12-28 UTC

Base 8c3f58a08. Run `bash rattle/reference/check.sh` and `bash tests/reference_receivers.sh` with a release AnTT as in [F166](../audits/F166.md). Keep the F157 suite and F120 bootstrap tied to their own inputs. Continue the F163 and F167 bounded comparisons, and verify the main compiler actions independently. Constant blocks inside paths remain outside the pattern traversal. No Proof Lab exchange or release.

## F168 handoff · 2026-12-28 UTC

Run `bash tests/bootstrap_auto_names.sh` and `bash tests/bootstrap_rounds.sh` from the repository root. [F168](../audits/F168.md) covers missing decisions and direct restart. Keep a trusted WORK with unchanged inputs. Compare the lower-budget naming runs separately before selecting any new mode. F120 and F157 are independent. No Proof Lab exchange or release.

## F163 handoff · 2026-12-28 UTC

Use the [bounded replay](../audits/F163.md) and `bash tests/bootstrap_auto_names.sh` with a trusted cache. Retain F169 as an isolated test of the seven crates at 2,304 MiB. Compare decisions and planner peaks before considering the F171 prototype. F120, F157 and the F164 proof checks are separate jobs. No Proof Lab exchange or release.

## F174 handoff · 2026-12-28 UTC

Use `python3 -B -m app.bootstrap_evidence build.log rattle/build --memory-events` for a trusted running log. Add an exit status only after the driver exits. See [F174](../audits/F174.md) for restart and failure checks. Continue the lower-budget driver and planner trials and compare the separate F157 verdict retry with the retained program. No change to Proof Lab exchange.

## F171 handoff · 2026-12-28 UTC

Start with `bash tests/bootstrap_rounds.sh` and `bash tests/bootstrap_replay.sh`. For a trusted saved stage use `bash tests/bootstrap_batches.sh --prewarm crate --group-width 4 --process-memory 2304MiB`. [F171](../audits/F171.md) separates the earlier bounded native inputs from the new selectable mode. Track the F172 reference run separately from F175 verdict retries and the F120 bootstrap. Check F164 action logs before main compiler integration. No new Proof Lab exchange or release.

## F179 handoff · 2026-12-28 UTC

Base 0d8e55196. Run `python3 -B -W error tests/bootstrap_reference.py -v` and the [F175 comparison](../audits/F175.md) on trusted inputs. Keep F172 separate from the F157 replay. Check whether its std finish is whole when judging the first case. Compare F181 against F169 before selecting a fixed layout. Keep F120 and the delayed main compiler proofs on their own inputs. No new Proof Lab exchange or release.

## F185 handoff · 2026-12-28 UTC

Base 17dc51d1d. Run `bash tests/reference_receivers.sh` with a matching AnTT and `python3 -B -m app.bootstrap_ranges WORK MANIFEST` on stationary data. The F172 build predates F184. Compare its verdict and full inventory after termination. Continue F181 and F183 before recommending a fixed layout. F120 and delayed main compiler proofs use separate builds. No change to Proof Lab exchange or releases.

## F182 handoff · 2026-12-28 UTC

Base 47e2030f0. Start with `bash tests/bootstrap_rounds.sh` and `python3 -B tests/bootstrap_jobs.py`. Use a fresh WORK with `RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-rounds` as in [F182](../audits/F182.md). Check the separate F181 retry and F183 nine-crate run, including the first verdict. F120 and F172 retain their own inputs. Continue the main compiler proof checks when resources allow. No new Proof Lab exchange or release.

## F186 and F187 handoff · 2026-12-28 UTC

Base 5d927addb. Run `bash rattle/reference/check.sh` and `bash tests/reference_receivers.sh` on Linux with a matching native checker. For F120 use `python3 -B -m app.bootstrap_ranges WORK MANIFEST` again after the driver stops, then check Stage 4 and 5 if present. The MIR snapshot passed. Keep F188 recovery timing separate from the original run. Check the F181 restart, F183 fixed projections and F172 verdicts before recommending settings. F189 has passed the syntax actions and awaits compiler comparisons. Proof Lab exchange is unchanged.

## F189 and F192 handoff · 2026-12-28 UTC

Base 4603d9729. Run `bash tests/native_union.sh new` with the F189 compiler and matching interfaces. WSL also passed boundary, concat, cycle, fragment, span, binding, repetition and attribute checks. The old installed compiler remains separate pending the statement proof trial. Run `python3 -B tests/bootstrap_mir_groups.py` for parallel reporting. No scheduling option changed. F120 reached survey after 2,679 translations. Verify F172 and F183 separately at 2,304 MiB and compare all five F188 recovery costs before selecting any new retry strategy. The exchange format and proof permissions remain unchanged.

## F195 and F196 handoff · 2026-12-29 UTC

Base 7b8070c89. Run `python3 -B tests/bootstrap_survey.py` and `python3 -B tests/bootstrap_pieces.py` on Linux. F194 resumed the earlier F120 Stage 1 after a host interruption. Count one restart and keep its original inputs. F183 reproduced the first verdict with fixed projections under 2,304 MiB. Inspect all 148 results before making a broader claim. F193 repeated compiler builds matched, but check the remaining F164 proof actions before installation. No change to the proof exchange.

## F198 handoff · 2026-12-29 UTC

Base c9c00b509. Run `python3 -B tests/bootstrap_reference.py` and `python3 -B tests/bootstrap_jobs.py` on Linux. Follow the [suite instructions](../rattle/reference/tests/README.md#limiting-checker-memory) for a separate native run. F197 still uses the pre-change observer. Verify its fresh suite separately from the recovered verdict comparison. F120 reached 419 pieces after one Stage 1 restart. Check the driver result and outstanding F164 proof actions. The exchange and verification policy are unchanged.

## F199 handoff · 2026-12-29 UTC

Base 3747892b8. Use `python3 -B -m app.bootstrap_ranges WORK MANIFEST --group-width 4` after the writer stops. Omit the option for a mixed restart. F120 finished the resumed Stage 1 with 419 pieces and matching omissions. Check the continuation exit, samples and both final trees. F197 pauses during image compilation. F200 reproduced missed nested patterns in the combined candidate. Recheck expansion and resolve before publishing a compiler change. No exchange change.

## F120 and F194 handoff · 2026-12-29 UTC

Base 51361ac20. Check the saved combined log with `python3 -B -m app.bootstrap_evidence build.log rattle/build --stage1-restarts 1 --exit-code 0` for this successful continuation only. Keep separate records for the ongoing F197 reference suite and F201 candidate proofs. Verify malformed stub projection and incomplete path lists in `bash tests/bootstrap_omissions.sh`. Leave all resource defaults and proof exchange settings unchanged.

## F202 handoff · 2026-12-29 UTC

Base 1e1214a1d. Run `bash tests/bootstrap_omissions.sh` on Linux. Keep the separate F197 results tied to their original checker wrapper. The F201 expansion checks and resolve theorem passed. Wait for resolve typing and repeat compilation. Check deferred parsing separately in F203. No change to exchange or proof policy.

## F133 and F204 handoff · 2026-12-29 UTC

Base 2bc679974. Run `python3 -B -m app.bootstrap_join WHOLE LEFT RIGHT` for a trusted two-part output. Use `tests/bootstrap_named.py` when fresh normalization is required. F155 hit both import normalization and finish checking limits for core. Verify the split recovery separately. F201 repeat builds and the 312 main compiler cases passed. Resolve typing is still queued. The F203 syntax replay used different contracts. No exchange changes.

## F155, F190 and F197 handoff · 2026-12-29 UTC

Keep the interrupted rounds4 suite and the successful fixed-rounds run distinct. Recheck the [F197 command](../audits/F197.md) against the published worker with an empty cache. Require an independent argument trace, every selector and verdict, exact group and program comparisons, and the full process history. Use one temporary seed copy at a time for the remaining grouped MIR comparisons.

## F209 handoff · 2026-12-29 UTC

Check the index after the worker pipeline as well as before dispatch. Repeat the [F209 tests](../audits/F209.md) when integrating intermediate retries. A partially published group must not cause a non-memory error in the other half to be bypassed. Test this with two jobs before considering the optional mode.

## F201 handoff · 2026-12-29 UTC

Use the [range matrix](../audits/F201.md) with the matching interfaces. Preserve opaque macro arguments and the grammar boundary. Keep the return-dot example in the separate parser comparison. Check the remaining cost of MIR retries and the image peak independently of this compiler change. The new matcher has no proof edit for the exchange protocol.

## F207 and F208 handoff · 2026-12-29 UTC

The [pair experiment](../audits/F207.md) measures isolated calls. Test lower process limits with the initial refusal included and retain secondary refusals. The installed F201 compiler and matching libraries passed the 312 range cases, the diagnostic suite and the two linked literal controls. The deferred grammar comparison remains isolated. Do not mix contracts across distinct static images.

## F214 handoff · 2026-12-29 UTC

From f47a0e7, see [F214](../audits/F214.md) for the tool, tests and measurements. After a fresh reference run stops, run `python3 -B -m app.bootstrap_pieces "$RUN/work" "$RUN/program"` and compare its digest with the saved program. Keep the checker verdict separate. No exchange changes.

## F217 handoff · 2026-12-29 UTC

From a180de75a, run `python3 -B -m unittest discover -s tests -p 'test_bootstrap_parts.py'` before comparing a further finish with `app.bootstrap_join --parts` as in [F217](../audits/F217.md). Keep the check of the rendered join and the memory measurement separate. F215 and F216 remain local experiments. No exchange changes.

## F219 handoff · 2026-12-29 UTC

From 2c8034904, run `python3 -B -W error tests/bootstrap_recheck.py -v` after any change to Stage 0 option validation. The fixture isolates listing output. Build failures after cleanup still need a fresh run. F218 is registered separately and its experimental layout is outside this change. No exchange changes.

## F220 handoff · 2026-12-29 UTC

From 69c0284e6, run `bash tests/native_syntax.sh expansion` with a matching Linux build after changes to the macro reader. Use the [protocol tests](../audits/F220.md) before extending the runner. F213 proof actions remain separate. No exchange changes.

## F221 handoff · 2026-12-29 UTC

From d104735ec, use `python3 -B -W error -m unittest discover -s tests -p test_bootstrap_given.py` before changing driver path handling. The [fixture](../audits/F221.md) uses stand-ins. Keep the F218 jobs fixture changes when integrating that candidate. No exchange changes.

## F206 handoff · 2026-12-29 UTC

Use [the fresh reference result](../audits/F206.md) at 55ab7c6af as the fixed-rounds control for the lower setting. Compare `python3 -B -m app.bootstrap_pieces "$base/suite/work" "$base/suite/program"` on each stationary output. This evidence covers the reference tests only. No exchange changes.

## F213 handoff · 2026-12-29 UTC

From 58def91a9, use matching interfaces and `bash tests/native_statement_ranges.sh` to check [the new diagnostic](../audits/F213.md). The public expansion error enum gained a variant. Rebuild proof dependents together. Invocation locations, matcher acceptance and v1 shape remain unchanged. F222 and F223 register separate assembly experiments. No exchange data sent.

## F210–F212 and F215 handoff · 2026-12-29 UTC

From 2dcc79c24, compare the [whole image measurements](../audits/F210.md) before changing a Rust profile. Run `python3 -B tests/bootstrap_mir_groups.py` when adjusting the [retry policy](../audits/F211.md). F218 and F222 remain separate trials. The installed compiler matches F213 with its own libraries. No exchange changes.

## F222 and F223 handoff · 2026-12-29 UTC

From 6788a699b use `bash tests/bootstrap_piece_replay.sh --group 38 2 --process-memory 2304MiB` on the trusted [retained inputs](../audits/F222.md). Replaying a group after piece zero cannot check completeness. F224 registers a separate recovery trial. No exchange changes.

## F224 handoff · 2026-12-29 UTC

Run `python3 -B -W error tests/bootstrap_pieces.py` and the other [F224 checks](../audits/F224.md#tests). For F225 run `RATTLE_BOOTSTRAP_PIECE_GROUP=auto bash "$RATTLE_ROOT/bootstrap/assemble.sh" ../program` only inside an isolated copy of the F206 suite work directory with the reference worker configured. Verify every call and compare the 27 pieces and 109 selectors. F218 remains a separate fresh reference run.

## F225 handoff · 2026-12-29 UTC

Run `python3 -B -W error tests/bootstrap_pieces.py`. For the larger Stage 1 trial follow [the copied-work procedure](../audits/F225.md#inputs-and-procedure) with a fresh copy of the retained F120 source, project, statics and cache, two jobs, `RATTLE_BOOTSTRAP_SURVEY_BATCH=300` and `RATTLE_REFERENCE_ANTT_MIB=2304`. Compare the worklist and final layout independently of the changed batch boundaries. Preserve both 900-request failures. F218 is independent.

## F227 and F228 handoff · 2026-12-29 UTC

Run `bash rattle/reference/mounts/generate.sh --check`, `bash rattle/bootstrap/mounts/generate.sh` and `python3 -B -m unittest discover -s tests -p native_split.py -v` with a Linux debug checker. F229 tests the extra projection on a fresh suite separately. The first local scheduling candidate rejects its own fourth-part check log on restart. Validate the corrected preflight on both successful and failed joins before considering a driver change. F218 and the smaller F226 survey remain separate trials.

## F218 handoff · 2026-12-29 UTC

Reproduce with the [F218 commands](../audits/F218.md#fresh-reference-run) in a new WORK. Keep both marker directories for a trusted restart. F229 separately evaluates six-part imports at 2,048 MiB. F226 is the larger retained Stage 1 assembly. Do not extrapolate the reference setting to a whole bootstrap. Check `python3 -B -m unittest discover -s tests -p test_bootstrap_ranges.py` after changing layout selection.

## F230 handoff · 2026-12-29 UTC

Run `python3 -B -W error tests/bootstrap_pieces.py` and `python3 -B -W error -m unittest discover -s tests -p test_bootstrap_evidence.py`. Use `--piece-events` on complete driver logs. Check original checker statuses and raw outputs independently for F226. Its standalone assembly stream has no Stage 1 driver markers. F229 is the separate reference trial.

## F231 handoff · 2026-12-29 UTC

Run `python3 -B -W error -m unittest discover -s tests -p test_bootstrap_parts.py`. Use `python3 -B -m app.bootstrap_join --six` with [the documented arguments](REGRESSION_TESTS.md#comparing-saved-name-tables) on stopped outputs only. Keep the independent checker logs. The API does not certify the input source or a complete run. After F229 stops, compare its two imports directly as well as through the saved fourth parts.

## F233 handoff · 2026-12-29 UTC

On c5f8cf0be plus F233, run `python3 -B -m app.bootstrap_survey "$WORK"` on stopped assembly directories. Compare the smaller survey batches in F226 with F194, including every response and the program independently. Linux passed 230 host and 50 integration tests. The file exchange is unchanged. The reader alone checks neither the raw evaluations nor the process budget.

## F229 handoff · 2026-12-29 UTC

On c89fa5aa2 plus F229, follow the fresh Linux command in [F229](../audits/F229.md#controlled-run). Recheck the 16 range cases and driver suites using [F218](../audits/F218.md#regression-controls). Linux passed 230 host and 50 integration tests. Keep the first-part experiment separate. The suite does not establish a source bootstrap at that limit. The exchange is unchanged.

## F226 handoff · 2026-12-29 UTC

At af91c1bb2 plus this evidence, run `python3 -B -m app.bootstrap_survey "$WORK"` and `python3 -B -m app.bootstrap_pieces "$WORK" "$PROGRAM"` on the stopped copy. The new and original survey digests matched over 89,119 requests. Prior translations and cached dependencies were reused. Keep the 1,920 MiB core import experiments separate. No exchange changes.

## F234–F237 handoff · 2026-12-29 UTC

On 1950f375a plus these changes, use `python3 -B -W error tests/native_split.py` with the matching checker and generated mounts. The fresh report checked 44 declarations. The release and debug tests and both refusal controls passed. Linux passed 239 host and 50 integration tests. The six-part schedule remains the only one of these three offered by the driver. Next check the same isolated projections against std before considering any scheduling change. No file exchange changes.

## F232 and F238 handoff · 2026-12-29 UTC

At bddd2c3cd plus this documentation, start with [the guide](BOOTSTRAP_MEMORY.md). The std replay reused all three rounds. Its 26 calls checked the final import only. The respective core and std experiments are separate. The installed F213 compiler again passed 826 Linux cases, the 286-fixture diagnostic test and both link controls. Run `python3 -B -W error -m unittest discover -s tests` and `python3 -B -W error -m unittest discover -s integration/tests` for host coverage. The v1 file exchange remains unchanged. Before another long build, check free storage and use a disposable checkout. Compare a fresh uninterrupted source build with [F194](../audits/F194.md) when capacity permits.

## F239 and F241 handoff · 2026-12-30 UTC

On 043231e9c plus the integrated Stage 0 changes, reproduce [F239](../audits/F239.md) from the [memory guide](BOOTSTRAP_MEMORY.md). Compare stopped runs with `python3 -B -m app.bootstrap_tables "$LEFT_WORK" "$RIGHT_WORK" Imported_core`. The full reference suite and all 11 table comparisons passed. The [std counterexample](../audits/F241.md) uses different manifests. Keep the separate F240 source run intact and inspect its actual driver status with `python3 -B -m app.bootstrap_evidence "$log" rattle/build --exit-code "$rc" --piece-events`. No changes to the proof exchange.

## F242 handoff · 2026-12-30 UTC

After eab5d5992, run `python3 -B -W error -m unittest discover -s tests -p test_bootstrap_evidence.py`. Use the [driver status instructions](../audits/F242.md) for a stopped build. A negative Python return code for a directly observed Linux driver supplies the positive signal number, while a normal shell exit still uses `--exit-code`. Preserve the original status, observer records and logs. F240 remains a separate experiment. The proof exchange is unchanged.

## F243 and F244 handoff · 2026-12-30 UTC

On e6086df2d with [small naming recovery](../audits/F244.md), run `bash tests/bootstrap_rounds.sh` and the [memory guide](BOOTSTRAP_MEMORY.md) reference suite in fresh directories. Inspect `names retry:` messages separately from the split counters. The mir replay included a matching source prefix and dependency caches. No lower bound for a full build follows from it. Keep the F240 source run and its logs separate. The proof exchange is unchanged.

## F240 handoff · 2026-12-30 UTC

Preserve the stopped build. For a new uninterrupted trial use the [F240 invocation](../audits/F240.md#inputs-and-scope) in a fresh checkout with its own cache and enough wall time. Check the actual driver status, omissions, Stage 4 and 5 trees, installed copy and compiler tests. The typeck import replay never entered MIR planning. Do not pass this interruption to the post-MIR restart reader.

## F246 handoff · 2026-12-31 UTC

On 8e2e92f4a plus the [new reader](../audits/F246.md), run `python3 -B -W error -m unittest discover -s tests -p test_bootstrap_small.py`. For a stopped run use `python3 -B -m app.bootstrap_evidence "$log" "$build" --small-events` and include the actual driver outcome when known. Check the final tables and retry logs independently. F245 started with 8e2e92f4a in a fresh workspace. Preserve it and the older stopped build. The proof exchange is unchanged.

## F247 handoff · 2026-12-31 UTC

At 46fd5d1f4 plus this change, run `python3 -B -W error -m unittest discover -s tests -p 'test_bootstrap_survey*.py'`. For F245 use `python3 -B -m app.bootstrap_survey "$WORK" --jobs 2 --batch-limit 300` on the stationary assembly directory. Check raw projections and registrations separately. Preserve the original inputs and observer records. No changes to the proof exchange.

## F248 handoff · 2026-12-31 UTC

On 7755788ed plus this change, run `bash tests/native_slices.sh` with matching interfaces and `python3 -B -W error -m unittest discover -s integration/tests -p test_compiler_diagnostics.py`. The v1 type category now includes three slice messages. Existing projections can be regenerated from trusted local reports. The schema and proof exchange are unchanged. Repeat the native checks with the F245 compiler if the independent build completes.

## F249 handoff · 2026-12-31 UTC

At 8f1937904 plus the [new option](../audits/F249.md), run `python3 -B -W error -m unittest discover -s tests -p 'test_bootstrap_survey*.py'`. Once F245 assembly has stopped writing, use `python3 -B -m app.bootstrap_survey "$WORK" --jobs 2 --batch-limit 300 --raw-results`. Cross-check step sources separately. Retain the raw files for future comparisons. No changes to the proof exchange.

## F250 handoff · 2026-12-31 UTC

The [Stage 1 evidence](../audits/F250.md) uses inputs at 8e2e92f4a and readers through 385ab458d. Once the F245 driver exits, run `python3 -B -m app.bootstrap_evidence "$log" "$build" --exit-code "$rc" --small-events` for a normal exit, or use the [signal option](../audits/F242.md) for a directly observed driver signal. Check stages, installation and tests separately. Preserve both the new workspace and earlier installations. No proof exchange changes.
