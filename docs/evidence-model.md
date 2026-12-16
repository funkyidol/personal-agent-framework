# Evidence model

Phase 2 implements the runner. This document fixes the schemas and rules so prompts and scripts agree.

## Artifacts

| Artifact | Path | Committed |
|---|---|---|
| Plan doc | `docs/plans/<slug>.md` | Yes |
| Research doc | `docs/research/<slug>.md` | Yes |
| Evidence | `.opencode/plans/<slug>.evidence.ndjson` | No |
| Findings | `.opencode/plans/<slug>.findings.ndjson` | No |
| Reviews | `.opencode/plans/<slug>.reviews.ndjson` | No |
| Remediation | `.opencode/plans/<slug>.remediations.ndjson` | No |
| Logs | `.opencode/plans/logs/` | No |
| Ignore rule | `.opencode/plans/.gitignore` | No |
| Lock | `.opencode/plans/<slug>.lock` | No |

All telemetry is NDJSON: one object per line, append-only. The lock serializes writers.

## Plan doc frontmatter

Schema 2 is the default plan format. It keeps every schema 1 frontmatter field and adds per-phase `human_ref` and `acceptance_ref`; plan docs are now one file carrying both the human-first narrative and the static machine pointer map.

```yaml
schema: 2
plan: auth-session
status: draft            # draft | approved | active | complete
profile: standard        # fast | standard | rigorous
research: []             # paths under docs/research/ must exist when listed
created: "2026-12-16"
base_revision: HEAD
preexisting_dirty: []
git:
  checkpoints: none      # none | phase | final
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
    scope:
      - auth/repository/**
      - tests/auth/repository/**
    # acceptance is optional in schema 2; the Human plan **Acceptance** bullets are canonical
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
```

`human_ref` MUST equal the phase's own `id` and `acceptance_ref` MUST equal `<id>.acceptance`. The frontmatter `acceptance` list is optional for schema 2. `scope` must be a non-empty list, at least one check per phase must be required, and a `standard` or `rigorous` profile requires at least one required final check. Commands must be real commands with no `<...>` placeholders.

## Plan doc body (schema 2)

- Top-level sections: exactly one `## Human plan` followed by exactly one `## Machine plan`, in that order. Any other top-level `##` heading is an error. Headings and lines inside fenced code blocks are ignored.
- `## Human plan` carries the human-first narrative in `###` subsections: required `### Goal`, `### Decisions`, `### Risks`, `### Review log`, `### Phase log` and `### Outcome`, plus exactly one `### <ID> — <name>` per frontmatter phase using an em dash where `<name>` equals the frontmatter `name` exactly. Extra prose `###` headings are allowed, except any heading matching the phase-heading pattern must resolve to a frontmatter phase id.
- Each phase section contains an `**Acceptance**` label. The block starts after the label (blank lines are allowed immediately after the label and between bullets), requires one or more non-empty `- ` bullets as the canonical acceptance criteria, and ends at the next Markdown heading or the end of the phase section. Any other non-bullet line inside the block, or zero bullets, is an error.
- `### Phase log` records per-phase notes and commit SHAs.
- `## Machine plan` is a static pointer map and contains no mutable statuses or state: only `### Phase pointers` with `- <ID>: Human plan / <ID> — <name>` bullets matching the frontmatter phase ids and names, and `### Static pointers` with one or more non-empty `- <pointer>` bullet lines. No plan or phase status token (`draft`, `approved`, `active`, `complete`, `pending`, `in_progress`, `verified`, `blocked`) is allowed as a word in `## Machine plan`.
- Plan bodies use pure Markdown references: no HTML anchors.

Duplicate or mismatched headings, cross-phase refs, wrong refs, missing acceptance bullets, extra top-level sections and machine-plan mismatches are validation errors.

## Plan doc frontmatter (legacy schema 1)

Schema 1 remains accepted unchanged as legacy. Schema 1 phases omit `human_ref` and `acceptance_ref`, require a non-empty `acceptance` list, and have no body grammar: the body may be arbitrary Markdown.

```yaml
schema: 1
plan: auth-session
status: draft            # draft | approved | active | complete
profile: standard        # fast | standard | rigorous
research: []             # paths under docs/research/ must exist when listed
created: "2026-12-16"
base_revision: HEAD
preexisting_dirty: []
git:
  checkpoints: none      # none | phase | final
  branch: main
budget:
  max_phases: 8
  max_repair_attempts: 2
  max_review_rounds: 2
  max_remediation_rounds: 2
phases:
  - id: P01
    name: Add session repository
    depends_on: []
    phase_base: null
    scope:
      - auth/repository/**
      - tests/auth/repository/**
    acceptance:
      - Successful login returns a session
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
```

## Evidence entry

```json
{"schema":1,"plan":"<slug>","plan_doc":"docs/plans/<slug>.md","phase":"P01","attempt":1,"phase_base":"<sha>","revision":"<sha>","started":"<iso>","finished":"<iso>","scope":{"declared":[],"excluded":[],"touched":[],"ok":true},"checks":[{"id":"unit","command":"<command>","cwd":".","result":"passed","exit":0,"duration_ms":0,"observed_cases":0,"output_log":".opencode/plans/logs/<slug>.P01.unit.1.log","output_digest":"sha256:..."}],"result":"verified"}
```

Check results: `passed`, `failed`, `timeout`, `not_run`. Phase results: `verified`, `failed`, `blocked`, `baseline`. A `baseline` entry records pre-existing failures and does not change status. A missing or unobservable required check blocks; it never passes.

Evidence also carries `worktree_digest`, a hash of the verified files. Validation warns when those files change afterwards.

## Findings entry

```json
{"schema":1,"id":"F1","plan":"<slug>","target":"phase:P01","source":"reviewer","category":"lint","severity":"minor","judgment":false,"file":"path","line":1,"summary":"...","status":"open","at":"<iso>"}
```

Categories: `formatting`, `lint`, `typo`, `plan-hygiene`, `coverage`, `docs`, `evidence`, `api`, `dependency`, `schema`, `security`, `architecture`, `test-integrity`, `ambiguous`. Status: `open`, `auto_fixed`, `escalated`, `wontfix`.

## Review entry

```json
{"schema":1,"plan":"<slug>","target":"phase:P01","round":1,"reviewer":"paf-reviewer","verdict":"changes_requested","finding_ids":["F1"],"at":"<iso>"}
```

## Remediation entry

```json
{"schema":1,"plan":"<slug>","target":"phase:P01","round":1,"finding_ids":["F1"],"owner":"paf-implementer","files":[],"clean_at_start":true,"result":"fixed","checks":"passed","at":"<iso>"}
```

`result` is `fixed`, `reverted`, `partial` or `refused`. A revert is recorded when a clean batch breaks checks and its files are restored.

## Writer rules

- Planner: plan doc content while `draft`.
- Researcher: research doc.
- Coordinator: plan status after approval, logs, amendments, review records, outcome.
- Runner: evidence, logs, `verified`, `final_status`.
- No other agent writes docs or telemetry.
- Humans approve amendments and verification exceptions.

## Triage

| Category | Default |
|---|---|
| formatting, lint, typo, plan-hygiene (draft), coverage, docs, evidence | auto |
| api, dependency, schema, security, architecture, test-integrity, ambiguous, `judgment: true` | escalate |

Auto-remediation never commits, expands scope, weakens tests, or touches auth, security, contracts, dependencies or migrations.

## Failure semantics

- A required check that fails, times out or cannot run blocks the phase.
- A suite that discovers zero cases fails when `min_cases` is declared.
- A regression after an auto-fix reverts the batch's files when they were clean at batch start.
- Missing evidence is not a pass. Unknown state is `blocked`, not `verified`.
