---
name: Systematic Debugging
description: Reproduce a defect, find the cause, fix it and prove the regression is covered.
---

# Systematic Debugging

Use for a failing behavior or a flaky test.

## Procedure

1. Reproduce with the smallest command that fails. Record it.
2. Capture the exact error and the revision.
3. Narrow the cause: read the code path, check recent changes, bisect if needed.
4. State a hypothesis and the observation that would confirm or reject it.
5. Fix the cause, not the symptom.
6. Add or update a regression test that fails before the fix.
7. Re-run the failing command and the relevant suite.
8. Report: reproduction, cause, fix, tests, residual risk.

## Completion

- The original command passes.
- A regression test covers the defect.
- No unrelated behavior changed.

## Failure handling

If the cause is not found within the step budget, report the evidence and the remaining hypotheses. Do not paper over the failure by loosening a test or raising a timeout.
