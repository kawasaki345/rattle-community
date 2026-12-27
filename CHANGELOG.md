# Community changes

## Unreleased · Compiler and bootstrap maintenance through F67

### Building and checking

- [Control bootstrap parallelism](docs/REGRESSION_TESTS.md#choosing-bootstrap-parallelism) across Cargo and compiler stages. Automatic reference worker selection accounts for visible cgroup limits. Cargo-only job settings also reach the isolated image build.
- Plan MIR batches in smaller groups on request and check saved translations before resuming. [Compare replayed modules](audits/F46.md) with the saved evaluations in a trusted workspace.
- Choose a [lighter standalone checker build](audits/F25.md) or [trim allocator retention during image compilation](audits/F29.md). Each option affects a different process. Neither establishes a minimum RAM requirement.
- [Cap proof workers per Bazel action](audits/F13.md) and record bootstrap measurements separately from [stage equality](audits/F47.md).

### Main compiler

- Accept [`expr_2021` macro fragments](audits/F50.md) in both file modes. [Missing and unknown specifiers](audits/F62.md) now point to the offending colon or identifier in directly written module rules.
- [Compare explicit binding modifiers](audits/F38.md) across or-pattern alternatives even when binding types agree.
- Include [missing contract information](audits/F9.md) when the compiler has recorded the dependency. Use [structured proof diagnostics](audits/F12.md) for the supported failure groups.

### Community tools

- Project [compiler diagnostics](integration/DIAGNOSTICS.md) into v1 locations and categories, including macro fragment syntax and unsatisfied trait requirements. The projection omits source and paths.
- Optionally [recheck the bundled candidate with both AnTT kernels](audits/F56.md). The exchange file still represents an unverified candidate.
- Follow the [research guide](docs/RESEARCH.md) to reproduce public examples and identify which claims each test covers.

## Unreleased · F5

- Compare stable columns of AnTT's public core workload at one and four jobs. Record timings and peak RSS separately in JSON.

## Unreleased · F4

- Show the enclosing expression's type and byte span on tuple and nested action parentheses in AnTT info ([upstream issue 377](https://github.com/anthropics/rattle/issues/377)).

## Unreleased · F3

- Preserve first-read order and remove duplicate dependencies when an AnTT refusal receives a more specific diagnostic ([upstream issue 1454](https://github.com/anthropics/rattle/issues/1454)).

## Unreleased · F2

- Add a build preflight for AnTT, report missing pins and distinguish installed tools from source requirements.
- Convert standalone AnTT file reports to versioned diagnostic locations.
- Check the synthetic proof and three negative cases on Linux. Replay the accepted object with both kernels.

## Unreleased · F1

- Check bootstrap manifests and reject cycles before clearing existing build stages.
- Report missing and failed AnTT benchmark controls explicitly. Keep whole-process timings separate.
- Add local prerequisite reporting, regression checks and a synthetic proof exchange prototype.
