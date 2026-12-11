---
description: Run plan validation and the evidence runner for a phase or final checks
agent: paf-coordinator
---

Verify: $ARGUMENTS

1. Resolve the plan path. If no slug is given, list `docs/plans/*.md` and ask which one.
2. Run `paf-validate-plan --plan docs/plans/<slug>.md`.
3. If the request says `final`, run `paf-verify --plan docs/plans/<slug>.md --final`.
   Otherwise run `paf-verify --plan docs/plans/<slug>.md --phase <id>`.
4. Report the exact result: verified or blocked, the checks, exit codes, observed case counts, and the evidence path.
5. If blocked, name the failing check and the log path. Do not edit the plan status yourself.

The runner is the only thing that can set `verified`. Never claim a phase passed from memory.
