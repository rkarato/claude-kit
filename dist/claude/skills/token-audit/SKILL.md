---
name: token-audit
description: Measure Claude token use and find the biggest savings. Use when asked about token use, usage limits, costs, or why limits run out.
---

# Token audit

1. In the claude-kit repo run:
   `uv run claude-kit usage --since <YYYY-MM-DD> --csv usage.csv`
   It reads Claude Code transcripts in `~/.claude/projects/` and prints spend by model and the top projects, at API prices from `config/agent-policy.yaml`. On a subscription, read the dollars as relative weight, not a bill.
2. Check, in this order:
   - Share of cost on the judgment tier (Opus). Above ~40% for routine work means routing is off.
   - Cache hit share of input. Below ~60% in long sessions suggests changing prompts or tools mid-session.
   - Projects with many messages per day: candidates for skills or scripts.
   - Scheduled jobs that run when nothing changed.
3. Note what Claude.ai project threads and CrewAI runs cost separately; they are not in these transcripts.
4. Write the findings (top 3 levers, each with the expected saving) to the vault under `20 Areas/AI Setup/token-audit-<date>.md`.
