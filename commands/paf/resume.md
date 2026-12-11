---
description: Resume a plan after compaction or interruption from docs, evidence and Git
agent: paf-coordinator
---

Resume: $ARGUMENTS

1. Find the plan doc under `docs/plans/`. If there are several, list them and ask which one.
2. Run `paf-validate-plan --plan docs/plans/<slug>.md`.
3. Read the plan status, phase statuses, linked research, the latest evidence per phase, and any open findings.
4. Inspect `git status` and `git log --oneline -10`.
5. Compare the recorded `phase_base` with the tree. If they disagree, mark the plan blocked and report why.
6. Report the next action: the next ready phase, a blocked phase, final checks, or an escalation.
7. Continue only if the state is consistent and the user asked to continue.

Do not trust chat history. The docs and evidence are the source of truth.
