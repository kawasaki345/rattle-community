# Community changes

## Unreleased

### Source builds and memory

- Use the [memory guide](docs/BOOTSTRAP_MEMORY.md) to choose worker settings, reproduce a reference run and distinguish a checker refusal from a failure in another stage.
- Resolve large crates with [fixed import and finish projections](rattle/reference/stage0/README.md#fixed-projections-with-import-rounds). The [six-part run](audits/F229.md) completed 257 reference cases at 2,048 MiB per checker. The ten-part experiments cover [core](audits/F236.md) and [std](audits/F238.md) imports in isolation.
- Set `RATTLE_BOOTSTRAP_PIECE_GROUP=auto` for [bounded piece retries](audits/F224.md). A smaller [survey batch](audits/F226.md) can help when the same request list fails again in serial.
- Compare [saved tables](docs/REGRESSION_TESTS.md#comparing-saved-name-tables), [survey requests](audits/F233.md) and [decoded pieces](audits/F214.md) without executing the program. Opt into [schema 4](audits/F230.md) to count assembly retry announcements.

### Main compiler

- Accept boolean literals in [inert attributes](audits/F123.md) in both file modes. Reject expressions such as `#[doc = !1]`.
- Detect [constant cycles](audits/F131.md) in array repeat counts and assignment targets at definition time. This change excludes generic arguments and type annotations.
- Preserve leading zeros in decimal floating-point arguments to [concat!](tests/native_concat.sh). For example, `concat!(0007f64, " ", -0_1_f32)` yields `0007 -01`.
- Point to the macro invocation when an inclusive range pattern consumed by a macro [lacks its endpoint](audits/F213.md). Downstream exhaustive matches on the diagnostic enum may need a `MissingRangeEnd` arm. Rebuild dependent proof artifacts together.

### Reference frontend

- Match [expr_2021](audits/F114.md) and [keyword identifiers](audits/F116.md). The [stmt matcher](audits/F156.md) leaves the final semicolon of a let or expression for the matcher and consumes an item's own terminator.
- Preserve the grouping of an eligible negative literal substituted as a [method receiver](audits/F187.md) after a supported arithmetic prefix. The targeted [AnTT tests](tests/reference_receivers.antt) check expansion and parsing. Execution is covered separately by [the reference suite](audits/F229.md).

## Earlier community work through F67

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
