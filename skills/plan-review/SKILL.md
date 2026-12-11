---
name: Plan Review
description: Challenge a plan's assumptions, phase boundaries, checks and integration risk before implementation.
---

# Plan Review

Use before approving a plan.

## Inputs

- `docs/plans/<slug>.md`.
- Linked research docs and `AGENTS.md`.

## Procedure

1. Check the goal and non-goals: is the scope right?
2. Check the phase boundaries: can each phase be implemented and verified alone?
3. Check dependencies: cycles, missing order, hidden shared files.
4. Check scopes: do two ready phases overlap?
5. Check acceptance criteria: are they observable?
6. Check verification: exact commands, realistic timeouts, final checks.
7. Check risks and assumptions: what would invalidate the plan?
8. Report findings by severity and give a verdict.

## Completion

- Every blocking finding names the phase and the fix.
- The verdict is approve, approve with notes, or changes requested.

## Failure handling

If a check command cannot be evaluated from the repository, mark it blocking rather than assuming it works.
