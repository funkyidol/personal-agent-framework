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

mode_of() {
  python3 -c 'import os,sys; print(format(os.stat(sys.argv[1]).st_mode & 0o777, "o"))' "$1"
}

run_code() {
  local expected="$1"; shift
  local rc
  set +e
  "$@" >"$TMP/run.out" 2>"$TMP/run.err"
  rc=$?
  set -e
  if [ "$rc" -ne "$expected" ]; then
    echo "expected exit $expected, got $rc for: $*" >&2
    cat "$TMP/run.out" >&2 || true
    cat "$TMP/run.err" >&2 || true
    exit 1
  fi
}

assert_snippet() {
  python3 - "$TMP/run.err" "$1" <<'PY'
import json
import re
import sys

text = open(sys.argv[1], "r", encoding="utf-8").read()
base = sys.argv[2]
m = re.search(r"(?m)^\{\s*$", text)
assert m is not None, text
data = json.loads(text[m.start():])
agents = data["agents"]
expected = {
    "paf-planner": base + "#max",
    "paf-reviewer": base + "#max",
    "paf-researcher": base + "#max",
    "paf-test-specialist": base + "#max",
    "paf-implementer": base + "#high",
    "paf-coordinator": base + "#high",
}
assert set(agents) == set(expected), sorted(agents)
assert {role: entry["model"] for role, entry in agents.items()} == expected, agents
PY
}

assert_pins() {
  python3 - "$1" "$2" <<'PY'
import json
import sys

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
base = sys.argv[2]
expected = {
    "paf-planner": base + "#max",
    "paf-reviewer": base + "#max",
    "paf-researcher": base + "#max",
    "paf-test-specialist": base + "#max",
    "paf-implementer": base + "#high",
    "paf-coordinator": base + "#high",
}
agents = cfg["agents"]
for role, model in expected.items():
    assert agents[role]["model"] == model, (role, agents[role])
PY
}

BASE="opencode-go/deepseek-v4.1-flash"

echo "5. role policy: absent config creates opencode.json with 6 pins"
C5="$TMP/cfg5"; B5="$TMP/bin5"
run_code 0 env XDG_CONFIG_HOME="$C5" PAF_BIN="$B5" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
test -f "$C5/opencode/opencode.json"
test "$(mode_of "$C5/opencode/opencode.json")" = "600"
assert_pins "$C5/opencode/opencode.json" "$BASE"
test -e "$C5/opencode/agents/paf-coordinator.md"
leftovers="$(find "$C5/opencode" -maxdepth 1 \( -name 'opencode.json.*' -o -name '.opencode.json.*' \) -print)"
test -z "$leftovers"
grep -q -- "--apply-role-policy" "$TMP/run.out"
grep -q -- "--role-model" "$TMP/run.out"
grep -q -- "--force-role-models" "$TMP/run.out"
grep -qi "exit codes" "$TMP/run.out"
test ! -e "$C5/opencode/paf-backups"

echo "6. role policy: merge preserves unrelated keys, agents and fields; backup + mode"
C6="$TMP/cfg6"; B6="$TMP/bin6"; mkdir -p "$C6/opencode/paf-backups"
chmod 755 "$C6/opencode/paf-backups"
cat > "$C6/opencode/opencode.json" <<'JSON'
{
  "$schema": "https://opencode.ai/config.json",
  "default_agent": "paf-coordinator",
  "unrelated": {"keep": [1, 2, 3]},
  "agents": {
    "someone-else": "not-an-object",
    "paf-planner": {"prompt": "keep-me", "temperature": 0.2}
  }
}
JSON
chmod 640 "$C6/opencode/opencode.json"
cp "$C6/opencode/opencode.json" "$TMP/cfg6.orig"
run_code 0 env XDG_CONFIG_HOME="$C6" PAF_BIN="$B6" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
test "$(mode_of "$C6/opencode/opencode.json")" = "640"
assert_pins "$C6/opencode/opencode.json" "$BASE"
python3 - "$C6/opencode/opencode.json" <<'PY'
import json
import sys

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
assert cfg["$schema"] == "https://opencode.ai/config.json"
assert cfg["default_agent"] == "paf-coordinator"
assert cfg["unrelated"] == {"keep": [1, 2, 3]}
assert cfg["agents"]["someone-else"] == "not-an-object"
assert cfg["agents"]["paf-planner"]["prompt"] == "keep-me"
assert cfg["agents"]["paf-planner"]["temperature"] == 0.2
assert len(cfg["agents"]) == 7, cfg["agents"]
PY
test "$(mode_of "$C6/opencode/paf-backups")" = "700"
leftovers="$(find "$C6/opencode" -maxdepth 1 \( -name 'opencode.json.*' -o -name '.opencode.json.*' \) -print)"
test -z "$leftovers"
backup_dir="$(ls -d "$C6"/opencode/paf-backups/*/ | head -n 1)"
test "$(mode_of "${backup_dir%/}")" = "700"
test "$(mode_of "$backup_dir/opencode.json")" = "600"
cmp -s "$TMP/cfg6.orig" "$backup_dir/opencode.json"

echo "7. role policy: dry run writes nothing"
C7="$TMP/cfg7"; B7="$TMP/bin7"; mkdir -p "$C7/opencode"
printf '{"agents": {}}\n' > "$C7/opencode/opencode.json"
chmod 640 "$C7/opencode/opencode.json"
cp "$C7/opencode/opencode.json" "$TMP/cfg7.orig"
run_code 0 env XDG_CONFIG_HOME="$C7" PAF_BIN="$B7" "$ROOT/scripts/install.sh" --dry-run --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg7.orig" "$C7/opencode/opencode.json"
test "$(mode_of "$C7/opencode/opencode.json")" = "640"
test ! -e "$C7/opencode/paf-backups"
test ! -e "$C7/opencode/agents"
grep -q "would write" "$TMP/run.out"
grep -q "would back up" "$TMP/run.out"
C7B="$TMP/cfg7b"; B7B="$TMP/bin7b"
run_code 0 env XDG_CONFIG_HOME="$C7B" PAF_BIN="$B7B" "$ROOT/scripts/install.sh" --dry-run --apply-role-policy --role-model "$BASE"
test ! -e "$C7B/opencode/opencode.json"
test ! -e "$C7B/opencode/agents"
grep -q "would write" "$TMP/run.out"

echo "8. role policy: idempotent second run is a no-op"
cp "$C5/opencode/opencode.json" "$TMP/cfg5.once"
run_code 0 env XDG_CONFIG_HOME="$C5" PAF_BIN="$B5" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg5.once" "$C5/opencode/opencode.json"
test ! -e "$C5/opencode/paf-backups"
grep -q "already up to date" "$TMP/run.out"
cp "$C6/opencode/opencode.json" "$TMP/cfg6.once"
run_code 0 env XDG_CONFIG_HOME="$C6" PAF_BIN="$B6" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg6.once" "$C6/opencode/opencode.json"
test "$(ls -d "$C6"/opencode/paf-backups/*/ | wc -l | tr -d ' ')" = "1"

echo "9. role policy: differing pin exits 3 unless --force-role-models"
C9="$TMP/cfg9"; B9="$TMP/bin9"; mkdir -p "$C9/opencode"
cat > "$C9/opencode/opencode.json" <<'JSON'
{
  "agents": {
    "paf-planner": {"model": "opencode-go/deepseek-v4.1-flash#max", "prompt": "keep"},
    "paf-reviewer": {"model": "opencode-go/deepseek-v4.1-flash#low"}
  }
}
JSON
cp "$C9/opencode/opencode.json" "$TMP/cfg9.orig"
run_code 3 env XDG_CONFIG_HOME="$C9" PAF_BIN="$B9" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg9.orig" "$C9/opencode/opencode.json"
test ! -e "$C9/opencode/paf-backups"
test ! -e "$C9/opencode/agents"
run_code 3 env XDG_CONFIG_HOME="$C9" PAF_BIN="$B9" "$ROOT/scripts/install.sh" --force --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg9.orig" "$C9/opencode/opencode.json"
test ! -e "$C9/opencode/agents"
C9B="$TMP/cfg9b"; B9B="$TMP/bin9b"; mkdir -p "$C9B/opencode"
cat > "$C9B/opencode/opencode.json" <<'JSON'
{
  "agents": {
    "paf-planner": {"model": {"providerID": "opencode-go", "model": "deepseek-v4.1-flash", "variant": "max"}}
  }
}
JSON
run_code 3 env XDG_CONFIG_HOME="$C9B" PAF_BIN="$B9B" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
grep -q "object-form pin configured" "$TMP/run.err"
if grep -q "providerID" "$TMP/run.err"; then
  echo "conflict message leaked dict repr" >&2
  exit 1
fi
run_code 0 env XDG_CONFIG_HOME="$C9" PAF_BIN="$B9" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE" --force-role-models
assert_pins "$C9/opencode/opencode.json" "$BASE"
python3 - "$C9/opencode/opencode.json" <<'PY'
import json
import sys

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
assert cfg["agents"]["paf-planner"]["prompt"] == "keep"
PY
test -e "$C9/opencode/agents/paf-coordinator.md"

echo "10. role policy: only opencode.jsonc exists exits 4 without writing"
C10="$TMP/cfg10"; B10="$TMP/bin10"; mkdir -p "$C10/opencode"
cat > "$C10/opencode/opencode.jsonc" <<'JSONC'
{
  // comment
  "default_agent": "paf-coordinator"
}
JSONC
cp "$C10/opencode/opencode.jsonc" "$TMP/cfg10.orig"
run_code 4 env XDG_CONFIG_HOME="$C10" PAF_BIN="$B10" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
test ! -e "$C10/opencode/opencode.json"
cmp -s "$TMP/cfg10.orig" "$C10/opencode/opencode.jsonc"
test ! -e "$C10/opencode/paf-backups"
test ! -e "$C10/opencode/agents"
grep -q "opencode.jsonc" "$TMP/run.err"
assert_snippet "$BASE"

echo "11. role policy: both opencode.json and opencode.jsonc exit 4 naming both"
C11="$TMP/cfg11"; B11="$TMP/bin11"; mkdir -p "$C11/opencode"
printf '{"agents": {}}\n' > "$C11/opencode/opencode.json"
printf '{}\n' > "$C11/opencode/opencode.jsonc"
cp "$C11/opencode/opencode.json" "$TMP/cfg11.json.orig"
cp "$C11/opencode/opencode.jsonc" "$TMP/cfg11.jsonc.orig"
run_code 4 env XDG_CONFIG_HOME="$C11" PAF_BIN="$B11" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg11.json.orig" "$C11/opencode/opencode.json"
cmp -s "$TMP/cfg11.jsonc.orig" "$C11/opencode/opencode.jsonc"
test ! -e "$C11/opencode/paf-backups"
test ! -e "$C11/opencode/agents"
grep -Eq 'opencode\.json\b' "$TMP/run.err"
grep -Eq 'opencode\.jsonc\b' "$TMP/run.err"
assert_snippet "$BASE"

echo "12. role policy: JSONC comments in opencode.json exit 4 with snippet"
C12="$TMP/cfg12"; B12="$TMP/bin12"; mkdir -p "$C12/opencode"
cat > "$C12/opencode/opencode.json" <<'JSON'
{
  // JSONC comment
  "agents": {}
}
JSON
cp "$C12/opencode/opencode.json" "$TMP/cfg12.orig"
run_code 4 env XDG_CONFIG_HOME="$C12" PAF_BIN="$B12" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg12.orig" "$C12/opencode/opencode.json"
assert_snippet "$BASE"

echo "13. role policy: invalid JSON exits 4 with snippet"
C13="$TMP/cfg13"; B13="$TMP/bin13"; mkdir -p "$C13/opencode"
printf '{not json\n' > "$C13/opencode/opencode.json"
cp "$C13/opencode/opencode.json" "$TMP/cfg13.orig"
run_code 4 env XDG_CONFIG_HOME="$C13" PAF_BIN="$B13" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg13.orig" "$C13/opencode/opencode.json"
assert_snippet "$BASE"

echo "14. role policy: non-object agents and non-object paf entries exit 4"
C14="$TMP/cfg14"; B14="$TMP/bin14"; mkdir -p "$C14/opencode"
printf '{"agents": []}\n' > "$C14/opencode/opencode.json"
cp "$C14/opencode/opencode.json" "$TMP/cfg14.orig"
run_code 4 env XDG_CONFIG_HOME="$C14" PAF_BIN="$B14" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg14.orig" "$C14/opencode/opencode.json"
assert_snippet "$BASE"
C14B="$TMP/cfg14b"; B14B="$TMP/bin14b"; mkdir -p "$C14B/opencode"
printf '{"agents": {"paf-planner": "oops"}}\n' > "$C14B/opencode/opencode.json"
cp "$C14B/opencode/opencode.json" "$TMP/cfg14b.orig"
run_code 4 env XDG_CONFIG_HOME="$C14B" PAF_BIN="$B14B" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg14b.orig" "$C14B/opencode/opencode.json"
grep -q "paf-planner" "$TMP/run.err"
assert_snippet "$BASE"

echo "15. role policy: role-model grammar errors exit 2"
i=0
for bad in "/model" "provider/" "a/b/c" "provider/model#max" "provider/model extra" " provider/model" "provider/mod el" "" $'provider/mod\x01el'; do
  i=$((i + 1))
  CG="$TMP/cfg15-$i"; BG="$TMP/bin15-$i"
  run_code 2 env XDG_CONFIG_HOME="$CG" PAF_BIN="$BG" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$bad"
  test ! -e "$CG/opencode/opencode.json"
  test ! -e "$CG/opencode/agents"
  test ! -e "$CG/opencode/paf"
done
run_code 2 env XDG_CONFIG_HOME="$TMP/cfg15-tail" PAF_BIN="$TMP/bin15-tail" "$ROOT/scripts/install.sh" --apply-role-policy --role-model
test ! -e "$TMP/cfg15-tail/opencode/opencode.json"
test ! -e "$TMP/cfg15-tail/opencode/agents"

echo "16. role policy: usage errors exit 2 without writing"
C16="$TMP/cfg16"; B16="$TMP/bin16"
run_code 2 env XDG_CONFIG_HOME="$C16" PAF_BIN="$B16" "$ROOT/scripts/install.sh" --apply-role-policy
run_code 2 env XDG_CONFIG_HOME="$C16" PAF_BIN="$B16" "$ROOT/scripts/install.sh" --apply-role-policy --role-model a/b --role-model c/d
run_code 2 env XDG_CONFIG_HOME="$C16" PAF_BIN="$B16" "$ROOT/scripts/install.sh" --role-model a/b
run_code 2 env XDG_CONFIG_HOME="$C16" PAF_BIN="$B16" "$ROOT/scripts/install.sh" --force-role-models
run_code 2 env XDG_CONFIG_HOME="$C16" PAF_BIN="$B16" "$ROOT/scripts/install.sh" --apply-role-policy --uninstall
run_code 2 env XDG_CONFIG_HOME="$C16" PAF_BIN="$B16" "$ROOT/scripts/install.sh" --apply-role-policy --role-model a/b --uninstall
test ! -e "$C16/opencode/opencode.json"
test ! -e "$C16/opencode/agents"
test ! -e "$C16/opencode/paf"

echo "17. role policy: --apply-role-policy works with --link and --copy"
C17="$TMP/cfg17"; B17="$TMP/bin17"
run_code 0 env XDG_CONFIG_HOME="$C17" PAF_BIN="$B17" "$ROOT/scripts/install.sh" --link --apply-role-policy --role-model "$BASE"
test -L "$C17/opencode/agents/paf-coordinator.md"
test -f "$C17/opencode/opencode.json"
assert_pins "$C17/opencode/opencode.json" "$BASE"
C17B="$TMP/cfg17b"; B17B="$TMP/bin17b"
run_code 0 env XDG_CONFIG_HOME="$C17B" PAF_BIN="$B17B" "$ROOT/scripts/install.sh" --copy --apply-role-policy --role-model "$BASE"
test -f "$C17B/opencode/agents/paf-coordinator.md"
test ! -L "$C17B/opencode/agents/paf-coordinator.md"
assert_pins "$C17B/opencode/opencode.json" "$BASE"

echo "18. role policy: help text documents flags, opt-in exception and exit codes"
run_code 0 "$ROOT/scripts/install.sh" --help
grep -q -- "--apply-role-policy" "$TMP/run.out"
grep -q -- "--role-model" "$TMP/run.out"
grep -q -- "--force-role-models" "$TMP/run.out"
grep -q "opencode.json" "$TMP/run.out"
grep -q "opt-in" "$TMP/run.out"
grep -q "Exit codes" "$TMP/run.out"
grep -Eq '^  0 ' "$TMP/run.out"
grep -Eq '^  2 ' "$TMP/run.out"
grep -Eq '^  3 ' "$TMP/run.out"
grep -Eq '^  4 ' "$TMP/run.out"
if grep -Fq "Never edits opencode.json(c)" "$TMP/run.out"; then
  echo "help still contains removed Never edits promise" >&2
  exit 1
fi
grep -Fq "This installer never edits opencode.json(c) unless you pass the opt-in" "$TMP/run.out"
run_code 0 python3 "$ROOT/scripts/lib/paf_config.py" --help
grep -q "Exit codes" "$TMP/run.out"
grep -q -- "--force-role-models" "$TMP/run.out"

echo "19. role policy: uninstall leaves config untouched"
cp "$C5/opencode/opencode.json" "$TMP/cfg5.preuninstall"
run_code 0 env XDG_CONFIG_HOME="$C5" PAF_BIN="$B5" "$ROOT/scripts/install.sh" --uninstall
cmp -s "$TMP/cfg5.preuninstall" "$C5/opencode/opencode.json"
test "$(mode_of "$C5/opencode/opencode.json")" = "600"
test ! -e "$C5/opencode/paf-backups"

echo "20. role policy: duplicate JSON keys and NaN exit 4 with snippet"
C20="$TMP/cfg20"; B20="$TMP/bin20"; mkdir -p "$C20/opencode"
cat > "$C20/opencode/opencode.json" <<'JSON'
{
  "agents": {},
  "agents": {}
}
JSON
cp "$C20/opencode/opencode.json" "$TMP/cfg20.orig"
run_code 4 env XDG_CONFIG_HOME="$C20" PAF_BIN="$B20" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg20.orig" "$C20/opencode/opencode.json"
grep -qi "duplicate" "$TMP/run.err"
assert_snippet "$BASE"
C20B="$TMP/cfg20b"; B20B="$TMP/bin20b"; mkdir -p "$C20B/opencode"
cat > "$C20B/opencode/opencode.json" <<'JSON'
{
  "agents": {},
  "temperature": NaN
}
JSON
cp "$C20B/opencode/opencode.json" "$TMP/cfg20b.orig"
run_code 4 env XDG_CONFIG_HOME="$C20B" PAF_BIN="$B20B" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg20b.orig" "$C20B/opencode/opencode.json"
grep -q "NaN" "$TMP/run.err"
assert_snippet "$BASE"

echo "21. role policy: force file backup permissions"
C21="$TMP/cfg21"; B21="$TMP/bin21"; mkdir -p "$C21/opencode/agents"
printf 'foreign file\n' > "$C21/opencode/agents/paf-coordinator.md"
run_code 0 env XDG_CONFIG_HOME="$C21" PAF_BIN="$B21" "$ROOT/scripts/install.sh" --force
test "$(mode_of "$C21/opencode/paf-backups")" = "700"
backup_dir="$(ls -d "$C21"/opencode/paf-backups/*/ | head -n 1)"
test "$(mode_of "${backup_dir%/}")" = "700"
test "$(mode_of "$backup_dir/paf-coordinator.md")" = "600"
grep -q "foreign file" "$backup_dir/paf-coordinator.md"

echo "22. role policy: config write failure exits 4 without traceback"
C22="$TMP/cfg22"; B22="$TMP/bin22"; mkdir -p "$C22/opencode"
printf '{"agents": {}}\n' > "$C22/opencode/opencode.json"
cp "$C22/opencode/opencode.json" "$TMP/cfg22.orig"
printf 'blocker\n' > "$C22/opencode/paf-backups"
run_code 4 env XDG_CONFIG_HOME="$C22" PAF_BIN="$B22" "$ROOT/scripts/install.sh" --apply-role-policy --role-model "$BASE"
cmp -s "$TMP/cfg22.orig" "$C22/opencode/opencode.json"
if grep -q "Traceback" "$TMP/run.err"; then
  cat "$TMP/run.err" >&2
  exit 1
fi
grep -q "config unchanged" "$TMP/run.err"

echo "phase1 smoke ok"
