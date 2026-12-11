#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/paf-smoke.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

export XDG_CONFIG_HOME="$TMP/config"
export PAF_BIN="$TMP/bin"
CONFIG="$XDG_CONFIG_HOME/opencode"

echo "1. dry run"
"$ROOT/scripts/install.sh" --dry-run >/dev/null
test ! -e "$CONFIG/agents/paf-coordinator.md"

echo "2. install"
"$ROOT/scripts/install.sh" >/dev/null
test -e "$CONFIG/agents/paf-coordinator.md"
test -e "$CONFIG/agents/paf-researcher.md"
test -e "$CONFIG/skills/paf-phased-planning/SKILL.md"
test -e "$CONFIG/commands/paf/plan.md"
test -f "$CONFIG/paf/manifest.json"
test -x "$TMP/bin/paf-verify"
test -x "$TMP/bin/paf-commit-phase"
test -f "$CONFIG/paf/lib/paf_common.py"

echo "3a. installed scripts import"
"$TMP/bin/paf-validate-plan" --help >/dev/null
"$TMP/bin/paf-verify" --help >/dev/null
"$TMP/bin/paf-triage" --help >/dev/null
"$TMP/bin/paf-commit-phase" --help >/dev/null
grep -q '"kind": "agent"' "$CONFIG/paf/manifest.json"
grep -q '"kind": "skill"' "$CONFIG/paf/manifest.json"
grep -q '"kind": "command"' "$CONFIG/paf/manifest.json"
grep -q '\.opencode/plans/\*\*' "$CONFIG/agents/paf-implementer.md"

echo "3. idempotent reinstall"
"$ROOT/scripts/install.sh" >/dev/null
test -e "$CONFIG/agents/paf-coordinator.md"

echo "4. uninstall"
"$ROOT/scripts/install.sh" --uninstall >/dev/null
test ! -e "$CONFIG/agents/paf-coordinator.md"
test ! -e "$CONFIG/skills/paf-phased-planning"
test ! -e "$CONFIG/commands/paf/plan.md"
test ! -f "$CONFIG/paf/manifest.json"
test ! -e "$TMP/bin/paf-verify"
test ! -e "$TMP/bin/paf-commit-phase"

echo "phase1 smoke ok"
