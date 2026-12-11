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

```yaml
schema: 1
plan: <slug>
status: draft | approved | active | complete
profile: fast | standard | rigorous
research: [docs/research/<slug>.md]
created: "YYYY-MM-DD"
base_revision: <git sha>
preexisting_dirty: []
git:
  checkpoints: none | phase | final
  branch: <branch>
budget:
  max_phases: 8
  max_repair_attempts: 2
  max_review_rounds: 2
  max_remediation_rounds: 2
phases:
  - id: P01
    name: <name>
    depends_on: []
    phase_base: null
    scope: []
    acceptance: []
    checks:
      - id: unit
        command: <command>
        cwd: .
        timeout_s: 600
        required: true
    status: pending
final_checks: []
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
