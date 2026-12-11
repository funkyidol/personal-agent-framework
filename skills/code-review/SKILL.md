---
name: Code Review
description: Review a diff for correctness, reliability, security, maintainability and test integrity.
---

# Code Review

Use after a phase is implemented.

## Inputs

- The phase diff (`git diff --stat` first).
- The plan phase and acceptance criteria.
- Check output and evidence, if present.

## Procedure

1. Read the diff stat, then the changed files and surrounding code.
2. Check correctness: does the change do what the phase claims?
3. Check edge cases: empty, null, error paths, concurrency, retries.
4. Check security: input validation, auth, secrets, injection.
5. Check maintainability: naming, duplication, dead code, comments.
6. Check tests: do they prove the behavior? Are they deleted, skipped or weakened?
7. Check scope: any file outside the declared scope.
8. Report findings in severity order with file, line, why it matters, and a direction.

## Completion

- Every finding has a severity and a location.
- The verdict is explicit: approve, approve with notes, or changes requested.

## Failure handling

If the diff is too large to review in the step budget, report the reviewed portion and say what was not reviewed.
