# Open verification and measurement gaps

These are limits of existing evidence. Revisit a row when the underlying toolchain or test changes.

| Area | Observed boundary | What would close the gap |
| --- | --- | --- |
| Bootstrap planning | [F9](../audits/F9.md) measured a lower planner peak with matched caches. [F14](../audits/F14.md) also measured a larger import process. | Compare complete, uninterrupted runs on the same revision with stage timings, peak process and cgroup measurements, checked omissions and equal final trees. A resumed build needs a separate record. |
| Rust image memory | [F29](../audits/F29.md) reduced the largest crate peak while the observed build took longer. [F49](../audits/F49.md) concerns the standalone checker. | Repeat paired image builds, control competing load, compare lock files, generated inputs, final image and linked behavior, then evaluate the resource tradeoff. |
| Compiler proof coverage | [F12](../audits/F12.md) completed the single-worker proof terms theorem after a resource interruption. That leaves the full target and compiler verdict separate. | Run the unfiltered proof-enabled targets under measured limits, distinguish cached actions and retain each target's status. See [worker settings](REGRESSION_TESTS.md#limiting-workers-inside-bazel-proof-actions). |
| Contract diagnostics | [F9](../audits/F9.md) can name a missing recorded crate. Untracked theorems lack that evidence. | Require reliable dependency metadata before naming a crate in this case. Keep the original failed check and test with complete, missing and duplicate inputs. |
| Proof exchange | The [v1 profile](../integration/COMPATIBILITY.md) handles a single standalone term. The [generated proof change](learning/FORMAL_VERIFICATION.md) needed coordinated edits. | Define and test any broader edit permissions, input digests and verification procedure before exchanging a new class of repair. Preserve refusal controls. |

A proposed fix should identify the failing input and a command that could disprove the claim. Record results in [audits](../audits/) and link the next maintenance step from the [roadmap](COMPILER_ROADMAP.md).
