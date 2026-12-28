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
[62 fragment cases](../audits/F121.md) and 32 binding cases, including
26 and 20 expected refusals respectively. Neither script runs the programs.

## Reference front end

The bootstrap front end has its own [matcher](../rattle/reference/src/Macros/Matching.antt).
The explicit `expr_2021` reader skips a leading underscore token or
`const` keyword. A grouped or nested expression still uses the ordinary
expression grammar. The reference forwards text, so a bare underscore
passed through another macro can still select a different arm from the
main compiler. The [known faults](../rattle/reference/README.md#known-faults)
also record different arm choices for two `takes_block!` calls and one
`is_dollar_crate!` call in the [macro rules fixture](../rattle/tests/language/macros/rules/src/main.rt).
These observations come from source and documentation. The scripts above
exercise only the main compiler.

### Macro identifiers in the reference

An `ident` fragment can capture a keyword such as `struct` in
`struct Widget {}`. The ordinary name grammar still rejects that keyword.
The [reader checks](../tests/reference_ident.antt) also exercise raw names,
bare underscores, byte strings, numbers and lifetimes. The reference
continues to use its ASCII word rules.

### Negative literal receivers in the reference

With `($x:literal) => { $x.abs() }` and the argument `-3i8`, the old
reference parsed a negated call, `-(3i8.abs())`. A body expansion now
groups a negative literal followed by a dot at the start of the
template or just inside leading parentheses, brackets or braces. This
covers templates such as `{ [$x.abs()] }` and `{ { $x.abs() } }`. The
search stops at the first other token. It skips repeated bindings and
leaves later substitutions alone. Use `($x).abs()` explicitly after a
prefix such as `1 +`. Forwarded literals keep their captured text.
Fragments remain transparent to other matchers in the reference.
See the [grouped receiver comparison](../audits/F184.md).

In a complete Linux checkout with the standalone AnTT executable from
bootstrap, run `bash tests/reference_receivers.sh` from the repository
root. Set ANTT to use a different matching executable. The check reads
the reference's output and parses expressions to the end. It does not
run the resulting program. The [Stage 0 fixture](../rattle/reference/tests/programs/macros/literal_receiver.rt)
uses the [reference test harness](../rattle/reference/tests/README.md).
