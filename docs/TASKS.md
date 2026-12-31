# F1 task register · revision 1

All owners read the eight project documents before acting. Each writer owns its files and runs its numbered checks. Use Python 3.10+ and unittest from the repository root. No checker, spec, axiom, compiler or language changes.

| P0 task and owner | Scope and acceptance checks |
| --- | --- |
| F1-B · bench | antt/bench/cross/summarize.py and tests/test_summary.py. B1 reproduce #1716 with failed and absent controls. B2 valid, zero and partially failed controls subtract correctly. B3 isolate systems and families across TSVs. B4 preserve failed case details, RSS, baseline rows and real.sh whole-process cases. Run CLI through unittest. |
| F1-X · exchange | integration/ only. X1 validate synthetic v1 task, diagnostic and result with JSON Schema. X2 reject mismatched identity, invalid versions, paths, edit regions and sensitive data. X3 convert to a native manifest and test actual Lab parser locally. X4 keep returned candidates unverified and reject invalid input without editing sources. Run unittest and report external dependencies. |
| F1-H · lead | Host and CI. H1 record versions and missing prerequisites in machine-readable form with explicit nonzero strict mode. H2 test CLI, missing tools and malformed arguments. H3 run combined suites, check upstream diff, attribution, privacy and remote SHA. |
| F1-A · acceptance and risk | Independent read-only audits of the same integrated tree, tests, public contents and limitations. Record findings under audits/. |
| F1-G · lead | rattle/bootstrap.sh, rattle/bootstrap/steps.sh, tests/bootstrap_graph.py. G1 fail before cleanup for missing transitive BUILD files and cycles in either target. G2 preserve shared dependencies and named labels. G3 compare both real traversal orders to upstream. Run in Linux, never launch a full build in these tests. |
| F1-R · lead | app/recheck_demo.py and tests/test_recheck_demo.py. R1 check one synthetic term and a hole in separate temporary projects. R2 fail closed on refusal, timeout, absent checker, accepted hole or invalid response. Test doubles cover process behavior only. |

## F2 · native checks and diagnostics · revision 1

Starting point 3346deeb6. Preserve F1 tests, the original trust boundary and source history. Work in English with synthetic or public fixtures only.

| Task and owner | Files, cases and evidence |
| --- | --- |
| F2-N · lead | AGENTS.md, workflow, native runner, docs and audits. N1 confirm both F1 refs and prior runs. N2 build pinned, locked AnTT for Linux and exercise a real term, rejected hole and ill-typed term with no cache. N3 run upstream report tests and compare native verdicts to the exchange adapter. Distinguish unavailable tools and limits. |
| F2-D · diagnostics | integration/adapters/diagnostics.py, integration/tests/test_diagnostics.py and integration/DIAGNOSTICS.md. D1 normalize upstream single-file AnTT report JSON to an array of v1 diagnostics with one-based spans. D2 cover actual goldens and hole, parser, type, scope and limit categories. D3 reject malformed or unlocated errors, never publish messages, paths or source. D4 test CLI success, empty diagnostics and invalid inputs via unittest. No verdict inference. |
| F2-H · host | app/doctor.py, tests/test_doctor.py. H1 split source-build prerequisites from installed-tool inventory with an opt-in AnTT build profile. H2 report missing pins and incomplete sources without tracebacks. H3 keep default and strict interface compatible, test CLI boundary and mock a usable Linux profile without prebuilt binaries. No installer or implicit downloads. |
| F2-A · acceptance and risk | Independently review the integrated tree, validation records and limits before public push. Lead verifies hosted results. |

## F3 · diagnostic dependency trace · revision 1

Baseline 5483b5599. Investigate [upstream issue 1454](https://github.com/anthropics/rattle/issues/1454). Preserve refusal semantics, resource handling and the public API.

| Task and owner | Files, cases and evidence |
| --- | --- |
| F3-T · lead | antt-terms private tests. T1 overlap and disjoint order. T2 empty and identical inputs, multiple kinds and tables. T3 retain the replacement diagnostic and nested order. Demonstrate failures before the fix. |
| F3-M · lead | antt-terms error.rs and trace.rs. Merge only refusal reads in stable first-read order. Run the terms suite, upstream report regressions, rebuild both tools and rerun the native suite. Extend native CI, record results and limits. |
| F3-A · acceptance and risk | Independent review of the staged tree, causality, tests, trust and compatibility. |

## F4 · AnTT editor positions · revision 1

Baseline d4d6fdfbb. [Issue 377](https://github.com/anthropics/rattle/issues/377) affects hover and CLI info. Preserve ordinary grouping and checking.

| Task and owner | Files, cases and evidence |
| --- | --- |
| F4-I · lead | antt/crates/antt-elab/src/ide.rs, CI, docs. Reproduce mismatches at both delimiters. Select the largest node within the pair including delimiters. Run editor regressions, recompile, compare positions and spans to exact selections, rerun native proof checks. |
| F4-T · diagnostics | tests/native_hover.py only. Use antt info --no-cache --json on a self-contained temporary project. T1 both parentheses of tuple, nested tuples and nested action. T2 assert exact byte spans and type, preserve ordinary grouping and inner component lookups. T3 run with baseline and rebuilt executable. |
| F4-A · acceptance and risk | Independently check scope, regressions, editor behavior and attribution. |

## F5 · Core workload regression · revision 1

Baseline 414e69a7f. Keep existing upstream assemblers and measurement tools unchanged. Use the public All.core.antt workload, trusted local binaries and temporary directories only.

| Task and owner | Files, cases and evidence |
| --- | --- |
| F5-W · lead | app/check_workload.py, tests/test_workload.py, documentation. W1 compare all stable columns at one and four jobs, optionally across two builds. W2 validate the pinned F4 baseline and detect drift even across identical runs. W3 report JSON with digests and timings, fail closed on command or input errors. W4 run the actual comparison on Linux, keep the workspace clean and verify simulated failures on Windows and Linux. |
| F5-A · acceptance and risk | Independently review parser, CLI, isolation, coverage, evidence and claims. |

Revision 2 · W5 (lead). Reject non-regular executables before assembly or hashing. Repeat W1–W4 and both reviews.

Revision 3 · W4–W5 (lead). Use a regular placeholder to reach the input digest check. Verify the exact rejection and a non-regular baseline path. Rerun both suites and reviews.

## F7 · Bounded bootstrap and independent cache regression

| Owner | Scope, dependencies and acceptance |
| --- | --- |
| F7-L · lead | rattle/bootstrap.sh, rattle/bootstrap/steps.sh, tests/bootstrap_jobs.py, docs, CI. L1 validate an opt-in job ceiling before cleanup. L2 bound every parallel stage including Cargo, propagate errors and preserve verified inputs and comparison. L3 run isolated Linux bootstrap with measured resource limits, record the last verified stage and failures. |
| F7-H · host | app/bootstrap_resources.py and tests/test_bootstrap_resources.py only. H1 report Linux memory, cgroup v2 ancestor constraints, CPU and OOM counters. H2 derive a conservative jobs suggestion and disclose uncertainty. H3 exercise nested, partial and malformed fixtures without host mutations. Independent of L. |
| F7-C · diagnostics | tests/native_cache.py and docs/CACHE_TESTS.md only. C1 independent public cold and warm project. C2 edit an imported declaration and require dependent rejection with and without cache. C3 compare trust reporting on Linux using the existing native binaries. Independent of L. |
| F7-B · bench | Read-only analysis of bootstrap memory and concurrency including nested workers, failure propagation and safe interventions. No builds. Advise L. |
| F7-A · acceptance and risk | Independently review the staged implementation, evidence and limitations after L, H and C. |

F7-N · exchange. Read-only analysis of splitting the single-process reference name-resolution peak into equivalent batches. Identify existing boundaries, invariants, comparison tests and constraints. No source changes or builds. Input to L.

F7 revision 2 · L2 (lead). Apply the ceiling after the automatic reference estimate. Keep the cap private to callers of prepare_jobs. Exercise a one-CPU estimate below the cap and a separate profile-style caller that sources steps without enabling bootstrap settings. Repeat both reviews.

## F8 · Bootstrap evidence and main compiler regressions · revision 1

| Owner | Scope and acceptance |
| --- | --- |
| F8-L · lead | Verify F7 exit and byte equality, retain the executable only in ignored local storage, measure memory and exercise real programs and proof checks on Linux. Integrate tooling, run suites, maintain README, docs and audits. |
| F8-D · diagnostics | app/rattle_diagnostics.py and tests/test_rattle_diagnostics.py. D1 parse main compiler location headers and final counts into redacted JSON. D2 handle multiple errors, notes and malformed or incomplete output conservatively. D3 test CLI and location semantics with synthetic inputs. Coordinate real fixtures with L and N. |
| F8-N · native | tests/native_rattle.py only. N1 run the installed compiler on upstream positive and negative inputs, compare stable locations and counts. N2 check the redacted adapter on real refusals after D. Use isolated temporary outputs, explicit native prerequisites and a bounded timeout. |
| F8-M · metrics | Read-only independent evaluation of F7 metrics in the isolated build. M1 calculate duration, peak and swap, OOM counts, std and largest workers with caveats. M2 advise L about evidence. |
| F8-A · acceptance and risk | Independently inspect the same staged tree, trust boundaries, tests and evidence. |

F8-L2 · lead. Target the largest sampled AnTT process, StepEnds. Prototype bounded grouping at crate boundaries in rattle/reference/stage0/{stage0.sh,src/Lib.antt} and a sourced helper if needed. Compare all 2,679 original batch boundaries byte for byte in an isolated copy, run positive and negative checks, measure process peaks and preserve the original default. Keep the change only with supporting evidence. F8-A will review the integrated version.

F8-L2 scope update · lead. Validate the split option before cleanup in both entry points, including rattle/bootstrap.sh. Extend tests/bootstrap_jobs.py with malformed options, group boundaries, order and failed evaluators. Add tests/bootstrap_batches.sh for rechecking complete plans with a trusted stage 1 workspace.

F8-N integration · lead after native handoff. Retain the original golden bytes and allow only the five known Git link placeholders in a Windows checkout to select their tracked Rust fixture targets. Rerun all 286 actual refusals on WSL and on the full Linux tree. No changes to the upstream fixtures.

## F9 · Missing contract diagnostics · revision 1

| Owner | Scope and acceptance |
| --- | --- |
| F9-L · lead | In rattle/compiler/cli/rattle and compiler/proving/prover, fix misleading typing failure advice for issue 1471. Rebuild in isolation, compare success and rejection, preserve the underlying reason, check proofs where feasible and document results. Own docs and audits. |
| F9-N · native | tests/native_typing.sh only. Build a fresh tracked Vec example against trusted Bazel outputs. Require complete inputs to succeed, omission of alloc to fail without a typing artifact and a useful named hint without false limit advice. Coordinate Linux execution with L. |
| F9-D · diagnostics | Read-only trace of the available metadata, alternative causes and appropriate scope for advice on untracked and tracked typing errors. No builds. |
| F9-M · metrics | Read-only inspection of grouped planner reproduction and comparison procedure. Identify a low-cost reproducible route to matched-cache memory measurements without additional toolchains. No builds. |
| F9-A · acceptance and risk | Independently review the integrated tree after N and L, including proof and diagnostic boundaries. |

F9-N integration · lead after native handoff. N2 repeat with an untracked theorem, require the same refusal without attributing it to a specific dependency. N3 check duplicate contract handling. Both cases use fresh output paths. F9-L also owns docs/learning/COMPILER_INTERNALS.md.

F9-M2 · metrics. After the read-only review, own only tests/bootstrap_batches.sh. Give each planner a fresh independent copy of one cache warmed on Every, validate that prewarming populated the cache, preserve both comparisons with the original Ends, record status and peak for each invocation and ensure the expected number of invocations. Use a fresh absolute workspace on every run. Keep the default uncapped and fail any unsuccessful run. Lead will run in Linux and update documentation.

F9-P · diagnostics. Independent read-only analysis of issue 1712 in ordinary function contracts. Identify existing main compiler protections, find representative positive controls in the repository and advise on the appropriate test phase. No implementation or upstream interaction. Lead owns isolated native compatibility probes with the F7 compiler. No changes to accepted syntax in F9.

F9 revision 2 · lead. Restore the depth wording expected by the existing tests/prover/refusals.sh checks for both typing and verdict. Keep all upstream checks intact. Strengthen the untracked test against naming alloc without evidence. Rebuild an optimized compiler, exercise the refusal cases, check the second optimized tree, and repeat both reviews.

## F10 · Arithmetic tactic and zero divisors · revision 1

Starting point 14ce720f8. Reproduce [issue 1756](https://github.com/anthropics/rattle/issues/1756) on Linux with local trusted inputs. Retain the original kernel, work limits and arithmetic semantics.

| Owner | Scope and acceptance |
| --- | --- |
| F10-L · lead | antt/crates/antt-tactics/src/omega/ and supporting docs, audits and CI. Account for products of zero-divisor expressions without bypassing proof construction. Reproduce four refusals, compare fixed and false statements, verify generated terms and upstream suites. Keep the F9 proof run isolated. |
| F10-N · native | antt/crates/antt/tests/omega.rs only. Add end-to-end cases for division and remainder by zero in products, closed and symbolic, a false goal and nonzero-divisor controls. Require genuine success or refusal by checking process status and report contents. Hand off native execution to L. |
| F10-D · diagnostics | Read-only trace of the tactic's reader, proof output and message paths. Identify where zero divisors remain opaque, any necessary proof justification and risks. |
| F10-M · metrics | Read-only check for existing arithmetic tests, native definitional equalities, resource accounting and appropriate differential controls. No builds. |
| F10-A · acceptance and risk | Independent audits of implementation, proof checking, resource behavior, compatibility and tests after L and N. |

## F11 · First project diagnostics · investigation

Read-only investigation of [issue 1746](https://github.com/anthropics/rattle/issues/1746) alongside F10. No changes to proof policy or automatic execution of installed binaries.

| Owner | Scope and acceptance |
| --- | --- |
| F11-D · diagnostics | Trace the two open-goal diagnostics and determine where function, goal and line are available before text rendering. Check existing interfaces. |
| F11-H · host | Compare app/doctor.py inventory with Bazel compiler discovery and existing host tests. Specify minimal compatible detection and negative controls. |
| F11-N · native | Identify a small native fixture and precise commands to exercise both open-goal paths with matching installed artifacts. Include truncation and line number behavior. |

### F11 · Default compiler discovery · revision 1

| Owner | Scope and acceptance |
| --- | --- |
| F11-H · host | app/doctor.py and tests/test_doctor.py only. Add an inventory-only bazel_default_compiler entry with on_path, path, input_file and executable. Keep existing strict semantics. Cover PATH only, local only, both, neither, links, directories, permissions and no tool execution. |
| F11-L · lead | Check the default Bazel label and input in isolated Linux, compare the host report, update usage and audit records. Evaluate open-goal evidence separately. |
| F11-A · acceptance and risk | Independent reviews of the staged discovery change and evidence after H and L. |

## F12 · Structured theorem diagnostics · revision 1

Follow-up to the F11 open-goal investigation and [issue 1746](https://github.com/anthropics/rattle/issues/1746). No changes to theorem statements, proof search, accepted inputs to the checker, default messages or status codes.

| Owner | Scope and acceptance |
| --- | --- |
| F12-D · diagnostics | Only rattle/compiler/proving/{proof-terms,prover}/src. Pass each goal name and optional source line alongside the two corresponding errors. Unanswered groups list goals in the diagnostic, including any already answered. Tactic failure groups list only refused goals. Preserve order and the text renderer. |
| F12-N · native | Only tests/native_goals.sh and a dedicated test helper if needed. Exercise the theorem JSON flag in isolation, preserving output status, ordinary diagnostics, macro and loop locations, 100-error text cutoff, successful and non-theorem controls. |
| F12-H · host | Only rattle/compiler/cli/src/arguments.rt. Accept --goals-json only for theorem, default off. Preserve other flags, help and checks. Check all Arguments constructors. |
| F12-L · lead | rattle/compiler/cli/rattle/src, integration, builds, diagnostics documentation and audits. Render the versioned report on standard output for theorem checker errors only. Check default behavior, successful proofs, negative controls and upstream regressions. |
| F12-A · acceptance and risk | Independently audit the staged implementation, diagnostic semantics, escaping, failure handling, resource use and verification evidence. |

## F13 · Proof worker memory · revision 1

The F12 core proof reported memory pressure with 12 workers despite Bazel action concurrency of two. Investigate and test a lower worker ceiling while keeping every proof action and all reservations. Scope excludes bootstrap and compilation flags.

| Owner | Scope and acceptance |
| --- | --- |
| F13-L · lead | rattle/bazel/proofs.bzl, CI, documentation and audits. Add an optional --define rattle_proof_threads=N ceiling for proof actions. Keep the default arguments and resource reservations. Collect action and proof evidence with the real compiler. |
| F13-B · bench | tests/proof_threads.py only. Use Bazel aquery to compare real proof action arguments and reservations before and after lowering the ceiling. Include a larger ceiling and invalid input. No compilation required. |
| F13-M · metrics | Read-only review of worker handling, cache keys, budgets and a measurement method for comparing a proof at different thread counts. |
| F13-A · acceptance and risk | Two independent reviews of worker selection, native results, execution requirements and verification scope. |

### F12 · Proof compatibility investigation

F12-D checks the new loop against the explicit generated-answers-impl-Answers-explain invariant and the iterator fields in the existing proof, read only. F12-L runs the compiler's theorem checks, owns any corresponding updates under rattle/compiler/proving/prover/proofs and assumes ownership of the completed source files if needed. Preserve all statements, checked obligations and trust settings. Repeat both reviews on any change.

## F14 · Whole bootstrap memory and evidence

| Owner | Scope and acceptance |
| --- | --- |
| F14-L · lead | Isolated full bootstrap from the F12 implementation with F10 AnTT and grouped planning, retained stage checks, separate build logs and sampled memory. Coordinate runs within the available budget. |
| F14-M · metrics | Read-only review of Cargo release and image settings. Find the source of high rustc memory in the project and a small controlled experiment. Do not change verification flags. |
| F14-B · bench | Read-only review of stage 0 scheduling, cache behavior and group planning. Identify the next reproducible low-memory regression or boundary case, with a minimal test. |
| F14-X · exchange | Read-only review of the F12 hand proof changes against the local exchange contract. Specify what can be recorded independently without broadening proof edits or publishing research. |
| F14-A · acceptance and risk | Independent checks of implementation and evidence after the investigation. |

## F15 · First MIR batch at small byte budgets

| Owner | Scope and acceptance |
| --- | --- |
| F15-B · bench | New tests/bootstrap_cuts.sh only. Test read_batch_cuts from reference/stage0/group-ends.sh with a local Ends file. Expect global cuts starting with a single 0. Cover initial zero, ordinary cut lists, empty input, no positive endpoint, internal repeats and decreasing endpoints. Exercise actual translation call ranges and downstream search if practical. Use a temporary folder. |
| F15-L · lead | Reproduce with actual AnTT, implement shared read_batch_cuts for both planners, wire it to reference/stage0/stage0.sh, CI and docs. Check upstream default cuts and proof boundary. |
| F15-A · acceptance and risk | Independently audit the staged change and evidence. |

## F16 · AnTT cgroup headroom when memory.stat is unavailable

| Owner | Scope and acceptance |
| --- | --- |
| F16-M · metrics | Write only antt/crates/antt-meter/src/lib.rs. Add a focused regression for a readable limit and usage with missing or unreadable statistics. First deliver tests only, then wait for lead's native failure reproduction before implementing the conservative fallback. Keep normal cache handling, all process and proof limits and public API unchanged. |
| F16-H · host | Read-only trace of the meter call sites and possible scheduling effects when no cache statistics are present. Check for relevant existing upstream tests, limitations and interaction with zero reported headroom. |
| F16-L · lead | Run a native isolated baseline and fixed regression, workspace checks as applicable, audit and handoff. Distinguish missing statistics from actual build pressure. |
| F16-A · acceptance and risk | Independently review the staged code and native evidence. |

## F17 · Replaying a single MIR planner under a process limit

| Owner | Scope and acceptance |
| --- | --- |
| F17-B · bench | Only tests/bootstrap_batches.sh. Add --planner whole or --planner grouped and optional --process-memory positive integer MiB or GiB. Default remains both. Pass the same process limit to prewarm and every measured invocation. Fail on unknown, missing or duplicate arguments. Require all selected calls and exact saved Ends. Describe only the selected result on success. |
| F17-N · native | Only new tests/bootstrap_replay.sh. Use a temporary fake trusted build and stand-in antt to assert mode selection, caps on prewarm and planner, independent warm cache, failures, mismatches and argument handling. Test default and single modes, keeping test data local. |
| F17-L · lead | Coordinate evidence, CI, regression instructions and isolated reproduction with the retained named modules. Keep limits separate from actual bootstrap options. |
| F17-A · acceptance and risk | Independent checks of staged implementation and native evidence. |

## F18 · A consumable theorem report contract

| Owner | Scope and acceptance |
| --- | --- |
| F18-D · diagnostics | New app/schemas/theorem-goals-v1.json only. Draft 2020-12 schema for the existing compiler JSON, closed nested records, version 1, positive error_count, groups of either known kind, function and goal names as strings, line null or a positive integer. Do not require a nonempty list, invent locations or change exchange v1. |
| F18-N · native | New tests/test_goal_reports.py only. Exercise app.goal_reports.summarize(raw_bytes) and main CLI with valid and invalid reports. Pin ordering-independent counts and no string leakage. Include duplicate keys, invalid numbers, unknown fields, absent groups, null line, 101 errors, mixed and empty groups. |
| F18-L · lead | app/goal_reports.py and docs. Validate raw reports using the local schema with additional integer and consistency checks. Produce {"schema":1,"error_count":N,"groups":G,"unanswered_listed":U,"tactic_failed":T,"without_line":L}. U and T count entries as listed. No names or locations in output. API raises ValueError. CLI python -B -m app.goal_reports FILE returns 0 for valid input and 2 for invalid or missing input without echoing report data. Check real native output through the reader. |
| F18-A · acceptance and risk | Independent schema, implementation and evidence reviews. No change to compiler, trust or interchange format. |

## F19 · Reproducible engineering notes

| Owner | Scope and acceptance |
| --- | --- |
| F19-D · diagnostics | Only docs/learning/FORMAL_VERIFICATION.md. Explain the observed F12 proof maintenance case using the current source, distinguishing generated obligations, the two preexisting counted invariants and checker output. Keep unpublished experiments and paths private. |
| F19-L · lead | Only docs/learning/COMPILER_INTERNALS.md and normal project evidence. Connect the reference planner and distinct batch starts to cache keys, measured peaks and stage comparison. Check links and published numbers. |
| F19-A · acceptance and risk | Review accuracy against source and prior accepted evidence. |

## F20 · Linux process memory readings

| Owner | Scope and acceptance |
| --- | --- |
| F20-L · lead | Verify the isolated antt-meter patch from [issue 1701](https://github.com/anthropics/rattle/issues/1701), integrate it with the F16 fallback, keep the original author and source reference, reproduce against synthetic proc data and run the Linux meter tests. Use no account or group changes. |
| F20-M · metrics | Read-only check of the existing public patch against allocation, short reads, interrupted reads, malformed or missing fields and the hot path. Identify any necessary integration tests. |
| F20-A · acceptance and risk | Two independent reviews of the staged code, provenance and evidence before publication. |

## F21 · Cost of building the standalone bootstrap checker

| Owner | Scope and acceptance |
| --- | --- |
| F21-L · lead | Measure a disposable Cargo release variant against the F14 sources, using the existing prebuilt path's two optimization settings only for the standalone AnTT build. No prebuilt compiler input, changes to the image, or public build defaults. Compare a workload and generated inputs after measuring. |
| F21-B · bench | Read-only check of the AnTT build and workload comparison protocol, especially compiler flags, expected output sensitivity and cache isolation. |
| F21-M · metrics | Read-only trace of Stage 0 CPU and memory controls. Identify testable ways to limit rustc without changing proof or checked arithmetic settings. |
| F21-A · acceptance and risk | Require independent review before publishing any build change. |

## F22 · Local bootstrap evidence

| Owner | Scope and acceptance |
| --- | --- |
| F22-H · host | New app/bootstrap_artifacts.py. compare(build: Path, digest: str) returns the number of identical regular files under stage4 and stage5. Require the exact same recursive entries and bytes, including subfolders. Require a nonempty rattle in each stage and at build/rattle matching the lowercase SHA-256 digest. Reject symlinks and special files. Stream file comparisons without filecmp shortcuts. Raise ValueError or OSError for invalid or inconsistent inputs. No file changes. |
| F22-B · bench | New tests/test_bootstrap_artifacts.py only. Check compare on synthetic trees with byte mismatches even at same timestamps, digest and install mismatches, missing or extra files and directories, links, special files and empty binaries. No native build required. |
| F22-L · lead | New app/bootstrap_evidence.py, tests/test_bootstrap_evidence.py and user documentation. Parse driver milestones, explicit exit code and final digest. Require independent artifact comparison before reporting equality. Check completed F7, in-progress F14 and failure controls. No binaries executed, no proof verdict and no raw diagnostic output. |
| F22-A · acceptance and risk | Independently check evidence semantics, file handling and actual examples. |

## F23 · Contract pattern compatibility

| Owner | Scope and acceptance |
| --- | --- |
| F23-L · lead | Trace the two public lephus changes from issues 1666 and 1712 to their base. Check license, build integration and regressions in disposable native sources before any import. Preserve authorship. Own integration and evidence. |
| F23-D · diagnostics | Read-only. Identify precise acceptance and refusal cases for macro tuple and constant-like contract patterns, including false positive risks and supported syntax. |
| F23-N · native | Read-only. Trace facade test, proof and rebuild dependencies through the upstream scripts. Identify the cheapest valid native comparison and any compiler rebuild boundary. |
| F23-E · exchange | Read-only. Check whether the latest public Proof Lab adapter can exchange existing integration examples and identify the most important concrete gap. No external writes. |
| F23-A · risk and acceptance | Independent review before publishing an implementation. |

### F23 integration and F24 · Pairing candidates with requests

| Owner | Scope and acceptance |
| --- | --- |
| F23-L · lead | Own the nine paths in the two lephus changes, added record label regression, attribution and compatibility notes. Compare the original, proposed and corrected native implementations. |
| F24-E · exchange | Only integration/adapters/exchange.py. Add opt-in request and receive operations for paired public fixtures. Preserve export, wrap, review and v1 data. request(task_path) returns {"version":"paired-v1","request_sha256":digest,"manifest":exported_manifest}. Digest is SHA-256 of the complete validated task serialized with sort_keys=True, ensure_ascii=False, separators=(",", ":") and UTF-8. receive(task_path, reply_path) accepts exactly {"version":"paired-v1","request_sha256":digest,"proof":proof}, compares the original digest, and produces the same unverified result shape as wrap. Reuse a single read of the task per operation and existing validation. |
| F24-B · bench | Only integration/tests/test_pairing.py. Write regressions for request and receive before F24-E implementation. Include mismatched tasks with identical manifest but different diagnostics, swapped replies, extra fields, malformed hashes, duplicate JSON keys, invalid proof, unchanged legacy shape and generic CLI errors. Use trusted synthetic data only. |
| F24-H · host | Only integration/INTEGRATION.md. Document opt-in request and receive commands, exact encoding, example and limitations. Keep the manifest usable by legacy consumers. No implied external adapter support, authentication, validation verdict or change to the schemas. |
| F24-L · lead | Verify the CLI against public examples and a native independent check, coordinate two reviews and separate publication. |

## F25 · Optional lower-memory build of the standalone checker

| Owner | Scope and acceptance |
| --- | --- |
| F25-L · lead | Own rattle/bootstrap.sh and docs/REGRESSION_TESTS.md. Offer RATTLE_BOOTSTRAP_LIGHT_ANTT=1 for the F21 Stage 0 Cargo settings. Require exactly 1 when set. Preserve original behavior without it, including when a compiler is given. No job, image, arithmetic, proof, checking or trust changes. |
| F25-B · bench | Only tests/bootstrap_jobs.py. Exercise the real driver in disposable fixtures with stand-ins. Reject invalid values before cleanup. Confirm exact two Cargo overrides only for opted-in Stage 0 or the existing given-compiler path, no duplication, no image argument changes, no change of Stage 1 path, preserved default. Capture failures before implementation. |
| F25-M · metrics | Read-only check of F21 measurements, possible confounders and ways to verify behavior on a larger representative Stage 1 workload. |
| F25-A · acceptance and risk | Independently review implementation and measurement boundaries. |

## F26 · Reproducible bootstrap memory sampling

| Owner | Scope and acceptance |
| --- | --- |
| F26-M · metrics | Only app/bootstrap_proc.py. Linux procfs reader for a trusted, isolated session. session(proc: Path, pid: int) returns the leader's start tick as int. Require live positive session leader, parse stat with parentheses in comm. sample(proc: Path, pid: int, start: int) returns (list of (kind, rss_kib, hwm_kib), skipped_count), checking the leader before and after scanning. Limit to the same session. Classify exact process comm cargo, rustc, antt, bootstrap, rattle, other. No cmdlines, raw paths or names returned. Skip vanished workers, count inaccessible or invalid live workers. Raise OSError or ValueError on invalid or changed leader. |
| F26-B · bench | Only tests/test_bootstrap_proc.py. Synthetic procfs fixtures covering worker membership, malformed or missing counters, parentheses, replacement, zombies and no leakage using the F26-M API. |
| F26-L · lead | Only app/bootstrap_watch.py, tests/test_bootstrap_watch.py and docs/PERFORMANCE.md. Bounded read-only observer using F26-M, no subprocess launch. Differentiate sampled concurrent RSS and single-process high water, partial evidence, and unavailable observations. Compare live F14 to independent sampler. |
| F26-A · acceptance and risk | Two independent reviews of measurement and failure handling. |

## F27 · Arithmetic lowering study

| Owner | Scope and acceptance |
| --- | --- |
| F27-N · native | Read-only trace of unsigned checked addition in the main lowering path and existing proof coverage. Identify one small, checkable source-to-MIR question and avoid duplicating existing proofs. |
| F27-D · diagnostics | Read-only trace of the reference compiler's unsigned addition handling. Identify a tiny compatibility fixture and clarify any differences from main. |
| F27-L · lead | Evaluate local feasibility. Keep experimental research outside publication until owner authorization. |

## F28 · Resuming interrupted MIR translations

| Owner | Scope and acceptance |
| --- | --- |
| F28-L · lead | Own rattle/reference/stage0/stage0.sh and group-ends.sh if needed. Check all retained translation ranges and selected Seen modules before dispatch. Preserve fresh evaluation, valid reuse and completion after an interruption between the raw result and its module. No claim of general cache validation. Replay retained F7 translations read-only. |
| F28-B · bench | Only tests/bootstrap_cuts.sh. Use existing driver fixture for later-start range mismatch, wrong crate, missing step, deceptive matching line followed by a different translation, raw result awaiting its generated module, and generated module without a raw result. Keep both planners, existing invalid cases and fresh/resumed cases. Capture red baseline. |
| F28-M · metrics | Read-only review of bootstrap/modules.sh and reference/stage0/stage0.sh for interrupted WORK states and cost of validating retained translations with shell builtins. Identify safe boundary and hazards. |
| F28-A · risk and acceptance | Independent reviews before publication. |

F28 extensions before integration. F28-B also covers stale extra modules consumed by the two later globs, empty raw results and empty generated modules. F28-L documents the trusted WORK boundary in docs/REGRESSION_TESTS.md.

## F29 · Static image memory investigation

| Owner | Scope and acceptance |
| --- | --- |
| F29-N · native | Read-only audit of static image reproducibility, release flags, bootstrap and manifest identity checks. Identify a bounded local experiment without weakening checks or changing the default artifact. |
| F29-M · metrics | Read-only review of memory cost attribution, applicable existing measurements and experiment controls for isolated image builds. |
| F29-L · lead | Own disposable Linux image experiments, monitor concurrent workloads, compare outputs and verification requirements. Keep diagnostic builds separate from official artifacts. |
| F29-A · risk and acceptance | Independent review of any proposed revision. |

## F30 · Native contract diagnostics regression

| Owner | Scope and acceptance |
| --- | --- |
| F30-D · diagnostics | Own tests/native_patterns.sh only. Turn the eleven F23 public examples into an opt-in native regression against an explicit trusted compiler and logic tree. Verify exact exit status, output presence, error kind and extracted location. Avoid full proof claims. |
| F30-B · bench | Read-only review of the location extractor against contract diagnostics and potential column pitfalls. |
| F30-L · lead | Verify fixture on both compiler builds and document prerequisites in docs/REGRESSION_TESTS.md. |
| F30-A · risk and acceptance | Independent acceptance and risk review. |

## F31 · Location extraction for missing contract imports

| Owner | Scope and acceptance |
| --- | --- |
| F31-B · bench | Own tests/test_rattle_diagnostics.py only. Add real-shaped import suggestions for the seven known mappings and fail closed on mismatched names, modules, prefixes, mixed notes, extra or reordered lines and unknown names. |
| F31-L · lead | Own app/rattle_diagnostics.py and docs/REGRESSION_TESTS.md after F30 edits. Reproduce with native contracts, support only the exact known suggestions and retain the output schema. |
| F31-A · risk and acceptance | Independent acceptance and risk review. |

F31-B extension from native captures. Also cover the exact inline spelling suggestions for none and some, reject mismatched or repeated suggestions. F31-L keeps plain and suggested headings paired with the same exact advice.

## F32 · Explicit AnTT memory setting for source bootstrap

| Owner | Scope and acceptance |
| --- | --- |
| F32-L · lead | Own rattle/bootstrap/steps.sh and docs/REGRESSION_TESTS.md. Opt-in RATTLE_BOOTSTRAP_ANTT_MIB=1..999999 on the top-level bootstrap runs Stage 1 through the existing single-worker AnTT wrapper even without a global job setting. Preserve smaller per-round limits and all proof flags. Reject malformed settings before cleanup. Explain that explicit sizes override AnTT's automatic default. |
| F32-B · bench | Own tests/bootstrap_jobs.py. Test the top-level driver before cleanup and real exported wrapper in children. Include check, nf, parallel smaller and larger limits, final retry with no supplied room, memory-only and combined mode. Validate no option changes by default. |
| F32-N · native | Read-only trace of Stage 1 check and nf invocations through the wrapper, final retry, and limitations of the AnTT default. |
| F32-A · risk and acceptance | Independent reviews of implementation and evidence boundaries. |

## F33 · Project located compiler errors to the v1 diagnostic schema

| Owner | Scope and acceptance |
| --- | --- |
| F33-L · lead | Own app/rattle_diagnostics.py and integration/adapters/compiler_diagnostics.py. Reuse one full-report validator, preserve existing parse and CLI output. Add normalize(text) and a file CLI returning a list of v1 diagnostics, no raw strings. Reject coordinates beyond 1,000,000. |
| F33-E · exchange | Own integration/tests/test_compiler_diagnostics.py only. Cover real bodies.stderr, contract import advice, unknown and near-miss headings, privacy, repeated positions, invalid or incomplete input, linked file, 1,000,000 coordinate boundary and schema validation. |
| F33-D · diagnostics | Read-only map of unambiguous exact type, parse and scope headings to compiler source and existing fixtures. Identify collisions. |
| F33-H · host | Own integration/DIAGNOSTICS.md only. Document the separate compiler adapter and limitations after agreement on mappings. |
| F33-A · risk and acceptance | Independent review before publication. |

## F34 · Compiler version coverage

| Owner | Scope and acceptance |
| --- | --- |
| F34-N · native | Read-only trace of compiler source identity across the bootstrap, Bazel, prover and installed file formats. Check whether production facade sources can safely participate and identify bootstrap cycles. |
| F34-B · bench | Read-only analysis of existing graph fixtures and minimal independent regression for production-only changes, unchanged test files and matching generated paths. |
| F34-D · diagnostics | Read-only trace of use of previously written contracts and stage interfaces, existing rejection messages and any other independent checks before reuse. |
| F34-L · lead | Reproduce file reuse between trusted compiler versions on public inputs, compare both source generators, and assess impact on bootstrap and deployment. Own the F32 cold-run evidence in audits/F32.md. |
| F34-A · risk and acceptance | Independent review of any production changes. |

F34 implementation allocation after tracing the two generators.

| Owner | Files and checks |
| --- | --- |
| F34-L · lead | rattle/bootstrap.sh, rattle/bootstrap/steps.sh, docs/REGRESSION_TESTS.md. Include production Rust facade source files in hash_compiler, check the facade entry file before cleanup, compare native stamps and test fresh and previous-version files. |
| F34-N · native | rattle/compiler/antt-facade/BUILD.bazel and rattle/compiler/cli/BUILD.bazel only. Share production Rust sources, require src/lib.rs and avoid graph-parser side effects. No compiled targets in the new dependency. |
| F34-B · bench | tests/bootstrap_graph.py only. Exercise production versus nonproduction edits, both generated path spellings, missing compiler/antt-facade/src/lib.rs before cleanup and unchanged graph baselines. |
| F34-H · host | tests/bootstrap_jobs.py only. Adapt isolated fixtures to the new facade entry file preflight. Avoid hiding other failures. |

## F35 · Visible reference translation progress

| Owner | Scope and acceptance |
| --- | --- |
| F35-L · lead | Own rattle/reference/stage0/stage0.sh, the selection message in rattle/bootstrap/steps.sh and docs/REGRESSION_TESTS.md. Report actual selected jobs and the controls that explain them. Count successful MIR calls including reuse through a separate descriptor and one reader. Show the last returning crate and elapsed seconds on stderr without touching retry records or changing translation data. |
| F35-B · bench | Own tests/bootstrap_cuts.sh. Assert progress lines and verify a parallel failure and successful retry count only once. A persistent failure must stay nonzero and never report full completion. Preserve both planner and stale-cache tests. |
| F35-M · metrics | Read-only review of shell descriptor handling and error propagation. |
| F35-A · risk and acceptance | Independent review before publication. |

F35-L also covers the automatic and explicit job-selection messages in tests/bootstrap_jobs.py after F34-H finished.

## F36 · Standalone checker allocation experiment

| Owner | Scope and acceptance |
| --- | --- |
| F36-L · lead | Use a fresh Linux copy, the F21 checker build settings and the F29 allocator environment. Compare bytes, lock files and memory with F21. Schedule separately from other large proofs and keep all generated files out of Git. |
| F36-M · metrics | Read-only review of risk and environment precedence if the image and standalone settings are exposed together. |
| F36-A · risk and acceptance | Independent review of proposed changes. |

F29 implementation allocation after per-crate profiling. Publication depends on the completed binary comparisons.

| Owner | Scope and acceptance |
| --- | --- |
| F29-L · lead | rattle/bootstrap.sh and docs/REGRESSION_TESTS.md. Add an optional RATTLE_BOOTSTRAP_TRIM_IMAGE=1 for build_image alone. Set Cargo's env.MALLOC_CONF default to narenas:1,dirty_decay_ms:0,muzzy_decay_ms:0. Keep all release, link and proof options. Compare before adoption. |
| F29-B · bench | tests/bootstrap_jobs.py only. Test rejected values before cleanup and inspect actual Cargo arguments with and without a job cap, with and without a supplied compiler and the light checker. Preserve the caller's Stage 0 environment and image isolation. |
| F29-A · risk and acceptance | Independent review of the implementation and comparison boundary. |

## F37 · Numeric AnTT level names

| Owner | Scope and acceptance |
| --- | --- |
| F37-L · lead | Reproduce upstream #247 on a fresh Linux export. Compare ordinary and copied core text, validate read-back, run antt-text regressions and check related community work. |
| F37-D · diagnostics | Own a Rust regression in antt/crates/antt-text/tests/numeric_levels.rs. Use existing helpers, independently test numeric, ordinary and mixed names and round-trip the type. No kernel or surface syntax changes. |
| F37-N · native | Own minimal changes under antt/crates/antt-text/src only. Preserve ordinary names, surface emission and already written levels. Coordinate affected files before writing. |
| F37-A · risk and acceptance | Independent review of the staged implementation. |

## F38 · Pattern binding modes

| Owner | Scope and acceptance |
| --- | --- |
| F38-L · lead | Local main compiler vs pinned Rust differential run for the documented or-pattern binding discrepancy. Require positive and negative controls and isolate the applicable dialect. |
| F38-H · host | Read-only trace of declaration representation and proof impact. Identify the smallest safe implementation boundary with no weakened proof obligations. |
| F38-B · bench | Read-only review of explicit and inferred pattern modes and Rust compatibility cases, including nested alternatives. |

F38 implementation follows the differential run. The pinned Rust compiler compares written modifiers even when two inferred bindings have the same type and access.

| Owner | Scope and acceptance |
| --- | --- |
| F38-L · lead | Own rattle/compiler/typeck/src/{tree.rt,checker/patterns/bindings.rt,message.rt}, rattle/tests/errors/messages/reasons.stderr and rattle/tests/dialect/README.md. Remember explicit ref separately from temporary lifetime and inferred access. Preserve variable typing and proof obligations. Require the old diagnostic control, native tests, compiler comparisons and check the affected theorem. |
| F38-B · bench | Own tests/native_bindings.sh only. Test both dialects and orders with main compiler and matching interfaces. Cover matching explicit and differing implicit modes, nested alternatives, shared and mutable borrowing. Require exact refusal and no artifact. |
| F38-A · risk and acceptance | Independent review. |

F37-L also owns .github/workflows/native-antt.yml for the numeric regression and the existing core printer comparison. F38-L takes over tests/native_bindings.sh after bench's handoff to add the independent lifetime control proposed in risk review.

## F39 · Compiler diagnostic consistency

| Owner | Scope and acceptance |
| --- | --- |
| F39-L · lead | Own app/rattle_diagnostics.py and integration/DIAGNOSTICS.md. Reject excerpts exceeding MAX_FILE_BYTES and inconsistent import notes. Retain valid Unicode columns and all supported goldens. |
| F39-H · host | Own tests/test_rattle_diagnostics.py. Check UTF-8 byte budgets for primary and secondary positions, use the real unimported fixture, verify name, heading and suggestion count and preserve prior coverage. |
| F39-D · diagnostics | Own integration/adapters/compiler_diagnostics.py and integration/tests/test_compiler_diagnostics.py. Cover the exact syntax messages found in swallowed, syntax and swallowed_macro fixtures, including Unicode entry positions, and classify the new F38 InconsistentBindings message if justified by its sole source. No arbitrary text matching. |
| F39-A · risk and acceptance | Independent review before integration. |

## F40 · Combined toolchain

| Owner | Scope and acceptance |
| --- | --- |
| F40-L · lead | Use the reviewed F38 source tree including F37, matching generated inputs and two equal optimized object sets. Check the regenerated shims and imports against the known inputs, build and relink the revised static image, compare both relinks and rerun main compiler and contract regressions. Preserve the prior local installation. |
| F40-M · metrics | Read-only review of evidence and limits on a combined static relink after checker and compiler changes. |
| F40-A · risk and acceptance | Independent review of the results and any public changes. |

## F41 · Require native evidence for the exchange demo

| Owner | Scope and acceptance |
| --- | --- |
| F41-L · lead | Own app/recheck_demo.py, integration/adapters/diagnostics.py and docs/REGRESSION_TESTS.md. Keep both project checks. Require matching no-cache file reports, clean kernel admission for chooseFlag and a genuine hole at the control position. Reject mismatches, missing reports and incomplete evidence without printing content. Remain limited to the fixed public demo. |
| F41-H · host | Own tests/test_recheck_demo.py. Keep the edit, exits, timeout, cleanup and response assertions. Cover a false positive from exits alone, invalid trust, wrong control, oversized and malformed reports and refusal. |
| F41-N · native | Own tests/native_antt.py only. Extend the real CLI regression with public invalid proposals and a second valid candidate, check status, no output leaks and unchanged inputs. |
| F41-A · risk and acceptance | Independent reviews of final tree. |

## F42 · Guard shared allocator sources before cleanup

| Owner | Scope and acceptance |
| --- | --- |
| F42-L · lead | Own rattle/bootstrap.sh and rattle/bootstrap/steps.sh, docs/REGRESSION_TESTS.md. Reproduce the F29 and F36 dangling memory.rs dependency. Fail before cleanup if either shared source is absent, empty, unreadable or a flattened memory.rs link. Keep genuine links and full copies usable. |
| F42-B · bench | Own tests/bootstrap_graph.py and tests/bootstrap_jobs.py. Cover absent, empty, directory, dangling and flattened memory.rs plus missing allocator.rs with old files preserved, prebuilt and source modes. Exercise working links and materialized source. Retain all existing tests. |
| F42-A · risk and acceptance | Independent reviews. |

F41-L takes over tests/test_recheck_demo.py after the host handoff to exercise contradictory origin, trust, declaration dependencies and probe data flagged in review.

F42-L takes over tests/bootstrap_graph.py after bench's handoff to inject read failures for both shared modules, as requested by both reviewers.

## F43 · Standalone checker path reproducibility

| Owner | Scope and acceptance |
| --- | --- |
| F43-L · lead | Keep the two earlier artifacts. In disposable Linux trees test package-scoped path trimming for the local allocator only. Compare two different source paths, the locked dependencies, native workload and generated sources before any rollout. |
| F43-M · metrics | Read-only review of path remapping options and reproducibility limitations. |
| F43-A · risk and acceptance | Review before publication. |

## F44 · Binding modes and bootstrap follow-up

| Owner | Scope and acceptance |
| --- | --- |
| F44-D · diagnostics | Own docs/learning/TYPE_SYSTEM.md. Explain the F38 counterexample using actual fixtures, what type equality fails to capture, reproduction and interview questions. Keep the contribution and verification boundaries clear. |
| F44-M · metrics | Read-only audit of the remaining Stage 1 memory and recovery risks against the actual scripts and existing tests. Identify a concrete missing regression if any. |
| F44-A · risk and acceptance | Independent reviews before publication. |

F43-L now owns rattle/bootstrap/steps.sh and docs/REGRESSION_TESTS.md. Allocator-only remapping left different Cargo metadata. Test an isolated workspace with relative allocator paths, the original manifest and a separate resolver lock.

F43-B · bench owns tests/bootstrap_jobs.py. Exercise both standalone profiles, manifest and allocator routing, lock separation, repeated use and unchanged source files. Keep all existing cases.

## F45 · Prevent unbounded assembly batches

| Owner | Scope and acceptance |
| --- | --- |
| F45-L · lead | Own rattle/bootstrap/assembly-limits.sh, bootstrap/assemble.sh, bootstrap.sh, reference/stage0/stage0.sh, bootstrap/recheck/recheck.sh and docs/REGRESSION_TESTS.md. Validate before cleanup on reference and backend paths. Preserve unset and empty defaults and avoid changing given-compiler builds. |
| F45-B · bench | Own tests/bootstrap_jobs.py, tests/bootstrap_graph.py and tests/bootstrap_cuts.sh. Cover early rejection, old outputs, standalone assembly with valid limits and ignored settings on the given-compiler path. Use a bounded stand-in. |
| F45-M · metrics | Reproduced non-progress with a capped trace of the original layout algorithm. |
| F45-A · risk and acceptance | Independent reviews. |

## F46 · Reject inconsistent materialized MIR on resume

| Owner | Scope and acceptance |
| --- | --- |
| F46-L · lead | Own rattle/reference/stage0/group-ends.sh and docs/CACHE_TESTS.md. Detect a nonempty cached module that disagrees with the saved normal form before any dispatch. Keep raw-only recovery and compare with the saved F14 modules. |
| F46-B · bench | Own tests/bootstrap_cuts.sh. Reproduce nonempty mismatches for both planners. Test the actual module rendering with stripped source locations. Preserve existing cases. |
| F46-A · risk and acceptance | Independent review before publication. |

## F47 · Distinguish evidence after Stage 1 interruptions

| Owner | Scope and acceptance |
| --- | --- |
| F47-L · lead | Own app/bootstrap_evidence.py and docs/REGRESSION_TESTS.md. Keep strict default behavior. Add explicit Stage 1 restart count for the F14 log, compare syntax, ordered crate names and MIR batch counts across attempts, keep the final tree comparison and label resumed evidence separately. |
| F47-H · host | Own tests/test_bootstrap_evidence.py. Exercise repeated Stage 1 controls and mismatch cases, CLI privacy, status and artifact gates. Preserve default schema and rejection of duplicates. |
| F47-A · risk and acceptance | Independent reviews. |

## F48 · Check the AnTT build boundary in native contracts

| Owner | Scope and acceptance |
| --- | --- |
| F48-L · lead | Own tests/native_contracts.sh, tests/native_patterns.sh, tests/native_logic.sh and docs/CACHE_TESTS.md. Reuse the real Bazel logic order. With two explicit trusted Rattle builds sharing compiler inputs but different AnTT images, require both same-build theorem outputs and a specific cross-build refusal with no output. |
| F48-B · bench | Own tests/test_native_contracts.py. Use bounded Linux stand-ins and no real checker. Cover missing controls, wrong refusal, residual output and identical executables. |
| F48-A · risk and acceptance | Independent review. |

F48-L takes over tests/test_native_contracts.py after the bench handoff to check the output-specific prover cache identified in risk review.

## F49 · Standalone checker code generation memory

| Owner | Scope and acceptance |
| --- | --- |
| F49-L · lead | Use two scratch copies of the same F43 path-stable configuration. Isolate the antt-elab compilation, compare 16 and 64 codegen units with release checks intact. Measure rustc wait4, workload and generated files. Keep any intermediate change local. |
| F49-M · metrics | Read-only review of potential validity pitfalls and scheduling costs for the comparison. |
| F49-A · risk and acceptance | Independent review before publication. |

## F50 · Rust macro expression fragments

| Owner | Scope and acceptance |
| --- | --- |
| F50-L · lead | Reproduce the documented expr_2021 refusal using a pinned Rust control and the F40 compiler. Evaluate handling of outermost underscore and const blocks, groups, forwarding, ordered arms and invalid input. Keep compiler changes separate from the ongoing resource runs. |
| F50-D · diagnostics | Read-only survey of the Rattle matcher, existing coverage, proof obligations, reference behavior and likely compatibility risks. |
| F50-X · exchange | Read-only review of available public upstream and related fork implementations to avoid duplicating existing work. |
| F50-A · risk and acceptance | Independent review before publication. |

F50-L now owns rattle/compiler/syntax/expand/src/{token,rules,matcher,fragment}.rt, rattle/tests/dialect/README.md and docs/UPSTREAM_TRACKING.md. Adapt the explicit expr_2021 portion of Open Rattle #1572 without importing edition policy. Keep the original fragment_end proof boundary and check the expansion crate.

F50-B · bench owns tests/native_fragments.sh, using the actual F40 compiler for a baseline and ordinary expr controls. Cover both dialects, direct, nested, forwarded and invalid cases without publishing local artifacts.

## F51 · Bootstrap dependency errors

| Owner | Scope and acceptance |
| --- | --- |
| F51-L · lead | Check failure propagation through the reference manifest and compiler build steps in rattle/bootstrap/steps.sh. Preserve valid ordering and invocations, stop before incomplete input is used. |
| F51-H · host | Own tests/bootstrap_graph.py. Reproduce a cycle and a missing BUILD file through compile_with_antt. Check a valid manifest with a fake stage0 driver in a temporary directory. |
| F51-N · native | Read-only audit of status handling and dependent callers in bootstrap scripts. |
| F51-A · risk and acceptance | Independent implementation review before publication. |

## F52 · Automatic job sizing in limited containers

F52-M · metrics, read-only. Compare the existing bootstrap_resources tool and shell driver under hard cgroup limits. Identify a minimal compatibility-preserving way to apply the estimate and its real costs. No changes to drivers or running builds.

F51-B · bench owns tests/bootstrap_jobs.py. Check source_step, compile, optimize and optimize_crate with a producer that emits partial dependency data and returns nonzero. Require failure before consumption and preserve successful scheduling checks. The top-level preflight already checks stable missing files and cycles. Direct callers and subsequent graph reads are the focus here.

F52-M now owns app/bootstrap_resources.py and tests/test_bootstrap_resources.py. Add --reference-ceiling for a downward-only static bound on automatic Stage 1 workers. Use the tightest visible finite cgroup v2 memory.max even with hidden ancestors, reserve 2 GiB plus 4 GiB per worker, floor at 1, cap at 9999. Print a single decimal plus newline or no output when no bound is readable. Keep advisory JSON and its stricter headroom rules unchanged. Test both interfaces.

F52-L owns the optional call in rattle/bootstrap/steps.sh and docs/REGRESSION_TESTS.md after F51. Preserve explicit JOBS, never raise automatic workers, handle an empty MemAvailable estimate without choosing zero. No change to Cargo, other stages or proof limits. F52-A · risk and acceptance review independently.

F52-B · bench owns tests/bootstrap_jobs.py after F51. Test automatic worker selection against a mock tool in ../app/bootstrap_resources.py, with tight, loose, missing, failing and malformed bounds. Include missing MemAvailable and manual JOBS. Preserve all scheduling checks.

## F53 · Source roots and recheck dispatch

| Owner | Scope and acceptance |
| --- | --- |
| F53-L · lead | Validate single source roots in rattle/bootstrap/steps.sh and propagate graph and dependency errors through bootstrap/recheck/{mir,listing,caches}.sh. Share reference manifest generation and job sizing. Correct the recheck README command so a cache enumeration failure stops the caller. |
| F53-H · host | Own tests/bootstrap_graph.py. Cover missing and ambiguous sources through source_step and compile_with_antt with substitutes. Preserve valid generated sources. |
| F53-N · native | Own tests/bootstrap_recheck.py only. Exercise the three scripts in isolated fixtures, using substitutes for tool invocations. Check a missing dependency or cycle never reaches the compiler, listing cleanup or cache output, and check valid ordering. |
| F53-A · risk and acceptance | Independent review before publication. |

F53-L also registers the recheck test in .github/workflows/community.yml. Tests do not recheck a verdict.

## F54 · Macro fragment diagnostics

| Owner | Scope and acceptance |
| --- | --- |
| F54-L · lead | Reproduce missing and unsupported fragment names. Improve expansion diagnostics in rattle/compiler/syntax/expand/src without changing successful matching or existing proof obligations. Check the expansion crate and rebuild with a trusted compiler. |
| F54-D · diagnostics | Read-only trace of the actual diagnostic path and safe location handling. Check public prior art for overlap. |
| F54-B · bench | Own tests/native_fragments.sh after F50. Test exact messages and no output for missing and unknown fragment names in both file modes and retain all current controls. |
| F54-A · risk and acceptance | Independent implementation review before publication. |

## F55 · Standalone checker optimizer memory

F55-L · lead. Use the F49 measurement harness to compare the light profile with only antt-elab at opt-level 1. Preserve release overflow checks, the jobserver, locks, source and checker limits. Compare kernel workload and generated sources with F43. Check a real backend proof and representative normal forms before considering a driver option. Local experiment only until reviewed. F55-A · risk and acceptance review the evidence.

## F56 · Recheck the submitted demo term with both kernels

| Owner | Scope and acceptance |
| --- | --- |
| F56-L · lead | Extend app/recheck_demo.py and the recheck docs. Optional --antt-core requires independent evidence for the accepted term in a fresh private cache after the normal no-cache candidate and hole checks. Keep the public reply unverified and preserve default output. |
| F56-X · exchange | Own tests/native_antt.py. Exercise the new CLI with two valid terms and two invalid ones, a missing core and a preexisting unrelated cache. Preserve all current cases. |
| F56-H · host | Own tests/test_recheck_demo.py. Use process doubles for missing artifacts, nonzero checker results, missing or contradictory kernel output, control failure, source mutation and isolation. |
| F56-A · risk and acceptance | Independent review of trust boundary and evidence before publication. |

## F57 · Reduce image build memory

F57-L · lead. Measure a package-specific codegen unit count for antt-elab while keeping the final fat LTO image, one Cargo job, overflow checks, appendvec assertions, allocator, linked interfaces and proof settings. Use a disposable copy of the F29 allocator experiment, verify the effective compiler options and compare linked smoke tests before considering any opt-in. F57-M · metrics reviews experimental controls and peak-memory caveats. F57-A · independent risk and acceptance reviews before publication.

## F58 · Local semantics study

F58-L · lead owns private scratch work outside the repository. F58-N · native and F58-D · diagnostics inspect existing definitions and lemmas read-only. Keep unpublished research and all experiment artifacts local. No public compiler change, external exchange, new assumption or publication authorized by this assignment.

## F59 · Project fragment diagnostics into the existing v1 exchange

| Owner | Scope and acceptance |
| --- | --- |
| F59-L · lead | Reproduce the two F54 headings projecting as other. Own integration/adapters/compiler_diagnostics.py and integration/DIAGNOSTICS.md. Map those two exact syntax errors to parse, preserve the v1 shape, all unrelated classifications and report validation. |
| F59-X · exchange | Own integration/tests/test_compiler_diagnostics.py. Check exact and similar headings, privacy, both positions in a single report and no partial success on damaged input. |
| F59-N · native | Own tests/native_fragments.sh. Check the actual 16 refusal reports with the adapter including parse or other and exact coordinates. Preserve all native checks, configurable root and separate working directory. |
| F59-A · risk and acceptance | Independent review before publication. |

## F60 · Measure repeated backend loading in Stage 1

F60-L · lead. In an isolated copy of the completed inputs, replay native piece evaluations individually and in small groups with one worker and the same normalizer, imports and limits. Compare each output to the original bytes, measure peak RSS and wall time, preserve order and failures, and leave F14 unchanged. No production switch before evidence and review. F60-M · metrics checks controls. F60-B · bench reviews regression and resource risks for batching. F60-A · risk and acceptance review before publication.

## F61 · Optional serial groups of backend pieces

| Owner | Scope and acceptance |
| --- | --- |
| F61-L · lead | Own rattle/bootstrap/{assembly-limits.sh,assemble.sh,piece-groups.sh}, docs/REGRESSION_TESTS.md and .github/workflows/community.yml. Opt-in RATTLE_BOOTSTRAP_PIECE_GROUP=2 or 4 evaluates consecutive piece terms in one list with one process at a time. Unset or 1 keeps the original path. Require exact wrapper and per-piece validation, original order, unchanged budget and no partial executable. Replay the entire F14 piece set before adoption. |
| F61-H · host | Own tests/bootstrap_jobs.py. Exercise invalid values across the four assembly entry points before cleanup, valid values and skipped paths. Keep existing tests. |
| F61-B · bench | Own tests/bootstrap_pieces.py. Linux end-to-end assembly fixture with a stand-in for AnTT. Cover default, 1, 2, 4, boundaries, empty pieces, order, final partial group, one process, status, malformed or incomplete output and stale work, same executable bytes. |
| F61-M · metrics | Read-only review of peak and wall-time comparisons for the full replay. |
| F61-A · risk and acceptance | Independent review of implementation and evidence before publication. |

F61 review follow-up. The lead must reject noncanonical, zero and oversized Count values before either piece schedule or publication. Bench extends tests/bootstrap_pieces.py to cover these failures in both schedules. Repeat both independent reviews on the corrected tree.

## F62 · Locate macro matcher errors

| Owner | Scope and acceptance |
| --- | --- |
| F62-L · lead | Trace and, if supported by source locations, fix F54 fragment diagnostics pointing at the macro name. Own expansion and resolution edits, proof rechecks and native rebuild. Preserve source, expansion and saved-rule distinctions, messages and matching behavior. |
| F62-D · diagnostics | Read-only trace of macro definition spans in expansion and resolution, including generated rules, local definitions and safety of offsets. |
| F62-N · native | Read-only review of proof obligations and actual source roots for the resolver and expansion crates. |
| F62-B · bench | Own a focused tests/native_fragment_spans.sh after scope is confirmed. |
| F62-A · risk and acceptance | Independent implementation and evidence review before publication. |

F62 scope. Only directly written top-level macro rules in a single source piece are eligible. The lead owns rattle/compiler/syntax/expand/src/{lib,rules,token}.rt, rattle/third_party/rust/compiler/resolve/src/collect.rt (the existing symlink target), tests/native_fragments.sh and related docs. Bench owns tests/native_fragment_spans.sh and only that file. Keep the prior locations for local and generated rules. Do not reinterpret saved token offsets.

## F63 · Compiler maintenance index and learning notes

| Owner | Scope and acceptance |
| --- | --- |
| F63-L · lead | Own docs/COMPILER_ROADMAP.md, docs/TECHNICAL_DEBT.md and index links. Anchor each entry to reproducible evidence and an open engineering decision. Avoid duplicating the upstream roadmap. |
| F63-D · diagnostics | Own docs/LANGUAGE_LIMITATIONS.md. Document only demonstrated, versioned support boundaries from the main compiler and separately the reference front end. Cite local fixtures, avoid claims about unreproduced behavior. |
| F63-B · bench | Own docs/learning/INTERVIEW_NOTES.md. Short worked exercise on cold versus warm memory evidence, proof boundaries and interpreting failures using historical public evidence only. |
| F63-N · native | Own docs/SEMANTICS.md. Show existing public upstream semantics, proof scope and tests via checked-in source links. No research disclosure. |
| F63-A · risk and acceptance | Independent review before publication. |

## F64 · Feasibility of a genuine proof maintenance regression

F64-X · exchange and F64-H · host independently inspect the existing public F12 historical compiler proof change, read only. Identify what can be reproduced locally under the original statement, build inputs, gates and single-region policy. Do not transfer or publish task data, create a dataset, widen the exchange or run paid tools. F64-L · lead owns isolated local execution and decision on feasibility.

## F65 · Cost of the Stage 1 survey

F65-L · lead owns a local measurement on isolated copies of the retained F14 inputs. Compare single-worker evaluations over identical contiguous items under matched warm cache conditions. Keep the layout batches and all theorem inputs unchanged. F65-M · metrics and F65-B · bench independently check the design and guardrails read-only. Do not change production scheduling until measurements justify it. Keep the reference build, image and compiler proof checks ahead of this experiment.

## F66 · Preserve an explicit Cargo job budget for the image

F66-L · lead owns rattle/bootstrap/steps.sh and related guidance. Reproduce the image losing a Cargo-only job constraint under env -i. Keep environment isolation, the standalone command, global cap precedence and defaults intact. Use the pinned Cargo for local checks of supported values. F66-H · host owns tests/bootstrap_jobs.py only. F66-M · metrics inspects reproducible Cargo behavior and scope read-only. F66-A · risk and acceptance independently review before publication.

## F67 · Measure the remaining compiler diagnostic categories

F67-L · lead owns local measurement of the v1 projection across the upstream error corpus. F67-X · exchange and F67-D · diagnostics independently inspect the existing fixtures and formatter definitions read-only. Find common, unambiguous gaps first. Keep unlocated refusals, diagnostic text, filenames and verdicts outside the exchange. No schema or compiler change is implied.

F67 scope. The lead owns integration/adapters/compiler_diagnostics.py and integration/DIAGNOSTICS.md. Project explicit unsatisfied trait requirements into type. This includes a plain requirement with at most one matching cause, a field requirement including the exact Drop advice, and the two unmet-bound headings. Leave method lookup, lifetime errors and similarly worded messages alone. Exchange owns integration/tests/test_compiler_diagnostics.py. Diagnostics owns an independent read-only corpus comparison. Risk and acceptance review the candidate.

## F68 · Reproduce the grouped piece comparison on retained inputs

| Owner | Scope and acceptance |
| --- | --- |
| F68-L · lead | Own tests/bootstrap_piece_replay.sh, docs/REGRESSION_TESTS.md and .github/workflows/community.yml. Use the production serial piece function and the retained AnTT executable with one worker. Work only in a fresh copy of the trusted Stage 1 source and cache. Compare every requested optional word list, retain piece zero, distinguish prefix and full comparisons, measure each child and preserve failures. Do not run the assembled executable. |
| F68-B · bench | Own tests/bootstrap_piece_replay.py. Exercise input isolation, errors and exact comparisons with a small stand-in on Linux. |
| F68-H · host | Read-only review of replay isolation, path handling and reproducibility. |
| F68-A · risk and acceptance | Independent review before publication. |

## F69 · Proof target under the constrained builder

F69-L · lead owns the isolated local check of proof_terms_test and evidence. F69-H · host checks existing action inputs, storage and job configuration read-only. F69-M · metrics reviews memory scheduling and abort criteria read-only. Distinguish an individual theorem from the complete Bazel target. Do not edit a retained tree, alter proof arguments outside the existing thread ceiling, import a prior result as a new verdict or compete with the bootstrap image.

## F70 · Source locations for macro errors

F70-L · lead owns local reproduction and selection. F70-D · diagnostics and F70-B · bench independently inspect adjacent diagnostic paths and public compiler cases read-only. Look for an incorrect location or misleading error that can be reproduced by the installed main compiler. Keep generated token locations and the public diagnostic projection separate. No compiler edits until reproduction.

## F71 · Propagate backend survey read failures

F71-L · lead owns rattle/bootstrap/assemble.sh after F61 review. Reproduce a failed batch read after a valid prefix and a failed normal-form projection, including the case where no rows match. Preserve legitimate empty surveys, jobs and retries. F71-X · exchange owns tests/bootstrap_survey.py, a Linux fixture for production assembly without a real checker. F71-L owns the CI and regression guide entry. F71-A · risk and acceptance review the exact tree separately from F61/F68.

F70 scope after native reproduction. Lead owns rattle/compiler/syntax/expand/src/{lib,rules}.rt and integration/{adapters/compiler_diagnostics.py,DIAGNOSTICS.md,tests/test_compiler_diagnostics.py}. Give a repeated identifier in a matcher a dedicated diagnostic and use the second name for direct module rules. Preserve the macro name for local and generated rules and the malformed-rule fallback for non-identifiers. Report ambiguity as a choice during matching without asserting two complete matches. No call-site span change. Bench owns tests/native_macro_bindings.sh and covers both file modes, unchanged neighbors, locations, rejection and success. Risk and acceptance independently review.

## F72 · Preserve source bytes through the reference syntax batches

F72-L · lead owns rattle/reference/stage0/stage0.sh, the CI step, regression guide and local replay. Confirm the failure path from a short byte dump or failed conversion to the term fed to parse_pieces. Abort the failed attempt before evaluation and preserve complete source on retry. Do not change the parser or source formatting. F72-H · host owns tests/bootstrap_sources.sh for the actual driver with a substitute checker. F72-M · metrics independently inspects the shell status propagation and retained syntax replay design read-only. Risk and acceptance review the candidate.

## F73 · Enforce omission checks after a failed read

F73-L · lead owns the final omission checks in rattle/reference/stage0/stage0.sh, CI step and regression guide. Reproduce the driver losing exit status from reading stubs and sort inputs. Preserve the exact multiset comparison and optional list behavior. Test real retained F14 inputs with the same source lists, plus a refusal control. F73-X · exchange owns tests/bootstrap_omissions.sh, a small Linux fixture driving the final checks. F73-M · metrics checks shell and evidence boundaries read-only. Risk and acceptance review the new tree.

F73 extension. Lead also owns rattle/bootstrap/assemble.sh to distinguish a legitimate empty stub list from a failed projection. Bench owns the added producer cases in tests/bootstrap_survey.py only after the F71 review. Verify extraction, empty matches, grep errors, cut errors and failed output writes.

## F74 · Measure independent survey batch sizes

F74-L · lead owns a local analysis of the F14 request stream and isolated F65 checker comparisons. Separate the number of requests per survey from the layout parameters that determine addresses and pieces. Measure call counts, term and response size, completeness, memory and step limits. F74-M · metrics and F74-H · host independently inspect the algorithm, validation and retry costs read-only. Keep defaults and production code unchanged until the evidence supports a change.

## F75 · Bring the public engineering notes up to date

F75-L · lead owns CHANGELOG.md and links to the public research guide. F75-D · diagnostics owns docs/RESEARCH.md. Use published evidence through 507abfa10 only, separate upstream claims, local measurements and open questions, and distinguish experimental from independently checked results. No private data or release announcement. Risk and acceptance review the documentation.

F74 implementation after two matched F65 samples. Lead owns rattle/bootstrap/{assembly-limits.sh,assemble.sh}, measurement and guidance in docs/REGRESSION_TESTS.md. An explicit RATTLE_BOOTSTRAP_SURVEY_BATCH sets only the request cap (canonical decimal from 40 through the signed shell maximum). Unset preserves the exact BATCH branch including values below 40. No layout, retry, proof or default change. Host owns tests/bootstrap_jobs.py to cover validation at each existing entry before cleanup. Bench owns tests/bootstrap_survey.py to cover separate batching, a short final group, unchanged layout and retry. Preserve F71/F73 coverage. Risk and acceptance review the candidate independently.

F74 isolation. Lead also clears the unused survey setting alongside BATCH in tests/bootstrap_piece_replay.sh. Bench leaves the earlier replay fixture to the lead, who checks isolation with an invalid inherited setting in tests/bootstrap_piece_replay.py.

## F76 · Check the compatibility boundary of an alternate Rust image profile

F76-L · lead owns the comparison protocol and decision after F57. F76-M · metrics and F76-H · host separately check source-stamp, cached outputs, image reproducibility, supported controls and build isolation read-only. Use compiler and dependency files from the same build in positive controls. Do not infer that a matching source stamp or a reduced peak establishes equivalent code or approves a different default. No profile change before the measurements and controls.

## F77 · Keep failed evaluations out of the reference work directory

F77-L · lead owns rattle/bootstrap/modules.sh, the CI step and regression guide. Investigate how an empty checker result or a failed scan for a failures record can become a reusable value, particularly on a retry. Compare the behavior with retained F14 inputs. Preserve valid empty lists, explicit failure diagnostics and current retry scheduling. F77-B · bench owns tests/bootstrap_evaluate.sh, a Linux fixture using the real evaluate and each with a substitute command. Check no publication after a failed scan or empty output, transient retry, valid and refused outputs, and zero-byte cached results. F77-H · host independently checks callers and edge cases read-only. F77-M · metrics inspects repeated-check overhead and evidence from the retained bootstrap read-only. Risk and acceptance review the candidate.

## F78 · Preserve memory scheduling for reference macro expansion

F78-L · lead owns rattle/reference/stage0/stage0.sh, the CI step, regression guide and retained replay. Reproduce lost read errors in the macro detection, Part continuation test and crate size checks. Ensure these failures cannot silently skip chunking, schedule another Part or select a smaller job. Keep the 600-item chunk and 400,000-byte boundary. F78-X · exchange owns tests/bootstrap_names.sh, a fixture covering plain and macro sources, more than one Part, direct and split naming and the three read failures. F78-H · host reviews status and timing tradeoffs read-only. Risk and acceptance review the candidate.

## F79 · Examine diagnostic coverage on main compiler inputs

F79-D · diagnostics owns a read-only review of remaining v1 classification gaps in the local main compiler fixtures and F67/F70 evidence. F79-N · native checks outstanding source locations on main compiler macro errors, including module and local definitions, with tiny disposable native examples only. Identify a reproducible example with clear expected behavior and a feasible proof recheck. No production edits before reproduction. Lead owns integration decisions.

F79 implementation follows F70 tree f41058f62886c6968e8da711bfbe8ed9810aa14f. Lead owns integration/adapters/compiler_diagnostics.py, integration/DIAGNOSTICS.md, the public corpus comparison and native probes. Map the complete and unambiguous configurable budget messages from compiler/limits/src/effort.rt to the existing v1 limit category. Keep ambiguous search depth and nested solver errors, fixed level offsets, shortened advice and unrelated errors in other. Diagnostics owns integration/tests/test_compiler_diagnostics.py for exact positive and negative controls including computed_array and copied_static. No schema or compiler changes. Risk and acceptance review this delta independently.

## F80 · Locate missing macro repetition operators

F80-L · lead reviews the observed malformed-rule fallback in the matcher, the shared transcriber, direct span mapping and generated proof obligations after F70. F80-N · native owns tests/native_repetition.sh to reproduce missing operators at the end of a matcher in both file modes, with nested and separator cases, plus valid and unchanged neighboring inputs. F80-H · host examines rule and proof boundaries read-only. Keep shared transcriber behavior and malformed input fallbacks until shown otherwise. Risk and acceptance review any candidate.

F80 implementation follows 20 focused failures in 42 cases with the F70 compiler. Lead owns rattle/compiler/syntax/expand/src/{lib,rules}.rt, the native build, proof comparison and replay. Limit the new message to a malformed matcher with a closing delimiter immediately after the repeated group or its comma. Point to the closing parenthesis or the comma. Retain name fallback and expansion notes, unchanged transcription and ambiguous matches. Keep the adapter unchanged during the compiler check.

## F81 · Project the new repetition diagnostic to v1

F81-L · lead owns integration/adapters/compiler_diagnostics.py and integration/DIAGNOSTICS.md. Match only the complete F80 matcher diagnostic. F81-D · diagnostics owns integration/tests/test_compiler_diagnostics.py. F81-N · native owns tests/native_repetition.sh after F80 review. Cover direct, local and generated reports, preserving the original primary location and current other fallbacks. Review with F80 using the same native executable. No compiler changes. Risk and acceptance review the adapter and tests.

## F82 · Prepare a repeatable constrained source build

F82-L · lead owns isolated full-run preparation and local monitoring. F82-M · metrics examines stage and resource recording for a fresh current source run. F82-H · host checks the interaction between the current memory options and source bootstrap before launch. F82-B · bench checks available call counts and rough per-process budgets from public evidence. All three reviews are read-only. Use the pinned toolchain, no supplied compiler, no previous checker cache, separate offline dependencies and a new build tree. Preserve theorem settings, record failures and gate resource-intensive work against other proof actions. Do not substitute the prior recovered run for a fresh comparison.

## F84 · Detect long gaps in bootstrap memory samples

F84-L · lead owns app/bootstrap_watch.py, docs/PERFORMANCE.md, baseline reproduction and live Linux checks. The existing status counts nonempty results and skips. Long pauses in the recovered F14 observations motivate an optional caller-specified maximum spacing between nonempty scans. Keep the default JSON and status unchanged. F84-M · metrics owns tests/test_bootstrap_watch.py for deterministic wall and monotonic clock cases. F84-H · host reviews semantics and CLI behavior read-only. Retain the same session checks and privacy boundary, with no process control. Risk and acceptance review the candidate.

## F85 · Propagate assembly validation and static list errors

F85-L · lead owns rattle/bootstrap/assemble.sh. Check failures in the missing item and repeated hash pipelines and failures reading an explicit statics file. Preserve rejection diagnostics, exact textual hash comparisons, explicit order and fallback when the file is absent. F85-X · exchange owns tests/bootstrap_survey.py. Exercise the actual driver with injected failures and positive controls, including the absent list and an explicit list. F85-H · host independently inspects validation and output compatibility read-only. No changes to layout, the checker, theorem inputs or scheduling. Review with risk and acceptance.

F69 evidence follow-up · lead owns docs/TECHNICAL_DEBT.md and audits/F69.md for the measured target and any remaining work.

## F86 · Budget automatic reference jobs for larger workers

F86-L · lead owns rattle/bootstrap/steps.sh, app/bootstrap_resources.py and docs/REGRESSION_TESTS.md after reproducing automatic selection with JOB_MEMORY above 4 GiB. F86-H · host owns tests/bootstrap_jobs.py. F86-M · metrics owns tests/test_bootstrap_resources.py. Test a larger budget against host and cgroup limits, preserve automatic defaults, explicit JOBS, job ceilings, the standalone fallback and smaller budgets. F86-B · bench independently checks the retry arithmetic and configuration compatibility read-only. No changes to the checker, retry process sizes, Cargo or theorem settings. Review with risk and acceptance.

## F87 · Measure the cost of repeated reference MIR imports

F87-L · lead owns a local replay on retained F14 translations. Compare normalizing consecutive ranges separately and in one AnTT call with the same Seen module. Include skipped entries and large outputs. Preserve the original results and cache, count processes and record time and peak RSS. F87-B · bench assesses comparison methods and sample selection read-only. F87-H · host checks existing SOURCE_BYTES behavior, import and cache restrictions read-only. No production changes, no concurrent high-memory replay and no claim about the full source build from a pilot.

## F88 · Optional groups of reference MIR translations

F88-L · lead owns rattle/reference/stage0/{group-ends.sh,stage0.sh,translate-groups.sh,translated.py}, rattle/bootstrap.sh, docs/REGRESSION_TESTS.md and CI wiring. The F87 four-range pilot motivates a bounded opt-in schedule retaining the original cuts and per-range WORK files. RATTLE_BOOTSTRAP_MIR_GROUP is unset or 1 for the unchanged path, 2 or 4 for groups. Use one Seen module, keep cached work and short tails separate as needed, reject malformed or failed results before caching any member and retain per-range progress and reference retries. Use Python 3.10+ only for the grouped option. Keep individual process, theorem and compiler settings unchanged.

F88-X · exchange owns tests/bootstrap_mir_groups.py for Linux stage0 stand-in runs including both planners, ranges, retries, progress, cache reuse, failure and cross-crate boundaries. F88-M · metrics owns tests/test_translated.py for parser controls. F88-H · host owns tests/bootstrap_jobs.py for preflight before cleanup. F88-B · bench examines scheduling and cache invariants read-only. Lead compares with retained F14 raw results, generated modules and actual AnTT output. Requires separate risk and acceptance review. No default switch.

F88 review follow-up · lead takes over tests/test_translated.py and tests/bootstrap_mir_groups.py after the fixture authors finished. Add missing list element controls and isolate tests/bootstrap_{cuts,sources,names,omissions}.sh from an inherited grouping option. Keep checks on the default path and a valid grouped run.

F88 graph isolation · lead owns tests/bootstrap_graph.py. The broader inherited-option check also reached a graph-only fixture without stage0 files. Run the two bootstrap driver calls in that fixture with PATH only.

## F89 · Identify the compiler verdict workload

F89-L · lead owns a Bazel analysis in a disposable copy of the current compiler candidate. F89-H · host reads the rules for the compiler verdict and distinguishes the hosted executable, theorem, typing, verdict, build-time tests and trusted dependencies. F89-M · metrics reviews scheduling and storage bounds read-only. Inspect action arguments, flags, configured dependencies and reservations before choosing a bounded proof run. Do not interrupt the queued source build or run a competing large proof. Action analysis is not a verification result.

## F90 · Reduce the Stage 2 Rust elaborator peak

F90-L · lead owns rattle/bootstrap.sh, docs/REGRESSION_TESTS.md, docs/TECHNICAL_DEBT.md and audits/F57.md covering F57, F76 and F90. Gate an opt-in override on a fresh image comparison. Accept RATTLE_BOOTSTRAP_SPLIT_ELAB only unset or 1. Override only the release codegen units of antt-elab in build_image. Preserve the standalone AnTT settings, allocator choice, job caps, release checks, final LTO and unchanged default invocation.

F90-H · host owns tests/bootstrap_jobs.py for invalid values before cleanup and exact Cargo arguments with and without a trusted seed, allocator and job limits. Capture baseline failures. F90-M · metrics independently checks the comparison, reproducibility and limitations read-only. F90-B · bench inspects the build and cache boundaries read-only. Keep proof artifacts tied to one compiler build. Risk and acceptance review before publication.

## F91 · Reference negative literal captures

F91-L · lead owns local reproductions for the documented reference negative literal issue. Compare method calls and casts with explicit parentheses, plain and forwarded literal fragments, patterns and stringification. Keep reference, primary and Rust results distinct. F91-D · diagnostics reads the main compiler and identifies discriminating positive and refusal cases. F91-X · exchange studies reference token handling and forward compatibility read-only. F91-N · native identifies a small, isolated AnTT normalization route read-only. No change to the reference until the behavior and scope are measured. Do not compete with the proof or source run.

## F92 · Group a negative literal receiver at the start of an expression template

F92-L · lead owns an isolated candidate for rattle/reference/src/Macros/Expansion.antt, reference README and docs/LANGUAGE_LIMITATIONS.md. F91 normalized a negation of a call where the main compiler and Rust apply the method to the negative receiver. Target only a body call with a template starting in a captured literal followed by the exact dot token. Preserve raw captures in other positions including forwarding and built-in input. Keep remaining limitations explicit.

F92-N · native owns tests/reference_receivers.antt for output_of and full expression parsing using existing syntax, with controls for a nested macro argument, casts, an explicit group, a positive receiver, a pattern range and an item context. Lead owns the Linux runner tests/reference_receivers.sh and the stage0 program case. F92-D · diagnostics independently looks for counterexamples read-only. Require baseline rejection of the new expectation, real normalization, original and new controls, reference checks and separate risk and acceptance review. Keep the candidate out of the active bootstrap and the independent compiler tree.

## F93 · Detect failed workers in the reference test harness

F93-L · lead owns rattle/reference/tests/run.sh, Linux CI wiring and docs/REGRESSION_TESTS.md. Exercise the actual harness with small stand-ins. An xargs child can lose pipefail, so a failed checker that printed an expected value may look successful. An unreadable skipped list must also fail. Preserve normal expected refusals, the program return comparisons and allowed unused entries. F93-H · host owns tests/bootstrap_reference.py. Verify the serial and xargs paths, read failures and positive controls. F93-B · bench independently inspects failure propagation and compatibility read-only. Keep the ongoing F92 experiment on its original harness and record its limitations. No checker or reference semantics change.

## F94 · Recover a missing MIR module registration

F94-L · lead owns rattle/reference/stage0/group-ends.sh and docs/REGRESSION_TESTS.md. Reproduce interruption between publishing a completed MIR module and registering it in src/Lib.antt. Check how a downstream AnTT import behaves. In a trusted single-writer WORK, reuse the existing matching raw, step and module checks. Require a readable index, avoid duplicating entries and reject ambiguous registrations before dispatch. Preserve raw-only recovery and the unchanged-input requirement.

F94-H · host owns tests/bootstrap_cuts.sh. Exercise both planners with a missing registration for a completed module, duplicate registration, intact rerun and raw-only recovery. F94-B · bench inspects the module lifecycle, performance and alternatives read-only. F94-M · metrics checks how to measure a recovery against retained files without altering the original run. Keep the active bootstrap and the reference harness isolated. Risk and acceptance review required.

F94 follow-up · lead takes over tests/bootstrap_cuts.sh after the host agent completed the driver reproduction. Check truncated and ambiguous indexes directly, and preserve an existing generated index byte for byte on rejection.

## F95 · Locate memory use in the reference core import

F95-L · lead owns an isolated experiment with the retained F14 core syntax and parts, one AnTT thread and fixed process limits. Compare checking, forcing a small projection and computing the complete import. Validate full output against the retained result. F95-B · bench inspects the resolution and restoration stages read-only. F95-N · native examines allocation and normal form printing in the local AnTT sources read-only. A projection is a diagnostic control only. Neither it nor a cache hit can replace the checked full import. Do not compete with another large import or change production defaults.

## F96 · Measure reuse of the scope for empty imports

F96-L · lead owns a private candidate for rattle/reference/src/Names/Imports.antt and audit evidence. Check whether a named or self import that supplied no bindings can safely use the whole previous scope. Keep all import rounds, ordering, checks, error paths and globs. Compare checked complete output and resource use on F95 inputs before deciding on production use. F96-B · bench independently examines equivalence and edge cases. F96-N · native examines measurement of the output phase and safe alternatives. F96-H · host identifies low-cost regression controls for chained empty imports. All three work read-only. Keep F82 and F92 isolated.


## F97 · Bound memory when materializing a large name table

F97-L · lead owns a private experiment on F95 inputs, two checked normal forms and their exact reconstruction. Split the root of Named.own, keep failures, indexes and count intact and distinguish empty from a branch with no root items. Measure the cost under the original process limit, then test 3072 MiB and compare full import and finish results to F14. F97-N · native owns a standalone AnTT lemma in scratch for the trie split and join identity. F97-M · metrics independently analyzes how to verify peak and attribution using replay logs. F97-B · bench checks restart and failure behavior read-only. No production changes until checked. No changes to the AnTT kernel or its checks.


## F98 · Test an opt-in split of large Named evaluations

F98-L · lead owns rattle/bootstrap.sh, reference/stage0/{stage0.sh,group-ends.sh,split-names.sh} under rattle, the F97 trie definitions and proof under stage0/src, docs and native replay. Keep the default path, the existing 400000-byte threshold and the normal check_evaluation gate. Require two checked Named values for both import and finish, retaining failures and counts. Recombine with AnTT and validate the result before use. Keep private until the control, reconstruction, native checks and review justify adoption.

F98-H · host owns only tests/bootstrap_names.sh. Exercise the opt-in path, refusal of either half and recovery, counts, invalid options and the default threshold. F98-B · bench inspects integration and cache constraints read-only. F98-N · native checks the proposed proof boundary independently read-only. Exclude changes from F92 and both active builds. Require separate risk and acceptance reviews.


F98-B follow-up · bench takes ownership of tests/bootstrap_batches.sh and tests/bootstrap_replay.sh after identifying the missing dependencies of a reconstructed Crate module. Require both halves and their registrations during replay. Cover the legacy and split forms, including missing dependencies.


F98-H follow-up · host owns tests/bootstrap_jobs.py, tests/bootstrap_mir_groups.py and the option cleanup in tests/bootstrap_{cuts,omissions,sources}.sh to cover invalid settings before bootstrap cleanup and isolate tests from the caller's opt-in. Lead takes over tests/bootstrap_names.sh for cache mode and failure handling.

## F99 · Avoid caching truncated stage 0 modules

F99-L · lead owns stage0.sh and the affected docs after F98, plus local fault injection. The Translated path already stages stripped data before define. Test a prefix followed by producer failure on the other paths and a same-WORK retry. Preserve successful module bytes and the raw normal form. F99-H · host owns a new tests/bootstrap_render.sh for the actual step with stand-ins. F99-B · bench independently inspects the relevant callers, interruption points and file costs read-only. Keep F98 frozen during its native comparison. No broad cache redesign.

F99 follow-up · lead takes over tests/bootstrap_render.sh and community CI after the failing host reproduction, adding the List path and checking native retained output.

## F100 · Stop on a failed read of the program entry

F100-L · lead owns the final program_of call in stage0.sh and audits. Read the entry id before constructing the program. A failed cat can produce a shorter valid decimal, which an enclosing echo can silently accept. F100-H · host owns tests/bootstrap_omissions.sh for a failed read with full, partial and empty output and a control using a multi-digit id. Require refusal before Whole or assembly. F100-B · bench checks entry ID and downstream consumers read-only. Keep the valid 0 sentinel, original search tree and checks. Verify alongside F99.

## F101 · Validate split naming beyond the initial crate

F101-L · lead owns the isolated Linux comparison of a later crate with an empty root list, mixed ordinary and split modules and a 3072 MiB process limit. Compare all project boundaries with the trusted F14 prefix and check raw input and output equality. Keep separate inputs and caches from F82 and F92. F101-M · metrics reviews the endpoint and evidence checks read-only. Preserve refusals and avoid generalizing the result to a full build.

## F102 · Measure the cost of constructing the MIR lookup tree

F102-L · lead owns an isolated experiment with the binary search in stage0.sh and the retained F14 endpoints. Build the same balanced expression with a single command substitution and streaming writes, checking the status before defining Whole. Require exact output for a single range, uneven plans and all 2679 real ranges. F102-H · host owns tests/bootstrap_search.sh for the expression and an injected failed writer. F102-B · bench independently checks failure propagation and the tradeoff between shell variables and files read-only. Require evidence before selecting the change. Keep the checker and MIR ranges unchanged.

## F103 · Isolate the later crate's import pressure

F103-L · lead owns native projection controls in a separate project. F101 reproduced a 3072 MiB process refusal at StepLeftImported_std after core passed. Compare a small projection with the full and half results, prior dependency representation and recheck costs. F103-N · native inspects the compiler's normalization and checks for avoidable memory retention. F103-B · bench inspects how earlier crates are restored during imports. F103-M · metrics assesses when a split should be used. All three are read-only. No weakening of validation or changes to production defaults.

## F104 · Bound the cost of deeper projections

F104-L · lead owns a private nested projection experiment. Compare the right child, one further descent and the next level on the same F103 expression, preserving metadata, limits and checks. Only consider a new schedule if the measurements justify all reconstruction and proof costs. F104-N · native examines a general reversible decomposition preserving empty nodes and root lists read-only. F104-B · bench investigates cheaper ways to reduce computation before projection without dropping any files or checks read-only.

## F105 · Test four checked projections for the later import

F105-L · lead owns an isolated std trial on the F103 inputs with four independent normalizations capped at 3072 MiB. Require the full input, exact reconstruction, checked modules, the original finish and matching output. F105-N · native owns the scratch AnTT definitions and four-way identity proof. F105-H · host reviews the reference verdict runner's handling of discarded errors read-only. F105-B · bench independently checks how to keep a slow schedule optional and preserve module recovery read-only. No production option until the comparison and proof justify it.

## F106 · Surface checker failures in the reference verdict suite

F106-L · lead owns rattle/reference/tests/run.sh, docs and integration checks. A failed first verdict returned status 3 with no explanation during F92. Preserve the per-case status and print the test path and diagnostics on stderr for failures only. F106-H · host owns tests/bootstrap_reference.py for serial, parallel and silent errors and noisy success. F106-B · bench checks failure boundaries and output separation read-only. Keep all program comparisons, allowed refusals, fresh scratch isolation and strict worker exits.

## F107 · Optional four-way imports under a 3072 MiB cap

F107-L · lead owns the Stage 0 option, integration, recovery checks and native comparison. F107-N · native owns the reversible four-way definitions and identity in rattle/reference/stage0/src/Split.antt based on F105. F107-H · host owns dedicated shell tests in tests/bootstrap_quarters.sh. F107-M · metrics independently evaluates observed margins and projection costs read-only. F107-B · bench inspects recovery invariants and preflight requirements read-only. Preserve the default and two-way option, metadata, ordinary finish policy, every input and all validations. Require a real std comparison before recommending usage.

## F108 · Measure the cost of repeated indexes in a four-way import

F108-L · lead owns an isolated projection and comparison on the F105 input. Separate the one metadata result from four tree results, retaining rejection checks and counts in each. Require exact imported and finished output. F108-N · native owns the scratch declarations and generic reconstruction proof under work/native/IndexParts.antt only. F108-B · bench reviews scheduling and tradeoffs read-only. F108-M · metrics checks timing and margin comparisons read-only. No production option or proof shortcut in this experiment.

## F109 · Exercise the reference receiver regression in native CI

F109-L · lead owns .github/workflows/native-antt.yml and Linux checks with the debug toolchain. F109-B · bench inspects dependency paths and CI cost read-only. Require an isolated cache and the exact normalized value. Retain all existing native checks.

## F110 · Integrate a separate index projection for later imports

F110-L · lead owns Stage 0 integration, the native replay and documentation. F110-H · host owns tests/bootstrap_quarters.sh to check the header, four table parts, rejection and restart. F110-N · native reviews equivalence between the scratch and production proofs read-only. Keep the first crate and finish on the established two-way route. Verify integration under the original 3072 MiB limit before a recommendation.

## F111 · Check the current reference with no retained syntax or part modules

F111-L · lead owns the Linux build of the first seven library crates with the F92 source change, F110 naming driver, standalone F14 checker, empty checker cache and no retained Stage 0 results. Compare the named results, all prefix ranges and first core and std batches against F14. Preserve any failure and distinguish a bounded stop from a completed program. F111-M · metrics reviews peak accounting and cold-input claims read-only.

## F112 · Compare checked name modules across two Stage 0 projects

F112-L · lead owns the native Linux comparison and documentation. F112-H · host owns tests/bootstrap_named.py for a bounded check and normalization of named modules in two trusted WORK directories. F112-B · bench owns tests/test_bootstrap_named.py for missing inputs, refusals, unequal outputs, successful equality and process caps. F112-N · native inspects the surface printing and normalization boundary read-only. Keep the projects and their caches distinct. Compare actual joined modules after string rendering, independently of raw trie reconstruction. No declarations, proof rules or compilation defaults change.

## F113 · Validate crate starts against the MIR plan before dispatch

F113-L · lead owns Stage 0 integration and native plan comparisons. F113-H · host owns tests/bootstrap_starts.sh and reproduces a missing boundary in a multi-crate project with a substitute checker. F113-B · bench examines reachability, compatibility and costs read-only. Require strictly ordered unique crate starts, zero for the first and an actual nonterminal batch start for every crate. Preserve arbitrary length decimal IDs and ordinary and split schedules. No changes to translation or its proof obligations.

## F114 · Check explicit expr_2021 matching in the reference

F114-L · lead owns rattle/reference/src/Macros/Matching.antt, the runner, native checks, docs and CI. F114-N · native owns tests/reference_expr2021.antt for arm selection, grouping, token boundaries and fallback. F114-D · diagnostics owns rattle/reference/tests/programs/macros/expr_2021.rt for a small executable comparison. F114-B · bench reviews syntax and compatibility boundaries read-only. Require a failed original probe and ordinary expr controls. Mirror the existing explicit main compiler rule without changing edition defaults or claiming opaque fragments.

## F115 · Recover unregistered Stage 0 inputs on restart

F115-L · lead owns the Stage 0 implementation, independent native reproduction, documentation and integration. F115-B · bench inspects the interrupted module writes and compatibility read-only. F115-H · host owns tests/bootstrap_names.sh for missing registrations after a successful write, idempotence and failed reads. F115-M · metrics assesses additional memory constraints and bounded experiments read-only. Keep the raw checks and the existing bulk validation of MIR modules.

## F116 · Investigate another reference compatibility boundary

F116-N · native compares the reference and main macro readers against existing examples read-only. F116-L · lead checks the feasibility of a bounded reproduction. Do not assume that a suspected difference is a bug.

## F117 · Keep grouped MIR within the original worker budget on refusal

F117-L · lead owns rattle/bootstrap/modules.sh, rattle/reference/stage0/translate-groups.sh, live comparison and documentation. F117-B · bench owns tests/bootstrap_mir_groups.py. F117-M · metrics checks diagnostic specificity and the replay plan read-only. Retry the same individual ranges with their existing settings only after an explicit AnTT process memory refusal on a combined call. Keep unrelated errors, ordinary scheduling, range checks and result checks intact.

## F116 · Keyword capture tests

F116-N · native owns tests/reference_ident.antt. F116-D · diagnostics owns rattle/reference/tests/programs/macros/ident_keyword.rt. F116-L · lead owns Matching.antt after F114, the runner, CI, docs and comparison. Check keywords and raw identifiers alongside non-word tokens and underscore. Preserve the ordinary grammar for names.

## F115 · Include the retained MIR module path

F115-L · lead also owns rattle/reference/stage0/group-ends.sh and tests/bootstrap_cuts.sh. Check both live and dangling module links before translation. A restart must never count a missing source as a completed batch.

## F118 · Check a later compiler crate under the same name budget

F118-L · lead owns the isolated Linux reproduction of the retained F14 resolve import, its split projections, CPU and memory accounting and exact output comparison. F118-M · metrics examines the interpretation of the Stage 1 samples read-only. Use fresh copies of trusted projects and caches and the same 3072 MiB checker limit for both routes. Distinguish measured calls from skipped or refused calls. Keep the running bootstrap separate.

## F119 · Combined reference suite

F119-L · lead owns a fresh run with the F116 ident fixture, F115 recovery checks and F117 grouped translation. F119-B · bench checks readiness of the suite and the omitted-item criteria read-only. Preserve all program and verdict checks and record any restart or changed limit.

## F120 · Exercise the combined settings in a fresh source build

F120-L · lead owns Linux setup, private measurement logs, isolated caches and full verification. Use the public bb45ac3cf tree, one Cargo worker, at most two reference workers, a 3072 MiB AnTT process setting and the split elaborator. Keep all five stages, both omission checks, equality checks and native tests. Defer heavy work until the previous bootstrap, reference tests and queued proof experiments release the builder. F120-M · metrics independently evaluates the proposed process measurements read-only.

## F121 · Reproduce a remaining source diagnostic gap

F121-D · diagnostics inspects the main compiler's syntax diagnostics and checked fixtures for a narrow incorrect primary or missing precise location, with paired controls in both modes. F121-N · native independently examines reference syntax for the same comparison, including any deliberate difference in error reporting. F121-L · lead owns reproduction and scope. Read only until a concrete failure is established.

## F121 · Locate a mistyped macro rule arrow

F121-L · lead owns rattle/compiler/syntax/expand/src/{rules,lib}.rt, rebuild, native checks and verification. F121-D · diagnostics owns tests/native_fragments.sh. F121-X · exchange owns integration/adapters/compiler_diagnostics.py and integration/tests/test_compiler_diagnostics.py. F121-H · host inspects the implications for script counts and existing assertions read-only. Limit the exact diagnostic to a single -> or = between two valid groups with a valid rule boundary. Keep all other malformed rules on their existing path. Exercise both file modes, primary spans and the v1 projection.

## F122 · Reject an invalid separator in a visited reference macro rule

F122-L · lead owns rattle/reference/src/Macros/Expansion.antt, the runner, CI and native checks. F122-N · native owns tests/reference_rule_arrow.antt. F122-B · bench reviews malformed input and fallback boundaries read-only. Require the actual => token before trying the arm. Do not introduce eager definition validation or change ordinary arrows inside a template or matcher.

## F121 and F122 · Diagnostic controls

F121-L · lead also owns tests/native_fragment_spans.sh for comments, local rules and generated definitions. F122-L · lead also owns rattle/reference/tests/verdicts/names/macro_rule_arrow.rt for a full reference verdict with an invoked malformed rule. Compare the actual before and after verdicts on the same retained library inputs. Neither fixture changes the ongoing F114 and F119 workloads.

## F123 · Port boolean values in inert attributes

F123-L · lead owns rattle/compiler/syntax/expand/src/erase/attribute.rt and fragment.rt, provenance, native rebuild, proof replay and docs. Adapt mcaxtr's merged Open Rattle PR 345 after reproducing Anthropic issue 145 on this fork. F123-D · diagnostics owns tests/native_attributes.sh for .rs and .rt acceptance and exact refusals. F123-N · native inspects macro, token and cfg_attr boundaries read-only. F123-B · bench identifies a bounded route to run the expansion crate's tests read-only. F123-X · exchange assesses v1 projection compatibility read-only. Accept only a complete literal in the literal branch. Keep quote-only documentation for derives and all checks on trailing tokens and contracts.

## F124 · Recognize a grouped translation fallback in restart evidence

F124-L · lead owns app/bootstrap_evidence.py, a Linux driver capture, docs and integration. F124-H · host owns tests/test_bootstrap_evidence.py. F124-B · bench reviews workload preservation and failure boundaries read-only. Reproduce the F117 serial fallback line being rejected as a malformed MIR marker. Accept only the exact message following a valid plan. Preserve every count, stage, workload, trailer and artifact comparison.

## F125 · Measure selective name splitting

F125-L · lead owns the isolated comparison of full and split naming under a 3072 MiB process limit, peak RSS, CPU and byte comparisons. F125-B · bench examines a minimal route to avoid redundant splitting for imports that fit. F125-N · native examines resume compatibility and stale work. F125-M · metrics examines measurement controls and workload validity. Keep these investigations read-only in the checkout until there is paired evidence. Preserve the default, verification boundaries and every failure except a confirmed process memory refusal on the speculative call.

## F126 · Exercise selective naming and its interruption boundaries

F126-H · host owns tests/bootstrap_jobs.py for top-level opt-in preflight. F126-N · native owns tests/bootstrap_auto_names.sh for the standalone driver with a substitute checker. F126-B · bench reviews the plan read-only against the memory refusal and recovery cases. F126-L · lead owns integration, CI, documentation, retained input experiments and the eventual driver changes after F125. First establish the red tests. Keep the default and modes 1 and 4 unchanged. Cover complete results, import and finish refusals independently, failed reads and checks, interrupted retries and mode isolation. Confirm the same budget on every real call.

## F127 · Check automatic naming in the seven-crate plan

F127-L · lead owns a separate F110 project with the F126 driver, F14 syntax and parts, checker logging, byte comparisons and a deliberate stop before Mir78. F127-M · metrics checks the evidence requirements read-only. Require the 938 planned ranges, both selected MIR translations, every retained result check and identical complete or reconstructed name tables. Record each refusal separately. This partial test cannot certify the five-stage build.

## F128 · Preserve the module registry after a failed lookup

F128-L · lead owns bootstrap/modules.sh and the registry helper in bootstrap/assemble.sh. F128-H · host owns tests/bootstrap_evaluate.sh. F128-N · native owns the failed-read recovery case in tests/bootstrap_auto_names.sh. F128-B · bench reviews the Target and Compiled paths and suggests an assembly regression read-only. Reproduce a registry lookup returning status 2 for a module already present. Require failure without another entry or a checker call on a failed step registration. Check successful reuse, new entries and clean recovery. Document any difference between the earlier and final native replay inputs.

F128-L · lead also owns tests/bootstrap_pieces.py to inject lookup errors before checking Target and Compiled. Verify a clean retry of the same assembly directory.

F128-L · lead also checks the actual Target and Compiled registration block against a private copy of the F82 Stage 1 project. Compare both modules and their registration order with F82 and keep the two checks mandatory on retry.

## F129 · Generate the call table from the checked module list

F129-L · lead owns rattle/bootstrap/steps.sh, integration and native comparisons. F129-H · host owns tests/bootstrap_call_table.sh with small locked sources for parent precedence, deduplication, order, missing final newline and failed reads. F129-B · bench compares the Bazel rule with the generator and checks assumptions read-only. F129-N · native independently reproduces the current script returning success with a partial index read-only. Keep the input checks, source text, SPDX headers and namespace transformation intact. Compare the real generated tree and library hashes before and after. This work is independent of F126 and F128.

## F130 · Test upstream import rounds under the same memory budget

F130-L · lead owns a detached adaptation of Fernand0Devel0per's upstream PR 1605 on the F110 reference with F14 standard library inputs. Compare named records with the original under a 3072 MiB per-process cap before any integration. F130-N · native examines how to preserve the original entry points and checks. F130-B · bench examines the phase boundary and omitted or stale rounds. F130-M · metrics checks the paired comparisons. Read only in the checkout until the trial yields evidence. Credit both the upstream PR and Open Rattle's adoption. Preserve all original imports, final checks and fuel limits.

## F131 · Investigate missed constant cycles and scope boundaries

F131-L · lead owns isolated builds, direct comparisons, subsequent proof checks and integration. Start from Open Rattle PR 1054 for anthropics/rattle issue 87 and retain attribution. F131-D · diagnostics owns a standalone Bash script in the private workspace work/native/cycles131.sh for native old and new compiler comparisons with rejection controls. F131-N · native inspects resolver syntax, local values and generic arguments read only, looking for new false positives from the proposed traversal. F131-H · host independently checks the proof obligations and where an unchanged or adapted port might need more verification read only. Require a reproduced missed diagnostic and no new rejection of valid neighbors before any public port. Keep the project and local compiler unchanged until those comparisons pass.

## F132 · Exercise checked rounds in the integrated driver

F132-L · lead owns an isolated prototype of SPLIT_NAMES=rounds in reference/stage0/{stage0,group-ends,split-names}.sh and the three F130 definitions. Keep the first large crate on the automatic route when it is first in the manifest. For later large imports recalculate the exact Round sequence even on restart, then use the ordinary automatic decision for the final import and finish. Never use a prior Round value as input. Require the original checks. F132-B · bench owns a private work/native/rounds132.sh fixture with a stub checker to inject refusals, failed reads and restarts. F132-N · native reviews replay and acceptance boundaries read only. F132-M · metrics independently checks the measured F130 call grouping and accounting read only. No publication of an option before the paired comparison, actual checks and an integrated driver trial.

## F133 · Test the same seven libraries at 2816 MiB

F133-L · lead owns a private lower-cap replay of the F132 prototype. Reuse checked syntax and parts only after comparing the source and inputs. Confirm any process refusals came from this invocation. Require the full F127 plan, import and finish comparisons and both MIR ranges. Keep all hard limits except the lower per-process cap. F133-M · metrics reviews predicted pressure and checks historical evidence read only. F133-H · host tests the documented bootstrap_antt recipe for reference suite checks with a lightweight local fixture read only. No new public option or change to defaults from these measurements alone.

## F134 and F135 · Compare two macro expansion fixes

F134-L · lead owns a scratch adaptation of upstream PR 21 for integer tokens with a floating-point suffix in concat! and PR 312 for let statements beginning with an inclusive range. Check Open Rattle PR 1610 and upstream attribution before integration. Use the F131 compiler for comparisons. Recheck expansion and resolve proof actions on the combined sources after F131 passes. Do not change standalone pattern grammar.

F134-D · diagnostics owns work/native/concat134.sh for exact output of trusted local examples and refusals in both file modes. F135-B · bench owns work/native/stmt135.sh for statement arm selection, boundaries, refusals and standalone pattern controls. F134-N · native checks literal token and suffix handling read only. F135-H · host checks statement proof obligations and edge cases read only. Keep both trials separate from the reference frontend and from the existing F131 change.

## F136 · Preserve reference test evidence on request

F136-L · lead owns rattle/reference/tests/run.sh, its local README and the audit. Let RATTLE_REFERENCE_WORK name a new directory to retain a single invocation after success or failure. Keep the current temporary default and all comparison and verdict checks. Do not resume from an existing directory. F136-H · host owns a test patch for tests/bootstrap_reference.py prepared outside the checkout. Cover default cleanup, success, compiler and verdict failure, collision with an existing directory or link and an unset versus empty path. F136-B · bench checks the interface read only. Motivated by the lost first failure in F92 and the extra retention wrapper in F114. Keep unproved executables, caches and diagnostic logs outside version control.

## F137 and F138 · Locate the next memory peaks

F137-L · lead owns a private investigation of smaller budgets for checking Named modules. F137-N · native examines the projection and join code read only for ways to lower the peak while preserving every check. F137-B · bench looks for concrete restart or refusal handling problems in the automatic mode and proposes fault cases read only. The separate F133 run keeps its original parameters.

F138-L · lead owns isolation and comparison of Stage 2 image trials. F138-M · metrics reviews earlier image measurements and possible experiments for the remaining peak read only. F138-H · host checks build configuration, linking and safety constraints read only. Keep the release defaults, arithmetic checks, proof checks and trusted inputs unchanged. No public option until the measurements and compatibility tests justify one.

## F139 · Keep invalid projections out of restart inputs

F139-L · lead owns rattle/reference/stage0/split-names.sh and integration. Check newly normalized projections before publishing their raw records, including agreement with earlier counts. Reject invalid retained inputs and preserve them. F139-B · bench owns the candidate tests/bootstrap_auto_names.sh changes in work/native/auto139.sh outside the checkout. Reproduce the failed retry on the old code and include clean restart, count mismatch and malformed first record. Keep whole records and all final checks intact.

## F140 · Preserve worker limits with unrelated cgroup mounts

F140-L · lead owns app/bootstrap_resources.py, integration and the audit. Reproduce a missing reference ceiling when one cgroup v2 mount covers the running process and another exposes an unrelated subtree. Match roots by complete path components. Preserve conservative handling of zero or multiple covering views, malformed mounts, hidden parents and unknown host information. F140-H · host owns a proposed test file in work/native/resources140.py based on tests/test_bootstrap_resources.py. F140-M · metrics examines mount ambiguity and path handling read only. F140-B · bench checks the automatic worker path and options read only. No new public setting or change to explicit jobs.

## F141 · Test rounds on the resolver's 118 import dependencies

F141-L · lead owns the isolated paired import and finish trial for resolve. Use the F118 inputs with the F132 definitions and driver including F139 publication and the standard input correction. Compare both reloads with F14 at 3072 MiB, validate argument order, check every generated module and keep refused attempts in the measured totals. Use separate matched cache copies and a single checker process at a time. F141-M · metrics reviews comparison scope and F118 differences read only. F141-N · native checks driver and import ordering assumptions read only. Do not contend with the Bazel pilots or the resolver theorem step.

## F142 · Keep the 901st syntax batch in the crate

F142-L · lead owns the reference stage0.sh fix, ordering, integration, audit and CI. Reproduce a crate with Syntax100 through Syntax1000 and check the exact arguments to the next phase. Keep all existing three-digit batch inputs and order. F142-B · bench owns an isolated regression candidate in work/native/syntax142.sh. Exercise the real driver with inexpensive stand-ins and check module registration, numeric order and crate isolation. F142-N · native reviews downstream count and batch assumptions in the reference driver read only. Avoid running large builds.

## F143 · Inspect limits during parallel syntax checks

F143-L · lead owns integration and analysis of the per-job allowance inherited by the syntax check after nf. F143-H · host reproduces the direct reference driver's effective arguments with a small stand-in in work/native/check143.sh and checks explicit and implicit limits. F143-M · metrics reviews the existing worker limits and tests read only. Distinguish the outer bootstrap cap, direct reference runs and serial retries. Do not change defaults without evidence.

## F144 · Check optional operands in the main parser

F144-L · lead owns integration, an isolated comparison of the parser sources and any private proof replay. Assess anthropics/rattle issues 245 and 246, PR 311 and openrattleorg/rattle PR 1664. Keep the grammar, production compiler and proofs unchanged in the public tree during evaluation. F144-D · diagnostics owns a small paired native regression candidate in work/native/optional144.sh covering diagnostics and positive controls. F144-N · native reviews parser semantics and operator ambiguities read only. F144-M · metrics examines proof boundaries and needed rechecks read only. Check both dialects and separate parser acceptance from later refusal.

## F145 · Stop inferring unsupported syntax across token boundaries

F145-L · lead owns the isolated trial, implementation and integration for the main parser's error selection in error.rt and parser.rt. Check the adjacent-dot diagnostic from anthropics/rattle PR 311 independently of its grammar change. Reproduce a second problem with identifiers ending in r before a hash. Keep genuine ellipsis and raw-name refusals, the original token locations and every parsing decision. F145-D · diagnostics owns work/native/boundary145.sh for both source modes with exact location controls. F145-N · native reviews scanner boundaries and false positive cases read only. Leave optional operands and the grammar out of this trial.

## F146 · Check the parser library independently of the compiler image

F146-L · lead owns a private direct run of the syntax crate's own test harness with one build worker. Compare the F135 baseline, the F144 community patch trial and the F145 diagnostic-only variant. Check the test inventory before running selected cases, report any filtering and isolate large list and depth tests from memory-intensive proof actions. Preserve all assertions. Keep unproved harness execution separate from parser proofs and the Bazel test verdict. F146-H · host reviews test selection, exit and memory boundaries read only.

## F147 · Isolate missing operands after control flow

F147-L · lead owns a private parser experiment derived from F144. Keep the original rule for ranges and test the optional operand after break and return separately. Rebuild and exercise the parser library directly, preserve the community trial and its failing precedence test unchanged as a comparison, and use syntax tree assertions that distinguish prefix operands from operators. F147-N · native reviews the minimum grammar and implementation changes read only. F147-D · diagnostics proposes discriminating cases for prefixes, labels and suffixes read only. No grammar publication or change to compiler defaults during this experiment.

## F148 · Reproduce the parser unit tests from a local compiler

F148-L · lead owns tests/native_syntax.sh and its documentation. Use a temporary output tree, the real syntax dependency graph, test-enabled crate, generated test list and plain harness. Run tests separately with the upstream exit protocol, preserve all assertions and state the selection explicitly. Keep large list and depth jobs away from high-memory proofs. F148-B · bench reviews failure handling and initialization read only. F148-H · host checks the test and build invocation against Bazel read only. No new default build settings, CI downloads or claim of Bazel proof coverage.

## F149 · Locate the memory cost of naming a small dependent crate

F149-L · lead owns isolated checks of the os step after core, with the same inputs, dependencies and process cap as the lower-budget trials. Separate the cost of loading an earlier module from producing a new result. Test cache dependence, preserved raw and reconstructed records, compare with F14 and keep mandatory checks and retries intact. F149-N · native examines the AnTT paths and projection costs read only. F149-M · metrics reviews cache controls, measurements and possible confounders read only. The independent F133 and F137 runs keep their parameters.

## F150 · Check the native syntax runner in host CI

F150-H · host owns a small Linux-only regression candidate in work/native/test_native_syntax150.py for tests/test_native_syntax.py. Use temporary fixtures and a stand-in compiler to exercise the F148 script and real plain-test protocol. Cover the default and short selections, malformed test inventories, non-passing exit statuses, compiler failure and cleanup with a relative temporary path. Do not compile Rattle in this test. F150-L · lead integrates and checks the result on both hosts. Distinguish protocol tests from native execution.

## F151 · Measure swapped memory alongside resident memory

F151-L · lead owns app/bootstrap_proc.py, app/bootstrap_watch.py, CLI integration and a live Linux measurement. Add opt-in --swap reporting. Keep the existing reports unchanged without it, handle missing counters conservatively and use a single process snapshot for RSS and swap. F151-B · bench owns work/native/test_swap151.py, a candidate host regression file. F151-M · metrics reviews interpretation, schema compatibility and real-sample boundaries read only. Report peak swap sums and simultaneous RSS plus swap separately. Keep the command read only and exclude personal data and command lines.

## F152 · Recover when the generated module exceeds the checker budget

F152-L · lead owns an isolated reproduction of a successful whole normalization followed by a process-memory refusal while checking its rendered Named module. Check core at an intermediate budget, compare outputs, keep every mandatory check and distinguish a genuine refusal from other failures. Evaluate recovery and restart before changing automatic naming. F152-N · native reviews restart and validation boundaries read only. F152-H · host designs a private regression in work/native/check152.sh based on tests/bootstrap_auto_names.sh. F152-M · metrics inspects the constraints on transferring this result to later dependencies read only. Do not alter pending limit trials or relax proof settings.

## F153 · Preserve raw-name diagnostics across input pieces

F153-L · lead owns an isolated correction to the F145 diagnostic candidate and new native comparisons. The pinned dialect/raw_names.rs fixture reports an incorrect heading on r#ghost. Reproduce this without changing the expected text, test both file types and preserve genuine token gaps. Rerun the full error inventory before proof actions. F153-D · diagnostics examines how the dialect token stream represents this case and reviews possible fixes read only. F153-N · native reviews the lexer API, grammar and proof boundaries read only. Keep the first trial and the original regression unchanged.

## F154 · Check the import round API with small AnTT examples

F154-L · lead owns the isolated reference test runner, real AnTT executions and integration. F154-N · native owns a candidate AnTT fixture in work/native/round154.antt. Exercise empty and multi-step imports, fuel, a mismatched number of entries and a request past the last round where feasible. F154-D · diagnostics reviews the failure propagation and the distinction between replaying a trusted result and validating arbitrary bindings. Keep all trial source changes outside the public tree until the comparison is checked. Do not change the grammar, proof obligations or checker options.

## F155 · Combine checked recovery and import rounds at 2,944 MiB

F155-L · lead owns the private, bounded seven-crate replay using the integrated naming scripts, compared syntax and Part inputs and an initially empty decision directory. Verify whether automatic splitting after normalization and after a whole module check occur in the same run. Retain raw outputs, ordered checker records, original process refusal messages and the source registry. Check restart, the full range plan, two MIR translations and reconstructed results against earlier runs. No new default or full bootstrap claim.

## F156 · Reference macro statement fragments

F156-L · lead owns a private comparison of the missing stmt reader in the reference matcher. Reproduce fallback arm selection, distinguish semicolons on expressions and let bindings from those on items, and compare valid examples with the main compiler and Rust. F156-N · native owns an isolated draft of the reader at work/native/match156.antt. F156-D · diagnostics owns a separate AnTT regression candidate in work/native/cases156.antt. F156-H · host owns a small executable reference example at work/native/stmt156.rt. Each agent uses the matching project skills. Keep fixtures independent, preserve the parser grammar and do not modify any active suite or publish a partial result.

## F157 · Run the reference suite with import rounds

F157-L · lead owns a fresh full reference suite in isolation, with the F156 statement reader, the F132 import driver and the F152 recovery rules. Use one 3,072 MiB checker at a time. Retain generated cases, compare individual program outputs, check skipped items and confirm all verdict inputs against the original files. Coordinate with the separate compiler bootstrap and keep its inputs unchanged. F157-M · metrics reviews the worker schedule and resource limits read only. No release or change to the default profile.

## F158 · Check the 2,560 MiB naming boundary

F158-L · lead owns a separate bounded replay of the final std import and the larger core projection using the F137 syntax, Part and named inputs. Compare results with the pinned projections and whole values. Record process refusals, retain failed evidence and avoid contending with a compiler link. F158-N · native reviews possible reductions at the final import without editing the public sources. F158-B · bench checks the replay design for cache and comparison errors read only. Keep all checker settings, statement obligations and normal failure handling intact.

## F159 · Check control flow with cross-piece diagnostics

F159-L · lead owns the isolated combination of F147 and F153. Compare source inventories with both inputs, check all syntax library tests under a process cap, verify the object cases and original error inventory, and replay the affected proof actions with the changed dependencies specified explicitly. F159-D · diagnostics reviews remaining parser ambiguity for prefixes and infix-only tokens. F159-H · host checks the original error-report coverage and flags any suspect interaction with range cases. Both reviews are read only. Keep this grammar experiment outside the public compiler, including any changes to the AnTT definitions. No existing tests may be rewritten.

## F160 · Incomplete inclusive ranges after a lower bound

F160-L · lead owns a private main compiler candidate for a let statement ending its top-level pattern with an inclusive range operator. Use a macro that discards the capture. Run positive and refusal controls in both input modes and compare with Rust. F160-D · diagnostics reviews nested patterns, bound tokens and false positives read only. F160-H · host checks macro forwarding and crafts standalone case proposals read only. F160-N · native reviews the independent reference grammar and the limits of an equivalent guard read only. Keep the grammar trial out of this compiler. Preserve all F135 controls. Recheck the affected proof actions and repeat builds before public integration.

## F161 · Measure two checked projections of the final std import

F161-L · lead owns the isolated comparison after F158. Reuse the checked round inputs with an independent project and dependency cache for each run. Measure a two-part import, join check and std finish at 2,560 MiB. Compare with five partitions and check the final value separately against the F14 and F137 baselines. F161-M · metrics checks benchmark methodology read only. Do not combine partition choices in a work directory, change defaults or count extra comparisons as build steps.

## F162 · Validate the end of a captured let pattern in the reference

F162-L · lead owns an independent reader experiment in a fresh project on the F156 reference sources. Inspect the parsed pattern for an inclusive range without an upper bound. Test ordinary, negative, reference and at patterns, nesting and opaque macro arguments. Preserve the existing grammar and every F156 test. Compare with F160 and Rust and state the limits of each matcher.

## F163 · Seven-crate trial at 2,560 MiB

F163-L · lead owns a fresh bounded naming run including both whole-record failure paths and the round-based std import. Keep the syntax and Part comparisons, check the restart, both MIR samples and the plan even if an extra dump is too large. Separate memory scheduling from the F120 build and the F157 suite. No default changes.

## F164 · Compare token and syntax-tree checks for missing range bounds

F164-L · lead owns an independent compiler experiment for incomplete nested inclusive patterns and direct pattern captures. Compare with F160, use the parser's existing range nodes without inspecting opaque macro arguments, retain the original grammar and proof obligations, and test both ordinary and forwarded captures. F164-N · native reviews the fragment error paths and proof implications read only. F164-H · host proposes additional direct and opaque controls read only. No release or decision on integration before the evidence is compared.

## F165 · Check direct pattern fragments and forwarded captures

F165-L · lead owns the private follow-up to F162 on the reference matcher. Test direct pat and pat_param reads, let statements, nested forms and token trees that contain an opaque macro argument. Compare the matcher with Rust and the F164 experiment, including the separate behavior of leading inclusive ranges. Preserve the original grammar, all established tests and the F157 suite inputs.

## F166 · Direct pattern entry and inclusive range tokens

F166-L · lead owns the combined reference patch, comparison commands, regression cases and test notes. Check the leading token only for pat and pat_param. Compare let, nested and forwarded controls with F165, F164, the published main compiler and Rust. F166-N · native checks for false positives in the pattern traversal and direct token guard. F166-H · host reviews the coverage of forwarded fragments and separated tokens. F166-M · metrics checks the current bootstrap and suite schedules for avoidable stalls. These three reviews are read only. Preserve the prior suite inputs and avoid any update to a running driver.

## F167 · Test five checked projections for the first crate

F167-L · lead owns a separate trial at 2,304 MiB using the existing named_header and four parts for core. Preserve the original import and finish terms, compiler inputs, failures, counts and join checks. Compare with F137, including an independent higher-budget normalization only for byte comparison. Keep the public driver unchanged. F167-B · bench reviews the experimental design and F167-D · diagnostics checks restart hazards of any future extension. Both reviews are read only.

## F168 · Detect an orphaned finish split before replay

F168-L · lead owns the Stage 0 workspace checks and fault-injection tests. Reproduce loss of both automatic markers after a split finish with a whole import. Keep the output and project untouched on refusal. Cover the individual decision, the paired markers, both automatic modes, fixed layouts and the small-crate path. F168-D · diagnostics reviews false positives for old work directories, read only. Keep the F120, F157 and F163 workloads unchanged.

## F169 · Bound import projections throughout the first seven crates

F169-L · lead owns an isolated Stage 0 experiment at 2,304 MiB. Use the existing import rounds. Split the first large import into a header and four parts after a genuine refusal. Keep two projections for finishes. Compare against F163 and F167, including recovery decisions, the full plan, both sampled translations and restart. Retain every checker refusal. F169-N · native reviews dependencies and the use of first item counts read only. F169-M · metrics checks how to measure the remaining group planner headroom read only. Use new work directories. No change to public profiles or running jobs.

## F170 · Measure planning headroom after split imports

F170-L · lead owns a native seven-crate planner comparison from the completed F163 inputs. Use identical dependency caches with the last std module absent on entry. Generate group widths eight, four and one in separate projects. Measure CPU and single-process peak at 2,304 MiB. Compare raw ends, all crate starts and every planned call. Keep the production planner unchanged. F169 will separately test the existing width on a new cache.

## F171 · Prototype a distinct rounds4 mode

F171-L · lead owns isolated driver edits for a mode that keeps the round algorithm, selects four table quarters plus a header on any large import fallback and retains halves on finish fallback. Preserve the existing modes, their markers and worker limits. Test original workspaces, refusal paths, interrupted restarts, the outer entry point and the exact layout. F171-H · host owns a separate shell test proposal in work/native/extra171.sh. F171-D · diagnostics reviews the design for layout conflicts. F171-B · bench checks caller coverage and terminology. No public driver integration until the native inputs and results have been compared.

## F172 · Exercise the combined reference reader and naming driver

F172-L · lead owns an independent suite with the F166 reader and F171 candidate in a fresh project. Use a clean cache, one checker at a time and the original grouping width. Compare all programs, verdict sources, MIR ranges and omissions with their inputs. Preserve any process refusal and distinguish an incomplete run from a completed suite. Keep the in-flight F157 suite separate. No new benchmark or release claims.

## F173 · Replay smaller MIR planning groups reproducibly

F173-L · lead owns a bounded comparison option in tests/bootstrap_batches.sh and the shared grouping helper after F171. Keep production at eight crates. Exercise strict width selection, reject conflicts and preserve the ordered dependencies and exact Ends comparison. F173-H · host drafts width and failure tests in work/native/width173.sh only. F173-M · metrics reviews the distinction between warmed and first-import peaks read only. Compare the helper on a real saved stage before integration.

## F174 · Count Stage 1 process-limit retries in build reports

F174-L · lead owns the opt-in report in app/bootstrap_evidence.py and documentation. F174-H · host owns a standalone draft of focused unit tests at work/native/events174.py. F174-D · diagnostics reviews the exact driver lines, phases and incomplete input handling. F174-M · metrics reviews schema compatibility and restart aggregation. The latter reviews are read only. Do not expose paths or names, interpret retry messages as successes, modify the driver, or change existing reports without the new flag.

## F175 · Recover the first verdict and account for the whole suite

F175-L · lead owns isolated retries of the F157 first verdict. Keep the initial status 3 and do not change the original program or cases. Verify the real program output and unused-item inventory, distinguish first use from subsequent cache hits and compare each generated verdict input against its source. Keep the original checker arguments, then separate higher-budget comparisons if necessary. F175-N · native reviews the cost of importing Every for verdicts and possible alternatives read only. F175-B · bench checks whether the proposed rerun can reproduce the verdict inputs without treating a retry as an uninterrupted pass.

## F176 · Reduce first-load memory in saved planner comparisons

F176-L · lead owns an isolated variant of the F173 replay tool. Reproduce the independent Every prewarm refusal with a clean cache. Try loading each crate in order in a separate process under the same cap. Keep the final Every check, compare all planner outputs and retain checker diagnostics. Report every process, including the prewarm attempts. No changes to a saved project or the normal bootstrap.

## F177 · Test verdict imports before judging cases

F177-L · lead owns a paired comparison using an independent copy of the F157 cache and exactly the same failed input as F175. Use the verdict limits for checked imports, preserve the failed normalization, and account for every checker call. F177-N · native reviews the cache admission conditions and leaner loading options read only. F177-B · bench reviews the resource accounting and F157 replication script read only. No change to running suite or compiler jobs.

## F178 · Recheck split finishes under the verdict budget

F178-L · lead owns a separate copy of the F157 project. Recompute the two large finishes using existing checked halves and joins. Compare normalized joins with the saved whole results, then measure the original first verdict with and without checked imports on independent cache copies. Record both the setup and verdict budgets. Preserve the F157 program, dependencies, templates and failed run. F178-N · native reviews safe equivalence checks and F178-M · metrics reviews the planned cache controls, both read only. Do not modify F120 or F172.

## F179 · Distinguish signals from program return bytes

F179-L · lead owns reference/tests/run.sh, the Linux runner and documentation. Reproduce collisions between shell statuses and expected program outputs, including 142 for casts. Preserve valid high returns, stdin, command arguments, checker errors and timeout enforcement. F179-H · host owns the additional cases for tests/bootstrap_reference.py in a separate working copy. F179-D · diagnostics reviews timeout and process termination behavior. F179-B · bench checks the mapping of real reference programs to potential false successes and the previous observations. Both reviews are read only. Keep existing runner and dependency policies in effect.

## F180 · Isolate the effect of the std finish

F180-L · lead owns one independent F157 copy with the two verified core finish projections from F178 and the original whole std. Check the retained std entry and final imports with the Stage 0 budget, then run the identical first verdict with the lower step limit. Compare with F178 at 2,304 MiB. Do not mix a verdict cache into setup or modify the running F172 project.

## F181 · Measure a fixed layout for import rounds

F181-L · lead owns a new isolated seven-crate project with the existing import rounds, a header and quarters for large imports and two halves for large finishes from the start. Compare against F169 including both normal forms, every planned interval, restart and all process peaks at 2,304 MiB. F181-N · native evaluates how to avoid a new mode while protecting the lower budget. F181-M · metrics reviews how to handle verdict headroom for F172. Both reviews are read only. Keep automatic fallback behavior and running workspaces unchanged.

## F182 · Select a fixed layout without a failed attempt

F182-L · lead owns the Stage 0 driver, helper validation, import and finish selections, option tests and documentation. Try an explicit fixed-rounds layout that keeps the import round algorithm, checks five projections per large import and two per large finish from the start. Keep existing modes independent. Preserve all checks and require an identifiable workspace on restart. F182-H · host owns a separate copy of tests/bootstrap_rounds.sh for fixed selection, interrupted work and cross-mode rejection. F182-D · diagnostics reviews the preflight and marker behavior read only. Compare the prototype against the independent F181 trial before recommending a production profile.

## F183 · Validate the fixed mode against nine reference crates

F183-L · lead owns a fresh project using the F182 candidate and retained, trusted F172 syntax and part values. Recheck the selected imports, per-crate starting items and full translation plan. Compare all checked projection inputs with their previous definitions, normalize the newly split std module separately, and judge the first case at 2,304 MiB. Do not take a verdict cache from another test or write to the original project. F183-N · native reviews which raw inputs may be safely reused. F183-B · bench reviews the coverage checks and worker isolation. Both reviews are read only.

## F184 · Negative literal receivers inside leading groups

F184-L · lead owns isolated reference transcriber and AST tests. Reproduce sign placement when opening delimiters precede the receiver. Keep forwarding, ranges, repetition and item expansions unchanged. F184-H · host owns a separate program fixture and comparison plan for the current main compiler and Rust. F184-N · native reviews the delimiter boundary and lookalikes read only. F184-B · bench checks the effect of reference-only changes on cached proof inputs read only. Keep all trials separate from F120, F172, F181 and F183.

## F185 · Recover a local MIR inventory after dispatch

F185-L · lead owns a read-only Python command for trusted, stationary Stage 0 workspaces and its documentation. Reproduce the overwritten dispatch file in a completed run. Check the original endpoints, crate boundaries, leaf step arguments, published modules and registrations. Report aggregate counts without names or paths. Report structural evidence only. F185-H · host owns the unit tests in a separate working copy. F185-B · bench reviews corner cases using completed retained runs. F185-D · diagnostics checks privacy and failure behavior. Both reviews are read only. Do not execute generated code or change the driver.

## F186 · Locate memory pressure during the full build

F186-L · lead owns the local F120 sample analysis, structural replay and the F181 restart comparison. Bound each phase by complete log lines, separate sampled session totals from process peaks and cgroup events, and retain missing samples and time gaps. F186-M · metrics checks attribution and sampling independently. F186-B · bench inspects the grouped translation driver and retained F82 and F120 files for measurable repeated work or avoidable memory overlap. Both reviews are read only. Do not change running workspaces or infer a memory ceiling from a trace.

## F187 · Negative literal receivers following an operator

F187-L · lead owns isolated reference grammar checks and transcriber changes if warranted. Compare operator prefixes with nested macro input, repetition, casts and range controls. F187-H · host owns a standalone Rust and Rattle compatibility fixture in a separate working copy. F187-N · native checks which operator contexts can be handled without rewriting macro input or changing fragment matching. F187-D · diagnostics checks the outstanding main compiler diagnostic differences against existing tests. Both reviews are read only. Keep proof inputs, the compiler installation and all active runs separate.

## F188 · Test smaller translations after a grouped refusal

F188-L · lead owns a separate replay using a stationary copy of the F120 input. Compare pairs with four independent calls after reported four-way refusals under the same 3,072 MiB cap. Require exact per-range results, account for failures and compare against nearby successes. F188-B · bench checks safe extraction of dependencies and controls read only. Do not change a running build or publish an adaptive policy without evidence.

## F189 · Keep missing punctuation after a field named union

F189-L · lead owns a local compiler copy, diagnostic change, candidate builds, evidence and affected proof checks. Reproduce the reported unsupported feature on a missing field colon and verify locations and rendering in both file modes. Preserve the existing unsupported item diagnostics. F189-D · diagnostics owns standalone test cases in a separate working copy. F189-H · host checks how to run the upstream golden test independently. Keep the compiler installation unchanged while F164 is pending.

## F190 · Verify the first verdict independently at the smaller limit

F190-L · lead owns a fresh copy of the F172 suite after the runner stops. Check all MIR registrations, generated cases and program returns. If the first verdict reports process pressure, measure the original case under the same cap and the effect of the verified F183 layout with separate caches. Keep all failed verdicts and budgets distinct. F190-M · metrics audits the comparison plan for contaminated caches. F190-N · native reviews the isolated stage driver commands. Both reviews are read only.

## F191 · Evaluate retrying four translations in pairs

F191-L · lead owns an isolated translation helper experiment and comparison against F188 before considering integration. Require exact output recovery, unchanged checks, bounded work and a fresh evaluation for each changed group. F191-H · host owns a separate test extension for a four-way process refusal, pair recovery, double refusal and non-memory failures. F191-B · bench estimates repeated work and limits on splitting larger jobs, read only. Keep the published driver unchanged pending results.

## F192 · Surface parallel MIR memory retries in the driver log

F192-L · lead owns the Stage 0 progress channel, the grouped helper and additional checks against the published grouped test baseline. Reproduce the five messages missing from the F120 combined log when each redirects worker stderr. Keep the existing message syntax and completion counts, avoid stale events from previous runs and verify the evidence reader on real driver output. F192-D · diagnostics reviews retry channel semantics and restart behavior read only. This correction is independent of the isolated F191 pair experiment.

## F193 · Check the combined compiler candidate

F193-L · lead owns a new private build of the F189 sources with the F164 statement correction, started by the profiled F189 compiler. Check the complete compiler source delta, repeated profiled builds, unchanged imports and shims, matching interfaces, existing diagnostics, ranges, joins and examples. Compare syntax contracts with the actual inputs to expansion. Keep the independent expansion and resolve proof results mandatory. F193-N · native checks the syntax interface provenance and downstream action inputs read only. F193-H · host reviews the second installation and rollback checks read only. Do not change the installed compiler before verification and publication.

## F194 · Recover verification after a stopped build host

F194-L · lead owns the F120 continuation, measurements, recovery gates and final comparisons. Preserve prior logs and interrupted attempts. Verify the checker, options, script hashes, regenerated manifest, raw MIR and registrations before restarting Stage 1 with the original cache. Recompute the assembly survey. Require independent tree and omission checks, the driver result and the actual continuation count. F194-B · bench reviews the preserved translation and cache constraints. F194-N · native owns a separate copy of the F172 program and verdict recovery driver. F194-H · host owns the F193 candidate rebuild from the previous inputs. F194-M · metrics owns the F188 recovery script and validates completed pairs before measuring outstanding ones. F194-D · diagnostics inventories the remaining interrupted queues and dependencies. All recovery scripts stay outside the source tree. Compare the fixed F183 layout in its own project with fresh checker state. Do not mix proof budgets, use the stopped run as evidence of success or infer an out-of-memory kill from an exit status.

## F195 · Read each completed survey once during discovery

F195-L · lead owns the worklist loop in bootstrap/assemble.sh, performance comparisons on retained F82 and F172 data and end-to-end evaluation. Reproduce repeated reads, retain the exact discovery order and final item checks, and count bytes separately from checker cost. F195-H · host owns an isolated extension of the assembly tests for multi-round discovery, shared dependencies, empty rows, cycles and failing reads. F195-B · bench designs an independent comparison using retained survey files. F195-N · native reviews the order and failure invariants. Both reviews are read only. No changes to checker inputs, registrations, theorem statements or trust settings.

## F196 · Check machine word decoding on both assembly paths

F196-L · lead owns separate trials of the word decoder, its validation and replay on retained executables. Check the ungrouped piece grammar against grouped output and require exact byte equality on valid input. F196-H · host owns an isolated copy of the piece fixture with malformed single and grouped inputs, including leading zeroes, embedded bytes, missing line endings and integer overflow. F196-N · native examines the specified machine word domain and existing tool requirements. F196-B · bench identifies the retained piece data and the cost of its current decoder. Both reviews are read only. No running build or proof inputs change.

## F197 · Test the fixed naming profile from an empty cache

F197-L · lead owns an isolated reference run from c9c00b509, including the published fixed projections, receiver changes, registration checks, survey discovery and program observer. Start without retained evaluations and use one checker at 2,304 MiB. Require the actual suite exit, every program selector and every verdict, and check the inventory and the exact failed-call history before recommending the setting. Keep the recovery and fixed-layout comparison separate. F197-N · native owns a separate read-only post-run verifier script outside the repository. F197-M · metrics checks the worker and resource gates, including their interaction with the ongoing bootstrap. F197-H · host reviews how to keep paths and verdict identities comparable. No edits to live trials or production code.

## F198 · Limit the checker in the reference suite

F198-L · lead owns the opt-in RATTLE_REFERENCE_ANTT_MIB setting for reference/tests/run.sh, the shared process argument helper for bootstrap/steps.sh, bootstrap job fixture dependencies, native comparisons and documentation. Apply one worker and the cap to the theorem, naming, MIR, assembly and verdict calls. Preserve smaller per-call limits and all existing step and evaluator limits. Refuse invalid input before scratch creation. F198-H · host owns a separate copy of tests/bootstrap_reference.py with harness tests for default and bounded runs, subprocess propagation, failures, malformed settings and the selected checker. F198-D · diagnostics audits exported function and environment handling read only. F198-N · native reviews checker compatibility and test isolation read only. The F197 driver retains its original external wrapper.

## F199 · Check the saved group plan against its leaves

F199-L · lead owns the optional group check in app/bootstrap_ranges.py, retained data comparisons and documentation. Check the exact ordered lists and unique registrations that a fresh contiguous dispatch of width one, two or four would generate. Preserve the existing leaf report without the option. Do not infer actual execution, cache misses, refusals or checker validity from source files. F199-H · host owns grouped fixtures and CLI cases in a separate copy of tests/test_bootstrap_ranges.py. F199-D · diagnostics reviews the dispatch invariants and repeat behavior. F199-M · metrics checks group statistics independently on the stationary F120 data. Both reviews are read only.

## F200 · Locate the boundary of discarded pattern captures

F200-L · lead owns an isolated set of additional main compiler and Rust probes, including the blanked attribute path, multiple range nodes, unvisited arms and nested match expressions. Add confirmed regression cases to the F164 suite and keep failures outside that change visible. F200-N · native reviews the fragment algorithm and contract implications of any additional fix. F200-D · diagnostics independently reviews the expected errors and grammar boundaries. Keep the installed compiler and active proof directories unchanged.

## F201 · Inspect patterns inside deferred items and function bodies

F201-L · lead owns a follow-up trial and regression cases for function declarations inside blocks. Reproduce the discarded nested function body after F200. Traverse only deferred, parsed syntax using the original token input and a bounded work list. Require progress, preserve opaque macro arguments, rebuild matching interfaces, compare repeated profile builds and rerun all affected checks. F201-N · native reviews the syntax reader, input slices, progress and intermediate proof bounds. F201-D · diagnostics reviews deeper valid and invalid cases. Both reviews are read only.

## F202 · Keep every stub in the omission check

F202-L · lead owns reference/stage0/stage0.sh, direct reproduction, retained data comparisons and documentation. Exercise a successful projection that silently omits a malformed stub and a successful evaluation with fewer paths than requested. Reject incomplete inputs before publishing the program. Keep the existing allowance for repeated paths, the no-stub case, generic callees and the checker's limits. F202-H · host owns extensions in a separate copy of tests/bootstrap_omissions.sh. F202-D · diagnostics checks the actual rendered forms and neighboring scripts read only. F202-M · metrics checks representative saved lists read only. Do not change any active or completed trial.

## F203 · Separate parser recovery from the range check

F203-L · lead owns a private comparison of F201 with the earlier F159 grammar trial. Test a deferred item containing a missing upper bound and a bare control-flow expression followed by a dot. Include parenthesized and complete controls, check both source modes, and distinguish failed parsing from a successful match. F203-D · diagnostics reviews expected Rust behavior and the boundary of this comparison. F203-N · native reviews the F159 proof inputs and build dependencies read only. Keep grammar and contract changes outside the public compiler.

## F204 · Compare a joined name table without printing it again

F204-L · lead owns app/bootstrap_join.py, retained comparisons and documentation. The F133 join passed checking but an extra normalization to print the complete core import refused at 2,816 MiB. Compare trusted, stationary two-part name tables with an existing whole normal form by streaming their printed bytes. Keep the checker, split decisions, build commands and budgets unchanged. Cover empty roots and children, repeated indexes, boundary-spanning markers, incomplete inputs and differing bytes. Report only counts, status and the digest on success. F204-H · host owns an isolated test suite in the workspace. F204-N · native reviews the rendering and comparison contract read only. F204-M · metrics independently inspects retained inputs and resource measurements read only. This check cannot replace normalization, type checking or the join theorem.

## F205 · Bound scratch space for the remaining grouping trials

F205-L · lead owns the isolated F188 recovery queue. The four completed trials passed reinspection. Before admitting the remaining twelve, replace the two idle schedulers with a queue that uses a fresh temporary copy of the seed for each run. Keep the original source and seed, every new request, result, log and call record. Compare all retained results again before accepting a run. Do not share writable checker caches or overlap the image measurements.

## F206 · Check the published process limit in a fresh reference suite

F206-L · lead owns the isolated Linux run from 55ab7c6af with RATTLE_REFERENCE_ANTT_MIB set directly to 2,304 MiB. Reuse the F197 release checker and configuration but start without cached evaluations, generated source or program results. Record the final arguments and observe each process without adding a worker or memory option. Check selectors, verdicts, program bytes, omitted cases, grouped plans and refusal history against the F197 results. Schedule separately from the image measurements. F206-N · native reviews the independent argument observer. F206-H · host reviews comparison coverage read only. No release or default changes.

## F207 · Test an opt-in intermediate retry for groups of four

F207-L · lead owns translation helpers, validation at the driver entry points, integration, retained comparisons and documentation. Keep the existing recovery path unless RATTLE_BOOTSTRAP_MIR_RETRY=pairs is explicitly selected with width four. A refusal from the process monitor can cause two fresh attempts in pairs and a further refusal can go to singletons. Do not enlarge the limit, consume a failed output or change the translation theorem. F207-H · host owns a separate extension of the Bash driver tests. F207-M · metrics owns a separate extension of the build evidence parser and its tests. F207-B · bench reviews retained measurements and the cost trade-off read only. F207-N · native reviews resumability and concurrency of the retry path read only. All proposals stay outside the checkout pending the F191 comparison.

## F208 · Check the intermediate retry structure

F208-L · lead owns app/bootstrap_ranges.py and documentation. Keep existing validation strict by default. Add an explicit check for a fresh width-four plan using pair retries. Derive the two expected child modules from each four-way refusal log. Reject orphan, missing, duplicate and reordered entries. F208-D · diagnostics owns a separate extension of the existing range tests. Only check stationary, trusted outputs and keep source validation separate from the number of checker executions.

## F209 · Reconcile MIR registrations after worker retries

F209-L · lead owns a reproduction and the minimal fix in the Stage 0 driver and MIR index reader, tests/bootstrap_mir_groups.py and tests/bootstrap_cuts.sh. Interrupt registration between the final module rename and the index lookup. Check whether a successful retry leaves the current build without an entry. Require one complete registration per planned step and result before the final progress marker. Preserve raw and rendered output validation, parallel dispatch and existing scalar behavior. F209-N · native reviews the registration timing and constraints read only. Keep the separate pair experiment isolated.

## F210 · Compare the two linked Stage 2 compilers

F210-L · lead owns the local F138 follow-up. Confirm the build IDs and digests of the image and compiler in each directory. Record the effective Rust flags as well as measured peaks. Test fresh contract production and consumption with each build and both cross-build directions. Keep the build identity check, checked logic and existing release profile intact. F210-B · bench reviews the measurement procedure and the conditions for another controlled comparison. Do not replace any installed compiler.

## F211 · Probe the cost of retrying near the limit

F211-L · lead owns a local lower-limit experiment on the F188 translation subset after the 3,072 MiB experiment. Measure pairs that may themselves have to split and compare the same inputs with direct individual recovery. Use an independent seed copy per trial, identical worker settings, full call traces and raw output comparisons. F211-M · metrics checks the protocol and the interpretation of partial runs read only. No change to the default.

## F212 · Test a narrower image build only if the elaborator leads

F212-L · lead owns a conditional follow-up in a clean directory with the F138 inputs. If the ThinLTO arm puts the peak back in antt-elab, increase its codegen units from 16 to 32 alone. Keep a single Cargo job and the existing arithmetic settings. Repeat with another clean target if the highest rustc RSS falls at least 5% relative to thin16. Require byte agreement and check both the same-image and different-image behavior for any candidate before recommending it. The 5% threshold is an experiment selection rule, not a new user-facing requirement or default.

## F213 · Name a missing inclusive upper bound in a macro capture

F213-L · lead owns an isolated diagnostic trial on the F201 matcher. Distinguish the recognized absent upper bound from other unsupported syntax. Keep matcher acceptance, fragment selection, read boundaries, contract checks and opaque tokens unchanged. Only narrow an invocation location when the diagnostic can be tied to the original source without guessing through an expansion. Compare both input modes, nested and forwarded captures, Unicode and unrelated rejections. F213-D · diagnostics maps the main compiler's error and span propagation read only. F213-N · native checks which action inputs must change and where a new error variant could affect proofs. F213-H · host reviews the 312-case expectations for a specific message and proposes extra examples in a separate workspace copy. Keep the experiment out of the installed compiler and public sources until it is checked.

## F214 · Check saved program pieces without loading the executable

F214-L · lead owns app/bootstrap_pieces.py, documentation and comparisons with stationary Stage 1 and reference outputs. The earlier post-run verifier failed on legal group logs and read each piece into memory. Stream the numbered raw inputs and compare every decoded word to the supplied program, including EOF. Keep the command read only and omit paths, words and diagnostics from its JSON. F214-H · host owns a separate test file. F214-N · native checks the word format, group artifacts and compatibility boundary read only. F214-M · metrics checks the resource measurement method and retained file coverage read only. Do not run the program, alter the assembler or substitute the comparison for a checker verdict.

## F215 · Locate the largest allocation phase in the image elaborator build

F215-L · lead owns a local replay harness and resource guards. Use the measured thin16 inputs, the pinned compiler, one job and a separate output directory. Collect compiler phase statistics and compare the resulting elaborator library with the saved one before testing a single build variable. F215-M · metrics examines compiler and allocator controls for the peak read only. F215-N · native checks how to reproduce the Cargo invocation and jobserver settings without writing any shared build outputs. F215-B · bench examines the existing evidence for any change that could reduce both Rust build peaks without weakening checks. No new defaults or claim about proof compatibility from an unlinked library.

## F216 · Measure the core finish below the reference setting

F216-L · lead owns a bounded local comparison using the retained F183b inputs. Replay the heaviest import and finish projections at 2,176 MiB per checker. If a finish reaches the monitor, try the existing five projections on that expression, check every generated module and compare the reconstructed result. Retain the original checker failure. Record memory peaks and CPU separately from other queues. Do not treat a targeted replay as a full suite or introduce another public driver setting. F216-N · native reviews how to isolate the selected step, inputs and cache and distinguish a fresh normalization from a retained value.

## F217 · Check five saved projections against a whole Named result

F217-L · lead owns app/bootstrap_join.py, docs and comparisons, extending the two-file check only on explicit request. Compare the header and four trie parts in order with bounded reads, preserving an empty root list, both child holes and the original indexes. F217-H · host owns separate tests for the new mode. F217-D · diagnostics checks real record suffixes and the boundaries of the serialized tree. F217-M · metrics checks which saved results have matching whole controls, including which control inputs differ. Keep comparisons read only. Never substitute raw agreement for checking modules.

## F218 · Exercise the complete reference suite with quartered finishes

F218-L · lead owns an isolated fixed-quarters driver prototype and the Linux reference run. Keep import rounds and use a header and four parts from the start for both large imports and large finishes. Check every part, read the verified count from the header and preserve all worker limits and checks. Give the layout its own restart witnesses and reject mixed histories before cleanup. Use 2,176 MiB per checker, a fresh evaluation cache and no prior suite output. Retain caller-visible failures and compare with the two 2,304 MiB runs. A failed trial is evidence only.

F218-H · host owns a separate tests/bootstrap_rounds.sh candidate for the new mode, including interruption, malformed counts, layout changes and recovery. F218-D · diagnostics reviews the restart rules and surviving raw files read only. F218-M · metrics owns an independent app/bootstrap_ranges.py and tests/test_bootstrap_ranges.py candidate that checks the new complete join and rejects mixed layouts. F218-N · native reviews the fresh-suite call inventory, checker and verdict comparisons read only. F218-B · bench owns a separate bootstrap_jobs.py candidate for the outer entry point and preflight. All candidate files stay in an isolated workspace until evidence supports integration. No changes to default behavior.

F218-B also owns isolated updates to tests/bootstrap_batches.sh and tests/bootstrap_replay.sh to follow the five imports during retained batch planning. Preserve whole and half layouts, reject duplicate, mixed or incomplete imports and ignore unrelated files.

## F219 · Check listing options before replacing prior work

F219-L · lead owns rattle/bootstrap/recheck/listing.sh and docs. The listing entry point removes the saved listing work, cache and generated source directory before Stage 0 validates its split, grouping and assembly settings. Reuse the current validators before cleanup. Preserve the existing worker selection, successful listing arguments and checks. F219-H · host owns an isolated tests/bootstrap_recheck.py candidate using temporary directories and substitute tools. Require failed preflight to preserve prior artifacts, skip both replacement commands and retain the exact diagnostics. F219-B · bench checks coverage and the relationship to the outer bootstrap and job flags read only. No compiler theorem or checker changes.

## F213 follow-up · Project the specific macro range diagnostic

F213-L · lead owns integration/adapters/compiler_diagnostics.py, the corresponding tests and integration/DIAGNOSTICS.md. Keep v1 unchanged. Recognize only the new exact missing-bound heading as parse, leave no-match and generic unsupported input in other, and compare the one-based locations from both compiler modes for every refusal in the expanded matrix. Keep files and source text out of the projection. F213-D · diagnostics reviews neighboring headings and real-message projection requirements read only. Integrate with the compiler only after the scheduled proof checks.

## F220 · Run the expansion crate's own tests with a local compiler

F220-L · lead owns tests/native_syntax.sh and documentation. Add an explicit expansion selection that compiles compiler/syntax/expand:expansion and its expansion_tests crate with the existing baseline harness. Keep default, all and short scoped to the parser. Validate test names against the selected crate, use the original runner protocol and require a complete ordinary test list. Compare the current compiler and the diagnostic candidate in separate temporary directories. This exercises the test executable only. F220-H · host owns an independent tests/test_native_syntax.py candidate covering test-list provenance, actual crate and harness names, selection, failure propagation and unknown arguments. F220-N · native checks the build graph and protocol read only.

## F221 · Preserve an expensive build when the requested compiler cannot survive cleanup

F221-L · lead owns rattle/bootstrap.sh, tests/bootstrap_jobs.py, tests/bootstrap_graph.py, documentation and integration. Supplying build/stage5/rattle as the compiler can remove that file before the first use. GNU realpath can also resolve a missing final component. Reject a missing, empty, non-executable, non-regular or doomed compiler before cleanup. Preserve valid relative paths, symlinks to usable files, the existing compiler shortcut, graph and settings diagnostics and the reference route without a compiler. F221-H · host owns separate temporary tests of the real driver with substitute build functions and no real outputs. F221-N · native reviews path resolution and cleanup edge cases read only. F221-B · bench checks what stage outputs may be removed and how to preserve the F218 candidate fixture changes read only. No change to the trust placed in a supplied compiler.

## F222 · Isolate a late assembly group under a checker allowance

F222-L · lead owns rattle/bootstrap/piece-groups.sh, tests/bootstrap_piece_replay.sh, docs and the local Stage 1 measurements. The largest sampled AnTT child during resumed Stage 1 overlaps late piece generation. The existing replay can only start at zero with 4 GiB. Add a single aligned group option and an explicit process size to reproduce the pressure on retained input. Keep the production path starting at zero, the Counts and byte comparisons, full failure reporting and existing default. Record selected group coverage separately from a full build. Use isolated copies and monitor actual checker calls.

F222-H · host owns an isolated candidate for tests/bootstrap_piece_replay.py. Check explicit and default limits, invalid or unaligned inputs, final partial groups, caller-visible errors, original files and coverage. F222-N · native maps the replay cache and group semantics read only. F222-B · bench checks how to preserve production callers and shell error propagation. F222-M · metrics reviews which F120 groups overlap the sampled peak and how to interpret replay data. Do not modify retained builds or run a second bootstrap.

## F223 · Compare the original single-piece evaluator on the same retained layout

F223-L · lead owns an isolated conditional Stage 1 trial. If the selected group reaches the checker monitor under the smaller setting, replay the individual piece expressions from the assembler with the same limit and retained dependencies. Check Target, Compiled, Count and all successful outputs. Compare any surviving partitions to the corresponding F120 pieces. Preserve every refusal and keep original work and public defaults unchanged. F223-B · bench reviews the boundary between direct pieces and an outer list of one piece. F223-N · native examines which failures, if any, could justify narrower retries without changing proof or evaluation budgets. Do not infer a full build result from selected groups.

## F224 · Recover a refused assembly group using the original piece evaluator

F224-L · lead owns the isolated assembly-limits.sh and piece-groups.sh candidates, driver fixtures and integration. F222 found a process refusal on pieces 36 through 39 at 2,304 MiB. Try an explicit auto selection for groups of four with a serial fallback to the original piece function. Keep numeric settings and the default unchanged. Preserve the first diagnostic, require exit 3 plus the current process monitor message, discard incomplete output and keep all limits. A failing piece or unexpected group result stops assembly. Test on copied F120 inputs before considering publication.

F224-H · host owns an isolated tests/bootstrap_pieces.py candidate. Verify order, control cases, caps, registration and failure propagation. F224-B · bench reviews script contracts and the single-item tail. F224-N · native reviews the proof boundary and a targeted real-checker replay. Never modify the retained stage or checker settings to make a trial pass.

## F225 · Measure complete assembly with the retry policy

F225-L · lead owns the isolated Linux harness and audit. Reassemble a fresh copy of the F206 suite input with the published worker, the same checker, a copied dependency cache and a smaller process allowance. Verify all program selectors, piece bytes and executable against the retained control. Separate any refusal outside the group step from a successful recovery. Leave the original suite, defaults and proof budgets intact.

F225-N · native independently reviews the harness and output boundaries. F225-B · bench reviews the process allowance and control selection. Acceptance and risk review the staged evidence.

## F226 · Reassemble the complete retained Stage 1 under 2,304 MiB per checker

F226-L · lead owns isolated execution, guards, trace collection and validation. Use the F120 project, source, statics, mounts and copied cache, with no saved raw results or executable in the scratch work directory. Test the published auto setting through the current assembler and worker. Preserve the checker, theorem inputs, step and value limits. Compare every piece and the final executable. No new cold-start or later-stage claim.

F226-N · native reviews input scope, call coverage and expected output checks. F226-M · metrics reviews peak and retry attribution, including concurrent survey workers. F226-H · host checks repeatable Linux validation coverage. No changes to the retained build.

## F227 · Investigate the largest remaining core import projection

F227-L · lead owns targeted experiments outside the tree and integration. Replay the F218 high-water projection FourthImported_core at 2,048 MiB with fresh target modules. If it reaches the process limit, test left_table and right_table of this same fourth_part, verify reconstruction with join_table and check the surrounding join_parts. Compare complete raw bytes with the F183b fourth projection and verify the original F14 whole import. Measure before proposing a scheduling change. Keep all failure, check and process boundaries.

F227-N · native owns a local-only candidate for a composition lemma and checking instructions. F227-H · host owns an isolated 11-piece regression extension for the real worker's capped retry path discovered in F226. F227-B · bench reviews the representativeness of the projection comparison. All shared tree edits stay with lead.

## F226 follow-up · Bound survey requests before final assembly

F226-L · retain the 900-request refusal and its serial retry. Start the same complete assembly from a separate copy with the existing 300-request survey size. Keep the layout settings, checker and 2,304 MiB cap unchanged. Reconstruct round membership independently and compare the final sorted inputs even when batch names differ.

## F228 · Check Stage 0 split equalities in the native regression job

F228-L · lead owns an isolated clean Linux checkout and the native workflow change. Regenerate bootstrap mounts, check Split with a fresh cache using the matching AnTT binary, then repeat on a local negative control with the wrong fourth projection. Check the candidate composition before publication. Keep host fixtures distinct from native proof checks. F228-N · native reviews required paths and possible missing mounts. F228-M · metrics reviews the bounded verification procedure.

## F229 · Test the six-part import in a fresh reference run

F229-L · lead owns the isolated Linux candidate and the evidence. Use F218's quartered finish and the F227 split of the last import projection on both large crates. Keep the original arguments, failure lists, checker budgets and mandatory joins. Use empty project and checker caches and a dedicated work directory at 2,048 MiB per worker. No new production mode until independent correctness, restart and failure controls pass.

F229-N · native audits checks and generated terms. F229-M · metrics reviews resource accounting. F229-H · host designs independent negative fixtures. Keep the F218 comparison and F226 assembly separate.

## F230 · Make assembly retries visible in Stage 1 evidence

F230-L · lead owns app/bootstrap_evidence.py and the schema description. F224 introduced a retry message that schema 3 cannot distinguish from a run without assembly recovery. Add opt-in --piece-events selecting schema 4 with the existing memory counters and piece_groups. Count complete, aligned messages only after the MIR plan and an in-range piece count in the same Stage 1 attempt. Keep schemas 1–3 unchanged. This counts visible announcements and cannot establish that recovery succeeded.

F230-H · host owns an isolated test_bootstrap_evidence.py candidate. F230-M · metrics checks accounting against the real fixture and retained logs. F230-B · bench reviews malformed or truncated lines, restart scope and CLI compatibility. Lead integrates and tests on Linux and Windows.

## F231 · Compare a six-part table directly with a trusted whole

F231-L · lead owns app/bootstrap_join.py, Linux resource tests and integration. The two F227 comparisons depend on a retained fourth part. Provide compare_six and --six with a whole, header, first, second, third, left fourth and right fourth in that order. Stream directly without writing a missing fourth or reading the whole table into memory. Keep the original framing, hole, index, file and digest checks. Reuse the F229 core and std imports after they are stationary.

F231-H · host owns an isolated extension to test_bootstrap_parts.py. F231-N · native reviews the reconstruction against the existing projections and join_six. F231-M · metrics checks the resource controls. Compare all three CLI layouts and report malformed records without inputs or paths.

## F232 · Give maintainers a tested memory guide

F232-L · lead owns the README entry, memory guide and unreleased changelog. Distinguish the older resumed bootstrap, the retained assembly comparison, fresh reference programs and verdicts, native split checks and local compiler tests. Include commands and failure boundaries. Do not substitute a per-process setting for a machine requirement. F232-D · diagnostics reviews documented main compiler and reference changes against the public fixtures since F67. F232-M · metrics checks comparable limits and guardrails.

## F233 · Check survey coverage after changing the batch size

F233-L · lead owns app/bootstrap_survey.py, integration and real retained-work comparisons. Given a stationary trusted assembly directory, reconstruct each new sorted request list from the prior .lines files and check the numbered batches, final seen and absence of leftover rounds. Digest the round requests and response rows independent of batch boundaries. Do not run a checker, edit the work tree or claim the raw rows were proved. Exercise the two different batch sizes and the interrupted run from F226.

F233-H · host owns isolated tests for the offline verifier. F233-B · bench reviews byte ordering, suffixes and bounded traversal. F233-M · metrics checks independent validation of the F226-only raw projections. Lead coordinates Linux and Windows checks before staging.

## F234 · Isolate the first large import projection

F234-L · lead owns the controlled Linux experiment and evidence. The largest successful core import in the F229 trial so far is FirstImported_core. Check this projection alone at 1,920 MiB. If refused, keep the limit fixed and try splitting the even child while preserving the root and failure metadata. Use fresh target modules and a copied dependency cache. Test both joins and compare bytes with the F218 control. No production schedule change or full-suite claim.

F234-N · native owns a local AnTT composition candidate and proposed negative control. F234-H · host independently reviews reconstruction of the raw first projection, including empty roots. F234-B · bench checks workload scope and memory attribution. Lead integrates only validated public work.

## F235 · Check the seven-part reconstruction directly

F235-L · lead owns app/bootstrap_join.py, real comparisons and integration. Compare the original F14 core import with the F234 head and tail plus the F229 header, second, third and both fourth projections after checking their common input. Reject incompatible counts and settings, missing ancestors and occupied placeholders. Preserve all existing interfaces. No new production driver mode.

F235-H · host owns isolated fixtures for the new seven-part comparison. F235-N · native reviews proof coverage and prerequisites for comparing the trials. Keep the F229 six-part reference run separate.

## F236 · Measure all large core import parts together

F236-L · lead owns isolated replay and raw comparisons. After F234 the third part and the left side of the fourth still had F229 peaks above 1,920 MiB. The second was close to that setting. Run a complete import schedule under that single checker allowance on retained syntax dependencies. Recheck all projections and joins. Preserve the first trial's control failures. This is an isolated core import, with no driver mode or end-to-end claim.

F236-N · native owns a local composition candidate for splitting these subtrees with explicit proofs. F236-H · host designs a local comparison of the intermediates against earlier projections. F236-M · metrics reviews memory and cache scope. Lead will integrate validated evidence separately from F229 and F234.

## F237 · Compare the ten projections without retained intermediates

F237-L · lead owns the streaming reader, integration and real-data validation. F236 can be checked in stages with saved intermediate results from F218 and F229. Add a direct comparison from the measured ten files to the F14 whole table. Keep the six- and seven-part readers compatible, including missing-root and index checks. No driver change.

F237-H · host owns isolated coverage for empty ancestors, malformed projections, nested reconstruction and argument order. F237-N · native checks the order of substitutions against join_ten. F237-B · bench reviews the direct comparison and memory boundary.

## F238 · Check the retained std import after its rounds

F238-L · lead owns the isolated ten-part replay at 1,920 MiB from the F229 dependency prefix through Round3_std. Preserve import_from_rounds and all 81 direct dependencies. Require the original count of 19,509 and compare every intermediate and the full import. Keep import rounds outside the measurement. F238-M · metrics verifies comparability with F229 and F236. F238-N · native checks input membership and join assumptions. No change to the production schedule.

## F239 · Integrate the ten-part import schedule

Revision 1, based on 043231e9c. F239-L (lead) owns stage0.sh, group-ends.sh, integration, audit and resource limits. Use fixed-ten only on opt-in, preserve rounds, finishes, small imports and legacy modes. Require preflight rejection of mixed layouts, successful restart and fresh reference output comparisons where capacity permits. Keep source bootstrap claims separate.

F239-N (native) owns split-names.sh. Use the exact F236 and F238 projections, preserve every input, validate and check ten leaves then six joins. F239-H (host) owns tests/bootstrap_rounds.sh and tests/bootstrap_jobs.py. Test exact expressions and order, argument handling, restart, linked and stale outputs and unchanged legacy paths. F239-M (metrics) checks disk and checker constraints from earlier trial scripts. F239-B (bench) independently checks the inventory of generated names and restart conflicts. F239-A (acceptance) and F239-R (risk) review the integrated candidate separately.

## F240 · Run an uninterrupted source bootstrap with finer imports

Revision 1. Lead owns an isolated Linux checkout of the F239 candidate, fresh Cargo targets and prover cache, a host disk guard and the five-stage run. Target 2,560 MiB per Stage 1 checker with fixed-ten, four-way MIR, auto piece recovery and 300-request surveys. Require an unbroken driver log, matching omissions, Stage 4 and 5 comparisons, installed-copy checks within the disposable tree and compiler tests. Record interruptions as such. Preserve prior installations. Metrics and native independently review resource observations and invocation boundaries. Acceptance and risk review the evidence before publication.

## F241 · Compare saved name tables across split layouts

Revision 1. Lead owns app/bootstrap_tables.py, reading two stationary directories for the same Imported_NAME or Crate_NAME. Compare canonical byte streams directly with no whole-table temporary file. Reuse the existing join reader and recognize only one complete layout per side from the supported raw names. Return the schema, status, size, digest and two part counts. Do not claim provenance, type checking or completion of a build.

F241-H (host) owns tests/test_bootstrap_tables.py. Exercise all supported layouts, both directions, uneven chunk boundaries, inconsistent indexes, missing and mixed parts, invalid target names, links, CLI status and no writes. F241-B (bench) independently checks real layout membership and memory bounds. Lead compares stopped F194, F229 and F239 workloads as available. Acceptance and risk review the integrated tree separately.

## F242 · Report a bootstrap driver terminated by a signal

Revision 1. Lead owns app/bootstrap_evidence.py, CLI documentation and integration. Preserve the 0–255 exit-code contract. Accept one explicit Linux driver signal, without an exit code, and report failed status without checking build artifacts. Never infer a signal from a shell status. Retain partial progress and optional memory counters. Host owns tests/test_bootstrap_evidence.py coverage for boundaries, conflicting flags, stale artifacts, truncation, malformed logs and restart checks. Metrics independently checks the clock gap and termination evidence from the local run. Acceptance and risk review the integrated result before publication.

## F243 · Replay a small crate with a large naming peak

Revision 1. Lead owns an isolated replay of the F240 compiler input at Crate_mir. Match the existing raw bytes at 2,560 MiB, try the direct call at 1,920 MiB and compare a separate round-based import and finish at the same lower allowance. Use copies of the dependency prefix with no cached target, check every new module and preserve failures. Bench reviews measurement scope and native reviews the decomposition. Acceptance and risk review the evidence before publication. Leave the production schedule unchanged.

## F244 · Recover a refused small naming step in fixed-ten

Revision 1. Lead owns stage0.sh, split-names.sh, documentation and native comparison. In fixed-ten only, keep the ordinary small-crate attempt. A non-first small crate may retry only after exit 3 with the current process-memory diagnostic. Recompute rounds, a whole Brought_NAME import and a whole Finish_NAME result. Check before publishing Crate_NAME, with unchanged checker settings. No recursive retry or layout change. F243 demonstrated the separate transformations. Host owns tests/bootstrap_rounds.sh for refusal, success, restart and negative controls. Native reviews the recovery and restart boundary. Bench reviews native measurements. Acceptance and risk independently audit before publication.

## F245 · Fresh source run after small-crate recovery

Revision 1. Lead owns the isolated source build from 8e2e92f4a. Use new build and project caches, two reference jobs, 2,560 MiB per checker, fixed-ten, four-wide MIR, small surveys and automatic piece retries. Verify all Git input hashes and modes, preserve the old compiler, guard storage and sample the process group. F245-N (native) independently checks the invocation, workload and end conditions against F240 and F194. F245-M (metrics) checks the memory, disk and clock controls and compares the final samples. Report any interruption with the actual stage and exit. A pass requires driver exit zero, matched omissions and work inventories, equal Stage 4 and 5 outputs, installed copy comparison and native tests.

## F246 · Distinguish small naming retries in evidence

Revision 1. Lead owns app/bootstrap_evidence.py, documentation and integration. Provide an opt-in --small-events option, including the existing piece, translation and split counters plus small_crates. Count exact driver annotations only within the corresponding named crate before MIR planning. Never count stale, partial, mismatched or duplicate messages for the same announcement. Preserve previous output schemas and status semantics when absent. F246-H (host) owns a separate tests/test_bootstrap_small.py for positive and negative controls, signals, interrupted logs and CLI/API validation. F246-B (bench) checks the reporting boundary and compatibility using the retained evidence. F246-A (acceptance) and F246-R (risk) review the integrated tree independently.

## F247 · Verify the effective survey batch plan

Revision 1. Lead owns app/bootstrap_survey.py, documentation, integration and read-only checks of saved work. Optionally accept both jobs and batch_limit and verify every request file against the per-round split in assemble.sh. Preserve schema 1 and its batch-independent digest by default. F247-H (host) owns tests/test_bootstrap_survey_plan.py, including reordered boundaries, limits and invalid combinations. F247-B (bench) independently checks shell arithmetic, the documented settings and historical controls. F247-A (acceptance) and F247-R (risk) independently review the resulting tree. No changes to the running build or the schedule.

## F248 · Classify slice errors from the main type checker

Revision 1. Lead owns integration/adapters/compiler_diagnostics.py, integration/DIAGNOSTICS.md and integration checks. Map only the complete HasNoElements, UnsizedPattern and UnborrowedSlice headings to type. Keep unknown and neighboring errors in their original categories. F248-E (exchange) owns regression cases in integration/tests/test_compiler_diagnostics.py for mixed fixtures, near misses and CLI privacy. F248-D (diagnostics) owns tests/native_slices.sh for valid and rejected source controls in both file modes. Check the installed compiler before changing the reader, then recheck the full diagnostic inventory. F248-A (acceptance) and F248-R (risk) independently review the result. No changes to v1 structure, proofs, the compiler or its outputs.

## F249 · Check one raw survey answer per request

Revision 1. Lead owns app/bootstrap_survey.py, documentation, Linux trials and integration. The coverage reader accepts an empty batch response if it contributes no further requests. In an optional --raw-results mode, check the retained AnTT list syntax, match each non-runtime request to the corresponding result, and compare all projected rows exactly. Keep the previous schemas and digest by default. F249-H (host) owns tests/test_bootstrap_survey_raw.py for underfilled, reordered, damaged and unrelated answers, exact projections, CLI privacy and compatibility. F249-N (native) checks the format against Survey.antt and the assembler. F249-B (bench) checks the resource and evidence boundaries. F249-A (acceptance) and F249-R (risk) independently review the integrated changes. No checker, source language, driver or proof changes.

## F250 · Verify the first compiler produced during F245

Revision 1. Lead compares the stationary Stage 1 work with the old inputs and the actual dispatch. Separate the partial benchmark from the F245 driver verdict. F245-N (native) checks the typeck and prefix comparisons, groups, raw projections and omission evidence. F245-M (metrics) checks the phase samples, memory refusals and clock continuity. F250-A (acceptance) and F250-R (risk) review the integrated documentation independently. Require the Stage 2 marker and completed inventory checks. Do not change the running driver or use any later stage to infer a missing Stage 1 check.
