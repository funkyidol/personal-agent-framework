---
schema: 2
plan: example-slug
status: draft
profile: standard
research: []
created: "2026-12-11"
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
  wall_clock_minutes: 120
  token_limit: null
amendments: []
phases:
  - id: P01
    name: Replace with the first phase
    human_ref: P01
    acceptance_ref: P01.acceptance
    depends_on: []
    phase_base: null
    scope:
      - path/to/module/**
    # acceptance is optional in schema 2; the Human plan **Acceptance** bullets are canonical.
    # acceptance:
    #   - Replace with a verifiable outcome
    checks:
      - id: unit
        command: ./gradlew test    # replace with the project's unit-test command
        cwd: .
        timeout_s: 600
        required: true
      - id: lint
        command: ./gradlew ktlintCheck    # replace with the project's lint command
        cwd: .
        timeout_s: 300
        required: true
    status: pending
final_checks:
  - id: e2e
    command: ./gradlew integrationTest    # replace with the project's integration or E2E command
    cwd: .
    timeout_s: 1800
    required: true
final_status: pending
---

# Replace with the feature name

## Human plan

### Goal

One paragraph. What changes and why.

### Scope

- In scope.
- Out of scope.

### Non-goals

- Explicitly excluded.

### Assumptions

- What must be true for this plan to hold.

### Decisions

- Architecture and interface decisions, with the alternative rejected.

### Risks

- Risk, likelihood, mitigation.

### Research

- `docs/research/<slug>.md` or "none".

### P01 — Replace with the first phase

**Acceptance**

- Replace with a verifiable outcome.

### Review log

- Date, reviewer, verdict, blocking findings, resolution.

### Phase log

- P01: notes, check commands and exact results, review findings and resolution, commit SHA.

### Outcome

- What shipped.
- Checks run and final result.
- Residual risk and follow-ups.

## Machine plan

### Phase pointers

- P01: Human plan / P01 — Replace with the first phase

### Static pointers

- docs/plans/example-slug.md
- docs/research/example-slug.md
- path/to/module/src
