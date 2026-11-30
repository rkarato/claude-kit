"""Regression tests for config/schedules.yaml (scheduled jobs)."""
import re
from pathlib import Path

import pytest
import yaml

from claude_kit.policy import load_policy

ROOT = Path(__file__).resolve().parents[1]
SCHEDULES = ROOT / "config" / "schedules.yaml"


@pytest.fixture
def jobs():
    return yaml.safe_load(SCHEDULES.read_text())["jobs"]


def test_every_job_has_prompt_file(jobs):
    for name, job in jobs.items():
        assert (ROOT / job["prompt_file"]).is_file(), name


def test_job_tiers_exist_and_gathering_is_cheap(jobs):
    tiers = set(load_policy()["tiers"])
    for name, job in jobs.items():
        assert set(job["tiers"].values()) <= tiers, name
        assert job["tiers"]["gather"] == "cheap", name
        assert "frontier" not in job["tiers"].values(), name


def test_ai_radar_delivery(jobs):
    job = jobs["ai-radar"]
    assert job["cadence"] == "biweekly"
    assert job["deliver"]["channel"] == "gmail"
    assert all(re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]+", a) for a in job["deliver"]["to"])
    assert re.fullmatch(r"\$\{AI_RADAR_DELIVERY:-(send|draft)\}", job["deliver"]["mode"])


def test_prompt_mentions_no_model_ids():
    # model ids belong only in agent-policy.yaml
    text = (ROOT / "jobs/ai-radar/PROMPT.md").read_text()
    assert not re.search(r"claude-(haiku|sonnet|opus|fable)-\d", text)
