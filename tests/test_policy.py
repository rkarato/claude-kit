import copy
import re
from pathlib import Path

import pytest

from claude_kit.policy import PolicyError, load_policy, tier_for_model, validate

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def policy():
    return load_policy()


def test_policy_loads_and_validates(policy):
    assert set(policy["tiers"]) == {"cheap", "default", "judgment", "frontier"}


def test_env_expansion_default(policy, monkeypatch):
    assert policy["budgets"]["scheduled_job_usd_cap"] == "0.50"
    monkeypatch.setenv("JOB_USD_CAP", "2")
    assert load_policy()["budgets"]["scheduled_job_usd_cap"] == "2"


def test_reading_agents_are_cheap_and_read_only(policy):
    for name in ("scout", "librarian"):
        a = policy["agents"][name]
        assert a["tier"] == "cheap"
        assert not {"Edit", "Write", "Bash"} & set(a["tools"])


def test_reviewer_cannot_write(policy):
    assert not {"Edit", "Write", "Bash"} & set(policy["agents"]["reviewer"]["tools"])


@pytest.mark.parametrize("mutate,msg", [
    (lambda p: p["routing"].__setitem__("fetch", "nope"), "unknown tier"),
    (lambda p: p["agents"]["scout"].__setitem__("tier", "nope"), "unknown tier"),
    (lambda p: p.__setitem__("session_default_tier", "nope"), "session_default_tier"),
    (lambda p: p["tiers"]["cheap"].pop("model"), "missing"),
    (lambda p: p["agents"].__setitem__("Bad_Name", p["agents"]["scout"]), "kebab-case"),
])
def test_validation_rejects_bad_policy(policy, mutate, msg):
    bad = copy.deepcopy(policy)
    mutate(bad)
    with pytest.raises(PolicyError, match=msg):
        validate(bad)


def test_tier_for_model(policy):
    assert tier_for_model(policy, "claude-haiku-5-5") == "cheap"
    assert tier_for_model(policy, "claude-opus-5-5-20261101") == "judgment"
    assert tier_for_model(policy, "gpt-x") is None


def test_no_model_ids_outside_policy():
    """Model ids live only in the policy (and generated dist/ or test fixtures)."""
    pat = re.compile(r"claude-(haiku|sonnet|opus|fable)-\d")
    allowed = {ROOT / "config" / "agent-policy.yaml"}
    offenders = []
    import subprocess
    tracked = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    for p in (ROOT / t for t in tracked):  # ignored files such as usage.csv are not checked
        if not p.is_file() or p in allowed:
            continue
        rel = p.relative_to(ROOT).parts
        if rel[0] in {"dist", "tests", ".git", ".venv"} or ".pytest_cache" in rel:
            continue
        if pat.search(p.read_text(encoding="utf-8", errors="ignore")):
            offenders.append(str(p.relative_to(ROOT)))
    assert offenders == []


def test_prompts_keep_literal_env_syntax(policy):
    assert "${VAR:-default}" in policy["agents"]["builder"]["prompt"]
