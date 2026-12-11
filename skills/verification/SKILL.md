---
name: Verification
description: Run the plan validator and evidence runner, read the result, and report passed, failed, timeout or not run.
---

# Verification

Use before claiming any phase is done.

## Inputs

- `docs/plans/<slug>.md`
- The phase ID or `--final`
- `.opencode/plans/<slug>.evidence.ndjson`

## Procedure

1. Run `paf-validate-plan --plan docs/plans/<slug>.md`.
2. Run `paf-verify --plan docs/plans/<slug>.md --phase <id>` or `--final`.
3. Read the latest evidence entry for the target.
4. Report the exact commands, exit codes, observed case counts and result.
5. If the result is `blocked`, report the failing check and the log path.

## Completion

- The phase status is `verified` only if the evidence entry says `verified`.
- The report cites the evidence path and the check results.

## Failure handling

- A timeout, a zero-case suite, a missing check or an out-of-scope file is a block.
- Never re-run until green and then report the last run only; report every attempt.
- Never edit the plan doc to change a status. Only the runner does that.
