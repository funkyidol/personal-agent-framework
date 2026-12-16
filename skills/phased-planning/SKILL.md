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
2. Author a schema 2 single doc from `templates/plan.md`. Schema 1 remains accepted as legacy for existing plans; do not start new plans in schema 1.
3. State the goal in one paragraph and the non-goals in a short list.
4. Identify the smallest phases that can be implemented and verified independently.
5. For each phase define:
   - `id`, `name`, `human_ref` equal to `id`, `acceptance_ref` equal to `<id>.acceptance`, `depends_on`;
   - `scope` globs (writable paths only);
   - acceptance criteria that can be checked (frontmatter `acceptance` is optional in schema 2; put the canonical bullets under the Human plan `**Acceptance**` block);
   - at least one required `check` with an exact command, `cwd` and `timeout_s`.
6. Add `final_checks` for regression, integration or E2E.
7. Order phases so that no two ready phases touch the same files.
8. Write the schema 2 body in order:
   - `# <title>`, then `## Human plan`;
   - `### Goal`, `### Decisions`, `### Risks`, `### Review log`, `### Phase log` and `### Outcome` as required `###` prose sections;
   - one `### <ID> — <name>` section per phase using EM DASH U+2014 and the exact frontmatter `name`, each containing a `**Acceptance**` label followed by one or more `- ` bullets;
   - then `## Machine plan` containing only `### Phase pointers` bullets `- <ID>: Human plan / <ID> — <name>` and `### Static pointers` non-empty `- <pointer>` bullets. Never put prose, mutable state, status tokens or HTML anchors in the Machine plan.
9. Leave `status: draft`.

## Completion

- Every phase has a check that a script can run.
- No phase depends on an unknown phase.
- No command contains a placeholder.
- Frontmatter ids and names, Human plan phase headings, `**Acceptance**` blocks and Machine plan pointers agree exactly.
- The plan is short enough to reread.

## Failure handling

If a command cannot be discovered, write `unresolved: <reason>` in the phase and stop. Do not invent a command.
