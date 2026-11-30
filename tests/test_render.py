import json
from pathlib import Path

import yaml

from claude_kit import render
from claude_kit.policy import REPO_ROOT, load_policy


def _front(md: str) -> dict:
    _, fm, _ = md.split("---", 2)
    return yaml.safe_load(fm)


def test_render_agents_frontmatter():
    p = load_policy()
    files = render.render_all(p)
    for name, agent in p["agents"].items():
        fm = _front(files[f"claude/agents/{name}.md"])
        assert fm["name"] == name
        assert fm["model"] == p["tiers"][agent["tier"]]["cc_alias"]
        assert fm["tools"].split(", ") == agent["tools"]
        assert "\n" not in fm["description"]


def test_settings_and_env():
    p = load_policy()
    files = render.render_all(p)
    assert json.loads(files["claude/settings.fragment.json"]) == {"model": "sonnet"}
    env = files["crewai.env"]
    assert "TIER_CHEAP=anthropic/claude-haiku-5-5" in env
    assert "TIER_JUDGMENT=anthropic/claude-opus-5-5" in env


def test_claude_md_is_small_and_complete():
    p = load_policy()
    md = render.render_all(p)["claude/CLAUDE.md"]
    assert len(md.splitlines()) <= p["memory"]["index_max_lines"]
    for name in p["agents"]:
        assert f"`{name}`" in md
    assert "$" not in md.replace("${VAR:-default}", "")


def test_skills_have_valid_frontmatter():
    files = render.render_all(load_policy())
    skills = {k: v for k, v in files.items() if k.startswith("claude/skills/")}
    assert len(skills) >= 4
    for path, text in skills.items():
        fm = _front(text)
        assert fm["name"] == Path(path).parent.name
        assert 20 < len(fm["description"]) < 1024
        assert len(text.splitlines()) <= 150


def test_committed_dist_is_up_to_date():
    """Regression: dist/ must match a fresh render of the policy."""
    assert render.diff(render.render_all(load_policy()), REPO_ROOT / "dist") == []
