---
name: Remediation
description: Triage findings, batch the mechanical fixes, re-verify, and escalate only what needs judgment.
---

# Remediation

Use after every review or audit.

## Inputs

- `.opencode/plans/<slug>.findings.ndjson`
- The plan budget and status
- `paf-triage`

## Procedure

1. Normalize findings into the ledger with `id`, `target`, `category`, `severity`, `judgment`, `file`, `line`, `summary`.
2. Run `paf-triage --plan docs/plans/<slug>.md --target <target> --json`. If a fix is already drafted, pass `--fix-files` and `--fix-lines`; oversized fixes escalate.
3. Dispatch one fix batch per owner for the `auto` findings. Give finding IDs, allowed files and the constraint "no unrelated changes".
4. Re-run `paf-verify` for the target.
5. If checks regress, revert the batch's files when they were clean at batch start; otherwise leave the tree and escalate.
6. Append a remediation entry with the result.
7. Re-audit only the fixed finding IDs.
8. Escalate the remaining findings in one message.

## Completion

- Every open finding is `auto_fixed`, `escalated` or `wontfix`.
- The evidence shows a re-run after the fix.
- The summary is one line: `auto-fixed N, escalated M`.

## Failure handling

- Never weaken tests, skip tests, raise timeouts or edit check commands to pass. `test-integrity` always escalates.
- Never commit, expand scope or amend the plan.
- If a fix needs files outside the scope, escalate.
