# claude-kit

Rafael's personal Claude setup, driven by one policy file. Goal: spend tokens where judgment is needed and nowhere else.

Plan: "Claude-wide agentic setup and token plan" (Claude Doc, 2026-11-30). This repo covers steps M0–M3.

## What's here

| Path | What it is |
| --- | --- |
| `config/agent-policy.yaml` | Source of truth: model tiers (Haiku / Sonnet / Opus), routing by task kind, budgets, subagent roster |
| `skills/` | Skills: `progress-handoff`, `research-report`, `vault-refresh`, `token-audit` |
| `templates/CLAUDE.md.tmpl` | Global rules, filled from the policy |
| `dist/` | Generated files (committed so diffs are reviewable). Do not edit by hand. |
| `src/claude_kit/` | `render`, `check`, `usage` commands |
| `install.sh` | Copies subagents and skills into `~/.claude` with a backup; with `INSTALL_CLAUDE_MD=1` adds `claude-kit-rules.md` and an `@claude-kit-rules.md` import line, never replacing your CLAUDE.md |

## Use

```bash
uv venv && uv pip install -e '.[dev]'
uv run pytest                          # regression tests
uv run claude-kit usage --since 2026-11-23 --csv usage.csv   # M0 baseline from ~/.claude/projects
./install.sh                           # subagents + skills into ~/.claude (backs up first)
INSTALL_CLAUDE_MD=1 ./install.sh       # also add kit rules, imported from your existing CLAUDE.md
```

Then merge `dist/claude/settings.fragment.json` into `~/.claude/settings.json` (sets the default session model to Sonnet).

## Change the policy

1. Edit `config/agent-policy.yaml` (for example move `research` to `cheap`).
2. `uv run claude-kit render`
3. `uv run pytest` — fails if `dist/` is stale, if a model id appears outside the policy, or if a reading agent gets write tools.
4. `./install.sh` on each Mac.

## CrewAI

`dist/crewai.env` holds `TIER_CHEAP`, `TIER_DEFAULT`, `TIER_JUDGMENT`. In a crew's `config/agents.yaml` use `llm: ${TIER_CHEAP:-anthropic/<model>}` so crews follow the policy.

## Roadmap

- [x] M0 usage report · M1 policy + render · M2 subagent roster · M3 skills + global rules
- [x] M4 read-only Obsidian MCP + weekly consolidation skill
- [ ] M5 hooks: block destructive/outbound actions, token log, statusline
- [ ] M6 CrewAI Flow template with tiers, caching, Batch API
- [ ] M7 `schedules.yaml` runner with per-job caps (started: `config/schedules.yaml`, job `ai-radar`)

## M4: Obsidian vault (read-only)

```bash
uv pip install -e '.[dev,vault]'
claude mcp add -s user vault -- ~/dev/claude-kit/.venv/bin/claude-kit-vault
```

Tools: `vault_overview`, `vault_search`, `vault_read`, `vault_recent`, `vault_backlinks`. No write tools. The vault path is `memory.vault_path` in the policy; override with `VAULT_PATH=...` in the `claude mcp add -e` flag. The `vault-consolidate` skill makes a weekly digest on Haiku and only offers to save it as a new note in `00 Inbox`.
