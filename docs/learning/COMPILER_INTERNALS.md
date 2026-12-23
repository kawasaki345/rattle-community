# Reading the bootstrap dependency walker

A crate is compiled after the interfaces it imports. In a diamond, two siblings import the same library. In a cycle, a dependency leads back to a crate still waiting for its own imports. A single visited bit cannot tell these cases apart.

In [steps.sh](../../rattle/bootstrap/steps.sh), an unseen label enters the active state. Encountering an active label is a back edge. A finished label can be reused. Emitting the label after all its children preserves dependency order. The traversal costs O(V + E) graph operations and O(V) state, plus reading manifests and starting shell processes.

**Why did a failed read look successful?** Bash can run an empty or partial loop after a command substitution fails in the loop list. Capturing the substitution in an assignment and checking its status propagates the failure. The preflight runs before stage cleanup so an invalid graph leaves the old build available.

**What do the two hashes establish?** The ordered lists of labels for the measured revision stayed identical. This does not prove generated executables equivalent. That requires more evidence, including the normal bootstrap comparison. It says nothing about the trusted surface-to-MIR translation.

**What would you ask in an interview?** Draw both dependency graphs. Explain when a node can be shared, why a postorder walk puts interfaces first, and what a failure before cleanup protects. Then explain why a missing baseline cannot be treated as a measured zero in a performance comparison.
