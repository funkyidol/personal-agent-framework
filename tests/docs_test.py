#!/usr/bin/env python3
"""Doc coverage checks for schema 2 plans and the single-doc contract."""

import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALIDATE = os.path.join(ROOT, "scripts", "validate-plan")
STALE_OUTCOME_RE = re.compile(r"(?<!#)##\s+Outcome\b")
FENCED_BLOCK_RE = re.compile(r"(?ms)^```[A-Za-z0-9_-]*\n(.*?)^```\s*$")


def read_doc(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def section(text, heading, label):
    """Return a top-level ## section body, ignoring headings inside fences."""
    marker = "## %s\n" % heading
    assert marker in text, "%s: missing heading %r" % (label, marker.strip())
    start = text.index(marker) + len(marker)
    out = []
    in_fence = False
    for line in text[start:].splitlines(True):
        if line.startswith("```"):
            in_fence = not in_fence
        elif not in_fence and line.startswith("## "):
            break
        out.append(line)
    return "".join(out)


def require(text, needle, label):
    assert needle in text, "%s: missing %r" % (label, needle)


def reject(text, needle, label):
    assert needle not in text, "%s: unexpected %r" % (label, needle)


def reject_stale_outcome(text, label):
    match = STALE_OUTCOME_RE.search(text)
    assert not match, "%s: stale top-level ## Outcome reference: %r" % (
        label,
        match.group(0),
    )


def validate_plan_example(section_text, label):
    blocks = [
        block
        for block in FENCED_BLOCK_RE.findall(section_text)
        if block.startswith("---\n")
    ]
    assert len(blocks) == 1, (
        "%s: expected one fenced plan example starting with frontmatter, found %d"
        % (label, len(blocks))
    )
    plan_text = blocks[0]
    match = re.search(r"(?m)^plan:\s*([A-Za-z0-9_.-]+)\s*$", plan_text)
    assert match, "%s: plan example has no plan slug" % label
    slug = match.group(1)

    tmp = tempfile.mkdtemp(prefix="paf-docs-")
    try:
        for cmd in (
            ["git", "init", "-q"],
            ["git", "config", "user.email", "t@t.t"],
            ["git", "config", "user.name", "t"],
        ):
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            assert proc.returncode == 0, "%s: %s failed: %s" % (
                label,
                " ".join(cmd),
                proc.stderr,
            )
        plans_dir = os.path.join(tmp, "docs", "plans")
        os.makedirs(plans_dir)
        rel = "docs/plans/%s.md" % slug
        with open(os.path.join(tmp, rel), "w", encoding="utf-8") as fh:
            fh.write(plan_text)
        proc = subprocess.run(
            [sys.executable, VALIDATE, "--plan", rel],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, (
            "%s: documented plan example does not validate:\n%s\n%s"
            % (label, proc.stdout, proc.stderr)
        )
        assert "ok" in proc.stdout, (label, proc.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_readme():
    readme = read_doc("README.md")
    minimum = section(readme, "Plan minimum", "README.md")
    require(minimum, "schema: 2\n", "README.md Plan minimum")
    require(minimum, "human_ref: P01", "README.md Plan minimum")
    require(minimum, 'acceptance_ref: "P01.acceptance"', "README.md Plan minimum")
    require(minimum, "research: []", "README.md Plan minimum")
    require(minimum, "## Human plan", "README.md Plan minimum")
    require(minimum, "## Machine plan", "README.md Plan minimum")
    require(minimum, "### Phase pointers", "README.md Plan minimum")
    require(minimum, "### Static pointers", "README.md Plan minimum")
    require(minimum, "optional in schema 2", "README.md Plan minimum")
    require(minimum, "Schema 1 remains accepted as legacy", "README.md Plan minimum")
    require(minimum, "templates/plan.md", "README.md Plan minimum")
    require(minimum, "must exist", "README.md Plan minimum")
    validate_plan_example(minimum, "README.md Plan minimum")
    reject_stale_outcome(readme, "README.md")


def check_coordinator_contract():
    contract = read_doc("docs/coordinator-contract.md")
    docs = section(contract, "2. Docs", "docs/coordinator-contract.md")
    require(docs, "schema 2", "docs/coordinator-contract.md Docs")
    require(docs, "human-first", "docs/coordinator-contract.md Docs")
    require(docs, "`## Human plan`", "docs/coordinator-contract.md Docs")
    require(docs, "`## Machine plan`", "docs/coordinator-contract.md Docs")
    require(docs, "### Phase pointers", "docs/coordinator-contract.md Docs")
    require(docs, "### Static pointers", "docs/coordinator-contract.md Docs")
    require(
        docs,
        "schema 1 plans remain accepted as legacy",
        "docs/coordinator-contract.md Docs",
    )

    require(
        contract,
        "| Planner steps | 35 |",
        "docs/coordinator-contract.md budgets",
    )
    reject(
        contract,
        "| Planner steps | 25 |",
        "docs/coordinator-contract.md budgets",
    )

    require(contract, "### Outcome", "docs/coordinator-contract.md")
    require(contract, "Human plan `### Outcome`", "docs/coordinator-contract.md")
    reject_stale_outcome(contract, "docs/coordinator-contract.md")


def check_evidence_model():
    evidence = read_doc("docs/evidence-model.md")
    require(evidence, "schema: 2\n", "docs/evidence-model.md")
    require(evidence, "human_ref: P01", "docs/evidence-model.md")
    require(evidence, 'acceptance_ref: "P01.acceptance"', "docs/evidence-model.md")
    require(evidence, "## Human plan", "docs/evidence-model.md")
    require(evidence, "## Machine plan", "docs/evidence-model.md")
    require(evidence, "### Goal", "docs/evidence-model.md")
    require(evidence, "### Decisions", "docs/evidence-model.md")
    require(evidence, "### Risks", "docs/evidence-model.md")
    require(evidence, "### Review log", "docs/evidence-model.md")
    require(evidence, "### Phase log", "docs/evidence-model.md")
    require(evidence, "### Outcome", "docs/evidence-model.md")
    require(evidence, "**Acceptance**", "docs/evidence-model.md")
    require(
        evidence,
        "block starts after the label",
        "docs/evidence-model.md",
    )
    require(
        evidence,
        "blank lines are allowed immediately after the label",
        "docs/evidence-model.md",
    )
    require(
        evidence,
        "non-bullet line inside the block",
        "docs/evidence-model.md",
    )
    require(evidence, "next Markdown heading", "docs/evidence-model.md")
    require(evidence, "### Phase pointers", "docs/evidence-model.md")
    require(evidence, "### Static pointers", "docs/evidence-model.md")
    require(evidence, "status token", "docs/evidence-model.md")
    require(evidence, "HTML anchor", "docs/evidence-model.md")
    require(evidence, "pure Markdown", "docs/evidence-model.md")
    require(evidence, "em dash", "docs/evidence-model.md")
    require(evidence, "legacy schema 1", "docs/evidence-model.md")
    require(evidence, "schema: 1\n", "docs/evidence-model.md")
    require(evidence, "Plan doc body (schema 2)", "docs/evidence-model.md")

    frontmatter_docs = evidence.split("## Evidence entry", 1)[0]
    reject(frontmatter_docs, "<command>", "docs/evidence-model.md")
    reject(frontmatter_docs, "scope: []", "docs/evidence-model.md")
    reject(frontmatter_docs, "final_checks: []", "docs/evidence-model.md")
    require(evidence, "- auth/repository/**", "docs/evidence-model.md")
    require(evidence, "command: ./gradlew integrationTest", "docs/evidence-model.md")
    reject_stale_outcome(evidence, "docs/evidence-model.md")


def main():
    check_readme()
    check_coordinator_contract()
    check_evidence_model()
    print("docs tests ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
