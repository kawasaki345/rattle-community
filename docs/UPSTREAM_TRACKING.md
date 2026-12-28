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

The [F123 attribute fix](../audits/F123.md) adapts mcaxtr's [Open Rattle PR 345](https://github.com/openrattleorg/rattle/pull/345) for [Anthropic issue 145](https://github.com/anthropics/rattle/issues/145) and [Open Rattle issue 101](https://github.com/openrattleorg/rattle/issues/101). We used the production changes from [fe39d2571](https://github.com/openrattleorg/rattle/commit/fe39d25710c9c11ef69fb0f2aac5ea793680e3c6), merged as [8b0fd8d58](https://github.com/openrattleorg/rattle/commit/8b0fd8d58f303a13a8218cbda42e53bbbe280630). This fork adds main compiler object tests in both file modes and checks the affected proof actions separately.

The [constant cycle checks](../audits/F131.md) adapt expression traversal and examples from AlxcBTW's [Open Rattle PR 1054](https://github.com/openrattleorg/rattle/pull/1054), revision [71b3833a3](https://github.com/openrattleorg/rattle/commit/71b3833a3c86f694656e9649908e11dbc2506c4b), merged as [d5d20a04b](https://github.com/openrattleorg/rattle/commit/d5d20a04bafdc47d476e7a24b4c5c8feb1ddcd23). This addresses the expression cases of [Anthropic issue 87](https://github.com/anthropics/rattle/issues/87). The broader walk through type and generic arguments is deferred. A path like `RATE` in `width::<RATE>()` can refer to a type even when a constant of that name exists.
