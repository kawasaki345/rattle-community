# Compiler maintenance priorities

Start with a pinned Git tree. Use [the regression guide](REGRESSION_TESTS.md) to select the narrowest test that exercises the relevant compiler.

| Priority | Engineering decision | Evidence to collect |
| --- | --- | --- |
| P0 | Which bootstrap settings should become defaults? | Compare the same sources, profile and toolchain on a constrained host. Separate planner RSS, worker overlap and image compilation. See [measurement gaps](TECHNICAL_DEBT.md). |
| P0 | Can a diagnostic name the exact source token? | Reproduce the refusal in both file modes, check the primary location and expansion notes, include valid controls, and recheck the affected crates. Preserve the [v1 projection](../integration/DIAGNOSTICS.md) unless a version change is justified. |
| P0 | Does a compiler edit preserve its proof obligations? | Compare generated obligations with the originals. Check contracts, theorem and typing actions. Keep interrupted or filtered checks separate. [F12](../audits/F12.md) shows how a new loop affected a later proof. |
| P1 | Which dialect differences merit a change? | Start from [documented cases](LANGUAGE_LIMITATIONS.md), record the edition and comparison compiler, and test accepted and rejected neighbors. Check [community work](UPSTREAM_TRACKING.md) before implementing. |
| P1 | Can a proof repair move between projects? | Reproduce the old failure with frozen inputs. Compare the proposed edit region and checker with the [exchange profile](../integration/COMPATIBILITY.md). If they do not fit, keep the experiment local. Independently verify any candidate. |

## Trace a change

Follow the [pattern binding comparison](learning/TYPE_SYSTEM.md) from a source mismatch to the checker state, then run `bash tests/native_bindings.sh` against a matching Linux build. The type of a binding and the way it was written answer different questions. A successful test of this check says nothing about the rest of lowering. Use the [semantics guide](SEMANTICS.md) to identify where the claims change.

[Measurement exercises](learning/INTERVIEW_NOTES.md) cover the interpretation of peak memory and cache results. [Handoff notes](AGENT_HANDOFF.md) track the current checkout and unfinished runs.
