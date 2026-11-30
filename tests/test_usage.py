from pathlib import Path

import pytest

from claude_kit import usage
from claude_kit.cli import main
from claude_kit.policy import load_policy

FIX = Path(__file__).parent / "fixtures" / "projects"


@pytest.fixture
def rows():
    return usage.aggregate(load_policy(), usage.iter_entries(FIX))


def test_dedupes_and_skips_synthetic(rows):
    assert sum(r.messages for r in rows) == 4
    assert {r.model for r in rows} == {"claude-opus-5-5", "claude-haiku-5-5", "claude-sonnet-5-5"}


def test_costs(rows):
    by = {r.model: r.usd for r in rows}
    # opus: 1000*4 + 500*20 + 2000*5 = 24000 -> $0.024
    assert by["claude-opus-5-5"] == pytest.approx(0.024)
    # haiku: 100000*0.10 + 10000*0.50 = 15000 -> $0.015
    assert sum(r.usd for r in rows if r.model == "claude-haiku-5-5") == pytest.approx(0.115)
    # haiku also includes the proj-b subagent transcript: +1e6*0.10 = $0.10
    # sonnet: 1000*10 + 1e6*0.10 = 110000 -> $0.11
    assert by["claude-sonnet-5-5"] == pytest.approx(0.11)


def test_since_filter():
    rows = usage.aggregate(load_policy(), usage.iter_entries(FIX), since="2026-11-29")
    assert {r.day for r in rows} == {"2026-11-29"}


def test_summary_and_csv(rows):
    s = usage.summary(rows)
    assert s.splitlines()[2].startswith("| claude-haiku-5-5")
    assert "Cache hit share of input" in s
    assert usage.to_csv(rows).count("\n") == 5


def test_cli_usage(tmp_path, capsys):
    out = tmp_path / "u.csv"
    assert main(["usage", "--root", str(FIX), "--csv", str(out)]) == 0
    assert out.read_text().startswith("day,project,model")
    assert "Top projects" in capsys.readouterr().out
    assert main(["usage", "--root", str(tmp_path / "missing")]) == 2


def test_unpriced_models_are_flagged():
    rows = usage.aggregate(load_policy(), [("p", {"type": "assistant", "timestamp": "2026-11-29T00:00:00Z",
        "message": {"id": "x", "model": "claude-future-9", "usage": {"input_tokens": 10, "output_tokens": 1}}})])
    assert "Not priced (add to the policy tiers): claude-future-9" in usage.summary(rows)


def test_fable_is_priced():
    p = load_policy()
    rows = usage.aggregate(p, [("p", {"type": "assistant", "timestamp": "2026-11-29T00:00:00Z",
        "message": {"id": "y", "model": "claude-fable-5-2", "usage": {"input_tokens": 1_000_000, "output_tokens": 0}}})])
    assert rows[0].usd == pytest.approx(8.0)


def test_subagent_transcripts_count_toward_their_project(rows):
    sub = [r for r in rows if r.project == "proj-b" and r.model == "claude-haiku-5-5"]
    assert len(sub) == 1 and sub[0].tokens["input_tokens"] == 1_000_000
