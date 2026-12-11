---
name: Session Resume
description: Recover a plan after compaction or interruption from docs, evidence and Git state.
---

# Session Resume

Use when work restarts and chat history is gone or unreliable.

## Inputs

- `docs/plans/<slug>.md` and linked `docs/research/`
- `.opencode/plans/<slug>.evidence.ndjson`
- `.opencode/plans/<slug>.reviews.ndjson` and findings
- `git status` and `git log`

## Procedure

1. Run `paf-validate-plan --plan docs/plans/<slug>.md`.
2. Read the plan's `status`, each phase status and `final_status`.
3. Read the last evidence entry per phase. Ignore any phase marked verified without matching evidence.
4. Inspect `git status` and `git log --oneline -10`.
5. Compare the recorded `phase_base` with reality. If the tree does not match, mark the plan blocked and report why.
6. State the next action: next `ready` phase, repair a blocked phase, run final checks, or escalate.

## Completion

- The report names the plan path, the current phase, the evidence revision and the next action.
- No work starts until the state is validated.

## Failure handling

If the plan is missing, report the last known path and stop. If evidence and Git disagree, stop and ask; do not guess.
