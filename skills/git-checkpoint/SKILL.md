---
name: Git Checkpoint
description: Create a safe, scoped commit after a verified phase, without touching unrelated changes.
---

# Git Checkpoint

Use only after a phase is verified and commits were authorized at plan time.

## Inputs

- `docs/plans/<slug>.md` with `git.checkpoints` set to `phase` or `final`.
- The latest passing evidence for the target.
- A clean or understood working tree.

## Procedure

1. Run `paf-validate-plan --plan docs/plans/<slug>.md`.
2. Confirm the phase status is `verified` and the evidence matches.
3. Run `paf-commit-phase --plan docs/plans/<slug>.md --phase <id> --dry-run`.
4. If the dry run lists unrelated files, stop and fix the scope. Do not use `git add -A`.
5. Commit with `paf-commit-phase --plan docs/plans/<slug>.md --phase <id>`.
   For `git.checkpoints: final`, run `paf-commit-phase --plan docs/plans/<slug>.md --final` after final checks.
6. Record the returned commit SHA and phase notes in the schema 2 Human plan `### Phase log` (schema 1 legacy plans keep using their existing phase log section).

## Rules

- Never push, force-push, merge protected branches or rewrite history.
- Never commit pre-existing dirty files, build output or secrets.
- Never commit if `git.checkpoints` is `none`.
- If the commit fails, report the exact error; do not fall back to a broad `git add`.

## Failure handling

If unrelated changes exist, leave them untouched and report them. If authorization is missing, produce a patch and a summary instead of a commit.
