#!/usr/bin/env python3
"""Schema 2 validator and compatibility tests."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALIDATE = os.path.join(ROOT, "scripts", "validate-plan")
VERIFY = os.path.join(ROOT, "scripts", "verify")
TRIAGE = os.path.join(ROOT, "scripts", "triage")
COMMIT = os.path.join(ROOT, "scripts", "commit-phase")

SCHEMA2_PLAN = """---
schema: 2
plan: demo
status: active
profile: standard
research: []
created: "2026-12-16"
base_revision: BASE
preexisting_dirty: []
git:
  checkpoints: phase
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
    name: Passing phase
    human_ref: P01
    acceptance_ref: P01.acceptance
    depends_on: []
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - It passes
    checks:
      - id: unit
        command: echo "2 tests completed"
        cwd: .
        timeout_s: 30
        required: true
    status: in_progress
  - id: P02
    name: Second phase
    human_ref: P02
    acceptance_ref: P02.acceptance
    depends_on: [P01]
    phase_base: null
    scope:
      - src/**
    checks:
      - id: unit
        command: echo "1 test completed"
        cwd: .
        timeout_s: 30
        required: true
    status: pending
final_checks:
  - id: e2e
    command: echo "1 test completed"
    cwd: .
    timeout_s: 30
    required: true
final_status: pending
---

# Demo plan

## Human plan

### Goal

Ship the feature.

```text
## Fake top-level heading
### P99 — Fake phase
**Acceptance**
not a bullet
```

### Decisions

- Keep it simple.

### Risks

- Low risk.

### P01 — Passing phase

**Acceptance**

- It passes.

- It stays scoped.

### P02 — Second phase

**Acceptance**

- It waits.

### Review log

- none

### Phase log

- P01: pending.

### Outcome

- Not yet.

## Machine plan

### Phase pointers

- P01: Human plan / P01 — Passing phase
- P02: Human plan / P02 — Second phase

### Static pointers

```text
status: pending
## Not a heading
### P99 — Unknown
```

- docs/plans/demo.md
- tests/schema2_test.py
"""

SCHEMA1_PLAN = """---
schema: 1
plan: demo
status: active
profile: standard
research: []
created: "2026-12-16"
base_revision: BASE
preexisting_dirty: []
git:
  checkpoints: none
  branch: main
budget:
  max_phases: 8
  max_repair_attempts: 2
  max_review_rounds: 2
  max_remediation_rounds: 2
amendments: []
phases:
  - id: P01
    name: Legacy phase
    depends_on: []
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - It passes
    checks:
      - id: unit
        command: echo "1 test completed"
        cwd: .
        timeout_s: 30
        required: true
    status: in_progress
final_checks:
  - id: e2e
    command: echo "1 test completed"
    cwd: .
    timeout_s: 30
    required: true
final_status: pending
---

# Legacy plan

Arbitrary body without schema 2 headings.
"""


def run(cmd, cwd, check=True):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise AssertionError(
            "command failed: %s\n%s\n%s" % (cmd, proc.stdout, proc.stderr)
        )
    return proc


def init_repo(tmp):
    run(["git", "init", "-q"], tmp)
    run(["git", "config", "user.email", "t@t.t"], tmp)
    run(["git", "config", "user.name", "t"], tmp)
    os.makedirs(os.path.join(tmp, "docs", "plans"))
    os.makedirs(os.path.join(tmp, "src"))


def mutate(text, old, new, count=1):
    assert old in text, "mutation target missing: %r" % old
    return text.replace(old, new, count)


def main():
    tmp = tempfile.mkdtemp(prefix="paf-schema2-")
    try:
        init_repo(tmp)
        with open(os.path.join(tmp, "src", "app.txt"), "w") as fh:
            fh.write("base\n")
        run(["git", "add", "-A"], tmp)
        run(["git", "commit", "-qm", "init"], tmp)
        base = run(["git", "rev-parse", "HEAD"], tmp).stdout.strip()
        plan_path = os.path.join(tmp, "docs", "plans", "demo.md")

        def valid_text():
            return SCHEMA2_PLAN.replace("BASE", base)

        def check_ok(text, label):
            with open(plan_path, "w") as fh:
                fh.write(text)
            proc = run(
                [sys.executable, VALIDATE, "--plan", "docs/plans/demo.md"],
                tmp,
                check=False,
            )
            assert proc.returncode == 0, "%s failed:\n%s\n%s" % (
                label,
                proc.stdout,
                proc.stderr,
            )
            assert "ok" in proc.stdout, (label, proc.stdout)

        def check_fail(text, needle, label):
            with open(plan_path, "w") as fh:
                fh.write(text)
            proc = run(
                [sys.executable, VALIDATE, "--plan", "docs/plans/demo.md"],
                tmp,
                check=False,
            )
            assert proc.returncode == 1, "%s unexpectedly passed:\n%s" % (
                label,
                proc.stdout,
            )
            assert needle in proc.stdout, "%s: expected %r in:\n%s" % (
                label,
                needle,
                proc.stdout,
            )

        print("1. valid schema 2 and schema 1 plans are accepted")
        check_ok(valid_text(), "valid schema 2")
        check_ok(SCHEMA1_PLAN.replace("BASE", base), "valid schema 1")
        check_ok(
            mutate(valid_text(), "    acceptance:\n      - It passes\n", ""),
            "schema 2 without frontmatter acceptance",
        )
        check_fail(
            mutate(
                SCHEMA1_PLAN.replace("BASE", base),
                "    acceptance:\n      - It passes\n",
                "",
            ),
            "P01: acceptance must be a non-empty list",
            "schema 1 requires acceptance",
        )

        print("2. schema number and schema 2 frontmatter refs")
        check_fail(
            mutate(valid_text(), "schema: 2\n", "schema: 3\n"),
            "unsupported schema: 3",
            "schema 3 rejected",
        )
        check_fail(
            mutate(valid_text(), "human_ref: P01\n", "human_ref: P02\n"),
            "P01: human_ref must equal phase id",
            "human_ref mismatch",
        )
        check_fail(
            mutate(valid_text(), "    human_ref: P01\n", ""),
            "P01: human_ref is required",
            "human_ref missing",
        )
        check_fail(
            mutate(
                valid_text(),
                "acceptance_ref: P01.acceptance\n",
                "acceptance_ref: P02.acceptance\n",
            ),
            "P01: acceptance_ref must equal 'P01.acceptance'",
            "acceptance_ref mismatch",
        )
        check_fail(
            mutate(valid_text(), "    acceptance_ref: P01.acceptance\n", ""),
            "P01: acceptance_ref is required",
            "acceptance_ref missing",
        )
        check_fail(
            mutate(
                valid_text(),
                "    acceptance:\n      - It passes\n",
                "    acceptance: nope\n",
            ),
            "P01: acceptance must be a list when present",
            "schema 2 acceptance non-list",
        )
        check_fail(
            mutate(valid_text(), "depends_on: [P01]\n", "depends_on: [P99]\n"),
            "P02: unknown dependency P99",
            "existing schema 2 dependency validation",
        )

        print("3. top-level body structure")
        check_fail(
            mutate(valid_text(), "## Human plan\n", ""),
            "missing required heading: ## Human plan",
            "missing Human plan",
        )
        check_fail(
            mutate(valid_text(), "## Machine plan\n", ""),
            "missing required heading: ## Machine plan",
            "missing Machine plan",
        )
        check_fail(
            mutate(valid_text(), "## Human plan\n", "## Human plan\n\n## Human plan\n"),
            "duplicate ## Human plan",
            "duplicate Human plan",
        )
        check_fail(
            mutate(
                valid_text(),
                "## Machine plan\n",
                "## Machine plan\n\n## Machine plan\n",
            ),
            "duplicate ## Machine plan",
            "duplicate Machine plan",
        )
        text = valid_text()
        before, rest = text.split("## Human plan\n", 1)
        human_body, machine_body = rest.split("## Machine plan\n", 1)
        check_fail(
            before
            + "## Machine plan\n"
            + machine_body
            + "## Human plan\n"
            + human_body,
            "must place ## Human plan before ## Machine plan",
            "wrong section order",
        )
        check_fail(
            mutate(valid_text(), "## Machine plan\n", "## Notes\n\n## Machine plan\n"),
            "unexpected top-level heading in schema 2 body: ## Notes",
            "extra top-level heading",
        )

        print("4. fenced code blocks are ignored")
        check_ok(
            mutate(
                valid_text(),
                "### Outcome\n",
                "### Outcome\n\n```text\n## Fake machine\npending active\n```\n",
            ),
            "fence in Human plan ignores headings and tokens",
        )
        check_ok(
            mutate(
                valid_text(),
                "### P99 — Fake phase\n",
                '### P99 — Fake phase\n<a id="fenced-anchor"></a>\n',
            ),
            "fence ignores HTML anchors",
        )
        p01_section = (
            "### P01 — Passing phase\n\n"
            "**Acceptance**\n\n"
            "- It passes.\n\n"
            "- It stays scoped.\n"
        )
        check_fail(
            mutate(
                valid_text(),
                p01_section,
                "```text\n" + p01_section + "```\n",
            ),
            "P01: missing Human plan phase heading",
            "phase heading hidden in fence does not count",
        )

        print("4a. HTML anchor tags are rejected outside fences")
        for snippet in ('<a id="goal"></a>', '<a name="goal"></a>', "</a>"):
            check_fail(
                mutate(
                    valid_text(),
                    "### Goal\n",
                    "### Goal\n\n%s\n" % snippet,
                ),
                "HTML anchor",
                "HTML anchor rejected: %s" % snippet,
            )

        print("5. Human plan required and prose subsections")
        for name in (
            "Goal",
            "Decisions",
            "Risks",
            "Review log",
            "Phase log",
            "Outcome",
        ):
            check_fail(
                mutate(valid_text(), "### %s\n" % name, "### Note %s\n" % name),
                "Human plan is missing required heading: ### %s" % name,
                "missing %s" % name,
            )
        check_fail(
            mutate(valid_text(), "### Outcome\n", "### Goal\n\n### Outcome\n"),
            "Human plan has duplicate heading: ### Goal",
            "duplicate required heading",
        )
        check_ok(
            mutate(valid_text(), "### Outcome\n", "### Notes\n\n### Outcome\n"),
            "extra prose heading allowed",
        )

        print("6. Human plan phase headings")
        check_fail(
            mutate(valid_text(), "### P01 — Passing phase\n", "### Passing phase\n"),
            "P01: missing Human plan phase heading",
            "missing phase heading",
        )
        check_fail(
            mutate(
                valid_text(), "### P01 — Passing phase\n", "### P01 - Passing phase\n"
            ),
            "P01: missing Human plan phase heading",
            "ASCII dash phase heading rejected",
        )
        check_fail(
            mutate(valid_text(), "### P01 — Passing phase\n", "### P01 — Wrong name\n"),
            "P01: Human plan phase heading name 'Wrong name' must equal frontmatter name 'Passing phase'",
            "phase heading name mismatch",
        )
        check_fail(
            mutate(
                valid_text(),
                "### P02 — Second phase\n",
                "### P01 — Passing phase\n\n### P02 — Second phase\n",
            ),
            "P01: duplicate Human plan phase heading",
            "duplicate phase heading",
        )
        check_fail(
            mutate(
                valid_text(),
                "### P02 — Second phase\n",
                "### P99 — Unknown phase\n\n### P02 — Second phase\n",
            ),
            "P99: Human plan phase heading references unknown phase id",
            "unknown phase heading",
        )
        check_fail(
            mutate(
                valid_text(),
                "## Machine plan\n",
                "### P01 — Passing phase\n\n## Machine plan\n",
            ),
            "P01: duplicate Human plan phase heading",
            "cross-phase duplicate heading",
        )
        check_fail(
            mutate(
                valid_text(),
                "## Human plan\n",
                "### P99 — Ghost phase\n\n## Human plan\n",
            ),
            "P99: phase heading outside Human plan or Machine plan references unknown phase id",
            "unknown phase heading in preamble",
        )
        check_fail(
            mutate(
                valid_text(),
                "## Human plan\n",
                "### P01 — Passing phase\n\n## Human plan\n",
            ),
            "P01: duplicate phase heading across schema 2 body",
            "preamble phase heading duplicates Human plan heading",
        )
        check_fail(
            mutate(
                valid_text(),
                "## Human plan\n",
                "### P01 — Passing phase\n\n### P01 — Passing phase\n\n## Human plan\n",
            ),
            "P01: duplicate phase heading outside Human plan or Machine plan",
            "duplicate phase heading in preamble",
        )

        print("7. Human plan acceptance blocks")
        check_fail(
            mutate(
                valid_text(),
                "### P01 — Passing phase\n\n**Acceptance**\n",
                "### P01 — Passing phase\n\n",
            ),
            "P01: missing **Acceptance** block",
            "missing acceptance label",
        )
        check_fail(
            mutate(
                valid_text(),
                "### P01 — Passing phase\n\n**Acceptance**\n",
                "### P01 — Passing phase\n\n    **Acceptance**\n",
            ),
            "P01: missing **Acceptance** block",
            "4-space-indented acceptance label rejected",
        )
        check_fail(
            mutate(
                valid_text(),
                "**Acceptance**\n\n- It passes.\n\n- It stays scoped.\n",
                "**Acceptance**\n",
            ),
            "P01: **Acceptance** block requires at least one - bullet",
            "acceptance without bullets",
        )
        check_fail(
            mutate(valid_text(), "- It passes.\n", "- It passes.\nnot a bullet\n"),
            "P01: non-bullet line inside **Acceptance** block",
            "non-bullet line in acceptance block",
        )
        check_fail(
            mutate(
                valid_text(),
                "- It stays scoped.\n",
                "- It stays scoped.\n\n**Acceptance**\n\n- again\n",
            ),
            "P01: duplicate **Acceptance** label",
            "duplicate acceptance label",
        )
        check_ok(
            mutate(valid_text(), "- It stays scoped.\n", "- It stays scoped.\n\n\n"),
            "blank lines before next heading allowed",
        )

        print("8. Machine plan structure and pointers")
        check_fail(
            mutate(valid_text(), "### Static pointers\n", "### Notes\n"),
            "Machine plan: unexpected heading",
            "unexpected machine heading",
        )
        check_fail(
            mutate(
                valid_text(),
                "### Static pointers\n",
                "### Phase pointers\n\n### Static pointers\n",
            ),
            "Machine plan: duplicate ### Phase pointers heading",
            "duplicate machine heading",
        )
        check_fail(
            valid_text().split("### Static pointers\n")[0],
            "Machine plan is missing required heading: ### Static pointers",
            "missing static pointers heading",
        )
        check_fail(
            mutate(
                valid_text(),
                "- docs/plans/demo.md\n",
                "stray prose\n- docs/plans/demo.md\n",
            ),
            "Machine plan: unexpected non-bullet content",
            "machine prose rejected",
        )
        check_fail(
            mutate(valid_text(), "- P02: Human plan / P02 — Second phase\n", ""),
            "P02: missing Machine plan phase pointer",
            "missing phase pointer",
        )
        check_fail(
            mutate(
                valid_text(),
                "- P02: Human plan / P02 — Second phase\n",
                "- P01: Human plan / P01 — Passing phase\n",
            ),
            "P01: duplicate Machine plan phase pointer",
            "duplicate phase pointer",
        )
        check_fail(
            mutate(
                valid_text(),
                "- P02: Human plan / P02 — Second phase\n",
                "- P99: Human plan / P99 — Ghost phase\n",
            ),
            "Machine plan: phase pointer references unknown phase id: P99",
            "unknown phase pointer",
        )
        check_fail(
            mutate(
                valid_text(),
                "- P02: Human plan / P02 — Second phase\n",
                "- P02: Human plan / P01 — Second phase\n",
            ),
            "P02: Machine plan phase pointer must reference Human plan / P02 — Second phase (got P01)",
            "cross-phase pointer ref",
        )
        check_fail(
            mutate(
                valid_text(),
                "- P02: Human plan / P02 — Second phase\n",
                "- P02: Human plan / P02 — Different phase\n",
            ),
            "P02: Machine plan phase pointer name 'Different phase' must equal frontmatter name 'Second phase'",
            "phase pointer name mismatch",
        )
        check_fail(
            mutate(
                valid_text(),
                "- P02: Human plan / P02 — Second phase\n",
                "- P02: Human plan / P02 - Second phase\n",
            ),
            "Machine plan: malformed phase pointer",
            "malformed phase pointer",
        )
        check_fail(
            mutate(
                valid_text(),
                "### Static pointers\n\n```text\nstatus: pending\n## Not a heading\n### P99 — Unknown\n```\n\n- docs/plans/demo.md\n- tests/schema2_test.py\n",
                "### Static pointers\n",
            ),
            "Machine plan: ### Static pointers requires at least one non-empty - bullet",
            "static pointers without bullets",
        )
        check_fail(
            mutate(valid_text(), "- docs/plans/demo.md\n", "-   \n"),
            "Machine plan: ### Static pointers bullets must be non-empty",
            "empty static pointer bullet",
        )

        print("9. Machine plan forbidden status tokens")
        for token in (
            "draft",
            "approved",
            "active",
            "complete",
            "pending",
            "in_progress",
            "verified",
            "blocked",
        ):
            check_fail(
                mutate(
                    valid_text(),
                    "- tests/schema2_test.py\n",
                    "- tests/schema2_test.py\n- marker: %s value\n" % token,
                ),
                "forbidden status token %r" % token,
                "status token %s" % token,
            )
        check_fail(
            mutate(
                valid_text(),
                "- tests/schema2_test.py\n",
                "- tests/schema2_test.py\n- marker: Active value\n",
            ),
            "forbidden status token 'active'",
            "case-insensitive status token",
        )
        check_fail(
            mutate(
                mutate(valid_text(), "name: Second phase\n", "name: Active phase\n"),
                "- P02: Human plan / P02 — Second phase\n",
                "- P02: Human plan / P02 — Active phase\n",
            ),
            "Machine plan (P02): forbidden status token 'active'",
            "phase-specific status token",
        )
        check_ok(
            mutate(
                valid_text(),
                "- tests/schema2_test.py\n",
                "- tests/schema2_test.py\n- ref: inactive completion drafted in_progress_notes\n",
            ),
            "status tokens as substrings are allowed",
        )

        print("10. schema 2 compatibility with verify, triage and commit-phase")
        compat_tmp = tempfile.mkdtemp(prefix="paf-schema2-compat-")
        try:
            init_repo(compat_tmp)
            with open(os.path.join(compat_tmp, "src", "app.txt"), "w") as fh:
                fh.write("base\n")
            compat_plan = os.path.join(compat_tmp, "docs", "plans", "demo.md")
            with open(compat_plan, "w") as fh:
                fh.write(SCHEMA2_PLAN.replace("BASE", "null"))
            run(["git", "add", "-A"], compat_tmp)
            run(["git", "commit", "-qm", "init"], compat_tmp)
            compat_base = run(["git", "rev-parse", "HEAD"], compat_tmp).stdout.strip()
            compat_text = mutate(
                SCHEMA2_PLAN.replace("BASE", compat_base),
                "    acceptance:\n      - It passes\n",
                "",
            )
            with open(compat_plan, "w") as fh:
                fh.write(compat_text)

            with open(os.path.join(compat_tmp, "src", "new.txt"), "w") as fh:
                fh.write("verified\n")
            proc = run(
                [
                    sys.executable,
                    VERIFY,
                    "--plan",
                    "docs/plans/demo.md",
                    "--phase",
                    "P01",
                ],
                compat_tmp,
            )
            assert "verified P01" in proc.stdout, proc.stdout
            evidence_path = os.path.join(
                compat_tmp, ".opencode", "plans", "demo.evidence.ndjson"
            )
            with open(evidence_path) as fh:
                entry = json.loads(fh.readline())
            assert entry["result"] == "verified", entry
            with open(compat_plan) as fh:
                updated = fh.read()
            assert "## Machine plan" in updated, updated
            assert "human_ref: P01" in updated, updated
            assert "    acceptance:" not in updated, updated
            run([sys.executable, VALIDATE, "--plan", "docs/plans/demo.md"], compat_tmp)

            findings = os.path.join(
                compat_tmp, ".opencode", "plans", "demo.findings.ndjson"
            )
            with open(findings, "w") as fh:
                for fid, category in (("F1", "lint"), ("F2", "api")):
                    fh.write(
                        json.dumps(
                            {
                                "schema": 1,
                                "id": fid,
                                "plan": "demo",
                                "target": "phase:P01",
                                "source": "reviewer",
                                "category": category,
                                "severity": "minor",
                                "judgment": False,
                                "file": "src/new.txt",
                                "line": 1,
                                "summary": "finding",
                                "status": "open",
                                "at": "2026-12-16T00:00:00Z",
                            }
                        )
                        + "\n"
                    )
            proc = run(
                [
                    sys.executable,
                    TRIAGE,
                    "--plan",
                    "docs/plans/demo.md",
                    "--target",
                    "phase:P01",
                    "--json",
                ],
                compat_tmp,
            )
            decision = json.loads(proc.stdout)
            assert decision["auto"] == ["F1"], decision
            assert [x["id"] for x in decision["escalate"]] == ["F2"], decision

            proc = run(
                [
                    sys.executable,
                    COMMIT,
                    "--plan",
                    "docs/plans/demo.md",
                    "--phase",
                    "P01",
                    "--dry-run",
                ],
                compat_tmp,
            )
            assert "would commit" in proc.stdout, proc.stdout
            assert "src/new.txt" in proc.stdout, proc.stdout

            proc = run(
                [
                    sys.executable,
                    COMMIT,
                    "--plan",
                    "docs/plans/demo.md",
                    "--phase",
                    "P02",
                    "--dry-run",
                ],
                compat_tmp,
                check=False,
            )
            assert proc.returncode == 1, proc.stdout + proc.stderr
            assert "phase P02 is not verified" in proc.stderr, proc.stderr

            with open(os.path.join(compat_tmp, "unrelated.txt"), "w") as fh:
                fh.write("outside\n")
            proc = run(
                [
                    sys.executable,
                    COMMIT,
                    "--plan",
                    "docs/plans/demo.md",
                    "--phase",
                    "P01",
                    "--dry-run",
                ],
                compat_tmp,
                check=False,
            )
            assert proc.returncode == 1, proc.stdout + proc.stderr
            assert "refusing to commit unrelated changes" in proc.stderr, proc.stderr
            assert "unrelated.txt" in proc.stderr, proc.stderr
        finally:
            shutil.rmtree(compat_tmp, ignore_errors=True)

        print("11. schema 2 authoring surface contracts")

        def read_repo_file(rel):
            with open(os.path.join(ROOT, rel)) as fh:
                return fh.read()

        def require(text, needle, label):
            assert needle in text, "%s: missing %r" % (label, needle)

        assert re.search(r"(?m)^##\s+Outcome\b", "## Outcome\n")
        assert not re.search(r"(?m)^##\s+Outcome\b", "### Outcome\n")

        def no_top_outcome(text, label):
            match = re.search(r"(?m)^##\s+Outcome\b", text)
            assert not match, "%s still has a top-level ## Outcome heading: %r" % (
                label,
                match.group(0),
            )

        template = read_repo_file("templates/plan.md")
        require(template, "schema: 2\n", "templates/plan.md")
        require(template, "human_ref: P01\n", "templates/plan.md")
        require(template, "acceptance_ref: P01.acceptance\n", "templates/plan.md")
        require(template, "# acceptance:", "templates/plan.md")
        require(template, "optional in schema 2", "templates/plan.md")
        assert template.index("## Human plan") < template.index("## Machine plan"), (
            "templates/plan.md must place ## Human plan before ## Machine plan"
        )
        for heading in (
            "### Goal",
            "### Decisions",
            "### Risks",
            "### Review log",
            "### Phase log",
            "### Outcome",
            "### P01 \u2014 Replace with the first phase",
        ):
            require(template, heading + "\n", "templates/plan.md")
        require(template, "**Acceptance**\n", "templates/plan.md")
        require(template, "- Replace with a verifiable outcome.\n", "templates/plan.md")
        require(template, "### Phase pointers\n", "templates/plan.md")
        require(template, "### Static pointers\n", "templates/plan.md")
        require(
            template,
            "- P01: Human plan / P01 \u2014 Replace with the first phase\n",
            "templates/plan.md",
        )
        require(template, "- docs/plans/example-slug.md\n", "templates/plan.md")
        require(template, "- docs/research/example-slug.md\n", "templates/plan.md")
        require(template, "- path/to/module/src\n", "templates/plan.md")
        machine_plan = template.split("## Machine plan\n", 1)[1]
        bad_tokens = re.findall(
            r"\b(?:draft|approved|active|complete|pending|in_progress|verified|blocked)\b",
            machine_plan,
            re.IGNORECASE,
        )
        assert not bad_tokens, (
            "templates/plan.md Machine plan contains status tokens: %r" % bad_tokens
        )
        template_path = os.path.join(tmp, "docs", "plans", "example-slug.md")
        with open(template_path, "w") as fh:
            fh.write(template)
        proc = run(
            [sys.executable, VALIDATE, "--plan", "docs/plans/example-slug.md"],
            tmp,
            check=False,
        )
        assert proc.returncode == 0, "templates/plan.md does not validate:\n%s\n%s" % (
            proc.stdout,
            proc.stderr,
        )
        os.remove(template_path)

        planner = read_repo_file("agents/planner.md")
        require(planner, "steps: 35\n", "agents/planner.md")
        assert "steps: 25" not in planner, "agents/planner.md still has steps: 25"
        for needle in (
            "schema 2",
            "schema 1",
            "legacy",
            "human_ref",
            "acceptance_ref",
            "## Human plan",
            "## Machine plan",
            "### <ID> \u2014 <name>",
            "### Phase pointers",
            "### Static pointers",
            "Human plan / <ID> \u2014 <name>",
            "Phase log",
            "### Outcome",
            "HTML anchor",
        ):
            require(planner, needle, "agents/planner.md")
        no_top_outcome(planner, "agents/planner.md")

        coordinator = read_repo_file("agents/coordinator.md")
        require(coordinator, "Human plan `### Outcome`", "agents/coordinator.md")
        require(coordinator, "### Outcome", "agents/coordinator.md")
        no_top_outcome(coordinator, "agents/coordinator.md")

        execute = read_repo_file("commands/paf/execute.md")
        require(execute, "Human plan `### Outcome`", "commands/paf/execute.md")
        require(execute, "### Outcome", "commands/paf/execute.md")
        require(execute, "Human plan `### Phase log`", "commands/paf/execute.md")
        no_top_outcome(execute, "commands/paf/execute.md")

        plan_cmd = read_repo_file("commands/paf/plan.md")
        require(plan_cmd, "schema 2", "commands/paf/plan.md")
        require(plan_cmd, "schema 1", "commands/paf/plan.md")
        require(plan_cmd, "legacy", "commands/paf/plan.md")
        require(plan_cmd, "## Human plan", "commands/paf/plan.md")
        require(plan_cmd, "## Machine plan", "commands/paf/plan.md")
        no_top_outcome(plan_cmd, "commands/paf/plan.md")

        phased = read_repo_file("skills/phased-planning/SKILL.md")
        for needle in (
            "schema 2",
            "schema 1",
            "legacy",
            "human_ref",
            "acceptance_ref",
            "### Phase pointers",
            "### Static pointers",
            "HTML anchors",
        ):
            require(phased, needle, "skills/phased-planning/SKILL.md")
        no_top_outcome(phased, "skills/phased-planning/SKILL.md")

        checkpoint = read_repo_file("skills/git-checkpoint/SKILL.md")
        require(checkpoint, "schema 2", "skills/git-checkpoint/SKILL.md")
        require(
            checkpoint, "Human plan `### Phase log`", "skills/git-checkpoint/SKILL.md"
        )
        require(checkpoint, "commit SHA", "skills/git-checkpoint/SKILL.md")

        print("schema2 tests ok")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
