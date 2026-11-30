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
    assert sum(r.messages for r in rows) == 3
    assert {r.model for r in rows} == {"claude-opus-5-5", "claude-haiku-5-5", "claude-sonnet-5-5"}


def test_costs(rows):
    by = {r.model: r.usd for r in rows}
    # opus: 1000*4 + 500*20 + 2000*5 = 24000 -> $0.024
    assert by["claude-opus-5-5"] == pytest.approx(0.024)
    # haiku: 100000*0.10 + 10000*0.50 = 15000 -> $0.015
    assert by["claude-haiku-5-5"] == pytest.approx(0.015)
    # sonnet: 1000*10 + 1e6*0.10 = 110000 -> $0.11
    assert by["claude-sonnet-5-5"] == pytest.approx(0.11)


def test_since_filter():
    rows = usage.aggregate(load_policy(), usage.iter_entries(FIX), since="2026-11-29")
    assert {r.day for r in rows} == {"2026-11-29"}


def test_summary_and_csv(rows):
    s = usage.summary(rows)
    assert s.splitlines()[2].startswith("| claude-sonnet-5-5")
    assert "Cache hit share of input" in s
    assert usage.to_csv(rows).count("\n") == 4


def test_cli_usage(tmp_path, capsys):
    out = tmp_path / "u.csv"
    assert main(["usage", "--root", str(FIX), "--csv", str(out)]) == 0
    assert out.read_text().startswith("day,project,model")
    assert "Top projects" in capsys.readouterr().out
    assert main(["usage", "--root", str(tmp_path / "missing")]) == 2
