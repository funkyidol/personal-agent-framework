---
description: Research a question and write a sourced doc in docs/research
agent: paf-coordinator
---

Research: $ARGUMENTS

1. Derive a lowercase kebab-case slug. If `docs/research/<slug>.md` exists, reuse it.
2. Dispatch `paf-researcher` with the question, the scope and any repository context.
3. Require sources for factual claims, an options table and a recommendation.
4. If a plan doc exists for the same slug, add the research path to its `research` list.
5. Report the doc path and a five-line summary.

Do not implement code in this command.
