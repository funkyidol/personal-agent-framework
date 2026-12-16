# Personal Agent Framework for OpenCode V2

A small, project-agnostic team of subagents, skills, commands and scripts that adds a phased engineering workflow on top of OpenCode V2. The runtime still owns sessions, models, tools and permissions; this repo owns the behavior.

**PAF** stands for Personal Agent Framework. The `paf-*` agent/skill/script IDs and the `/paf/*` commands are its namespace, used to avoid collisions with built-in and project definitions.

**Status:** Phase 3 — plans, evidence, findings, budgets, safe commits. Worktrees and hooks are later phases.

## Quick start

Requires OpenCode v2.5.1 and Python 3.9+ (stdlib only).

```sh
./scripts/install.sh --dry-run     # inspect
./scripts/install.sh               # copy definitions and scripts
# copy the keys from config/snippet.jsonc into ~/.config/opencode/opencode.jsonc
# then, in a repository:
/paf/plan auth-session Add refresh-token rotation
/paf/execute auth-session
```

The installer writes a manifest at `~/.config/opencode/paf/manifest.json`, refuses to overwrite files it does not own, and never edits your config.

## Commands

| Command | Purpose |
|---|---|
| `/paf/plan <slug> <goal>` | Planner writes `docs/plans/<slug>.md`; reviewer checks it. |
| `/paf/research <slug> <question>` | Researcher writes `docs/research/<slug>.md` with sources and a recommendation. |
| `/paf/execute <slug>` | Execute phases with evidence and remediation. |
| `/paf/review <target> [--report-only]` | Independent review; mechanical findings auto-fix, judgment findings escalate. |
| `/paf/verify <slug> <phase>` | Run the evidence runner only. |
| `/paf/resume <slug>` | Recover from plan docs, evidence and Git state. |

## Scripts

| Script | Purpose |
|---|---|
| `paf-validate-plan --plan <doc>` | Validate schema, phases, dependencies, scopes, checks, research links and evidence. |
| `paf-verify --plan <doc> --phase <id>` | Run checks, enforce scope and budget, write evidence, set status. |
| `paf-verify --plan <doc> --final` | Run final checks after every phase is verified. |
| `paf-verify --plan <doc> --phase <id> --baseline` | Record pre-existing failures without changing status. |
| `paf-verify ... --revert-last-batch` | Undo a clean remediation batch when checks regress. |
| `paf-triage --plan <doc> --target <target> [--json]` | Split findings into auto-fix and escalate. |
| `paf-triage ... --fix-files 4 --fix-lines 250` | Escalate an oversized fix. |
| `paf-commit-phase --plan <doc> --phase <id>` | Scoped commit of a verified phase. |
| `paf-commit-phase --plan <doc> --final` | Scoped commit after final checks. |

`paf-verify` also accepts `--dry-run`. `paf-commit-phase` also accepts `--dry-run`, refuses unrelated files and never pushes.

## Workflow

1. **Plan.** The planner writes a phased plan with scopes, acceptance criteria and exact checks per phase.
2. **Review.** The reviewer checks the plan before work; plan-hygiene findings are fixed, judgment findings escalate.
3. **Execute one phase.** The implementer works inside the phase scope.
4. **Verify.** `paf-verify` runs the declared checks and records evidence. A phase is `verified` only when required checks pass and every touched path is in scope.
5. **Review and remediate.** Findings go to `.opencode/plans/<slug>.findings.ndjson`; triage fixes the mechanical ones, re-verifies, and escalates the rest.
6. **Repeat.** The repair budget stops loops. Final checks run after all phases.
7. **Commit.** Only if `git.checkpoints` allows it, and only through `paf-commit-phase`.

## Repository docs

```text
docs/plans/<slug>.md                  # committed plan doc (frontmatter + narrative)
docs/research/<slug>.md               # committed research doc
.opencode/plans/<slug>.evidence.ndjson
.opencode/plans/<slug>.findings.ndjson
.opencode/plans/<slug>.reviews.ndjson
.opencode/plans/<slug>.remediations.ndjson
.opencode/plans/logs/
.opencode/plans/<slug>.lock
```

`docs/` is committed; `.opencode/plans/` is ignored telemetry.

## Plan minimum

A plan is one schema 2 doc: frontmatter plus a human-first body with a `## Human plan` narrative and a static `## Machine plan` pointer map. `templates/plan.md` is the canonical skeleton. This example is a complete plan doc:

```markdown
---
schema: 2
plan: auth-session
status: draft            # draft | approved | active | complete
profile: standard        # fast | standard | rigorous
research: []             # paths under docs/research/ must exist
created: "2026-12-16"
base_revision: HEAD
preexisting_dirty: []
git:
  checkpoints: none
  branch: main
budget:
  max_phases: 8
  max_repair_attempts: 2
  max_review_rounds: 2
  max_remediation_rounds: 2
amendments: []
phases:
  - id: P01
    name: Add session repository
    human_ref: P01                     # must equal the phase id
    acceptance_ref: "P01.acceptance"   # must equal <id>.acceptance
    depends_on: []
    phase_base: null
    scope: [auth/repository/**, tests/auth/repository/**]
    # acceptance is optional in schema 2; the Human plan **Acceptance** bullets are canonical.
    checks:
      - id: unit
        command: ./gradlew test --tests '*AuthRepositoryTest'
        cwd: .
        timeout_s: 600
        required: true
    status: pending
final_checks:
  - id: e2e
    command: ./gradlew integrationTest
    cwd: .
    timeout_s: 1800
    required: true
final_status: pending
---

# Auth session

## Human plan

### Goal

Add a session repository with refresh-token rotation.

### Decisions

- Store sessions in the existing auth module.

### Risks

- Low; the repository replaces the inline session lookup.

### P01 — Add session repository

**Acceptance**

- Successful login returns a session.

### Review log

- Pending review.

### Phase log

- P01: pending.

### Outcome

- Not yet implemented.

## Machine plan

### Phase pointers

- P01: Human plan / P01 — Add session repository

### Static pointers

- docs/plans/auth-session.md
- auth/repository
```

Add research paths to the frontmatter `research` list (`docs/research/<slug>.md`) only when those files exist; a missing research doc is a validation error. The `acceptance` frontmatter list is optional for schema 2 and still required for schema 1. Schema 1 remains accepted as legacy; author new plans as schema 2. The Machine plan is a static pointer map with no statuses or state, and plan bodies use pure Markdown references rather than HTML anchors.

A plan with no phases, no required check, placeholder commands, cycles or a `verified` status without evidence is rejected.

## What is enforced

- **Scope:** touched paths must match the phase scope or an approved amendment.
- **Checks:** exit 0, observable test count where declared, no timeouts or zero-case suites.
- **Budget:** two review rounds per target; two blocked repair attempts per phase; native `steps` caps.
- **Evidence:** append-only NDJSON with logs, digest and a content digest of verified files.
- **Commits:** `paf-commit-phase` requires authorization, verified evidence, scope-only paths and leaves unrelated changes alone.

## Layout

```text
agents/      six role definitions
skills/      ten procedures
commands/    six /paf/* entry points
templates/   plan and research templates
scripts/     installer, validator, verifier, triage, commit helper, shared lib
docs/        coordinator contract, compatibility pin, evidence model
tests/       installer, unit, Phase 2 and Phase 3 tests
```

## Tests

```sh
./tests/phase1-smoke.sh
python3 tests/unit_test.py
python3 tests/phase2_test.py
python3 tests/phase3_test.py
```

## Trust

`paf-verify` executes the shell commands declared in the plan. Only verify plans you authored or approved. Logs and evidence tails redact values of environment variables named like `TOKEN`, `SECRET`, `PASSWORD`, `API_KEY` or `PRIVATE_KEY`, but redaction is best effort — do not put secrets in plan commands.

## Non-goals

No custom runtime, scheduler, dashboard, memory database, marketplace or plugin layer. No automatic push or destructive Git. No cross-repo orchestration.
