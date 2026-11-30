"""Render agent-policy.yaml into the native files each harness reads.

Outputs (all under dist/, which is committed so diffs are reviewable):
  claude/agents/<name>.md        Claude Code subagents (copy to ~/.claude/agents/)
  claude/skills/<name>/SKILL.md  skills (copied from skills/)
  claude/settings.fragment.json  keys to merge into ~/.claude/settings.json
  claude/CLAUDE.md               global rules block (copy to ~/.claude/CLAUDE.md)
  crewai.env                     TIER_* variables for CrewAI agents.yaml files
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from string import Template
from typing import Any

from .policy import REPO_ROOT

TEMPLATES = REPO_ROOT / "templates"
SKILLS = REPO_ROOT / "skills"


def render_agent(name: str, agent: dict[str, Any], tiers: dict[str, Any]) -> str:
    tier = tiers[agent["tier"]]
    description = " ".join(agent["description"].split())
    lines = [
        "---",
        f"name: {name}",
        f"description: {json.dumps(description)}",
        f"tools: {', '.join(agent['tools'])}",
        f"model: {tier['cc_alias']}",
        "---",
        f"<!-- generated from config/agent-policy.yaml (tier: {agent['tier']}, effort: {tier['effort']}) -->",
        agent["prompt"].rstrip(),
        "",
    ]
    return "\n".join(lines)


def render_claude_md(policy: dict[str, Any]) -> str:
    tiers = policy["tiers"]
    by_tier: dict[str, list[str]] = {t: [] for t in tiers}
    for kind, tier in policy["routing"].items():
        by_tier[tier].append(kind)
    routing = "\n".join(
        f"- **{t}** ({tiers[t]['cc_alias']}, effort {tiers[t]['effort']}): {', '.join(kinds) or '-'}"
        for t, kinds in by_tier.items()
    )
    agents = "\n".join(
        f"- `{n}` ({tiers[a['tier']]['cc_alias']}): {' '.join(a['description'].split())}"
        for n, a in policy["agents"].items()
    )
    b = policy["budgets"]
    tmpl = Template((TEMPLATES / "CLAUDE.md.tmpl").read_text(encoding="utf-8"))
    return tmpl.substitute(
        routing=routing,
        agents=agents,
        session_soft_tokens=f"{int(b['session_soft_tokens']):,}",
        subagent_summary_words=b["subagent_summary_words"],
        index_max_lines=policy["memory"]["index_max_lines"],
    )


def render_all(policy: dict[str, Any]) -> dict[str, str]:
    """Return {relative_path: content} for every generated file."""
    tiers = policy["tiers"]
    out: dict[str, str] = {}
    for name, agent in policy["agents"].items():
        out[f"claude/agents/{name}.md"] = render_agent(name, agent, tiers)
    default = tiers[policy["session_default_tier"]]
    out["claude/settings.fragment.json"] = json.dumps({"model": default["cc_alias"]}, indent=2) + "\n"
    out["claude/CLAUDE.md"] = render_claude_md(policy)
    env = [f"TIER_{t.upper()}=anthropic/{v['model']}" for t, v in tiers.items()]
    out["crewai.env"] = "# generated from config/agent-policy.yaml\n" + "\n".join(env) + "\n"
    for skill in sorted(SKILLS.glob("*/SKILL.md")):
        out[f"claude/skills/{skill.parent.name}/SKILL.md"] = skill.read_text(encoding="utf-8")
    return out


def write(files: dict[str, str], dist: Path) -> None:
    if dist.exists():
        shutil.rmtree(dist)
    for rel, content in files.items():
        p = dist / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def diff(files: dict[str, str], dist: Path) -> list[str]:
    """Paths whose committed copy in dist/ differs from a fresh render (or is extra/missing)."""
    problems = [rel for rel, c in files.items()
                if not (dist / rel).exists() or (dist / rel).read_text(encoding="utf-8") != c]
    if dist.exists():
        for p in dist.rglob("*"):
            if p.is_file() and p.relative_to(dist).as_posix() not in files:
                problems.append(p.relative_to(dist).as_posix())
    return sorted(problems)
