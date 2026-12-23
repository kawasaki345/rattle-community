# From a candidate to a checked term

In the [demo](../../integration/examples/project/src/Lib.antt), the type variable Item ranges over small types. Both flag and fallback have exactly the requested type. The signature alone cannot specify which one to choose. A specification requiring the first input would need a stronger statement. Acceptance of flag establishes inhabitation of this particular type.

AnTT can report a goal even when elaboration has recovered enough information to continue. An empty array from the diagnostic adapter proves nothing about the verdict. The [native suite](../../tests/native_antt.py) checks the process status, report verdict, trust and kernel status separately. Its negative cases distinguish a hole, a universe used where an Item was required and a name outside scope. The template marker starts at column 28. Parenthesizing the replacement puts the hole at column 29.

A check without cache cannot supply an object to the core checker. A separate check populates an empty temporary cache. Requesting the named definition with both kernels guards against testing an empty directory or unrelated object. These kernels still share the input format and upstream assumptions. They do not validate the specification, source lowering or emitted machine code.
