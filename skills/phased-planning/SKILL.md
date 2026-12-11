---
name: Phased Planning
description: Break work into testable phases with dependencies, scopes and exact verification commands.
---

# Phased Planning

Use when a task needs a written plan.

## Inputs

- Goal, constraints, non-goals.
- Repository `AGENTS.md` and any linked research doc.
- The real build and test commands.

## Procedure

1. Reuse `docs/plans/<slug>.md` if it exists.
2. State the goal in one paragraph and the non-goals in a short list.
3. Identify the smallest phases that can be implemented and verified independently.
4. For each phase define:
   - `id`, `name`, `depends_on`;
   - `scope` globs (writable paths only);
   - `acceptance` criteria that can be checked;
   - at least one required `check` with an exact command, `cwd` and `timeout_s`.
5. Add `final_checks` for regression, integration or E2E.
6. Order phases so that no two ready phases touch the same files.
7. Write the doc from `templates/plan.md` and leave `status: draft`.

## Completion

- Every phase has a check that a script can run.
- No phase depends on an unknown phase.
- No command contains a placeholder.
- The plan is short enough to reread.

## Failure handling

If a command cannot be discovered, write `unresolved: <reason>` in the phase and stop. Do not invent a command.
