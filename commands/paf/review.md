---
description: Review a plan, a phase or the current diff, then auto-fix what does not need judgment
agent: paf-coordinator
---

Review: $ARGUMENTS

1. Identify the target: a plan doc, `phase:<id>`, or the current diff.
2. Dispatch `paf-reviewer`. Ask for structured findings: id, category, severity, judgment, file, line, summary. For a diff, start with `git diff --stat`.
3. Append the findings to `.opencode/plans/<slug>.findings.ndjson` (one JSON object per line). Append a review entry to `.opencode/plans/<slug>.reviews.ndjson`.
4. Run `paf-triage --plan docs/plans/<slug>.md --target <target> --json`. If a fix is drafted, pass `--fix-files` and `--fix-lines` so oversized fixes escalate.
5. If the request includes `--report-only`, report the findings and stop.
6. Otherwise dispatch one fix batch for the `auto` findings, re-run `paf-verify` for the target, and append a remediation entry.
7. Escalate the remaining findings once, with severity and reason.

Never weaken tests to clear a finding. Test-integrity, API, dependency, schema, security and architecture findings always escalate.
