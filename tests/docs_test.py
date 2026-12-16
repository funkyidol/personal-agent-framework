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


ROLE_EFFORTS = (
    ("paf-planner", "max"),
    ("paf-reviewer", "max"),
    ("paf-researcher", "max"),
    ("paf-test-specialist", "max"),
    ("paf-implementer", "high"),
    ("paf-coordinator", "high"),
)


def require_role_row(text, role, effort, label):
    pattern = r"(?m)^\|\s*`?%s`?\s*\|\s*`?%s`?\s*\|\s*`?provider/model#%s`?\s*\|" % (
        re.escape(role),
        re.escape(effort),
        re.escape(effort),
    )
    assert re.search(pattern, text), (
        "%s: missing policy table row for %s with effort %s and pin provider/model#%s"
        % (label, role, effort, effort)
    )


def require_policy_table(text, label):
    require(text, "Variant pin", label)
    for role, effort in ROLE_EFFORTS:
        require_role_row(text, role, effort, label)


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


def check_readme_role_policy():
    readme = read_doc("README.md")
    policy = section(readme, "Role effort policy", "README.md")
    require_policy_table(policy, "README.md Role effort policy")
    require(policy, "agents.<role>.model", "README.md Role effort policy")
    require(policy, "same base `provider/model`", "README.md Role effort policy")
    require(policy, "`#variant`", "README.md Role effort policy")
    require(
        policy,
        "variant selection, not model switching",
        "README.md Role effort policy",
    )
    require(policy, "`request` overlays are not sent", "README.md Role effort policy")
    require(policy, "config/snippet.jsonc", "README.md Role effort policy")
    require(policy, "commented example", "README.md Role effort policy")
    require(policy, "user-specific", "README.md Role effort policy")
    require(policy, "prompt body", "README.md Role effort policy")
    reject(readme, "Markdown agents support only", "README.md Role effort policy")

    for flag in (
        "--apply-role-policy",
        "--role-model",
        "--force-role-models",
        "--force",
        "--dry-run",
        "--uninstall",
    ):
        require(policy, flag, "README.md Role effort policy")
    require(
        policy,
        "does not replace differing role model pins",
        "README.md Role effort policy",
    )
    require(policy, "config write failure", "README.md Role effort policy")
    require(policy, "does not print the snippet", "README.md Role effort policy")
    require(policy, "$CONFIG/opencode.json", "README.md Role effort policy")
    require(policy, "$XDG_CONFIG_HOME/opencode", "README.md Role effort policy")
    require(policy, "~/.config/opencode", "README.md Role effort policy")
    require(policy, "opencode.jsonc", "README.md Role effort policy")
    require(policy, "paste-ready", "README.md Role effort policy")
    require(
        policy,
        "Both `opencode.json` and `opencode.jsonc` exist",
        "README.md Role effort policy",
    )
    for code in ("0", "2", "3", "4"):
        require(policy, "| %s |" % code, "README.md Role effort policy exit codes")
    require(
        policy,
        "usage or validation error",
        "README.md Role effort policy exit codes",
    )
    require(
        policy,
        "existing paf role model differs",
        "README.md Role effort policy exit codes",
    )
    require(policy, "config unusable", "README.md Role effort policy exit codes")

    reject(readme, "and never edits your config.", "README.md")
    require(
        readme,
        "never edits your config unless you pass `--apply-role-policy`",
        "README.md config promise",
    )

    quick = section(readme, "Quick start", "README.md")
    require(quick, "opencode.json", "README.md Quick start")
    require(
        quick,
        "--apply-role-policy --role-model <provider/model>",
        "README.md Quick start",
    )
    require(quick, "opencode.jsonc", "README.md Quick start")
    require(quick, "paste-ready", "README.md Quick start")
    require(quick, "manually", "README.md Quick start")
    require(quick, "plain install exits 0", "README.md Quick start")

    tests = section(readme, "Tests", "README.md")
    for command in (
        "./tests/phase1-smoke.sh",
        "python3 tests/unit_test.py",
        "python3 tests/phase2_test.py",
        "python3 tests/phase3_test.py",
        "python3 tests/schema2_test.py",
        "python3 tests/docs_test.py",
    ):
        require(tests, command, "README.md Tests")

    layout = section(readme, "Layout", "README.md")
    for entry in (
        "agents/",
        "skills/",
        "commands/",
        "templates/",
        "scripts/",
        "docs/",
        "tests/",
        "scripts/lib/paf_config.py",
        "tests/schema2_test.py",
        "tests/docs_test.py",
    ):
        require(layout, entry, "README.md Layout")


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

    policy = section(
        contract,
        "3a. Role effort policy",
        "docs/coordinator-contract.md",
    )
    require_policy_table(policy, "docs/coordinator-contract.md Role effort policy")
    require(
        policy,
        "agents.<role>.model",
        "docs/coordinator-contract.md Role effort policy",
    )
    require(
        policy,
        "provider/model#variant",
        "docs/coordinator-contract.md Role effort policy",
    )
    require(
        policy,
        "variant selection, not model switching",
        "docs/coordinator-contract.md Role effort policy",
    )
    require(
        policy,
        "`request` overlays are not sent",
        "docs/coordinator-contract.md Role effort policy",
    )
    require(policy, "user-specific", "docs/coordinator-contract.md Role effort policy")
    require(policy, "prompt body", "docs/coordinator-contract.md Role effort policy")
    reject(
        contract,
        "Markdown agents support only",
        "docs/coordinator-contract.md Role effort policy",
    )
    require(
        policy,
        "config/snippet.jsonc",
        "docs/coordinator-contract.md Role effort policy",
    )
    require(
        policy,
        "--apply-role-policy --role-model <provider/model>",
        "docs/coordinator-contract.md Role effort policy",
    )


def check_compatibility():
    compat = read_doc("docs/compatibility.md")
    native = section(compat, "Native behavior relied on", "docs/compatibility.md")
    require(native, "OpenCode v2.5.1", "docs/compatibility.md Native behavior")
    require(
        native,
        "`agents` map entries as `Config.AgentEncoded`",
        "docs/compatibility.md Native behavior",
    )
    require(
        native,
        r"^[^/#]+\/[^#]+(?:#[^#]+)?$",
        "docs/compatibility.md Native behavior",
    )
    require(native, "`provider/model#variant`", "docs/compatibility.md Native behavior")
    require(
        native,
        "{providerID, model, variant}",
        "docs/compatibility.md Native behavior",
    )
    require(
        native,
        "`opencode-go/deepseek-v4.1-flash`",
        "docs/compatibility.md Native behavior",
    )
    require(native, "`low`, `high` and `max`", "docs/compatibility.md Native behavior")
    require(
        native,
        "`request` overlay caveat below still applies",
        "docs/compatibility.md Native behavior",
    )
    caveats = section(compat, "Known caveats", "docs/compatibility.md")
    require(caveats, "`request` overlays", "docs/compatibility.md Known caveats")
    require(caveats, "not sent", "docs/compatibility.md Known caveats")


def check_snippet():
    snippet = read_doc("config/snippet.jsonc")
    for role, effort in ROLE_EFFORTS:
        pattern = r'(?m)^\s*//.*"%s".*"provider/model#%s"' % (
            re.escape(role),
            effort,
        )
        assert re.search(pattern, snippet), (
            "config/snippet.jsonc: missing commented role pin %s with #%s"
            % (role, effort)
        )
    for line in snippet.splitlines():
        is_role_model = '"model"' in line and any(
            role in line for role, _ in ROLE_EFFORTS
        )
        if '"agents"' in line or is_role_model:
            assert line.lstrip().startswith("//"), (
                "config/snippet.jsonc: role model config must stay commented: %r" % line
            )
    require(snippet, "user-specific", "config/snippet.jsonc")
    require(snippet, "#variant", "config/snippet.jsonc")
    require(snippet, "available variants", "config/snippet.jsonc")
    require(snippet, "commented example", "config/snippet.jsonc")
    require(
        snippet,
        "--apply-role-policy --role-model <provider/model>",
        "config/snippet.jsonc",
    )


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
    check_readme_role_policy()
    check_coordinator_contract()
    check_compatibility()
    check_snippet()
    check_evidence_model()
    print("docs tests ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
