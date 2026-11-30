"""M0 baseline: token usage report from Claude Code session transcripts.

Claude Code writes one JSONL file per session under ~/.claude/projects/<project>/.
Assistant entries carry message.model and message.usage. A streamed message can
appear on several lines with the same message.id, so we count each id once.
"""
from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .policy import tier_for_model

USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


@dataclass
class Row:
    day: str
    project: str
    model: str
    messages: int = 0
    tokens: dict[str, int] = field(default_factory=lambda: dict.fromkeys(USAGE_KEYS, 0))
    usd: float = 0.0


def iter_entries(root: Path) -> Iterable[tuple[str, dict[str, Any]]]:
    # main sessions: <project>/<session>.jsonl; subagents: <project>/<session>/subagents/*.jsonl
    paths = sorted(set(root.glob("*/*.jsonl")) | set(root.glob("*/*/subagents/*.jsonl")))
    for path in paths:
        project = path.relative_to(root).parts[0]
        with path.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield project, json.loads(line)
                except json.JSONDecodeError:
                    continue


def cost(policy: dict[str, Any], model: str, tokens: dict[str, int]) -> float:
    tier = tier_for_model(policy, model)
    if tier is None:
        return 0.0
    p = policy["tiers"][tier]["price_usd_per_mtok"]
    return (
        tokens["input_tokens"] * p["input"]
        + tokens["output_tokens"] * p["output"]
        + tokens["cache_creation_input_tokens"] * p["cache_write"]
        + tokens["cache_read_input_tokens"] * p["cache_read"]
    ) / 1_000_000


def aggregate(policy: dict[str, Any], entries: Iterable[tuple[str, dict[str, Any]]], since: str | None = None) -> list[Row]:
    seen: set[str] = set()
    rows: dict[tuple[str, str, str], Row] = {}
    for project, e in entries:
        if e.get("type") != "assistant":
            continue
        msg = e.get("message") or {}
        usage = msg.get("usage")
        model = msg.get("model")
        if not usage or not model or model.startswith("<"):
            continue
        mid = msg.get("id") or e.get("uuid")
        if mid in seen:
            continue
        seen.add(mid)
        day = (e.get("timestamp") or "")[:10] or "unknown"
        if since and day < since:
            continue
        key = (day, project, model)
        row = rows.setdefault(key, Row(day, project, model))
        row.messages += 1
        for k in USAGE_KEYS:
            row.tokens[k] += int(usage.get(k) or 0)
    for row in rows.values():
        row.usd = cost(policy, row.model, row.tokens)
    return sorted(rows.values(), key=lambda r: (r.day, r.project, r.model))


def to_csv(rows: list[Row]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["day", "project", "model", "messages", *USAGE_KEYS, "est_usd"])
    for r in rows:
        w.writerow([r.day, r.project, r.model, r.messages, *(r.tokens[k] for k in USAGE_KEYS), f"{r.usd:.4f}"])
    return buf.getvalue()


def summary(rows: list[Row]) -> str:
    """Markdown summary: totals by model and the 5 most expensive projects."""
    by_model: dict[str, list[float]] = defaultdict(lambda: [0, 0, 0.0])
    by_project: dict[str, float] = defaultdict(float)
    cache_read = total_in = 0
    for r in rows:
        m = by_model[r.model]
        m[0] += r.tokens["input_tokens"] + r.tokens["cache_creation_input_tokens"] + r.tokens["cache_read_input_tokens"]
        m[1] += r.tokens["output_tokens"]
        m[2] += r.usd
        by_project[r.project] += r.usd
        cache_read += r.tokens["cache_read_input_tokens"]
        total_in += r.tokens["input_tokens"] + r.tokens["cache_creation_input_tokens"] + r.tokens["cache_read_input_tokens"]
    total = sum(v[2] for v in by_model.values())
    unpriced = sorted(m for m, v in by_model.items() if v[2] == 0 and (v[0] or v[1]))
    lines = ["| Model | Input tokens (all) | Output tokens | Est. USD at API prices | Share |", "| --- | --- | --- | --- | --- |"]
    for model, (i, o, usd) in sorted(by_model.items(), key=lambda kv: -kv[1][2]):
        share = f"{usd / total:.0%}" if total else "-"
        lines.append(f"| {model} | {int(i):,} | {int(o):,} | {usd:.2f} | {share} |")
    lines.append("")
    lines.append(f"Cache hit share of input: {cache_read / total_in:.0%}" if total_in else "No input tokens found.")
    if unpriced:
        lines.append(f"Not priced (add to the policy tiers): {', '.join(unpriced)}")
    lines.append("")
    lines.append("Top projects by estimated cost:")
    for proj, usd in sorted(by_project.items(), key=lambda kv: -kv[1])[:5]:
        lines.append(f"- {proj}: ${usd:.2f}")
    return "\n".join(lines) + "\n"
