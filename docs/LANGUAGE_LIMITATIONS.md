# Language limitations at `9ebdfc689`

## Main compiler

**Macro arm selection.** In the [fragment tests](../tests/native_fragments.sh),
`$x:expr_2021` skips bare `_` and `const { 1 }`. A later token-tree arm
can match them. Without that arm, `no_arm_hole` and `no_arm_const` fail.
Grouping either input in parentheses lets the first arm match. Forwarding
through `$v:expr` also works because the receiving macro sees an opaque
expression. Forwarding token trees exposes the original tokens. Ordinary
`expr` matches both bare inputs across the [four editions tested](../audits/F50.md).

**Or-pattern bindings.** In the [binding tests](../tests/native_bindings.sh),
`shared` matches a `(bool, u8, &u8)` against `(true, ref x, _) | (false, _, x)`.
Both alternatives give `x` the type `&u8`, but only one writes `ref`. The
compiler rejects either order. The `explicit` control writes `ref` on both
sides and compiles. See the [binding comparison](../audits/F38.md).

Run from the repository root on Linux with Python 3.10+, a trusted
`rattle/build/rattle` and matching `core` and `std` interfaces and
codegen interfaces in `rattle/build/stage5`.

```bash
bash tests/native_fragments.sh
bash tests/native_bindings.sh
```

Both scripts check object compilation in `.rs` and `.rt` files. Expect
[48 fragment cases](../audits/F59.md) and 32 binding cases, including
16 and 20 expected refusals respectively. Neither script runs the programs.

## Reference front end

The bootstrap front end has its own [matcher](../rattle/reference/src/Macros/Matching.antt).
Inspect `readers` and its lookup in `match_then`. The table includes `expr`
and has no entry for `expr_2021`. The [known faults](../rattle/reference/README.md#known-faults)
also record different arm choices for two `takes_block!` calls and one
`is_dollar_crate!` call in the [macro rules fixture](../rattle/tests/language/macros/rules/src/main.rt).
These observations come from source and documentation. The scripts above
exercise only the main compiler.
