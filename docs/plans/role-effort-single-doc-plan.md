---
schema: 1
plan: role-effort-single-doc-plan
status: complete
profile: rigorous
research: []
created: "2026-12-16"
base_revision: HEAD
preexisting_dirty: []
git:
  checkpoints: phase
  branch: main
budget:
  max_phases: 8
  max_repair_attempts: 2
  max_review_rounds: 2
  max_remediation_rounds: 2
  wall_clock_minutes: 180
  token_limit: null
amendments:
  - phase: P05
    paths:
      - scripts/install.sh
      - scripts/lib/paf_config.py
    reason: "Align exit-4 write-failure wording across README and help text (review K1)"
phases:
  - id: P01
    name: Validate and accept schema 2 plans
    depends_on: []
    phase_base: dac699dc69624c6cb0114ec18695f98d4db8d8d9
    scope:
      - scripts/validate-plan
      - tests/schema2_test.py
    acceptance:
      - "validate-plan accepts schema 2 and keeps schema 1 plans accepted as legacy; other schema numbers fail with a clear message"
      - "Schema 2 phases require human_ref equal to the phase own id and acceptance_ref equal to the phase id plus .acceptance; frontmatter acceptance is optional for schema 2 and still required for schema 1"
      - "Schema 2 body requires exactly one Human plan followed by exactly one Machine plan in that order; any other top-level ## heading is an error; headings and lines inside fenced code blocks are ignored"
      - "Human plan requires Goal, Decisions, Risks, Review log, Phase log and Outcome ### subsections plus one exact ### <ID> — <name> heading per phase with an **Acceptance** label and one or more - bullets; extra ### prose headings are allowed except any heading matching the phase-heading pattern must match a frontmatter phase id"
      - "Machine plan contains only ### Phase pointers bullets formatted - <ID>: Human plan / <ID> — <name> equal to frontmatter phase ids and names, plus ### Static pointers with one or more non-empty - <pointer> bullet lines; it contains no mutable statuses or state and no plan or phase status token (draft, approved, active, complete, pending, in_progress, verified, blocked) as a word case-insensitive"
      - "Duplicate or mismatched headings, cross-phase refs, wrong refs, missing acceptance bullets, extra top-level sections and machine-plan mismatches fail with clear phase-specific errors"
      - "tests/schema2_test.py covers valid schema 2, schema 1 regression, body grammar edge cases including static-pointer bullets and forbidden status tokens, and schema 2 compatibility with verify, triage and commit-phase"
    checks:
      - id: schema2-tests
        command: python3 tests/schema2_test.py
        cwd: .
        timeout_s: 180
        required: true
      - id: phase2-regression
        command: python3 tests/phase2_test.py
        cwd: .
        timeout_s: 240
        required: true
      - id: phase3-regression
        command: python3 tests/phase3_test.py
        cwd: .
        timeout_s: 240
        required: true
      - id: unit
        command: python3 tests/unit_test.py
        cwd: .
        timeout_s: 120
        required: true
      - id: self-plan-valid
        command: python3 scripts/validate-plan --plan docs/plans/role-effort-single-doc-plan.md
        cwd: .
        timeout_s: 120
        required: true
    status: verified
  - id: P02
    name: Update schema 2 plan authoring surfaces
    depends_on: [P01]
    phase_base: 9e2681303e820ed7f4ef5d406e827114940d4500
    scope:
      - templates/plan.md
      - agents/planner.md
      - agents/coordinator.md
      - skills/phased-planning/SKILL.md
      - skills/git-checkpoint/SKILL.md
      - commands/paf/plan.md
      - commands/paf/execute.md
      - tests/schema2_test.py
    acceptance:
      - "templates/plan.md uses schema 2 with human_ref and acceptance_ref, optional acceptance, and the exact Human plan then Machine plan body grammar"
      - "agents/planner.md describes schema 2 authoring and raises steps from 25 to 35"
      - "skills/phased-planning/SKILL.md, skills/git-checkpoint/SKILL.md and commands/paf/plan.md require the schema 2 single-doc layout and keep schema 1 as legacy"
      - "skills/git-checkpoint/SKILL.md points phase notes and commit SHAs to the schema 2 Human plan Phase log"
      - "agents/coordinator.md and commands/paf/execute.md replace ## Outcome references with the schema 2 Human plan ### Outcome, covered by tests/schema2_test.py contract assertions"
      - "tests/schema2_test.py asserts the template, planner, git-checkpoint, coordinator and execute contract and still passes schema 1 and schema 2 validation cases"
    checks:
      - id: schema2-tests
        command: python3 tests/schema2_test.py
        cwd: .
        timeout_s: 180
        required: true
      - id: unit
        command: python3 tests/unit_test.py
        cwd: .
        timeout_s: 120
        required: true
      - id: self-plan-valid
        command: python3 scripts/validate-plan --plan docs/plans/role-effort-single-doc-plan.md
        cwd: .
        timeout_s: 120
        required: true
    status: verified
  - id: P03
    name: Add installer role effort pinning
    depends_on: []
    phase_base: c4ced7ddf6f37a35e37e66b161aedfaedbee6503
    scope:
      - scripts/install.sh
      - scripts/lib/paf_config.py
      - tests/phase1-smoke.sh
    acceptance:
      - "install.sh --apply-role-policy --role-model provider/model pins max for paf-planner, paf-reviewer, paf-researcher and paf-test-specialist and high for paf-implementer and paf-coordinator"
      - "--apply-role-policy may accompany normal install, --link, --copy and --dry-run; it requires exactly one --role-model; missing or duplicate --role-model and combining --apply-role-policy with --uninstall are usage errors with exit 2"
      - "--role-model and --force-role-models given without --apply-role-policy are usage errors with exit 2"
      - "All flags, role-model grammar and config usability are validated before any file or config writes; config merge runs only after file installation succeeds"
      - "role-model grammar requires exactly one slash with non-empty provider and model segments and rejects #, whitespace, control characters, /model, provider/ and a/b/c with exit 2; exit codes are 0 ok, 2 usage or validation, 3 differing existing paf role model needing --force-role-models, and 4 unusable config with paste-ready snippets"
      - "--force keeps its existing meaning of overwriting files not owned by this installer; --force-role-models is required to replace differing existing paf role models"
      - "Config merge preserves unrelated keys, other agents and other fields on paf agent entries; creates absent config; is idempotent; backs up existing config before replacing it"
      - "Target precedence uses CONFIG/opencode.json: existing opencode.json or neither file creates or merges it; only opencode.jsonc exists exits 4 without writing and prints a paste-ready snippet; both files exist exits 4 naming both files"
      - "Top-level agents if present must be a JSON object and each existing agents.<paf-role> entry must be a JSON object or absent; unrelated agents.<other> entries are preserved untouched and not type-validated; non-object top-level agents exits 4 with a paste snippet"
      - "JSONC comments or unparseable config are never rewritten and produce exit 4 with a clear error plus paste-ready agents snippet"
      - "Atomic config replace preserves existing file mode and owner; newly created opencode.json is mode 0600; backup directory is mode 0700 and backup file is mode 0600; tests assert mode preservation and backup permissions"
      - "install.sh --help and normal install output describe the --apply-role-policy config exception and --role-model, --force-role-models and exit-code behavior"
      - "scripts/lib/paf_config.py is stdlib only and supports --help; tests/phase1-smoke.sh retains all existing assertions and adds role-policy coverage for absent config, merge, dry-run, idempotence, force and force-role-models, backup permissions, target precedence, JSONC fallback, usage errors including role flags without --apply-role-policy, help text and uninstall preserving config"
    checks:
      - id: install-syntax
        command: bash -n scripts/install.sh
        cwd: .
        timeout_s: 120
        required: true
      - id: config-helper-help
        command: python3 scripts/lib/paf_config.py --help
        cwd: .
        timeout_s: 120
        required: true
      - id: phase1-smoke
        command: ./tests/phase1-smoke.sh
        cwd: .
        timeout_s: 240
        required: true
    status: verified
  - id: P04
    name: Document schema 2 in repo docs
    depends_on: [P02]
    phase_base: 3f7774fe41b3560047aad53c55a964cf1b75d9e5
    scope:
      - README.md
      - docs/coordinator-contract.md
      - docs/evidence-model.md
      - tests/docs_test.py
    acceptance:
      - "README.md Plan minimum shows schema 2 frontmatter with human_ref and acceptance_ref and notes schema 1 remains accepted as legacy"
      - "docs/coordinator-contract.md Docs section describes the human-first single doc with a static Machine plan and updates the planner budget to 35 steps"
      - "docs/coordinator-contract.md Outcome references use the schema 2 Human plan ### Outcome and tests/docs_test.py covers it"
      - "docs/evidence-model.md documents the schema 2 frontmatter and body grammar including Phase log alongside legacy schema 1"
      - "tests/docs_test.py asserts schema 2 docs coverage and planner steps 35 and passes"
    checks:
      - id: docs-tests
        command: python3 tests/docs_test.py
        cwd: .
        timeout_s: 120
        required: true
      - id: schema2-tests
        command: python3 tests/schema2_test.py
        cwd: .
        timeout_s: 180
        required: true
      - id: self-plan-valid
        command: python3 scripts/validate-plan --plan docs/plans/role-effort-single-doc-plan.md
        cwd: .
        timeout_s: 120
        required: true
    status: verified
  - id: P05
    name: Document role effort policy and installer contract
    depends_on: [P03, P04]
    phase_base: dbcb524590eee7f402d5af4c1b526588cf2c6214
    scope:
      - config/snippet.jsonc
      - README.md
      - docs/coordinator-contract.md
      - docs/compatibility.md
      - tests/docs_test.py
    acceptance:
      - "config/snippet.jsonc remains a commented example with a user-specific base model and #variant suffix guidance, not active placeholder model config, showing max and high variants for all six paf roles"
      - "README.md has the role effort policy table, documents --apply-role-policy with --role-model, --force-role-models, --dry-run, exit codes, opencode.json target precedence and the JSONC manual snippet path, and replaces the never-edits-config promise with the explicit opt-in exception"
      - "README.md Quick start explains the installer targets opencode.json and how JSONC users apply the snippet; README.md Tests and Layout sections include tests/schema2_test.py, tests/docs_test.py and scripts/lib/paf_config.py"
      - "docs/coordinator-contract.md records the role effort policy and config variant mechanism"
      - "docs/compatibility.md Native behavior relied on records the OpenCode v2.5.1 Config.AgentEncoded citation, the shorthand regex and object alternative, and the opencode-go/deepseek-v4.1-flash variants low, high and max"
      - "tests/docs_test.py covers policy table, snippet guidance, installer flags and exit codes, target precedence, compatibility citation and README Tests and Layout entries"
    checks:
      - id: docs-tests
        command: python3 tests/docs_test.py
        cwd: .
        timeout_s: 120
        required: true
      - id: phase1-smoke
        command: ./tests/phase1-smoke.sh
        cwd: .
        timeout_s: 240
        required: true
      - id: self-plan-valid
        command: python3 scripts/validate-plan --plan docs/plans/role-effort-single-doc-plan.md
        cwd: .
        timeout_s: 120
        required: true
    status: verified
final_checks:
  - id: phase1-smoke
    command: ./tests/phase1-smoke.sh
    cwd: .
    timeout_s: 240
    required: true
  - id: unit
    command: python3 tests/unit_test.py
    cwd: .
    timeout_s: 120
    required: true
  - id: phase2
    command: python3 tests/phase2_test.py
    cwd: .
    timeout_s: 240
    required: true
  - id: phase3
    command: python3 tests/phase3_test.py
    cwd: .
    timeout_s: 240
    required: true
  - id: schema2
    command: python3 tests/schema2_test.py
    cwd: .
    timeout_s: 180
    required: true
  - id: docs
    command: python3 tests/docs_test.py
    cwd: .
    timeout_s: 120
    required: true
  - id: self-plan
    command: python3 scripts/validate-plan --plan docs/plans/role-effort-single-doc-plan.md
    cwd: .
    timeout_s: 120
    required: true
final_status: verified
---

# Role effort policy and single-doc schema 2 plans

## Goal

Add a documented role-based reasoning effort policy pinned through OpenCode model variants, with an opt-in installer path that safely merges role pins into the user's OpenCode config, and move plan docs to one schema 2 file that carries a human-first narrative plus a static machine pointer map while keeping schema 1 plans valid as legacy.

## Scope

- Role effort policy for the six `paf-*` roles, documented in `config/snippet.jsonc`, `README.md`, `docs/coordinator-contract.md` and `docs/compatibility.md`.
- Opt-in `scripts/install.sh --apply-role-policy --role-model <provider/model>` config merge, backed by `scripts/lib/paf_config.py` and installer smoke tests.
- Schema 2 frontmatter additions, body validation in `scripts/validate-plan`, template/agent/skill/command/doc updates, and schema 2 tests while keeping schema 1 accepted.
- Out of scope: schema 1 migration tooling, behavior changes to `verify`, `triage` or `commit-phase`, config rewriting of JSONC files, and automatic commits.

## Non-goals

- No automatic model switching, per-turn effort control, prompt edits or provider/model request overlays.
- No config edits during uninstall, no interactive config editor and no JSONC comment-preserving writer.
- No new runtime dependencies; Python remains 3.9+ stdlib only and Bash remains the installer shell.
- No HTML anchors or generated links in plan bodies.
- No active placeholder model config in `config/snippet.jsonc`; it stays a commented example.

## Assumptions

- Verified OpenCode v2.5.1 variant support: the config schema defines `agents` entries as `Config.AgentEncoded`, whose `model` is either shorthand matching `^[^/#]+\/[^#]+(?:#[^#]+)?$` (`provider/model#variant`) or an object `{providerID, model, variant}`; the `opencode-go/deepseek-v4.1-flash` models list declares variants `low`, `high` and `max`.
- `scripts/verify`, `scripts/triage` and `scripts/commit-phase` depend only on frontmatter fields (`plan`, `status`, `phases[].id/status/scope/checks/phase_base`, budgets and evidence), so schema 2 body additions do not require script changes.
- Tests run from the repository root without network access; installer tests isolate config through `XDG_CONFIG_HOME`.
- This plan doc itself stays schema 1 so it validates before and after schema 2 support lands.

## Decisions

- **Effort policy:** `max` for `paf-planner`, `paf-reviewer`, `paf-researcher`, `paf-test-specialist`; `high` for `paf-implementer`, `paf-coordinator`. Same base model with different `#variant` suffixes; no model switching.
- **Mechanism:** per `docs/compatibility.md`, markdown agents support only description, mode, steps and permissions, and V2 `request` overlays are not sent. Effort is therefore a config-level `agents.<role>.model` pin, not an agent prompt edit.
- **Variant support (verified):** OpenCode v2.5.1 config schema defines `agents` map entries as `Config.AgentEncoded`. Its `model` is either shorthand matching `^[^/#]+\/[^#]+(?:#[^#]+)?$` (`provider/model#variant`) or an object `{providerID, model, variant}`. For `opencode-go/deepseek-v4.1-flash` the models list declares effort variants `low`, `high`, `max`. Chosen form is the string `provider/model#variant`; the object form is a valid alternative. P05 records this citation in `docs/compatibility.md` under Native behavior relied on.
- **Installer CLI:** `./scripts/install.sh --apply-role-policy --role-model provider/model [--dry-run] [--force] [--force-role-models]` plus existing `--link` and `--copy`. `--apply-role-policy` may accompany normal install, `--link`, `--copy` and `--dry-run`. It requires exactly one `--role-model`; missing or duplicate `--role-model` is usage error exit 2. It is incompatible with `--uninstall` (exit 2). `--role-model` and `--force-role-models` given without `--apply-role-policy` are usage error exit 2. `--force` keeps its meaning of overwriting existing files not owned by this installer; `--force-role-models` is the separate flag for differing existing paf role models. Role-model grammar requires exactly one `/`, non-empty provider and model segments, and no `#`, whitespace or control characters; `/model`, `provider/` and `a/b/c` are rejected exit 2. All flags, role-model grammar and config usability are validated before any file or config writes; config merge runs only after file installation succeeds, and precheck failures write nothing. Exit codes: 0 ok, 2 usage or validation, 3 role-model conflict needing `--force-role-models`, 4 config unusable (prints a paste-ready `agents` snippet). Help and normal output document this. Rejected alternative: a standalone config command or interactive editor.
- **Installer safety and targets:** merge target is `$CONFIG/opencode.json` (from `$XDG_CONFIG_HOME/opencode` or `~/.config/opencode`). If only `opencode.json` exists, or neither file exists, create or merge `opencode.json`. If only `opencode.jsonc` exists, never write: exit 4 with a paste-ready snippet. If both exist, refuse with exit 4 naming both files. Existing strict JSON is merged, preserving unrelated keys, other agents and other fields on paf agent entries. Top-level `agents`, if present, must be a JSON object; each existing `agents.<paf-role>` entry must be a JSON object or be absent; unrelated `agents.<other>` entries are preserved untouched and not type-validated; non-object top-level `agents` exits 4 with a paste snippet. JSONC comments or unparseable config are never rewritten and exit 4 with a clear error and paste-ready snippet. Existing differing paf role models require `--force-role-models` (else exit 3). Second run with identical pins is a no-op. Writes are atomic via temp file and rename; existing file mode and owner are preserved, a newly created `opencode.json` is mode 0600, backup directory is mode 0700 and backup file is mode 0600, and backups go under `$XDG_CONFIG_HOME/opencode/paf-backups/<timestamp>/`. `--uninstall` never edits config. Installed file writes happen only after all prechecks pass.
- **Schema 2 frontmatter:** schema 2 adds per-phase `human_ref` and `acceptance_ref`. `human_ref` MUST equal the phase's own `id`; `acceptance_ref` MUST equal `"<id>.acceptance"`. The `acceptance` list is optional for schema 2 and remains required for schema 1. Schema 1 remains accepted unchanged.
- **Schema 2 body grammar:** fenced code blocks are ignored for heading and grammar validation. Exactly one `## Human plan` followed by exactly one `## Machine plan`, both required in that order; any other top-level `##` heading is an error. All Human plan prose lives in `###` subsections: required `### Goal`, `### Decisions`, `### Risks`, `### Review log`, `### Phase log` (per-phase notes and commit SHAs) and `### Outcome`, plus exactly one `### <ID> — <name>` per frontmatter phase using EM DASH (U+2014) where `<name>` equals the frontmatter `name` exactly. Extra prose `###` headings are allowed except any heading matching the phase-heading pattern `^### ([A-Za-z0-9_.-]+) — ` must resolve to a frontmatter phase id. Each phase section contains a `**Acceptance**` label followed by one or more `- ` bullets: the block starts after the label, allows blank lines between bullets, and terminates at the next Markdown heading line (a blank line immediately before that heading is allowed) or at the end of the phase section; any other non-bullet line inside the block is an error. `## Machine plan` contains only `### Phase pointers` with bullets `- <ID>: Human plan / <ID> — <name>` matching frontmatter ids and names, and `### Static pointers` with one or more non-empty `- <pointer>` bullet lines (validator requires at least one); it contains no mutable statuses or state. Mechanically, `## Machine plan` must not contain any plan or phase status token (`draft`, `approved`, `active`, `complete`, `pending`, `in_progress`, `verified`, `blocked`) as a whole word, case-insensitive. Pure Markdown refs, no HTML anchors.
- **Schema 2 validation:** strict refs: `human_ref` equals phase id and `acceptance_ref` equals phase id plus `.acceptance`; duplicate headings, cross-phase refs and name mismatches are errors. Every Human plan phase heading matches a frontmatter id; each referenced phase section resolves to exactly one `**Acceptance**` block with at least one bullet; Machine plan phase pointers exactly equal frontmatter phase ids and names; other top-level `##` headings, missing/duplicate sections, wrong refs and machine-plan mismatches fail with phase-specific messages. Schema 1 validation rules are unchanged.
- **Authoring surfaces:** planner raises `steps` from 25 to 35; `templates/plan.md`, `agents/planner.md`, `agents/coordinator.md`, `skills/phased-planning/SKILL.md`, `skills/git-checkpoint/SKILL.md`, `commands/paf/plan.md` and `commands/paf/execute.md` describe schema 2; phase logs and commit SHAs point to the Human plan `### Phase log` and Outcome references point to the Human plan `### Outcome`.
- **Snippet:** `config/snippet.jsonc` remains a commented example with a user-specific base model and `#variant` suffix guidance, not active placeholder model config.
- **Tests:** new `tests/schema2_test.py` for schema 2 validator and script compatibility, new `tests/docs_test.py` for doc invariants, and additive assertions in `tests/phase1-smoke.sh` that retain all existing checks and add installer config safety, permission and CLI behavior coverage. Existing schema 1 fixtures and test files remain passing.
- **No code changes to `verify`, `triage` or `commit-phase`:** inspection shows frontmatter-only dependencies; schema 2 compatibility is proven by tests in P01.

## Risks

- Installer could clobber user config. Likelihood medium; mitigation: strict JSON only, prechecks before writes, backup, atomic replace preserving mode and owner, `--force-role-models` for differing pins, target precedence refusal, JSONC manual fallback, dry-run and smoke tests.
- Schema 2 body parsing could reject valid prose or accept drift. Likelihood medium; mitigation: fixed heading and pointer grammar, fenced-block skipping, phase-specific errors, positive and negative tests, legacy schema 1 retained.
- Scripts could accidentally depend on `acceptance` or body content. Likelihood low; mitigation: frontmatter contract unchanged, schema 2 compatibility tests for `verify`, `triage` and `commit-phase`.
- README and coordinator contract are touched by both topics. Likelihood high; mitigation: P05 depends on P04 and both are sequential.
- Provider variant names may differ. Likelihood medium; mitigation: verified schema citation recorded in `docs/compatibility.md`, policy records default suffixes, example stays user-specific and config remains user-editable.

## Research

- none

## Review log

- 2026-12-16 — round-1 `paf-reviewer`: verdict "approve with fixes". Findings F1–F11: installer CLI semantics and exit codes, config/backup permissions, verified OpenCode variant support citation, strict schema 2 refs, exact body grammar, Human plan Phase log plus git-checkpoint wording, installer help exception text, role-model grammar and agents map typing, opencode.json target precedence, README Tests/Layout and snippet status, additive phase1 smoke assertions. All recommended resolutions are incorporated in Decisions, Assumptions, phase scopes/acceptance and this log. Awaiting re-review.
- 2026-12-16 — round-2 `paf-reviewer`: verdict "approve with fixes". Findings F12–F14: coordinator and execute Outcome references moved to P02 scope/acceptance plus coordinator-contract P04 acceptance, role flags without `--apply-role-policy` are exit 2 usage errors, and Static pointers bullets plus forbidden status-token rule encoded in grammar, P01 acceptance and tests coverage. All three resolutions are incorporated.

## Phase log

### P01

- Status: verified (`9e26813`), runner evidence 5/5 checks passed.
- Checks: schema2-tests, phase2-regression, phase3-regression, unit, self-plan-valid.
- Review: round-1 findings G1–G5 fixed (preamble phase headings, Acceptance label indent, fence test, omitted-acceptance compatibility, HTML anchor rejection); round-2 approve.
- Notes: `git add -N` on the plan doc was used so the untracked `docs/plans/` directory did not trip the scope check.

### P02

- Status: verified (`c4ced7d`), runner evidence 3/3 checks passed.
- Checks: schema2-tests, unit, self-plan-valid.
- Review: round-1 findings H1–H4 fixed (stronger Outcome/schema-1 negative assertions, planner wording, template static pointers); H5 stale-evidence warning accepted as advisory; round-2 approve.

### P03

- Status: verified (`3f7774f`), runner evidence 3/3 checks passed.
- Checks: install-syntax, config-helper-help, phase1-smoke.
- Review: round-1 findings I1–I8 fixed (OSError to exit 4, strict JSON NaN/duplicate keys, installer-only helper wording, backup tree 0700/0600, tightened smoke assertions, help alignment, object-pin message); optional nits N1/N2 accepted; round-2 approve.

### P04

- Status: verified (`dbcb524`), runner evidence 3/3 checks passed.
- Checks: docs-tests, schema2-tests, self-plan-valid.
- Review: round-1 findings J1–J6 fixed (README Plan minimum made validator-valid and validated by docs_test, acceptance-block wording, validator-shaped examples, stronger assertions, UTF-8); round-2 approve.

### P05

- Status: verified (`9006e08`), runner evidence 3/3 checks passed with amendment for `scripts/install.sh` and `scripts/lib/paf_config.py`.
- Checks: docs-tests, phase1-smoke, self-plan-valid.
- Review: round-1 findings K1–K5 fixed (exit-4/write-failure wording across README and help texts, `--force` table row, variant-pin column assertions, JSONC qualification, prompt-body wording); round-2 approve.

## Outcome

- Shipped: role effort policy (max for planner/reviewer/researcher/test-specialist, high for implementer/coordinator) documented in `config/snippet.jsonc`, README and coordinator contract, with opt-in `install.sh --apply-role-policy --role-model <provider/model>` config merge (`scripts/lib/paf_config.py`, safe JSON merge, backups, exit codes 0/2/3/4) and verified OpenCode v2.5.1 variant citation in `docs/compatibility.md`; plan-doc schema 2 validator and authoring surfaces (template, planner/coordinator agents, skills, commands), docs, and new `tests/schema2_test.py` and `tests/docs_test.py`; legacy schema 1 remains accepted.
- Checks run: phase checks all verified; final checks 7/7 passed (`phase1-smoke`, `unit`, `phase2`, `phase3`, `schema2`, `docs`, `self-plan`); plan status `complete`, `final_status: verified`.
- Residual risk and follow-ups: stale-evidence warnings for earlier phases are advisory and expected from ordered overlapping scopes; optional hardening nits N1/N2 on `paf_config.py` accepted; provider variant names remain user/model-specific and must be supplied by the user; commits were made per phase under `git.checkpoints: phase` (P01–P05), final commit pending via `paf-commit-phase --final`; no push.
