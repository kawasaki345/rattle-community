# Open verification and measurement gaps

These are limits of existing evidence. Revisit a row when the underlying toolchain or test changes.

| Area | Observed boundary | What would close the gap |
| --- | --- | --- |
| Bootstrap planning | [F9](../audits/F9.md) measured a lower planner peak with matched caches. [F14](../audits/F14.md) also measured a larger import process. | Compare complete, uninterrupted runs on the same revision with stage timings, peak process and cgroup measurements, checked omissions and equal final trees. [F194](../audits/F194.md) reached equal trees after one restart at 3,072 MiB per Stage 1 checker. An uninterrupted run is still needed. |
| Rust image memory | [F57 and F76](../audits/F57.md) lowered the largest observed rustc peak with trimming and one job. The final link used more memory and the proof build ID changed. [F49](../audits/F49.md) concerns the standalone checker. | The [F194](../audits/F194.md) Stage 2 observation used a different revision. Test the [opt-in split](REGRESSION_TESTS.md#splitting-code-generation-for-the-stage-2-elaborator) on current sources with matched host load, isolated caches and separate proof outputs. [F210](../audits/F210.md) found that ThinLTO shifted the peak to the elaborator on matched historical inputs. Compare all stages on current sources before changing defaults. |
| Compiler proof coverage | [F69](../audits/F69.md) passed the full proof terms test with one worker on [F12](../audits/F12.md) inputs. The theorem matched the earlier direct replay. | Measure the separate compiler verdict and affected targets on newer sources. Retain action logs to distinguish cache hits. See [worker settings](REGRESSION_TESTS.md#limiting-workers-inside-bazel-proof-actions). |
| Contract diagnostics | [F9](../audits/F9.md) can name a missing recorded crate. Untracked theorems lack that evidence. | Require reliable dependency metadata before naming a crate in this case. Keep the original failed check and test with complete, missing and duplicate inputs. |
| Proof exchange | The [v1 profile](../integration/COMPATIBILITY.md) handles a single standalone term. The [generated proof change](learning/FORMAL_VERIFICATION.md) needed coordinated edits. | Define and test any broader edit permissions, input digests and verification procedure before exchanging a new class of repair. Preserve refusal controls. |

A proposed fix should identify the failing input and a command that could disprove the claim. Record results in [audits](../audits/) and link the next maintenance step from the [roadmap](COMPILER_ROADMAP.md).
