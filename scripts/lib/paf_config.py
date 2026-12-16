#!/usr/bin/env python3
"""Role-policy config helper for scripts/install.sh. Python 3.9+, stdlib only.

Validates a base provider/model string and safely merges paf role effort model
pins into the user's opencode.json. Never rewrites JSONC and never follows
non-regular config files.
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

ROLE_POLICY = (
    ("paf-planner", "max"),
    ("paf-reviewer", "max"),
    ("paf-researcher", "max"),
    ("paf-test-specialist", "max"),
    ("paf-implementer", "high"),
    ("paf-coordinator", "high"),
)

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_CONFLICT = 3
EXIT_CONFIG = 4


class UsageError(Exception):
    pass


class ConflictError(Exception):
    pass


class ConfigUnusable(Exception):
    pass


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "opencode")


def validate_role_model(model):
    if not model:
        raise UsageError("role model must be non-empty provider/model")
    if "#" in model:
        raise UsageError(
            "role model must not contain '#': %r (the installer appends #max/#high)"
            % model
        )
    for ch in model:
        if ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F:
            raise UsageError(
                "role model must not contain whitespace or control characters"
            )
    if model.count("/") != 1:
        raise UsageError(
            "role model must contain exactly one '/': %r (expected provider/model)"
            % model
        )
    provider, model_name = model.split("/")
    if not provider or not model_name:
        raise UsageError(
            "role model must have non-empty provider and model segments: %r" % model
        )
    return model


def desired_pins(role_model):
    return {role: "%s#%s" % (role_model, variant) for role, variant in ROLE_POLICY}


def agents_snippet(role_model):
    agents = {role: {"model": pin} for role, pin in desired_pins(role_model).items()}
    return json.dumps({"agents": agents}, indent=2) + "\n"


def emit_unusable(message, role_model):
    print("error: %s" % message, file=sys.stderr)
    print("", file=sys.stderr)
    print(
        "Nothing was written. Add these role pins to your OpenCode config manually:",
        file=sys.stderr,
    )
    print(agents_snippet(role_model), end="", file=sys.stderr)


def resolve_target(cfg_dir):
    target = os.path.join(cfg_dir, "opencode.json")
    jsonc = os.path.join(cfg_dir, "opencode.jsonc")
    has_json = os.path.lexists(target)
    has_jsonc = os.path.lexists(jsonc)
    if has_json and has_jsonc:
        raise ConfigUnusable(
            "both %s and %s exist; refusing to edit either" % (target, jsonc)
        )
    if has_jsonc and not has_json:
        raise ConfigUnusable(
            "only %s exists; this installer never rewrites JSONC files" % jsonc
        )
    if has_json and (os.path.islink(target) or not os.path.isfile(target)):
        raise ConfigUnusable("%s exists but is not a regular file" % target)
    return target


def _reject_constant(name):
    raise ValueError("non-standard JSON constant %s" % name)


def _no_duplicate_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON object key %r" % key)
        obj[key] = value
    return obj


def read_existing(target):
    if not os.path.lexists(target):
        return None, None
    try:
        with open(target, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        raise ConfigUnusable("cannot read %s: %s" % (target, exc))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ConfigUnusable("%s is not valid UTF-8 JSON: %s" % (target, exc))
    try:
        data = json.loads(
            text,
            object_pairs_hook=_no_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except ValueError as exc:
        raise ConfigUnusable(
            "%s is not strict JSON (JSONC comments, invalid JSON, duplicate keys and NaN/Infinity are never rewritten): %s"
            % (target, exc)
        )
    if not isinstance(data, dict):
        raise ConfigUnusable("%s must contain a top-level JSON object" % target)
    return raw, data


def plan_merge(data, role_model, force_role_models):
    """Return merged config object, or None when all pins already match."""
    if data is None:
        data = {}
    if "agents" in data and not isinstance(data["agents"], dict):
        raise ConfigUnusable('top-level "agents" in config must be a JSON object')
    agents = data.get("agents", {})
    for role, _variant in ROLE_POLICY:
        if role in agents and not isinstance(agents[role], dict):
            raise ConfigUnusable("agents.%s in config must be a JSON object" % role)

    pins = desired_pins(role_model)
    differing = []
    for role, desired in pins.items():
        entry = agents.get(role)
        if isinstance(entry, dict) and "model" in entry and entry["model"] != desired:
            differing.append((role, entry["model"], desired))
    if differing and not force_role_models:
        details = "; ".join(
            "%s has %s, expected %r"
            % (
                role,
                "existing object-form pin configured"
                if isinstance(existing, dict)
                else repr(existing),
                desired,
            )
            for role, existing, desired in differing
        )
        raise ConflictError(
            "existing paf role model pins differ: %s (pass --force-role-models to replace them)"
            % details
        )

    changed = []
    for role, desired in pins.items():
        entry = agents.get(role)
        if entry is None:
            agents[role] = {"model": desired}
            changed.append(role)
        elif entry.get("model") != desired:
            entry["model"] = desired
            changed.append(role)
    if not changed:
        return None
    data["agents"] = agents
    return data


def backup_existing(cfg_dir, target, raw):
    root = os.path.join(cfg_dir, "paf-backups")
    os.makedirs(root, mode=0o700, exist_ok=True)
    os.chmod(root, 0o700)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    name = stamp
    suffix = 1
    while True:
        bdir = os.path.join(root, name)
        try:
            os.mkdir(bdir, 0o700)
            break
        except FileExistsError:
            suffix += 1
            name = "%s-%d" % (stamp, suffix)
    os.chmod(bdir, 0o700)
    bpath = os.path.join(bdir, os.path.basename(target))
    fd = os.open(bpath, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fd = None
            fh.write(raw)
    finally:
        if fd is not None:
            os.close(fd)
    return bpath


def write_atomic(target, data):
    cfg_dir = os.path.dirname(target)
    os.makedirs(cfg_dir, exist_ok=True)
    mode = None
    uid = None
    gid = None
    if os.path.lexists(target):
        st = os.stat(target)
        mode = st.st_mode & 0o7777
        uid = st.st_uid
        gid = st.st_gid
    text = json.dumps(data, indent=2) + "\n"
    fd, tmp = tempfile.mkstemp(prefix=".opencode.json.", dir=cfg_dir)
    try:
        if mode is None:
            os.fchmod(fd, 0o600)
        else:
            os.fchmod(fd, mode)
            try:
                os.fchown(fd, uid, gid)
            except OSError:
                pass
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fd = None
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
        tmp = None
    finally:
        if fd is not None:
            os.close(fd)
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def run_check(args, cfg_dir):
    target = resolve_target(cfg_dir)
    _raw, data = read_existing(target)
    plan_merge(data, args.role_model, args.force_role_models)
    return EXIT_OK


def run_apply(args, cfg_dir):
    target = resolve_target(cfg_dir)
    raw, data = read_existing(target)
    merged = plan_merge(data, args.role_model, args.force_role_models)
    if merged is None:
        print("role model pins already up to date in %s" % target)
        return EXIT_OK
    if args.dry_run:
        if raw is not None:
            print(
                "would back up %s -> %s/<timestamp>/%s"
                % (
                    target,
                    os.path.join(cfg_dir, "paf-backups"),
                    os.path.basename(target),
                )
            )
        if raw is None:
            print("would write %s (role model pins; new file, mode 0600)" % target)
        else:
            print(
                "would write %s (role model pins; existing file mode and owner preserved)"
                % target
            )
        return EXIT_OK
    try:
        if raw is not None:
            backup = backup_existing(cfg_dir, target, raw)
            print("backed up %s -> %s" % (target, backup))
        existed = raw is not None
        write_atomic(target, merged)
    except OSError as exc:
        print(
            "error: cannot write %s: %s (config unchanged)" % (target, exc),
            file=sys.stderr,
        )
        return EXIT_CONFIG
    if existed:
        print("updated %s (role model pins)" % target)
    else:
        print("created %s (role model pins)" % target)
    return EXIT_OK


def build_parser():
    epilog = """Target precedence:
  $CONFIG is $XDG_CONFIG_HOME/opencode or ~/.config/opencode; the write target
  is $CONFIG/opencode.json. Existing opencode.json, or neither file: create or
  merge opencode.json. Only opencode.jsonc exists, or both files exist: exit 4,
  write nothing, print a paste-ready agents JSON snippet.

Config rules:
  Existing opencode.json must be strict JSON (JSONC comments, invalid JSON,
  duplicate keys and NaN/Infinity are never rewritten).
  Top-level "agents" must be a JSON object when present; existing paf role
  entries must be JSON objects or absent; unrelated keys, other agents and
  other fields on paf entries are preserved untouched.
  Differing existing paf role models require --force-role-models (else exit 3).
  Identical pins are an idempotent no-op with no write or backup.
  Writes are atomic (temp file + rename), preserve existing file mode and owner,
  create new opencode.json as 0600, and back up existing config to
  $CONFIG/paf-backups/<timestamp>/ (paf-backups root and timestamp dir 0700,
  backup file 0600).
  A write failure (backup/write OSError) prints
  "error: cannot write ... (config unchanged)", leaves config unchanged, may
  already have created a backup, and prints no paste-ready snippet.

Exit codes:
  0  ok (including idempotent no-op and dry run)
  2  usage or role-model validation error
  3  existing paf role model differs; pass --force-role-models to replace it
  4  config unusable (JSONC, invalid/duplicate-key JSON, NaN/Infinity, ambiguous
     target, non-object agents, non-object paf entry, non-regular or symlink
     target): nothing written, paste-ready snippet printed; or config write
     failure: config unchanged (a backup may already exist), no snippet printed
"""
    parser = argparse.ArgumentParser(
        prog="paf_config.py",
        description=(
            "Validate and apply paf role effort model pins in opencode.json. "
            "Used by scripts/install.sh --apply-role-policy."
        ),
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p):
        p.add_argument(
            "--role-model",
            required=True,
            metavar="PROVIDER/MODEL",
            help="base model; #max/#high is appended per role",
        )
        p.add_argument(
            "--force-role-models",
            action="store_true",
            help="replace differing existing paf role model pins",
        )

    p_check = sub.add_parser(
        "check",
        help="validate role model and config usability without writing",
        description="Validate the role model, config usability and conflicts without writing.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    add_common(p_check)

    p_apply = sub.add_parser(
        "apply",
        help="merge role model pins into opencode.json atomically with backup",
        description="Merge paf role model pins into opencode.json.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    add_common(p_apply)
    p_apply.add_argument(
        "--dry-run",
        action="store_true",
        help="print what would be backed up or written without writing",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        validate_role_model(args.role_model)
        cfg_dir = config_dir()
        if args.command == "check":
            return run_check(args, cfg_dir)
        return run_apply(args, cfg_dir)
    except UsageError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return EXIT_USAGE
    except ConflictError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return EXIT_CONFLICT
    except ConfigUnusable as exc:
        emit_unusable(str(exc), args.role_model)
        return EXIT_CONFIG
    except OSError as exc:
        print(
            "error: cannot write config: %s (config unchanged)" % exc,
            file=sys.stderr,
        )
        return EXIT_CONFIG


if __name__ == "__main__":
    sys.exit(main())
