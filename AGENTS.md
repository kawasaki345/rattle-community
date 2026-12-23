## Rattle Community maintenance

Rattle Community added this section. Before changes, read AGENTS.md, README.md and docs/{REQUIREMENTS,ARCHITECTURE,ROADMAP,PROGRESS,TASKS,DECISIONS}.md in full. Check docs, hardware, mechanical, firmware, algorithms, simulator, app, tests and audits. Restore missing entries before coding. Inspect nested rules. Hardware-related folders are reserved. Keep one writer per file and re-read changed instructions.

Use English, Python 3.10+ for community tooling and Bash on Linux for bootstrap. Keep upstream notices, mark modified files and preserve the verification boundary. Never weaken a theorem, authorize new axioms, publish private experiments or treat checker absence as a pass. Run the relevant README tests and record what actually ran. Use separate acceptance and risk reviewers, update docs/AGENT_HANDOFF.md and record findings under audits. Remote publication, releases and paid work require owner authorization.

### Continuous engineering

During an authorized session, resume from docs/AGENT_HANDOFF.md, verify the branch, upstream revision, local changes and latest CI results, then select the highest-priority reproducible problem. Work in the owner's community fork. Keep private Proof Lab data, logs and credentials outside the public tree.

- Carry work from reproduction to regression test, minimal fix, verification, independent review and evidence. Continue directly to the next justified task while resources and authorization permit. A plan, milestone, commit or passing CI run is not a stopping point.
- Parallelize independent modules with named agents. Record owners, file boundaries, acceptance cases and dependencies in docs/TASKS.md. The lead integrates changes, reruns affected checks and coordinates two independent reviews. Do not edit another writer's active files or overwrite local changes.
- Prefer incremental checks. Distinguish host tests, native AnTT verdicts, reference frontend behavior, main compiler behavior, bootstrap equality and proof rechecks. Record failures and unexecuted checks. Preserve statements, proof obligations, compiler checks and the trusted base.
- On a blocker, diagnose it, try a bounded alternative and advance independent tasks. Ask only for decisions, access or authorization that are genuinely missing. Stop on an owner pause or cancellation. Respect existing limits on public pushes, releases, budget, system changes and research disclosure.
- Keep user-facing updates brief and in Chinese. Skip routine milestone summaries and requests to continue. Maintain concise English evidence in docs/PROGRESS.md, audits/ and docs/AGENT_HANDOFF.md, including exact commands, remaining blockers and the next executable step. Never imply work is running after a session ends without an actual authorized runner.

# Working with this repository

Rattle is a Rust-like language whose contracts and proofs are written in AnTT, a proof assistant. Neither is Rust, Lean or Agda, so read the matching skill before you write any.

| To write | Read |
|---|---|
| Rattle code, contracts or proofs (`.rt` files, `specs/`, `proofs/`) | [skills/rattle/SKILL.md](skills/rattle/SKILL.md), then the one below |
| AnTT definitions or proofs (`.antt` files) | [skills/antt/SKILL.md](skills/antt/SKILL.md) |

The compiler has to be [built from source](rattle/README.md#building-from-source) first, which takes hours. Check for `rattle/build/rattle` before you start that.
