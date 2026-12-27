# Upstream and community snapshot

On 2026-12-23 the public fork started at [3237c1496](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56). The [original README](https://github.com/anthropics/rattle) describes an unmaintained research preview. Preserve the root LICENSE, NOTICE and component-specific terms. Keep the owner fork as origin. Compare future changes with `git fetch upstream main` and `git log --left-right --oneline HEAD...upstream/main` before merging. Never overwrite local work to sync.

GitHub's compare API reported the following main-branch snapshots. Counts drift and the API file list can be truncated. These are samples of commits and file contents, not assessments of whole distributions.

| Fork | Ahead / behind | Observed work and possible collaboration |
| --- | --- | --- |
| [openrattleorg/rattle](https://github.com/openrattleorg/rattle) | 3225 / 0 | macOS AnTT builds, cache isolation and CI. Compare platform tests before adding a port. |
| [chigwell/rattlex](https://github.com/chigwell/rattlex) | 50 / 0 | Source installers and Linux release automation. Review packaging only after reproducing local builds. |
| [rattlelang/rattle](https://github.com/rattlelang/rattle) | 30 / 0 | AnTT verdict and unfinished-proof reporting across platforms. Compare diagnostics fixtures. |

All three copies of antt/bench/cross/summarize.py matched the upstream blob 58ef766c1e7a5b7062fe46c29823c7c91313104a. The dependency walker in OpenRattle and rattlelang still marked nodes before descending without distinguishing active nodes. The same path in rattlex was unavailable at inspection. No uniqueness claim follows from this sample.

[Issue 1716](https://github.com/anthropics/rattle/issues/1716) is reproduced in tests/test_summary.py. Never infer a main compiler defect from [reference-only limitations](../rattle/reference/README.md#known-faults).

The [F9 native tests](../audits/F9.md) reproduced [issue 1712](https://github.com/anthropics/rattle/issues/1712). For F23 we integrated richard's [tuple and record macro checks](https://github.com/lephus/rattle/commit/477dbffa4d4d03b9062b3dd8aa5c7e4d5d19f9a3) from [issue 1666](https://github.com/anthropics/rattle/issues/1666) and [value pattern checks](https://github.com/lephus/rattle/commit/3dc74ea11fc6e9771baed2d5a6fa1b797953266b). We combined the two pattern scans, corrected a false refusal for numbered fields inside nested patterns and included large generated modules in the diagnostic lookup. See the [remaining limitations](../rattle/docs/THREAT_MODEL_DETAILS.md#contracts-that-mislead).

The explicit `expr_2021` matcher in F50 adapts [noler-projects' Open Rattle change](https://github.com/openrattleorg/rattle/pull/1572) at `ef99a2b13011036758b7e56f9042942e0857a675`. We retained the existing fragment boundary and passed the restriction directly to it. The broader edition policy in that change remains out of scope. Compare the [Rust macro reference](https://doc.rust-lang.org/reference/macros-by-example.html#metavariables) and [current dialect limits](../rattle/tests/dialect/README.md#older-editions).
