# Components and trust boundaries

The [main compiler](../rattle/compiler/) processes syntax, typed bodies and [lowering](../rattle/compiler/lower/README.md) to MIR. The [reference front end](../rattle/reference/README.md) is an independent AnTT implementation for bootstrap. Its accepted subset and MIR spelling may differ. Neither establishes a surface-to-MIR correctness theorem.

[AnTT](../antt/README.md) checks dependent proof terms. The [logic](../rattle/logic/README.md) lifts contracts to obligations over [MIR semantics](../rattle/logic/semantics/README.md). Values, byte layouts, faults and aborts are distinct in that model. The [backend](../rattle/compiler/backend/README.md) transforms MIR and emits x86-64 Linux code under explicit assumptions. [Library](../rattle/library/) crates carry their own specs and proofs.

[Bootstrap](../rattle/bootstrap/README.md) runs from Cargo through AnTT and a first compiler to self-hosting and two byte-identical optimized builds. That comparison cannot validate the trusted front end or linked runtime. Community Python tools operate outside the checker. A timing report or exchanged candidate supplies no proof evidence by itself.
