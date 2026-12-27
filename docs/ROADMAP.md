# Roadmap

1. Establish a local tool regression suite, reliable benchmark summaries and a versioned file exchange.
2. Build on x86-64 Linux with the pinned Rust toolchain, preserve bootstrap comparisons, collect compiler and proof test baselines, then reproduce a diagnostic in each relevant frontend.
3. Start source-to-MIR semantics with constants, explicit arithmetic modes and faults. Require machine-checked local claims before generalizing.
4. Extend tooling after compatibility data identifies a need. Coordinate with existing forks before duplicating work.

Use the [compiler roadmap](COMPILER_ROADMAP.md) for the tests behind each decision and the [open evidence gaps](TECHNICAL_DEBT.md) for unresolved work.
