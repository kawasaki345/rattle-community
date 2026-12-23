# Progress

2026-12-23 · F1 · community/foundation · upstream 3237c1496bb7566637d2bacf51c67d8c984d4e56

The public fork initially matches upstream. Windows requires a sparse working tree. Native AnTT, Bazel, Rust and Rattle were unavailable in the inspected environment. No compiler bootstrap or proof result is claimed. F1 covers host tools and file compatibility.

## F1 integration

[Independent review and test record](../audits/F1.md) covers the staged implementation. Both reviewers passed the prototype. No review rework. Windows and WSL each passed 23 tests. Linux passed another five bootstrap graph checks and the AnTT scheduler self-test. See [handoff](AGENT_HANDOFF.md) for baseline failures, environment limits and next commands.

Run native tests in a disposable sandbox as [upstream recommends](../rattle/README.md#testing). They can execute unverified programs. No real proof or compiler build is certified by this increment.

## F1 revision 2

One correction after publication. The first workflow failed during YAML parsing. Quoting the pip command resolved the parser error. The [review record](../audits/F1.md) preserves the failure, retests and follow-up reviews. Inspect the [workflow runs](https://github.com/kawasaki345/rattle-community/actions/workflows/community.yml) for the latest hosted result.
