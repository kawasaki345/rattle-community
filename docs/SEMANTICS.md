# Reading Rattle's MIR semantics

This guide follows the public tree at `9ebdfc689`. Start with the
[MIR overview](../rattle/logic/semantics/README.md) for the trusted
definitions, the proofs about them and the examples checked by AnTT.

## Why can a remainder of zero overflow?

Take two signed eight-bit integers, −128 and −1. Their mathematical
remainder is zero. In strict MIR arithmetic the quotient matters too.

1. [Syntax.antt](../rattle/logic/semantics/language/src/Syntax.antt#L106-L122)
   gives both `div` and `rem` a `Mode`. A
   [binary rvalue](../rattle/logic/semantics/language/src/Syntax.antt#L167)
   carries the operator, a type and two operands.
2. [`binary_value`](../rattle/logic/semantics/language/src/Operators.antt#L155-L157)
   sends these matching integer types to
   [`int_binary`](../rattle/logic/semantics/language/src/Operators.antt#L87-L92).
   Its remainder clause uses `bind` to require a successful `quotient`
   before returning the remainder.
3. [`quotient`](../rattle/logic/semantics/language/src/Operators.antt#L41-L63)
   rejects a zero divisor first. Here it passes 128 to `int_result`.
   The [`fits` check](../rattle/logic/semantics/language/src/Value.antt#L48-L55)
   fails because `i8` ends at 127. Strict division and remainder both yield
   `none`. In wrapping mode the quotient wraps to −128 and the remainder
   operation can return zero.
4. For an assignment, [`evaluate`](../rattle/logic/semantics/denotation/src/Expressions.antt#L233-L240)
   propagates `none`. [`run_statement`](../rattle/logic/semantics/denotation/src/Denotation.antt#L178-L180)
   passes the result through [`run_rvalue`](../rattle/logic/semantics/denotation/src/Denotation.antt#L80-L84).
   For this binary expression [`run_action none = node fault`](../rattle/logic/semantics/denotation/src/Denotation.antt#L53-L55).

## Reproduce the two checks

From the repository root, use a complete Linux checkout with the
[Rattle build prerequisites](../rattle/README.md#getting-started).

```sh
cd rattle
bazel build --jobs=1 //logic/semantics/language/tests:tests
bazel test --jobs=1 //compiler/interpreter/tests:interpreter_tests_run
```

The [first target](../rattle/logic/semantics/language/tests/BUILD.bazel)
checks examples as theorems. [`min_div_minus_one` and `min_rem_minus_one`](../rattle/logic/semantics/language/tests/src/Operators.antt#L57-L61)
both use `refl`, so AnTT checks those concrete equalities by reduction.
[`division_wraps`](../rattle/logic/semantics/language/tests/src/Operators.antt#L157-L160)
checks the wrapping quotient.

The [second target](../rattle/compiler/interpreter/tests/BUILD.bazel)
runs the interpreter tests with `proved = False`. The interpreter's
[`remainder`](../rattle/compiler/interpreter/src/language/operators.rt#L102-L114)
checks the quotient before computing the remainder.
The [arithmetic cases](../rattle/compiler/interpreter/tests/src/operators.rt#L47-L85)
use the bit patterns `0x80` and `0xff` and expect `Err(Overflow)` for strict
remainder and `Ok(0)` for wrapping remainder.

These checks cover specific MIR inputs. They leave open whether the
[front end](../rattle/README.md#how-it-works) lowers a particular source
expression to that MIR and whether the interpreter agrees with the model
on every input.
