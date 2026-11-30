from pathlib import Path

import pytest

from claude_kit import crewcfg
from claude_kit.cli import main
from claude_kit.policy import REPO_ROOT

FIX = Path(__file__).parent / "fixtures" / "crews"


def test_good_fixture_passes():
    assert crewcfg.lint(FIX / "good") == []


def test_missing_llm_fails():
    problems = crewcfg.lint(FIX / "bad_missing")
    assert len(problems) == 1 and "b: missing llm" in problems[0]


def test_non_tier_llm_and_unpinned_crewai_fail():
    problems = "\n".join(crewcfg.lint(FIX / "bad_openai"))
    assert "must be a tier reference" in problems
    assert "pinned below 1.16" in problems


def test_planning_llm_must_also_be_a_tier(tmp_path):
    (tmp_path / "agents.yaml").write_text("a:\n  llm: ${TIER_CHEAP}\n  planning_llm: gpt-6\n")
    assert any("planning_llm" in p for p in crewcfg.lint(tmp_path))


def test_empty_agents_file_fails(tmp_path):
    (tmp_path / "agents.yaml").write_text("")
    assert crewcfg.lint(tmp_path)


def test_template_passes_lint():
    assert crewcfg.lint(REPO_ROOT / "templates" / "crewai") == []


def test_load_agents_resolves_tiers_from_dist():
    agents = crewcfg.load_agents(REPO_ROOT / "templates" / "crewai" / "config" / "agents.yaml", env={})
    assert agents["fetcher"]["llm"].startswith("anthropic/claude-haiku")
    assert agents["writer"]["llm"].startswith("anthropic/claude-sonnet")
    assert agents["reviewer"]["llm"].startswith("anthropic/claude-opus")


def test_env_overrides_dist():
    agents = crewcfg.load_agents(REPO_ROOT / "templates" / "crewai" / "config" / "agents.yaml",
                                 env={"TIER_CHEAP": "anthropic/test-model"})
    assert agents["fetcher"]["llm"] == "anthropic/test-model"


def test_unresolved_variable_raises(tmp_path):
    (tmp_path / "a.yaml").write_text("a:\n  llm: ${NOPE}\n")
    with pytest.raises(KeyError):
        crewcfg.load_agents(tmp_path / "a.yaml", env={})


def test_cli_exit_codes(capsys):
    assert main(["lint-crews", str(FIX / "good")]) == 0
    assert main(["lint-crews", str(FIX / "bad_missing")]) == 1
    assert "1 problem(s)" in capsys.readouterr().out


def test_repo_itself_has_no_crew_violations():
    """Regression: anything committed to claude-kit must pass its own lint (fixtures excluded)."""
    problems = [p for p in crewcfg.lint(REPO_ROOT) if "tests/fixtures" not in p]
    assert problems == []
