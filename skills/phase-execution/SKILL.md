---
name: Phase Execution
description: Execute exactly one approved plan phase without scope expansion, then report evidence.
---

# Phase Execution

Use when the coordinator assigns one phase.

## Inputs

- The plan doc and the assigned phase ID.
- The phase scope, acceptance criteria and checks.

## Procedure

1. Read the plan doc and the phase. Do not read ahead into other phases unless a dependency requires it.
2. Read the relevant code and `AGENTS.md` before editing.
3. Implement the phase and its tests.
4. Run the declared checks. Capture the exact command and result.
5. Report: files changed, checks run, result, deviations, open issues.

## Completion

- The phase's acceptance criteria are met.
- Declared checks pass, or failures are reported with output.
- The diff stays inside the scope.

## Failure handling

If the fix needs files outside the scope, stop and report. If a check cannot run, report it as `not_run`; never mark it passed. If the phase is blocked, say why and what decision is needed.
