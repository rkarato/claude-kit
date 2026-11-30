---
name: research-report
description: Cheap, cited web research on a topic. Use when asked to research, compare options or find the latest on something.
---

# Research report

1. Split the question into 2-4 sub-questions.
2. For each, run a web search yourself, then hand the 1-3 best URLs to the `scout` subagent (Haiku) with the sub-question. Ask for at most 500 words with a URL per point. Run scouts in parallel.
3. Ask the `librarian` subagent whether the vault or project memory already covers the topic; reuse it instead of re-researching.
4. Write the report yourself from the scout summaries: answer first, then a table where items are compared, then Sources (only pages actually read).
5. Label vendor claims and unsourced numbers as such.
6. Save the report as markdown in the vault under `10 Projects/<topic>/` and link it from Home.md, if the vault is reachable.

Do not fetch pages in the main session; that is what scouts are for.
