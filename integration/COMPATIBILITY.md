# Compatibility and independent review

## v1 profile

This first profile covers a single standalone AnTT template under `project/src/Lib.antt` beside the task. Its SHA-256 covers the exact file bytes including line endings. Keep the example in LF form. The adapter requires exactly one `{{PROOF}}` as the right side of a simple clause. Review the source to confirm the intended position, goal and assumptions. The textual check does not parse AnTT.

Identifiers start with a lowercase ASCII letter and use lowercase letters, digits and hyphens. Version pins use three decimal components or a full lowercase 40-hex Git revision. Goal and context use a small single-line alphabet. Candidate expressions allow letters, digits, spaces and balanced parentheses, up to 2,048 characters. The adapter rejects selected declaration and admission keywords. Unsupported syntax, schema revisions and additional fields require a new agreement between both sides.

| Native field | Source |
| --- | --- |
| task.id, task.project | task_id, project_id |
| task.family, task.goal, task.context | Same fields on the original task |
| task.revision | version, source_commit, toolchain_version, compiler_version, antt_version joined in order with `/` |
| checker | Fixed AnTT configuration for root `project`, file `src/Lib.antt`, target `src`, timeout 300 seconds |

Keep the task locally. The manifest omits its diagnostic and template digest. The revision label partitions retrieval by all four pins and the protocol version. It cannot attest to the installed tools. Keep SQLite memory private and outside the project. Recheck every retrieved suggestion. Exclude held-out projects and theorem families from training and freeze memory during evaluation.

## Verification remains separate

Use a clean disposable copy of the trusted inputs with independently pinned tools, dependencies and caches. Preserve the statement, source, axioms, build rules and verifier options. Review a proposed term and restrict replacement to the one marked expression. Require a fresh `antt check --no-cache src` and rejection of a deliberate hole at the same site in another copy. Record refusals, infrastructure errors and timeouts separately.

Existing-expression repair requires a reproduced refusal of the original before trying a replacement. For a Rattle crate also require the intended full proof-enabled build. Neither workflow is executed here. Raw checker histories, repair reports and transfer scores are outside v1. Only a proof-only proposal can be wrapped and all returned terms remain unverified.

## Local interoperability check

The public suite needs only the published validator dependency and its dependencies. For a separate consumer test, copy the synthetic examples into a temporary directory. Save the export there as a sibling of the task. Use the consumer's native manifest reader, compare its task and checker objects with the export, then bind the checker configuration against that directory without invoking it. An empty in-memory lookup should return no suggestions. The bound checker and lookup supply no verification evidence.
