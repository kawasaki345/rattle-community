# Community changes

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
