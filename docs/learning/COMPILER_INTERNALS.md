# Reading the bootstrap dependency walker

A crate is compiled after the interfaces it imports. In a diamond, two siblings import the same library. In a cycle, a dependency leads back to a crate still waiting for its own imports. A single visited bit cannot tell these cases apart.

In [steps.sh](../../rattle/bootstrap/steps.sh), an unseen label enters the active state. Encountering an active label is a back edge. A finished label can be reused. Emitting the label after all its children preserves dependency order. The traversal costs O(V + E) graph operations and O(V) state, plus reading manifests and starting shell processes.

**Why did a failed read look successful?** Bash can run an empty or partial loop after a command substitution fails in the loop list. Capturing the substitution in an assignment and checking its status propagates the failure. The preflight runs before stage cleanup so an invalid graph leaves the old build available.

**What do the two hashes establish?** The ordered lists of labels for the measured revision stayed identical. This does not prove generated executables equivalent. That requires more evidence, including the normal bootstrap comparison. It says nothing about the trusted surface-to-MIR translation.

**What would you ask in an interview?** Draw both dependency graphs. Explain when a node can be shared, why a postorder walk puts interfaces first, and what a failure before cleanup protects. Then explain why a missing baseline cannot be treated as a measured zero in a performance comparison.

## Diagnosing missing contracts

The [typing command](../../rattle/compiler/cli/rattle/src/proofs.rt) reads a theorem and loads the contracts and adjacent layouts of its dependencies. A function can name types from another crate indirectly. For example, constructing a Vec from the prelude can need layouts supplied with alloc. A missing layout can surface as a failed PartPasses computation, even for a tiny function. A Boolean mismatch alone does not identify the cause.

**Where does the name come from?** A tracked theorem [records interfaces](../../rattle/compiler/cli/rattle/src/inputs.rt) by crate and checksum. The command already indexes decoded contracts by crate. After a MIR type rejection, it looks for the first recorded crate absent from that index. This costs at most one map lookup per recorded interface. The hint describes an observed gap. An interface can be read without using its layouts, so treating the gap itself as a rejection would change what the compiler accepts.

**What if the theorem has no record?** Bazel [passes --untracked](../../rattle/bazel/proofs.bzl) when making the theorem. The command then has no recorded names to compare. It reminds the caller to check transitive dependencies. File names alone cannot establish which crate was passed. The command also keeps the original checker explanation. The separate step-limit path retains its existing advice.

**How would you test this in an interview?** Hold the theorem fixed and change one input at a time. Use fresh output paths. Require a nonempty result with complete inputs, a rejection with no typing file when alloc is omitted and the same AnTT failure before and after improving the message. Then remove the tracking metadata and check that the message stops naming the missing crate. See the [regression](../../tests/native_typing.sh).

## Why a smaller MIR batch can reuse the wrong result

The [reference planner](../../rattle/reference/stage0/src/Lib.antt) walks the items of each crate in order. It estimates their translation cost and emits an item ID when adding that item would reach the budget. The item goes into the next batch. Every noninitial crate root also starts a batch. That last rule lets separate processes plan groups of crates independently. Their cuts can be concatenated in order, with the total item count appended just once.

**What happens when the budget is 50?** The first module root has weight 50. The planner emits zero. Adding another zero as the initial start gives intervals [0,0) and [0,1). The [translator](../../rattle/reference/stage0/stage0.sh) names both results Mir0 because it uses only the start ID. A serial run can reuse the empty result. Parallel jobs can write the same file. Both planners can agree exactly and still trigger this bug.

The reader now consumes one optional leading zero and checks that the remaining endpoints increase strictly. This keeps the translation names unique and makes the range lookup unambiguous. Exercise the collision regression and check the lookup tree with `bash tests/bootstrap_cuts.sh` from the root. The test uses a stand-in for AnTT. See the [native reproduction](../../audits/F15.md) for the original failure.

**How would you test a memory improvement?** Hold the input, budget and warm cache contents fixed. Compare the largest process peak, every planned cut and the actual translation calls. The [matched cache experiment](../../audits/F9.md) measured a 73.8% lower planner peak. Other stages have their own peaks. Establishing bootstrap equality still requires comparing the two complete optimized trees.

## A pattern that disappears during macro expansion

Consider a macro with two arms. The first captures a statement and discards it. The second accepts token trees. Their return types make the chosen arm observable.

```rust
macro_rules! pick {
    ($s:stmt) => { 7u8 };
    ($($other:tt)*) => { false };
}
fn probe() -> u8 { pick!(let 1..= = 2) }
```

**Which phase can still see the mistake?** The parser can represent an absent range endpoint. An ordinary statement would reach later validation. Here expansion can replace the entire statement with `7u8` and leave the type checker with a well-typed function. The matcher needs to check the captured pattern while the operator and its absent upper bound are still visible. An incomplete inclusive pattern is an error. The token-tree arm must not rescue this attempted statement match.

**Why inspect syntax instead of searching the input?** `1..=` can occur inside a string or a nested macro invocation. The latter takes token trees and need not parse them as a pattern at all. An outer item can also defer parsing a function body. The [fragment reader](../../rattle/compiler/syntax/expand/src/fragment.rt) uses the parsed nodes and revisits strictly smaller deferred slices. A failed parse of one of those slices limits what the reader can conclude. See the [tests and known limit](../../audits/F201.md).
