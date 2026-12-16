#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
MANIFEST_DIR="$CONFIG_DIR/paf"
MANIFEST="$MANIFEST_DIR/manifest.json"
BIN_DIR="${PAF_BIN:-$HOME/.local/bin}"

DRY_RUN=0
UNINSTALL=0
COPY=1
FORCE=0
APPLY_ROLE_POLICY=0
FORCE_ROLE_MODELS=0
ROLE_MODEL=""
ROLE_MODEL_COUNT=0

usage() {
  cat <<'EOF'
Usage: install.sh [options]

  --dry-run                 Print actions without changing anything
  --link                    Symlink instead of copying (edits in the repo apply live)
  --copy                    Copy files (default; safest for discovery)
  --force                   Overwrite existing files not owned by this installer
  --uninstall               Remove everything listed in the manifest (never edits config)
  --apply-role-policy       Opt-in config exception: merge paf role model pins into
                            opencode.json; requires exactly one --role-model; may
                            accompany normal install, --link, --copy and --dry-run;
                            incompatible with --uninstall
  --role-model <provider/model>
                            Base model for the six paf roles; the installer appends
                            #max (planner, reviewer, researcher, test-specialist)
                            or #high (implementer, coordinator)
  --force-role-models       With --apply-role-policy: replace differing existing paf
                            role model pins (otherwise exit 3)
  -h, --help                Show this help

Installs:
  agents/*.md          -> ~/.config/opencode/agents/paf-*.md
  skills/*/SKILL.md    -> ~/.config/opencode/skills/paf-*/
  commands/paf/*.md    -> ~/.config/opencode/commands/paf/*.md
  scripts/validate-plan, verify, triage, commit-phase -> ~/.local/bin/paf-*
  scripts/lib/paf_common.py -> ~/.config/opencode/paf/lib/
  scripts/lib/paf_config.py is an installer-only helper (not installed)

Config:
  This installer never edits opencode.json(c) unless you pass the opt-in
  --apply-role-policy --role-model provider/model (optionally --force-role-models).
  Target precedence: the write target is $CONFIG/opencode.json where $CONFIG is
  $XDG_CONFIG_HOME/opencode or ~/.config/opencode. Existing opencode.json, or
  neither file: create or merge opencode.json. If only opencode.jsonc exists,
  or both files exist, nothing is written and exit 4 prints a paste-ready
  agents JSON snippet to add manually.
  Existing opencode.json must be strict JSON with a JSON object top level and
  object-or-absent paf role entries; JSONC comments, invalid/duplicate-key JSON,
  NaN/Infinity, non-object agents, non-regular or symlink targets are unusable:
  nothing is written and exit 4 prints the paste-ready agents JSON snippet.
  Usable existing config is backed up to $CONFIG/paf-backups/<timestamp>/
  (paf-backups root and timestamp dir 0700, backup file 0600) and replaced
  atomically preserving file mode; a newly created opencode.json is mode 0600.
  A write failure prints "error: cannot write ... (config unchanged)", leaves
  config unchanged, may already have created a backup, and prints no snippet.
  --uninstall never edits config.

Exit codes:
  0  ok (including idempotent no-op and dry run)
  2  usage or validation error (bad flags or role-model grammar)
  3  existing paf role model differs; pass --force-role-models to replace it
  4  config unusable (only opencode.jsonc exists, both files exist, non-regular
     or symlink target, JSONC/invalid/duplicate-key JSON, NaN/Infinity,
     non-object agents, non-object paf entry) writes nothing to
     $CONFIG/opencode.json and prints a paste-ready agents snippet; a config
     write failure leaves config unchanged (a backup may already exist) and
     prints no snippet
EOF
}

die() { printf 'error: %s\n' "$*" >&2; exit 1; }
usage_error() { printf 'error: %s\n' "$*" >&2; exit 2; }
log() { printf '%s\n' "$*"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --uninstall) UNINSTALL=1 ;;
    --copy) COPY=1 ;;
    --link) COPY=0 ;;
    --force) FORCE=1 ;;
    --apply-role-policy) APPLY_ROLE_POLICY=1 ;;
    --force-role-models) FORCE_ROLE_MODELS=1 ;;
    --role-model)
      if [ $# -lt 2 ]; then usage_error "--role-model requires a value"; fi
      ROLE_MODEL="$2"
      ROLE_MODEL_COUNT=$((ROLE_MODEL_COUNT + 1))
      shift
      ;;
    -h|--help) usage; exit 0 ;;
    *) usage_error "unknown option: $1" ;;
  esac
  shift
done

if [ "$UNINSTALL" -eq 1 ] && [ "$APPLY_ROLE_POLICY" -eq 1 ]; then
  usage_error "--apply-role-policy cannot be used with --uninstall"
fi
if [ "$ROLE_MODEL_COUNT" -gt 0 ] && [ "$APPLY_ROLE_POLICY" -eq 0 ]; then
  usage_error "--role-model requires --apply-role-policy"
fi
if [ "$FORCE_ROLE_MODELS" -eq 1 ] && [ "$APPLY_ROLE_POLICY" -eq 0 ]; then
  usage_error "--force-role-models requires --apply-role-policy"
fi
if [ "$APPLY_ROLE_POLICY" -eq 1 ]; then
  if [ "$ROLE_MODEL_COUNT" -gt 1 ]; then
    usage_error "--role-model may be given only once"
  fi
  if [ "$ROLE_MODEL_COUNT" -eq 0 ]; then
    usage_error "--apply-role-policy requires --role-model <provider/model>"
  fi
fi

CONFIG_HELPER="$ROOT/scripts/lib/paf_config.py"

config_precheck() {
  [ -f "$CONFIG_HELPER" ] || die "missing config helper at $CONFIG_HELPER"
  local args=(check --role-model "$ROLE_MODEL")
  if [ "$FORCE_ROLE_MODELS" -eq 1 ]; then args+=(--force-role-models); fi
  set +e
  python3 "$CONFIG_HELPER" "${args[@]}"
  local rc=$?
  set -e
  [ "$rc" -eq 0 ] || exit "$rc"
}

config_apply() {
  local args=(apply --role-model "$ROLE_MODEL")
  if [ "$FORCE_ROLE_MODELS" -eq 1 ]; then args+=(--force-role-models); fi
  if [ "$DRY_RUN" -eq 1 ]; then args+=(--dry-run); fi
  set +e
  python3 "$CONFIG_HELPER" "${args[@]}"
  local rc=$?
  set -e
  [ "$rc" -eq 0 ] || exit "$rc"
}

if [ "$APPLY_ROLE_POLICY" -eq 1 ]; then
  config_precheck
fi

json_escape() {
  printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'
}

is_owned() {
  [ -f "$MANIFEST" ] && grep -Fq "\"dest\": \"$1\"" "$MANIFEST"
}

ENTRIES="$(mktemp "${TMPDIR:-/tmp}/paf-install.XXXXXX")"
OLD_ENTRIES="$(mktemp "${TMPDIR:-/tmp}/paf-old.XXXXXX")"
trap 'rm -f "$ENTRIES" "$OLD_ENTRIES"' EXIT

if [ -f "$MANIFEST" ]; then
  grep -o '"dest": "[^"]*"' "$MANIFEST" | sed 's/^"dest": "//; s/"$//' > "$OLD_ENTRIES" || true
fi

record() {
  printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "$ENTRIES"
}

write_manifest() {
  mkdir -p "$MANIFEST_DIR"
  {
    printf '{\n  "version": 1,\n  "installed": [\n'
    first=1
    while IFS=$'\t' read -r kind src dest; do
      [ -z "${kind:-}" ] && continue
      if [ "$first" -eq 0 ]; then printf ',\n'; fi
      first=0
      printf '    {"kind": "%s", "source": "%s", "dest": "%s"}' \
        "$(json_escape "$kind")" "$(json_escape "$src")" "$(json_escape "$dest")"
    done < "$ENTRIES"
    printf '\n  ]\n}\n'
  } > "$MANIFEST.tmp"
  mv "$MANIFEST.tmp" "$MANIFEST"
}

uninstall_all() {
  [ -f "$MANIFEST" ] || die "no manifest at $MANIFEST"
  count=0
  while IFS= read -r dest; do
    [ -z "$dest" ] && continue
    case "$dest" in
      "$CONFIG_DIR"/*|"$BIN_DIR"/*) ;;
      *) die "refusing to remove path outside $CONFIG_DIR or $BIN_DIR: $dest" ;;
    esac
    if [ "$DRY_RUN" -eq 1 ]; then
      log "would remove $dest"
    else
      rm -rf "$dest"
    fi
    count=$((count + 1))
  done < <(grep -o '"dest": "[^"]*"' "$MANIFEST" | sed 's/^"dest": "//; s/"$//')
  if [ "$DRY_RUN" -eq 1 ]; then
    log "would remove $MANIFEST"
  else
    rm -f "$MANIFEST"
    rmdir "$CONFIG_DIR/paf/lib" 2>/dev/null || true
    rmdir "$MANIFEST_DIR" 2>/dev/null || true
    rmdir "$CONFIG_DIR/commands/paf" 2>/dev/null || true
  fi
  log "uninstalled $count item(s)"
}

install_item() {
  kind="$1"; src="$2"; dest="$3"

  if [ "$DRY_RUN" -eq 1 ]; then
    log "would install $kind: $src -> $dest"
    record "$kind" "$src" "$dest"
    return
  fi

  mkdir -p "$(dirname "$dest")"

  if [ -e "$dest" ] || [ -L "$dest" ]; then
    if is_owned "$dest"; then
      :
    elif [ "$FORCE" -eq 1 ]; then
      if [ "$DRY_RUN" -eq 0 ]; then
        backup_root="$CONFIG_DIR/paf-backups"
        mkdir -p "$backup_root"
        chmod 0700 "$backup_root"
        backup_dir="$backup_root/$(date +%Y%m%dT%H%M%S)"
        mkdir -p "$backup_dir"
        chmod 0700 "$backup_dir"
        (
          umask 077
          cp -R "$dest" "$backup_dir/$(basename "$dest")"
        )
        find "$backup_dir" -type d -exec chmod 0700 {} +
        find "$backup_dir" -type f -exec chmod 0600 {} +
        log "backed up $dest -> $backup_dir/$(basename "$dest")"
      fi
    else
      die "collision: $dest exists and is not owned by this installer (use --force)"
    fi
  fi

  if [ "$COPY" -eq 0 ] && [ -L "$dest" ] && [ "$(readlink "$dest")" = "$src" ]; then
    record "$kind" "$src" "$dest"
    return
  fi

  rm -rf "$dest"
  if [ "$COPY" -eq 1 ]; then
    cp -R "$src" "$dest"
  else
    ln -s "$src" "$dest"
  fi
  if [ "$kind" = "script" ]; then
    chmod +x "$dest"
  fi
  record "$kind" "$src" "$dest"
}

if [ "$UNINSTALL" -eq 1 ]; then
  uninstall_all
  exit 0
fi

[ -d "$ROOT/agents" ] || die "agents directory missing at $ROOT"

for f in "$ROOT"/agents/*.md; do
  [ -e "$f" ] || continue
  install_item agent "$f" "$CONFIG_DIR/agents/paf-$(basename "$f")"
done

for d in "$ROOT"/skills/*/; do
  [ -f "$d/SKILL.md" ] || continue
  name="$(basename "$d")"
  install_item skill "${d%/}" "$CONFIG_DIR/skills/paf-$name"
done

for f in "$ROOT"/commands/paf/*.md; do
  [ -e "$f" ] || continue
  install_item command "$f" "$CONFIG_DIR/commands/paf/$(basename "$f")"
done

install_item lib "$ROOT/scripts/lib/paf_common.py" "$CONFIG_DIR/paf/lib/paf_common.py"

for pair in "validate-plan:paf-validate-plan" "verify:paf-verify" "triage:paf-triage" "commit-phase:paf-commit-phase"; do
  src="$ROOT/scripts/${pair%%:*}"
  dest="$BIN_DIR/${pair##*:}"
  install_item script "$src" "$dest"
done

remove_stale() {
  [ -s "$OLD_ENTRIES" ] || return 0
  while IFS= read -r dest; do
    [ -z "$dest" ] && continue
    if cut -f3 "$ENTRIES" | grep -Fxq "$dest"; then
      continue
    fi
    case "$dest" in
      "$CONFIG_DIR"/*|"$BIN_DIR"/*) ;;
      *) continue ;;
    esac
    if [ "$DRY_RUN" -eq 1 ]; then
      log "would remove stale $dest"
    else
      rm -rf "$dest"
      log "removed stale $dest"
    fi
  done < "$OLD_ENTRIES"
}

remove_stale

if [ "$DRY_RUN" -eq 1 ]; then
  if [ "$APPLY_ROLE_POLICY" -eq 1 ]; then
    config_apply
  fi
  log "dry run: no files written"
  exit 0
fi

write_manifest
log "installed $(wc -l < "$ENTRIES" | tr -d ' ') item(s)"
log "manifest: $MANIFEST"
log "scripts: $BIN_DIR/paf-*"
if [ "$APPLY_ROLE_POLICY" -eq 1 ]; then
  config_apply
  log "role policy: opt-in config edit applied with --apply-role-policy --role-model $ROLE_MODEL (--force-role-models replaces differing pins; existing config backed up under $CONFIG_DIR/paf-backups/)"
  log "exit codes: 0 ok, 2 usage/validation, 3 role-model conflict needing --force-role-models, 4 config unusable (paste the printed agents snippet)"
else
  log "config unchanged; opt-in exception: --apply-role-policy --role-model provider/model pins paf role models in opencode.json (--force-role-models replaces differing pins)"
  log "exit codes: 0 ok, 2 usage/validation, 3 role-model conflict needing --force-role-models, 4 config unusable (paste the printed agents snippet)"
  log "snippet: copy keys from $ROOT/config/snippet.jsonc to make paf-coordinator the default"
fi
