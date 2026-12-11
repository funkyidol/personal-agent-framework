#!/usr/bin/env python3
"""Phase 3 smoke test: budgets, revert, commit safety, baseline."""

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALIDATE = os.path.join(ROOT, "scripts", "validate-plan")
VERIFY = os.path.join(ROOT, "scripts", "verify")
COMMIT = os.path.join(ROOT, "scripts", "commit-phase")

PLAN = """---
schema: 1
plan: demo
status: active
profile: standard
research: []
created: "2026-12-11"
base_revision: BASE
preexisting_dirty:
  - notes.txt
git:
  checkpoints: phase
  branch: main
budget:
  max_phases: 8
  max_repair_attempts: 2
  max_review_rounds: 2
  max_remediation_rounds: 2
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
        command: echo "2 tests completed"
        cwd: .
        timeout_s: 30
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
    name: Baseline phase
    depends_on: [P01]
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
  - id: P04
    name: Pending baseline phase
    depends_on: [P01]
    phase_base: null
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
    status: pending
final_checks:
  - id: e2e
    command: echo "1 test completed"
    cwd: .
    timeout_s: 30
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
preexisting_dirty:
  - notes.txt
git:
  checkpoints: phase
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
    command: echo "1 test completed"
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
    tmp = tempfile.mkdtemp(prefix="paf-phase3-")
    try:
        run(["git", "init", "-q"], tmp)
        run(["git", "config", "user.email", "t@t.t"], tmp)
        run(["git", "config", "user.name", "t"], tmp)
        os.makedirs(os.path.join(tmp, "docs", "plans"))
        os.makedirs(os.path.join(tmp, "src"))
        with open(os.path.join(tmp, "src", "app.txt"), "w") as fh:
            fh.write("base\n")
        with open(os.path.join(tmp, "notes.txt"), "w") as fh:
            fh.write("notes\n")
        with open(os.path.join(tmp, "docs", "plans", "demo.md"), "w") as fh:
            fh.write(PLAN.replace("BASE", "null"))
        run(["git", "add", "-A"], tmp)
        run(["git", "commit", "-qm", "init"], tmp)
        base = run(["git", "rev-parse", "HEAD"], tmp).stdout.strip()
        with open(os.path.join(tmp, "docs", "plans", "demo.md")) as fh:
            text = fh.read().replace("phase_base: null", "phase_base: " + base)
        with open(os.path.join(tmp, "docs", "plans", "demo.md"), "w") as fh:
            fh.write(text)
        with open(os.path.join(tmp, "notes.txt"), "a") as fh:
            fh.write("dirty\n")
        with open(os.path.join(tmp, "src", "new.txt"), "w") as fh:
            fh.write("in scope\n")

        print("1. validate")
        run([sys.executable, VALIDATE, "--plan", "docs/plans/demo.md"], tmp)

        print("2. verify P01")
        run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P01"],
            tmp,
        )

        print("3. commit refuses unrelated changes")
        with open(os.path.join(tmp, "outside.txt"), "w") as fh:
            fh.write("outside\n")
        proc = run(
            [sys.executable, COMMIT, "--plan", "docs/plans/demo.md", "--phase", "P01"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "outside.txt" in proc.stderr, proc.stderr
        os.unlink(os.path.join(tmp, "outside.txt"))

        print("4. commit succeeds and leaves pre-existing dirty files")
        run(
            [sys.executable, COMMIT, "--plan", "docs/plans/demo.md", "--phase", "P01"],
            tmp,
        )
        log = run(["git", "log", "-1", "--pretty=%s"], tmp).stdout
        assert "P01" in log, log
        status = run(["git", "status", "--porcelain"], tmp).stdout
        assert "notes.txt" in status, status
        assert "src/new.txt" not in status, status

        print("4a. commit requires authorization")
        plan_path = os.path.join(tmp, "docs", "plans", "demo.md")
        with open(plan_path) as fh:
            plan_text = fh.read()
        with open(plan_path, "w") as fh:
            fh.write(plan_text.replace("checkpoints: phase", "checkpoints: none"))
        proc = run(
            [sys.executable, COMMIT, "--plan", "docs/plans/demo.md", "--phase", "P01"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "not authorized" in proc.stderr, proc.stderr
        with open(plan_path, "w") as fh:
            fh.write(plan_text)

        print("5. revert a broken remediation batch")
        with open(os.path.join(tmp, "src", "app.txt"), "w") as fh:
            fh.write("broken fix\n")
        remediation = {
            "schema": 1,
            "plan": "demo",
            "target": "P02",
            "round": 1,
            "finding_ids": ["F1"],
            "owner": "paf-implementer",
            "files": ["src/app.txt"],
            "clean_at_start": True,
            "result": "fixed",
            "checks": "passed",
            "at": "2026-12-11T00:00:00Z",
        }
        os.makedirs(os.path.join(tmp, ".opencode", "plans"), exist_ok=True)
        with open(
            os.path.join(tmp, ".opencode", "plans", "demo.remediations.ndjson"), "w"
        ) as fh:
            fh.write(json.dumps(remediation) + "\n")
        proc = run(
            [
                sys.executable,
                VERIFY,
                "--plan",
                "docs/plans/demo.md",
                "--phase",
                "P02",
                "--revert-last-batch",
            ],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        with open(os.path.join(tmp, "src", "app.txt")) as fh:
            assert fh.read() == "base\n", "file was not reverted"
        with open(
            os.path.join(tmp, ".opencode", "plans", "demo.remediations.ndjson")
        ) as fh:
            entries = [json.loads(line) for line in fh if line.strip()]
        assert entries[-1]["result"] == "reverted", entries

        print("5b. revert refuses an out-of-scope batch")
        outside = os.path.join(tmp, "outside.txt")
        with open(outside, "w") as fh:
            fh.write("outside\n")
        bad = dict(remediation)
        bad["files"] = ["outside.txt"]
        with open(
            os.path.join(tmp, ".opencode", "plans", "demo.remediations.ndjson"), "a"
        ) as fh:
            fh.write(json.dumps(bad) + "\n")
        proc = run(
            [
                sys.executable,
                VERIFY,
                "--plan",
                "docs/plans/demo.md",
                "--phase",
                "P02",
                "--revert-last-batch",
            ],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "refusing to revert" in proc.stderr, proc.stderr
        assert os.path.exists(outside), "out-of-scope file was reverted"
        os.unlink(outside)

        print("6. repair budget is enforced")
        proc = run(
            [sys.executable, VERIFY, "--plan", "docs/plans/demo.md", "--phase", "P02"],
            tmp,
            check=False,
        )
        assert proc.returncode == 1, proc.stdout
        assert "repair budget exhausted" in proc.stderr, proc.stderr

        print("7. baseline records without changing status")
        proc = run(
            [
                sys.executable,
                VERIFY,
                "--plan",
                "docs/plans/demo.md",
                "--phase",
                "P02",
                "--baseline",
            ],
            tmp,
            check=False,
        )
        assert proc.returncode == 0, proc.stdout
        with open(os.path.join(tmp, "docs", "plans", "demo.md")) as fh:
            plan_text = fh.read()
        assert "status: verified" not in plan_text.split("id: P02")[1].split("- id:")[0]

        print("7a. baseline on a pending phase")
        proc = run(
            [
                sys.executable,
                VERIFY,
                "--plan",
                "docs/plans/demo.md",
                "--phase",
                "P04",
                "--baseline",
            ],
            tmp,
            check=False,
        )
        assert proc.returncode == 0, proc.stdout
        with open(os.path.join(tmp, "docs", "plans", "demo.md")) as fh:
            plan_text = fh.read()
        segment = plan_text.split("id: P04")[1].split("final_checks:")[0]
        assert "status: pending" in segment, segment

        print("8. final commit")
        run(
            [sys.executable, COMMIT, "--plan", "docs/plans/demo.md", "--phase", "P01"],
            tmp,
        )
        head = run(["git", "rev-parse", "HEAD"], tmp).stdout.strip()
        final_path = os.path.join(tmp, "docs", "plans", "final-demo.md")
        with open(final_path, "w") as fh:
            fh.write(FINAL_PLAN.replace("BASE", head))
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
        run(
            [sys.executable, COMMIT, "--plan", "docs/plans/final-demo.md", "--final"],
            tmp,
        )
        log = run(["git", "log", "-1", "--pretty=%s"], tmp).stdout
        assert "final-demo" in log and "final" in log, log

        print("phase3 smoke ok")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
