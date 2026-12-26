# From a candidate to a checked term

In the [demo](../../integration/examples/project/src/Lib.antt), the type variable Item ranges over small types. Both flag and fallback have exactly the requested type. The signature alone cannot specify which one to choose. A specification requiring the first input would need a stronger statement. Acceptance of flag establishes inhabitation of this particular type.

AnTT can report a goal even when elaboration has recovered enough information to continue. An empty array from the diagnostic adapter proves nothing about the verdict. The [native suite](../../tests/native_antt.py) checks the process status, report verdict, trust and kernel status separately. Its negative cases distinguish a hole, a universe used where an Item was required and a name outside scope. The template marker starts at column 28. Parenthesizing the replacement puts the hole at column 29.

A check without cache cannot supply an object to the core checker. A separate check populates an empty temporary cache. Requesting the named definition with both kernels guards against testing an empty directory or unrelated object. These kernels still share the input format and upstream assumptions. They do not validate the specification, source lowering or emitted machine code.

## Why a new loop changed a proof about a later loop

In [`Answers::explain`](../../rattle/compiler/proving/prover/src/generated/answers.rt), the prover visits `attempts` and then `shared_attempts`. F12 added a loop inside the first pass. It pairs each goal with its report entry and collects the name and optional line of each goal that a tactic failed to prove. The second pass stayed the same. Why did its proof need an edit?

A loop invariant is a condition that holds when the loop starts and after each step. For the added loop, Rattle generated a requirement for a `loop-goal` field in the [invariant record](../../rattle/compiler/proving/prover/proofs/Invariants/Generated/Answers.antt) for `explain`. The checker rejected the old record because it lacked that field. The new loop uses `Unit`, which requires no extra fact about its state. Both existing loops over attempts keep [`loops.Counted`](../../rattle/compiler/lemmas/goals/specs/Loops.antt). It tracks how many items the iterator has consumed and which items remain.

The new loop changed the names of facts available to the [second preservation proof](../../rattle/compiler/proving/prover/proofs/Answers/Generated/Answers.antt). Both uses of `known.in-Some-next-2` became `known.in-Some-next-3`. The suffix identifies a particular branch where the iterator returned `Some`. The first use, `.field-0.now`, gives the item inside `Some`. The second, `.is`, rewrites the iterator's postcondition to show that the old list consisted of that item followed by the remaining list. The references to `borrow-next-3` and `next-3` stayed unchanged. The proof still applies `loops.counted_step` to advance the count.

The [F12 rerun](../../audits/F12.md#generated-proof-maintenance) passed `prover_test`. That check covers the prover component. Full compiler verification remains open.
