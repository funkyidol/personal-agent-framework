---
name: Research
description: Investigate a question, compare options and write a sourced research doc with a recommendation.
---

# Research

Use when a decision needs evidence from outside the current file.

## Inputs

- One precise question.
- Access to the repository, documentation and web sources.

## Procedure

1. Reuse `docs/research/<slug>.md` if it exists.
2. Split the question if it is really two questions.
3. Collect primary sources. Record URL, version and date for each claim.
4. Summarize findings, separating fact from inference.
5. Compare options in a table: pros, cons, cost, risk.
6. Write a recommendation, or state that evidence is insufficient.
7. Write the doc from `templates/research.md` and return the path.

## Completion

- Every factual claim has a source.
- The recommendation is explicit.
- Open questions are listed.

## Failure handling

If sources conflict, report the conflict instead of choosing silently. If no reliable source exists, say so and mark the doc `draft`.
