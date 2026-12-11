# Changelog

## 0.3.0 — Phase 3: gates, budgets and safety

- `paf-verify` enforces the per-phase repair budget and refuses a third blocked attempt.
- Added `--baseline` to record pre-existing failures without changing status, including on a pending phase.
- Added `--revert-last-batch` to revert a clean remediation batch when checks regress; refuses batches outside the phase scope.
- Evidence now carries a `worktree_digest` of the verified files; validation warns when they change.
- Added `paf-commit-phase`: requires `git.checkpoints` authorization, verified evidence, scope-only paths, and leaves unrelated or pre-existing dirty files untouched. Supports `--phase` and `--final`, including amendment paths. Never pushes.
- Added hard Git `policies` to the config snippet: push, hard reset, clean, branch delete.
- Added the `git-checkpoint` skill.
- Added Phase 3 tests for commit refusal, scoped commits, revert, budget exhaustion and baseline.

## 0.2.0 — Phase 2: durable plans and evidence

- Added `paf-validate-plan`: schema, phase, dependency, scope, placeholder, research-link and evidence-consistency checks.
- Added `paf-verify`: lock, phase range, scope diff, amendments, timeouts, supported case-count parsers, per-check logs, NDJSON evidence, phase and final status.
- Added `paf-triage`: findings ledger and deterministic auto-fix versus escalate classification.
- Added `verification`, `session-resume` and `remediation` skills.
- Added `/paf/verify` and `/paf/resume` commands; upgraded `/paf/plan`, `/paf/execute` and `/paf/review` to use the validator, evidence and findings ledger.
- Installer now installs scripts to `~/.local/bin` and the shared library to `~/.config/opencode/paf/lib`.
- Added the Phase 2 smoke test.
- Hardening: `paf-verify` runs the validator first; creates `.opencode/plans/.gitignore`; uses `*` vs `**` glob semantics; warns on stale evidence; counts Go cases; rejects duplicate YAML keys, missing `phase_base`, bad budgets and negative timeouts.
- Installer backs up collision targets before `--force`, removes stale framework-owned definitions on reinstall, and redacts secret-like environment values from logs.
- Triage accepts `--fix-files` and `--fix-lines` and escalates oversized fixes.

## 0.1.0 — Phase 1: native MVP

- Added six agents: coordinator, planner, researcher, implementer, reviewer, test specialist.
- Added six skills: phased planning, research, phase execution, code review, plan review, systematic debugging.
- Added four commands: `/paf/plan`, `/paf/research`, `/paf/execute`, `/paf/review`.
- Added plan and research templates under `templates/`.
- Added the installer with dry-run, copy/link, manifest, collision detection and uninstall.
- Added the Phase 1 smoke test.
- Added the coordinator contract, compatibility pin and evidence model documents.

Not yet included: evidence runner, plan validator, findings ledger, deterministic triage, auto-remediation, budgets enforcement, worktrees, hooks. Those are Phase 2 and later.
