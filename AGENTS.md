## Rattle Community maintenance

Rattle Community added this section. Before changes, read AGENTS.md, README.md and docs/{REQUIREMENTS,ARCHITECTURE,ROADMAP,PROGRESS,TASKS,DECISIONS}.md in full. Check docs, hardware, mechanical, firmware, algorithms, simulator, app, tests and audits. Restore missing entries before coding. Inspect nested rules. Hardware-related folders are reserved. Keep one writer per file and re-read changed instructions.

Use English, Python 3.10+ for community tooling and Bash on Linux for bootstrap. Keep upstream notices, mark modified files and preserve the verification boundary. Never weaken a theorem, authorize new axioms, publish private experiments or treat checker absence as a pass. Run the relevant README tests and record what actually ran. Use separate acceptance and risk reviewers, update docs/AGENT_HANDOFF.md and record findings under audits. Remote publication, releases and paid work require owner authorization.

# Working with this repository

Rattle is a Rust-like language whose contracts and proofs are written in AnTT, a proof assistant. Neither is Rust, Lean or Agda, so read the matching skill before you write any.

| To write | Read |
|---|---|
| Rattle code, contracts or proofs (`.rt` files, `specs/`, `proofs/`) | [skills/rattle/SKILL.md](skills/rattle/SKILL.md), then the one below |
| AnTT definitions or proofs (`.antt` files) | [skills/antt/SKILL.md](skills/antt/SKILL.md) |

The compiler has to be [built from source](rattle/README.md#building-from-source) first, which takes hours. Check for `rattle/build/rattle` before you start that.
