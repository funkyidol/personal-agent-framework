"""Shared helpers for the paf scripts. Python 3.9+, stdlib only."""

import hashlib
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone


class PlanError(Exception):
    pass


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "opencode")


def add_lib_path():
    lib = os.path.join(config_dir(), "paf", "lib")
    if lib not in os.sys.path:
        os.sys.path.insert(0, lib)


def repo_root(start=None):
    cwd = start or os.getcwd()
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except OSError:
        pass
    return cwd


def git(args, cwd):
    out = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    if out.returncode != 0:
        raise PlanError("git %s failed: %s" % (" ".join(args), out.stderr.strip()))
    return out.stdout


def git_ok(args, cwd):
    out = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    return out.returncode == 0


# ---------------------------------------------------------------- YAML subset

_KEY_RE = re.compile(r"^([A-Za-z0-9_.-]+):(.*)$")


def _strip_comment(line):
    out = []
    quote = None
    escape = False
    for ch in line:
        if escape:
            out.append(ch)
            escape = False
            continue
        if ch == "\\":
            out.append(ch)
            escape = True
            continue
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def _unquote(s):
    body = s[1:-1]
    return (
        body.replace('\\"', '"')
        .replace("\\'", "'")
        .replace("\\n", "\n")
        .replace("\\\\", "\\")
    )


def _split_inline(s):
    parts = []
    cur = []
    quote = None
    depth = 0
    for ch in s:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            cur.append(ch)
        elif ch == "[":
            depth += 1
            cur.append(ch)
        elif ch == "]":
            depth -= 1
            cur.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def _scalar(s):
    s = s.strip()
    if s == "":
        return None
    if s in ("null", "~", "None"):
        return None
    if s.lower() == "true":
        return True
    if s.lower() == "false":
        return False
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_scalar(x) for x in _split_inline(inner)]
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return _unquote(s)
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _split_key(text):
    m = _KEY_RE.match(text.strip())
    if not m:
        raise PlanError("cannot parse line: %s" % text)
    return m.group(1), m.group(2).strip()


def _put(mapping, key, value):
    if key in mapping:
        raise PlanError("duplicate key: %s" % key)
    mapping[key] = value


def _parse_map(lines, i, indent):
    out = {}
    while i < len(lines) and lines[i][0] == indent:
        if lines[i][1].startswith("- "):
            break
        key, val = _split_key(lines[i][1])
        i += 1
        if val == "":
            if i < len(lines) and lines[i][0] > indent:
                child, i = _parse_block(lines, i, lines[i][0])
                _put(out, key, child)
            else:
                _put(out, key, None)
        else:
            _put(out, key, _scalar(val))
    return out, i


def _parse_list(lines, i, indent):
    out = []
    while i < len(lines) and lines[i][0] == indent and lines[i][1].startswith("- "):
        rest = lines[i][1][2:].strip()
        i += 1
        if _KEY_RE.match(rest):
            key, val = _split_key(rest)
            item = {}
            if val == "":
                if i < len(lines) and lines[i][0] > indent:
                    child, i = _parse_block(lines, i, lines[i][0])
                    _put(item, key, child)
                else:
                    _put(item, key, None)
            else:
                _put(item, key, _scalar(val))
            while i < len(lines) and lines[i][0] > indent:
                if lines[i][1].startswith("- "):
                    raise PlanError("unexpected list item inside map item")
                child_indent = lines[i][0]
                k, v = _split_key(lines[i][1])
                i += 1
                if v == "":
                    if i < len(lines) and lines[i][0] > child_indent:
                        child, i = _parse_block(lines, i, lines[i][0])
                        _put(item, k, child)
                    else:
                        _put(item, k, None)
                else:
                    _put(item, k, _scalar(v))
            out.append(item)
        else:
            out.append(_scalar(rest))
            if i < len(lines) and lines[i][0] > indent:
                raise PlanError("unexpected indentation under scalar list item")
    return out, i


def _parse_block(lines, i, indent):
    if lines[i][1].startswith("- "):
        return _parse_list(lines, i, indent)
    return _parse_map(lines, i, indent)


def parse_yaml(text):
    lines = []
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        line = _strip_comment(raw)
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        lines.append((indent, line.strip()))
    if not lines:
        return {}
    value, i = _parse_block(lines, 0, lines[0][0])
    if i != len(lines):
        raise PlanError("unparsed YAML at line: %s" % lines[i][1])
    return value


# ------------------------------------------------------------------- plan doc


def read_plan(path):
    with open(path, "r") as fh:
        text = fh.read()
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise PlanError("missing frontmatter: %s" % path)
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        raise PlanError("unterminated frontmatter: %s" % path)
    front = "\n".join(lines[1:end])
    try:
        data = parse_yaml(front)
    except PlanError as exc:
        raise PlanError("%s: %s" % (path, exc))
    if not isinstance(data, dict):
        raise PlanError("frontmatter is not a mapping: %s" % path)
    return data, text


def write_plan(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)


def _yaml_value(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    if text == "" or re.search(r"[:#\[\]{},&*!|>'\"%@`]", text):
        return '"%s"' % text.replace("\\", "\\\\").replace('"', '\\"')
    return text


def set_plan_field(text, field, value):
    lines = text.split("\n")
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            break
        if re.match(r"^%s:\s*" % re.escape(field), lines[idx]):
            lines[idx] = "%s: %s" % (field, _yaml_value(value))
            return "\n".join(lines)
    # insert after plan: or schema:
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            break
        if re.match(r"^(schema|plan):\s*", lines[idx]):
            lines.insert(idx + 1, "%s: %s" % (field, _yaml_value(value)))
            return "\n".join(lines)
    raise PlanError("cannot insert field %s" % field)


def set_phase_field(text, phase_id, field, value):
    lines = text.split("\n")
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        raise PlanError("unterminated frontmatter")
    start = None
    for idx in range(1, end):
        m = re.match(r"^(\s*)-\s+id:\s*(.+?)\s*$", lines[idx])
        if m and m.group(2).strip("\"'") == phase_id:
            start = idx
            break
    if start is None:
        raise PlanError("phase not found: %s" % phase_id)
    item_indent = len(re.match(r"^(\s*)", lines[start]).group(1)) + 2
    stop = end
    for idx in range(start + 1, end):
        m = re.match(r"^(\s*)-\s+", lines[idx])
        if m and len(m.group(1)) < item_indent:
            stop = idx
            break
    for idx in range(start + 1, stop):
        m = re.match(r"^(\s*)%s:\s*" % re.escape(field), lines[idx])
        if m and len(m.group(1)) >= item_indent:
            lines[idx] = "%s%s: %s" % (m.group(1), field, _yaml_value(value))
            return "\n".join(lines)
    lines.insert(start + 1, "%s%s: %s" % (" " * item_indent, field, _yaml_value(value)))
    return "\n".join(lines)


# ------------------------------------------------------------------- ledgers


def read_ndjson(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r") as fh:
        for num, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError as exc:
                raise PlanError("%s:%d: invalid JSON: %s" % (path, num, exc))
    return out


def append_ndjson(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as fh:
        fh.write(json.dumps(obj, separators=(",", ":")) + "\n")


def ledger_paths(repo, slug):
    base = os.path.join(repo, ".opencode", "plans")
    return {
        "dir": base,
        "evidence": os.path.join(base, slug + ".evidence.ndjson"),
        "findings": os.path.join(base, slug + ".findings.ndjson"),
        "reviews": os.path.join(base, slug + ".reviews.ndjson"),
        "remediations": os.path.join(base, slug + ".remediations.ndjson"),
        "lock": os.path.join(base, slug + ".lock"),
        "logs": os.path.join(base, "logs"),
    }


def acquire_lock(path, stale_seconds=1800):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return
    except FileExistsError:
        age = time.time() - os.path.getmtime(path)
        if age > stale_seconds:
            os.unlink(path)
            return acquire_lock(path, stale_seconds)
        raise PlanError(
            "lock exists: %s (remove it if no verification is running)" % path
        )


def release_lock(path):
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


# --------------------------------------------------------------------- git


def touched_paths(repo, base):
    paths = set()
    try:
        out = subprocess.run(
            ["git", "diff", "--name-only", "-z", base],
            cwd=repo,
            capture_output=True,
            text=True,
        )
        if out.returncode == 0:
            for item in out.stdout.split("\0"):
                if item:
                    paths.add(item)
    except OSError:
        pass
    out = subprocess.run(
        ["git", "status", "--porcelain", "-z"],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    if out.returncode == 0:
        for entry in out.stdout.split("\0"):
            if not entry:
                continue
            status = entry[:2]
            path = entry[3:]
            if status.strip() == "??" and path:
                paths.add(path)
    return sorted(paths)


_GLOB_CACHE = {}


def _glob_regex(pattern):
    rx = _GLOB_CACHE.get(pattern)
    if rx is not None:
        return rx
    out = ["^"]
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "*":
            if i + 1 < len(pattern) and pattern[i + 1] == "*":
                if i + 2 < len(pattern) and pattern[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                else:
                    out.append(".*")
                    i += 2
            else:
                out.append("[^/]*")
                i += 1
        elif ch == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(ch))
            i += 1
    out.append("$")
    rx = re.compile("".join(out))
    _GLOB_CACHE[pattern] = rx
    return rx


def scope_ok(path, patterns):
    path = path[2:] if path.startswith("./") else path
    for pat in patterns or []:
        pat = str(pat)
        if pat.startswith("./"):
            pat = pat[2:]
        if pat.endswith("/**") and path == pat[:-3]:
            return True
        if _glob_regex(pat).match(path):
            return True
    return False


def observed_cases(output):
    text = output or ""
    patterns = [
        r"(\d+)\s+tests?\s+completed",
        r"Tests run:\s*(\d+)",
        r"Tests:\s+(\d+)\s+passed",
        r"test result:\s*ok\.\s*(\d+)\s+passed",
        r"(\d+)% tests passed,.*out of (\d+)",
        r"(\d+)\s+passed",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            try:
                return int(m.group(m.lastindex))
            except (TypeError, ValueError):
                pass
    passes = re.findall(r"(?m)^--- PASS:", text)
    if passes:
        return len(passes)
    return None


def digest(text):
    return "sha256:" + hashlib.sha256((text or "").encode()).hexdigest()


def worktree_digest(repo, paths):
    h = hashlib.sha256()
    for rel in sorted(str(x) for x in (paths or [])):
        h.update(rel.encode())
        h.update(b"\0")
        path = os.path.join(repo, rel)
        if os.path.isfile(path):
            with open(path, "rb") as fh:
                h.update(fh.read())
        else:
            h.update(b"<missing>")
        h.update(b"\0")
    return "sha256:" + h.hexdigest()


def ensure_dir(path):
    if path:
        os.makedirs(path, exist_ok=True)


def ensure_ledger_dir(path):
    ensure_dir(path)
    ignore = os.path.join(path, ".gitignore")
    if not os.path.exists(ignore):
        with open(ignore, "w") as fh:
            fh.write("*\n")


_SECRET_KEY = re.compile(
    r"(TOKEN|SECRET|PASSWORD|API[_-]?KEY|PRIVATE[_-]?KEY)", re.IGNORECASE
)


def redact_secrets(text):
    text = text or ""
    for key, value in os.environ.items():
        if value and len(value) >= 6 and _SECRET_KEY.search(key):
            text = text.replace(value, "[redacted]")
    return text
