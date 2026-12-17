# Personal Agent Framework for OpenCode V2

A small, project-agnostic team of subagents, skills, commands and scripts that adds a phased engineering workflow on top of OpenCode V2. The runtime still owns sessions, models, tools and permissions; this repo owns the behavior.

**PAF** stands for Personal Agent Framework. The `paf-*` agent/skill/script IDs and the `/paf/*` commands are its namespace, used to avoid collisions with built-in and project definitions.

**Status:** Phase 3 — plans, evidence, findings, budgets, safe commits. Worktrees and hooks are later phases.

## Quick start

Requires OpenCode v2.5.1 and Python 3.9+ (stdlib only).

```sh
./scripts/install.sh --dry-run     # inspect
./scripts/install.sh               # copy definitions and scripts
# optional: merge the role effort policy into ~/.config/opencode/opencode.json
./scripts/install.sh --apply-role-policy --role-model <provider/model>
# or copy the keys from config/snippet.jsonc into ~/.config/opencode/opencode.jsonc
# then, in a repository:
/paf/plan auth-session Add refresh-token rotation
/paf/execute auth-session
```

The installer writes a manifest at `~/.config/opencode/paf/manifest.json` and refuses to overwrite files it does not own. It never edits your config unless you pass `--apply-role-policy`; that opt-in merge targets ~/.config/opencode/opencode.json (`$XDG_CONFIG_HOME/opencode/opencode.json` when `XDG_CONFIG_HOME` is set). A plain install exits 0 and leaves config untouched. With `--apply-role-policy`, if you use `opencode.jsonc`, nothing is rewritten: the installer prints a paste-ready `agents` JSON snippet and exits 4, and you apply that snippet manually.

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

## Role effort policy

| Role | Effort | Variant pin |
|---|---|---|
| `paf-planner` | `max` | `provider/model#max` |
| `paf-reviewer` | `max` | `provider/model#max` |
| `paf-researcher` | `max` | `provider/model#max` |
| `paf-test-specialist` | `max` | `provider/model#max` |
| `paf-implementer` | `high` | `provider/model#high` |
| `paf-coordinator` | `high` | `provider/model#high` |

Effort is a per-role config pin on `agents.<role>.model` using a model variant: each role keeps the same base `provider/model` and only the `#variant` suffix differs, so this is variant selection, not model switching. Markdown agents support `description`, `mode`, `steps`, `permissions` and the prompt body, and V2 `request` overlays are not sent, so the pin lives in OpenCode config rather than in an agent prompt. The base model is user-specific and the `#variant` suffix must be a variant the model actually declares. `config/snippet.jsonc` is a commented example, not active placeholder model config.

### Installer contract

`./scripts/install.sh --apply-role-policy --role-model <provider/model>` is the automated path. It also accepts `--dry-run`, `--force-role-models`, `--force`, `--link` and `--copy`.

| Flag | Meaning |
|---|---|
| `--apply-role-policy` | Opt in to merging the six paf role model pins; requires exactly one `--role-model`, may accompany normal install, `--link`, `--copy` and `--dry-run`, and is incompatible with `--uninstall`. |
| `--role-model <provider/model>` | Base model for all six roles; requires exactly one `/` with non-empty provider and model segments and no `#`, whitespace or control characters. The installer appends `#max` or `#high` per the policy. |
| `--force-role-models` | Replace differing existing paf role model pins; without it a differing pin exits 3. |
| `--force` | Overwrite existing files not owned by this installer; does not replace differing role model pins (use `--force-role-models`). |
| `--dry-run` | Print actions including the planned config merge without changing anything. |

Target precedence: the write target is `$CONFIG/opencode.json` where `$CONFIG` is `$XDG_CONFIG_HOME/opencode` or `~/.config/opencode`.

- Existing `opencode.json` or neither file: create or merge `opencode.json`, preserving unrelated keys, other agents and other fields; existing config is backed up and replaced atomically.
- Only `opencode.jsonc` exists: never write; exit 4 prints a paste-ready `agents` JSON snippet to apply manually.
- Both `opencode.json` and `opencode.jsonc` exist: refuse with exit 4 naming both files.
- Config unusable is never rewritten: only `opencode.jsonc`, both files, JSONC comments, unparseable/duplicate-key/NaN JSON, non-object `agents`, non-object paf entries or a symlink/non-regular target exit 4, write nothing and print the paste-ready snippet. See `scripts/install.sh --help` for the full matrix.
- A config write failure prints `error: cannot write ... (config unchanged)`, leaves config unchanged, may already have created a backup, and does not print the snippet.
- `--uninstall` never edits config.

| Exit code | Meaning |
|---|---|
| 0 | ok, including idempotent no-op and `--dry-run` |
| 2 | usage or validation error (bad flags or role-model grammar) |
| 3 | existing paf role model differs; pass `--force-role-models` to replace it |
| 4 | config unusable (jsonc-only, both files, invalid/duplicate JSON, NaN, non-object agents, non-object paf entry, symlink/non-regular target): nothing written, paste-ready snippet printed; config write failure: config unchanged, backup may already exist, no snippet printed |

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
scripts/lib/paf_config.py  installer-only role-policy config helper
docs/        coordinator contract, compatibility pin, evidence model
tests/       installer, unit, Phase 2, Phase 3, schema 2 and docs tests
tests/schema2_test.py  schema 2 plan validator and script compatibility tests
tests/docs_test.py     documentation invariant tests
```

## Tests

```sh
./tests/phase1-smoke.sh
python3 tests/unit_test.py
python3 tests/phase2_test.py
python3 tests/phase3_test.py
python3 tests/schema2_test.py
python3 tests/docs_test.py
```

## Trust

`paf-verify` executes the shell commands declared in the plan. Only verify plans you authored or approved. Logs and evidence tails redact values of environment variables named like `TOKEN`, `SECRET`, `PASSWORD`, `API_KEY` or `PRIVATE_KEY`, but redaction is best effort — do not put secrets in plan commands.

## Non-goals

No custom runtime, scheduler, dashboard, memory database, marketplace or plugin layer. No automatic push or destructive Git. No cross-repo orchestration.

## License

MIT — see [LICENSE](LICENSE).
