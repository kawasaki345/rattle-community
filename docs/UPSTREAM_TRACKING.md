# Upstream and community snapshot

On 2026-12-23 the public fork started at [3237c1496](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56). The [original README](https://github.com/anthropics/rattle) describes an unmaintained research preview. Preserve the root LICENSE, NOTICE and component-specific terms. Keep the owner fork as origin. Compare future changes with `git fetch upstream main` and `git log --left-right --oneline HEAD...upstream/main` before merging. Never overwrite local work to sync.

GitHub's compare API reported the following main-branch snapshots. Counts drift and the API file list can be truncated. These are samples of commits and file contents, not assessments of whole distributions.

| Fork | Ahead / behind | Observed work and possible collaboration |
| --- | --- | --- |
| [openrattleorg/rattle](https://github.com/openrattleorg/rattle) | 3225 / 0 | macOS AnTT builds, cache isolation and CI. Compare platform tests before adding a port. |
| [chigwell/rattlex](https://github.com/chigwell/rattlex) | 50 / 0 | Source installers and Linux release automation. Review packaging only after reproducing local builds. |
| [rattlelang/rattle](https://github.com/rattlelang/rattle) | 30 / 0 | AnTT verdict and unfinished-proof reporting across platforms. Compare diagnostics fixtures. |

All three copies of antt/bench/cross/summarize.py matched the upstream blob 58ef766c1e7a5b7062fe46c29823c7c91313104a. The dependency walker in OpenRattle and rattlelang still marked nodes before descending without distinguishing active nodes. The same path in rattlex was unavailable at inspection. No uniqueness claim follows from this sample.

[Issue 1716](https://github.com/anthropics/rattle/issues/1716) is reproduced in tests/test_summary.py. [Issue 1712](https://github.com/anthropics/rattle/issues/1712) is an unverified lead on contract patterns. Reproduce with a trusted, proof-enabled compiler before proposing a change. Never infer a main compiler defect from [reference-only limitations](../rattle/reference/README.md#known-faults).
