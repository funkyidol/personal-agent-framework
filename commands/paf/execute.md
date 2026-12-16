---
description: Execute an approved plan phase by phase with evidence and remediation
agent: paf-coordinator
---

Execute the plan: $ARGUMENTS

1. Resolve `docs/plans/<slug>.md`. Run `paf-validate-plan --plan <path>`.
   If `status` is `draft`, stop and ask for approval.
2. Set the plan to `active` if it is `approved`.
3. For each phase in order:
   - Skip phases already `verified` with matching evidence.
   - Set the phase to `in_progress` and record `phase_base` as the current `git rev-parse HEAD`.
   - Dispatch `paf-implementer` with only that phase.
   - Run `paf-verify --plan <path> --phase <id>`.
   - If blocked, inspect the evidence and log. Repair within two attempts, then escalate.
   - Dispatch `paf-reviewer` against the diff and evidence. Record findings in `.opencode/plans/<slug>.findings.ndjson`.
   - Run `paf-triage --plan <path> --target phase:<id> --json`. If the drafted batch exceeds 3 files or 200 lines, pass `--fix-files` and `--fix-lines` so it escalates.
   - Dispatch one fix batch for the `auto` findings, then re-run `paf-verify`. Append a remediation entry.
   - Escalate the remaining findings in one message. Do not ask about auto-fixable items.
4. After all phases, run `paf-verify --plan <path> --final`.
5. Fill in the schema 2 Human plan `### Outcome`, set the plan to `complete` only after the final evidence passes, and report.
6. If `git.checkpoints` is `phase`, run `paf-commit-phase --plan <path> --phase <id>` after each verified phase. If it is `final`, run it once with `--final`. Never push. Record phase notes and returned commit SHAs in the Human plan `### Phase log`.

The runner owns `verified`. Never edit a phase status to verified yourself. Do not commit unless authorized at plan time.
