---
description: Create or update a phased plan doc in docs/plans, validate it and have it reviewed
agent: paf-coordinator
---

Create or update a plan for: $ARGUMENTS

1. Derive a lowercase kebab-case slug. If `docs/plans/<slug>.md` exists, reuse it; otherwise start from `templates/plan.md` and author it as a schema 2 single doc (schema 1 is legacy and remains accepted for existing plans only).
2. If the request depends on unknown external facts, dispatch `paf-researcher` to write `docs/research/<slug>.md` first and link it in the plan's `research` list.
3. Dispatch `paf-planner` to write the plan doc in the schema 2 layout: `## Human plan` with `### Goal`, `### Decisions`, `### Risks`, `### Review log`, `### Phase log`, `### Outcome` and one `### <ID> — <name>` section with `**Acceptance**` bullets per phase, then `## Machine plan` with static `### Phase pointers` and `### Static pointers`. It must include phases with scopes, `human_ref`, `acceptance_ref` and at least one exact check command per phase, plus `final_checks`.
4. Run `paf-validate-plan --plan docs/plans/<slug>.md`. Send validation errors back to the planner.
5. Dispatch `paf-reviewer` against the plan doc. Record findings in the findings ledger.
6. Run `paf-triage --plan docs/plans/<slug>.md --target plan --json`. Send `auto` findings back to the planner; escalate judgment findings.
7. Re-validate and re-review only the changed findings.
8. When validation and review pass, set `status: approved` and report the path, profile, phase count and checks.

Do not implement code in this command.
