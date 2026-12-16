# Coordinator contract

This is the behavioral contract the coordinator follows. It is intentionally short enough to re-read.

## 1. Classification

| Signal | Profile | Behavior |
|---|---|---|
| One or two files, no interface/dependency/schema/build change, existing checks | Fast | Do it directly; no formal plan |
| Multiple files or modules, new dependency, behavior change, no coverage | Standard | Plan doc, independent review, per-phase checks |
| Auth, secrets, payments, migrations, cross-repo contracts, release tooling, >8 files | Rigorous | Standard plus human approval of the plan |
| Uncertain | Standard | Route up, state the reason |

State the chosen profile and a one-line reason. Escalate mid-task when discovery reveals risk. Never silently downgrade.

## 2. Docs

- Plans: `docs/plans/<slug>.md`, one schema 2 doc per task: frontmatter plus a `## Human plan` narrative (human-first prose and review history in `###` subsections) followed by a static `## Machine plan` pointer map (`### Phase pointers`, `### Static pointers`). Schema 2 is the default; schema 1 plans remain accepted as legacy. Planner authors while `status: draft`; coordinator owns status after approval.
- Research: `docs/research/<slug>.md`. Researcher authors; planner links it in the plan's `research` list.
- Telemetry: `.opencode/plans/` (ignored). Evidence, findings, reviews, remediation and logs only.
- Reuse an existing doc for the task. Never create a parallel doc.
- Docs are Markdown, committed, and contain no secrets.

## 3. Delegation

| Work | Agent |
|---|---|
| Discovery, codebase mapping | `explore` (native) |
| External or comparative research | `paf-researcher` |
| Plan authoring | `paf-planner` |
| Phase implementation | `paf-implementer` |
| Independent review | `paf-reviewer` |
| Test coverage and failures | `paf-test-specialist` |

Rules:

- The coordinator is the only dispatcher. Depth stays at 1.
- Every dispatch includes objective, context, allowed scope, expected output, verification requirement and step budget.
- Workers cannot launch subagents.
- A worker report is not verification.

## 3a. Role effort policy

| Role | Effort | Variant pin |
|---|---|---|
| `paf-planner` | `max` | `provider/model#max` |
| `paf-reviewer` | `max` | `provider/model#max` |
| `paf-researcher` | `max` | `provider/model#max` |
| `paf-test-specialist` | `max` | `provider/model#max` |
| `paf-implementer` | `high` | `provider/model#high` |
| `paf-coordinator` | `high` | `provider/model#high` |

Mechanism: effort is pinned in OpenCode config via `agents.<role>.model` using a model variant (`provider/model#variant`). All roles share the same base `provider/model`; only the `#variant` suffix changes, so this is variant selection, not model switching. Markdown agents support `description`, `mode`, `steps`, `permissions` and the prompt body, and V2 `request` overlays are not sent, so the pin lives in config, not in a prompt. The base `provider/model` is user-specific and `#variant` must be one the model declares. See `config/snippet.jsonc` for the commented example and `./scripts/install.sh --apply-role-policy --role-model <provider/model>` for the opt-in merge.

## 4. Execution

1. Confirm the plan doc exists, `status` is `approved` or `active`, and `paf-validate-plan` passes.
2. Record `phase_base` and set `in_progress`.
3. Dispatch the implementer for exactly one phase.
4. Run `paf-verify --plan docs/plans/<slug>.md --phase <id>`. It runs the declared checks and writes evidence.
5. Dispatch the reviewer against the diff and the evidence.
6. Record findings, run `paf-triage`, fix the auto findings, re-verify, and escalate the rest in one batch.
7. The runner sets `verified`. Repeat for each phase, then run `paf-verify --final`.

The runner owns verification. A worker report is not evidence.

## 5. Gates

- Scope: touched paths inside the declared scope or an approved amendment.
- Checks: declared commands exit 0; no zero-case suites; no unexpected skips.
- Acceptance: each criterion mapped to a check or a documented exception.
- Review: no unresolved blocking finding.
- Docs: plan current; research linked and read.
- Final: `final_checks` pass.

## 6. Budgets

| Budget | Default |
|---|---|
| Phases per plan | 8 (rigorous 12) |
| Repair attempts per failing check | 2 |
| Review rounds per target | 2 |
| Implementer steps | 30 |
| Planner steps | 35 |
| Reviewer steps | 15 |
| Wall clock | 2 hours, advisory |

The runner enforces the repair budget per phase. Review rounds are recorded and stopped by the command. The wall clock is advisory.

At a limit: stop, report, escalate. Do not loop.

## 6a. Commits

Only when `git.checkpoints` is `phase` or `final`:

- `paf-commit-phase --plan docs/plans/<slug>.md --phase <id>` for a verified phase.
- `paf-commit-phase --plan docs/plans/<slug>.md --final` after final checks pass.
- The helper refuses unrelated files, pre-existing dirty paths, missing evidence and unauthorized modes.
- It never pushes, force-pushes, merges protected branches or rewrites history.

Commit messages reference the phase and the evidence revision.

## 7. Escalation

Escalate when requirements are ambiguous, a decision changes public behavior or contracts, a dependency or migration is needed, security or auth is touched, a check cannot run, or the repair budget is exhausted. One batched message, with the finding, the reason and the options.

## 8. Completion

- All phases verified; final checks pass.
- Plan doc `status: complete` and the Human plan `### Outcome` filled in.
- Evidence and review references recorded.
- Commit only if authorized at plan time. Never push.

## 9. Current limits

Phase 2 has the validator, evidence runner and triage. Still missing: remediation revert automation on regression, hard budget enforcement beyond the runner, worktrees and hooks. Until those land, the coordinator follows the budgets manually and says so when reporting.
