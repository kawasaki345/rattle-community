# Why two bindings of type `&u8` can disagree

In a `match` arm, the alternatives on either side of `|` share one body. In the
[`shared` test](../../tests/native_bindings.sh), the input has type
`(bool,u8,&u8)` and the body reads `*x`. Why would the checker reject the
second `x`?

| Alternative | How it obtains `x` | Type of `x` |
| --- | --- | --- |
| `(true,ref x,_)` | Borrows the byte in the second field | `&u8` |
| `(false,_,x)` | Copies the reference in the third field | `&u8` |

The type alone cannot tell us whether both alternatives wrote `ref`.
In F38, Rattle Community added [`Declaration.written_ref`](../../rattle/compiler/typeck/src/tree.rt).
When [`declare`](../../rattle/compiler/typeck/src/checker/patterns/bindings.rt)
reuses the first alternative's variable, it compares this flag alongside
mutability and still checks the type.

## Interview questions

**Could we compare inferred borrows instead?** In `inferred`, the input is
`&(bool,u8)`. Both `&(true,ref x)` and `(false,x)` borrow a byte. Only the
first spells out `ref`, so the pair fails.

**Could we reuse the temporary lifetime flag?** In `lifetime`, both
`(true,&ref x,_)` and `(false,_,ref x)` spell out `ref`. Only the first
places it under `&`. That changes `keeps_temporary`, yet the pair passes.

## Reproduce the comparison

From the repository root on Linux, use a trusted main compiler containing
F38 and its matching Stage 5 interfaces for `core` and `std`, including
codegen interfaces.

```bash
RATTLE="$PWD/rattle/build/rattle" RATTLE_STAGE="$PWD/rattle/build/stage5" \
  bash tests/native_bindings.sh
```

The script checks both orders in `.rs` and `.rt`. Expect 12 nonempty objects
and 20 exact refusals with no object. The [F38 audit](../../audits/F38.md)
records F34 accepting all 20 invalid cases. The separate proof replay
checked existing `typeck` obligations. General Rust compatibility remains
unproven.
