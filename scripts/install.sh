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

usage() {
  cat <<'EOF'
Usage: install.sh [options]

  --dry-run      Print actions without changing anything
  --link         Symlink instead of copying (edits in the repo apply live)
  --copy         Copy files (default; safest for discovery)
  --force        Overwrite existing files not owned by this installer
  --uninstall    Remove everything listed in the manifest
  -h, --help     Show this help

Installs:
  agents/*.md          -> ~/.config/opencode/agents/paf-*.md
  skills/*/SKILL.md    -> ~/.config/opencode/skills/paf-*/
  commands/paf/*.md    -> ~/.config/opencode/commands/paf/*.md
  scripts/validate-plan, verify, triage, commit-phase -> ~/.local/bin/paf-*
  scripts/lib/*.py     -> ~/.config/opencode/paf/lib/

Never edits opencode.json(c).
EOF
}

die() { printf 'error: %s\n' "$*" >&2; exit 1; }
log() { printf '%s\n' "$*"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --uninstall) UNINSTALL=1 ;;
    --copy) COPY=1 ;;
    --link) COPY=0 ;;
    --force) FORCE=1 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
  shift
done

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
        backup_dir="$CONFIG_DIR/paf-backups/$(date +%Y%m%dT%H%M%S)"
        mkdir -p "$backup_dir"
        cp -R "$dest" "$backup_dir/$(basename "$dest")"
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
  log "dry run: no files written"
  exit 0
fi

write_manifest
log "installed $(wc -l < "$ENTRIES" | tr -d ' ') item(s)"
log "manifest: $MANIFEST"
log "scripts: $BIN_DIR/paf-*"
log "config unchanged; copy keys from $ROOT/config/snippet.jsonc to make paf-coordinator the default"
