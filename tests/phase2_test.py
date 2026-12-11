#!/usr/bin/env python3
"""Phase 2 smoke test: validate, evidence, scope, min_cases, final."""

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALIDATE = os.path.join(ROOT, "scripts", "validate-plan")
VERIFY = os.path.join(ROOT, "scripts", "verify")
TRIAGE = os.path.join(ROOT, "scripts", "triage")

PLAN = """---
schema: 1
plan: demo
status: active
profile: standard
research: []
created: "2026-12-11"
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
  wall_clock_minutes: 120
  token_limit: null
amendments: []
phases:
  - id: P01
    name: Passing phase
    depends_on: []
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - It passes
    checks:
      - id: unit
        command: echo "3 tests completed"
        cwd: .
        timeout_s: 30
        min_cases: 2
        required: true
    status: in_progress
  - id: P02
    name: Failing phase
    depends_on: [P01]
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - It fails
    checks:
      - id: unit
        command: exit 1
        cwd: .
        timeout_s: 30
        required: true
    status: in_progress
  - id: P03
    name: Zero case phase
    depends_on: [P01]
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - It reports zero cases
    checks:
      - id: unit
        command: echo "0 tests completed"
        cwd: .
        timeout_s: 30
        min_cases: 1
        required: true
    status: in_progress
  - id: P04
    name: Scope phase
    depends_on: [P01]
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - It stays in scope
    checks:
      - id: unit
        command: echo "1 test completed"
        cwd: .
        timeout_s: 30
        required: true
    status: in_progress
  - id: P05
    name: Timeout phase
    depends_on: [P01]
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - A timeout blocks
    checks:
      - id: unit
        command: sleep 5
        cwd: .
        timeout_s: 1
        required: true
    status: in_progress
  - id: P06
    name: Amendment phase
    depends_on: [P01]
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - An approved amendment allows the file
    checks:
      - id: unit
        command: echo "1 test completed"
        cwd: .
        timeout_s: 30
        required: true
    status: in_progress
  - id: P07
    name: Generated file phase
    depends_on: [P01]
    phase_base: BASE
    scope:
      - src/**
    acceptance:
      - Generated files outside scope block
    checks:
      - id: unit
        command: touch generated.txt
        cwd: .
        timeout_s: 30
        required: true
    status: in_progress
final_checks:
  - id: e2e
    command: echo "2 tests completed"
    cwd: .
    timeout_s: 30
    min_cases: 1
    required: true
final_status: pending
---

# Demo
"""


FINAL_PLAN = """---
schema: 1
plan: final-demo
status: active
profile: standard
research: []
created: "2026-12-11"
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
phases:
  - id: P01
    name: Clean phase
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
    command: echo "2 tests completed"
    cwd: .
    timeout_s: 30
    required: true
final_status: pending
---

# Final
"""


def run(cmd, cwd, check=True):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise AssertionError(
            "command failed: %s\n%s\n%s" % (cmd, proc.stdout, proc.stderr)
        )
    return proc


def main():
    tmp = tempfile.mkdtemp(prefix="paf-phase2-")
    try:
        run(["git", "init", "-q"], tmp)
        run(["git", "config", "user.email", "t@t.t"], tmp)
        run(["git", "config", "user.name", "t"], tmp)
        os.makedirs(os.path.join(tmp, "docs", "plans"))
        os.makedirs(os.path.join(tmp, "src"))
        with open(os.path.join(tmp, "src", "app.txt"), "w") as fh:
            fh.write("base\n")
        with open(os.path.join(tmp, "docs", "plans", "demo.md"), "w") as fh:
            fh.write(PLAN.replace("BASE", "null"))
        run(["git", "add", "-A"], tmp)
        run(["git", "commit", "-qm", "init"], tmp)
        base = run(["git", "rev-parse", "HEAD"], tmp).stdout.strip()
        with open(os.path.join(tmp, "docs", "plans", "demo.md")) as fh:
            text = fh.read().replace("phase_base: null", "phase_base: " + base)
        with open(os.path.join(tmp, "docs", "plans", "demo.md"), "w") as fh:
            fh.write(text)

        print("1. validate")
        run([sys.executable, VALIDATE, "--plan", "docs/plans/demo.md"], tmp)

        print("1a. invalid plan is rejected")
        bad_path = os.path.join(tmp, "docs", "plans", "bad.md")
        with open(bad_path, "w") as fh:
            fh.write(text.replace("depends_on: [P01]", "depends_on: [P99]"))
        proc = run(
            [sys.executable, VALIDATE, "--plan", "docs/plans/bad.md"], tmp, check=False
        )
        assert proc.returncode == 1, proc.stdout
        assert "unknown dependency" in proc.stdout, proc.stdout
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/bad.md", "--phase", "P01"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "plan validation failed" in proc.stderr, proc.stderr
        os.unlink(bad_path)

        print("1b. verified without evidence is rejected")
        bad2_path = os.path.join(tmp, "docs", "plans", "bad2.md")
        with open(bad2_path, "w") as fh:
            fh.write(text.replace("status: in_progress", "status: verified", 1))
        proc = run(
            [sys.executable, VALIDATE, "--plan", "docs/plans/bad2.md"], tmp, check=False
        )
        assert proc.returncode == 1, proc.stdout
        assert "no passing evidence" in proc.stdout, proc.stdout
        os.unlink(bad2_path)

        print("1c. missing phase_base is rejected")
        bad3_path = os.path.join(tmp, "docs", "plans", "bad3.md")
        with open(bad3_path, "w") as fh:
            fh.write(text.replace("phase_base: " + base, "phase_base: null", 1))
        proc = run(
            [sys.executable, VALIDATE, "--plan", "docs/plans/bad3.md"], tmp, check=False
        )
        assert proc.returncode == 1, proc.stdout
        assert "phase_base is required" in proc.stdout, proc.stdout
        os.unlink(bad3_path)

        print("2. passing phase")
        with open(os.path.join(tmp, "src", "new.txt"), "w") as fh:
            fh.write("verified\n")
        run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P01"],
            tmp,
        )
        evidence = os.path.join(tmp, ".opencode", "plans", "demo.evidence.ndjson")
        assert os.path.exists(evidence)
        with open(evidence) as fh:
            entry = json.loads(fh.readline())
        assert entry["result"] == "verified", entry
        assert entry["checks"][0]["observed_cases"] == 3, entry
        ignore = os.path.join(tmp, ".opencode", "plans", ".gitignore")
        assert os.path.exists(ignore), ignore
        with open(ignore) as fh:
            assert fh.read().strip() == "*"

        print("2a. stale evidence warning")
        src = os.path.join(tmp, "src", "new.txt")
        with open(src, "w") as fh:
            fh.write("changed after verification\n")
        proc = run([sys.executable, VALIDATE, "--plan", "docs/plans/demo.md"], tmp)
        assert "stale" in proc.stdout, proc.stdout
        with open(src, "w") as fh:
            fh.write("verified\n")

        print("3. failing phase")
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P02"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "blocked P02" in proc.stdout, proc.stdout

        print("4. zero cases")
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P03"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "min_cases" in proc.stdout, proc.stdout

        print("5. out of scope")
        with open(os.path.join(tmp, "other.txt"), "w") as fh:
            fh.write("outside\n")
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P04"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "out of scope" in proc.stdout, proc.stdout
        os.unlink(os.path.join(tmp, "other.txt"))

        print("6. timeout")
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P05"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "timeout" in proc.stdout, proc.stdout

        print("7. amendment")
        with open(os.path.join(tmp, "other2.txt"), "w") as fh:
            fh.write("allowed by amendment\n")
        plan_path = os.path.join(tmp, "docs", "plans", "demo.md")
        with open(plan_path) as fh:
            plan_text = fh.read()
        amendment = (
            "amendments:\n"
            '  - at: "2026-12-11T00:00:00Z"\n'
            "    phase: P06\n"
            '    paths: ["other2.txt"]\n'
            '    reason: "test amendment"\n'
            "    approved_by: user"
        )
        plan_text = plan_text.replace("amendments: []", amendment)
        with open(plan_path, "w") as fh:
            fh.write(plan_text)
        run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P06"],
            tmp,
        )

        print("7a. check-generated file outside scope blocks")
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P07"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "out of scope" in proc.stdout, proc.stdout
        assert "generated.txt" in proc.stdout, proc.stdout
        os.unlink(os.path.join(tmp, "generated.txt"))

        print("8. triage")
        findings = os.path.join(tmp, ".opencode", "plans", "demo.findings.ndjson")
        os.makedirs(os.path.dirname(findings), exist_ok=True)
        with open(findings, "w") as fh:
            for fid, category in (
                ("F1", "lint"),
                ("F2", "api"),
                ("F3", "test-integrity"),
            ):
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
                            "file": "src/app.txt",
                            "line": 1,
                            "summary": "finding",
                            "status": "open",
                            "at": "2026-12-11T00:00:00Z",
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
            tmp,
        )
        decision = json.loads(proc.stdout)
        assert decision["auto"] == ["F1"], decision
        assert {x["id"] for x in decision["escalate"]} == {"F2", "F3"}, decision

        print("8a. oversized fix escalates")
        proc = run(
            [
                sys.executable,
                TRIAGE,
                "--plan",
                "docs/plans/demo.md",
                "--target",
                "phase:P01",
                "--json",
                "--fix-files",
                "4",
            ],
            tmp,
        )
        decision = json.loads(proc.stdout)
        assert decision["auto"] == [], decision
        assert any("3 files" in x["reason"] for x in decision["escalate"]), decision

        print("8b. lock contention")
        lock = os.path.join(tmp, ".opencode", "plans", "demo.lock")
        with open(lock, "w") as fh:
            fh.write("held\n")
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P06"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "lock exists" in proc.stderr, proc.stderr
        os.unlink(lock)

        print("9. final checks on a clean plan")
        run(["git", "add", "-A"], tmp)
        run(["git", "commit", "-qm", "before final"], tmp)
        final_base = run(["git", "rev-parse", "HEAD"], tmp).stdout.strip()
        final_path = os.path.join(tmp, "docs", "plans", "final-demo.md")
        with open(final_path, "w") as fh:
            fh.write(FINAL_PLAN.replace("BASE", final_base))
        run([sys.executable, VALIDATE, "--plan", "docs/plans/final-demo.md"], tmp)
        run(
            [
                sys.executable,
                VERIFY,
                "--plan",
                "docs/plans/final-demo.md",
                "--phase",
                "P01",
            ],
            tmp,
        )
        run(
            [sys.executable, VERIFY, "--plan", "docs/plans/final-demo.md", "--final"],
            tmp,
        )
        with open(final_path) as fh:
            plan_text = fh.read()
        assert "final_status: verified" in plan_text, plan_text
        assert "status: complete" in plan_text, plan_text

        print("phase2 smoke ok")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
