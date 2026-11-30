"""CrewAI config helpers (M6): tier references in agents.yaml, env expansion, and the lint.

CrewAI 1.15.38 changed the default model to an OpenAI model, so a crew whose agent has no
`llm:` silently stops using Claude and bills OpenAI. Every agent therefore pins a tier:
    llm: ${TIER_DEFAULT}
and `claude-kit lint-crews` fails when it does not.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

from .policy import REPO_ROOT

TIER_REF = re.compile(r"^\$\{TIER_(CHEAP|DEFAULT|JUDGMENT|FRONTIER)\}$")
_VAR = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")
LLM_KEYS = ("llm", "function_calling_llm", "planning_llm", "manager_llm")
SKIP_DIRS = {".venv", "node_modules", ".git", "dist", "__pycache__"}
PIN = re.compile(r"""crewai[^"']*<\s*1\.16""")


def tier_env(dist: Path | None = None) -> dict[str, str]:
    """TIER_* values from dist/crewai.env (rendered from the policy)."""
    path = (dist or REPO_ROOT / "dist") / "crewai.env"
    out: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def expand(value: Any, env: dict[str, str]) -> Any:
    if isinstance(value, str):
        def sub(m: re.Match) -> str:
            name, default = m.group(1), m.group(2)
            if name in env:
                return env[name]
            if default is not None:
                return default
            raise KeyError(f"unresolved ${{{name}}}")
        return _VAR.sub(sub, value)
    if isinstance(value, dict):
        return {k: expand(v, env) for k, v in value.items()}
    if isinstance(value, list):
        return [expand(v, env) for v in value]
    return value


def load_agents(path: Path | str, env: dict[str, str] | None = None) -> dict[str, Any]:
    """Load an agents.yaml with ${TIER_*} resolved: process env first, then dist/crewai.env."""
    merged = {**tier_env(), **(env if env is not None else os.environ)}
    return expand(yaml.safe_load(Path(path).read_text(encoding="utf-8")), merged)


def check_agents_file(path: Path) -> list[str]:
    problems = []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not data:
        return [f"{path}: no agents defined"]
    for name, agent in data.items():
        if not isinstance(agent, dict):
            problems.append(f"{path}: {name}: not a mapping")
            continue
        if not agent.get("llm"):
            problems.append(f"{path}: {name}: missing llm: (CrewAI would fall back to its default, an OpenAI model)")
        for key in LLM_KEYS:
            val = agent.get(key)
            if val is not None and not TIER_REF.match(str(val)):
                problems.append(f"{path}: {name}: {key}: {val!r} must be a tier reference like ${{TIER_DEFAULT}}")
    return problems


def check_pin(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    if re.search(r"crewai", text) and not PIN.search(text):
        return [f"{path}: crewai must be pinned below 1.16 (e.g. crewai>=1.15,<1.16)"]
    return []


def find_files(root: Path, name: str):
    for p in sorted(root.rglob(name)):
        if not (SKIP_DIRS & set(p.relative_to(root).parts)):
            yield p


def lint(root: Path) -> list[str]:
    problems: list[str] = []
    for p in find_files(root, "agents.yaml"):
        problems += check_agents_file(p)
    for p in find_files(root, "pyproject.toml"):
        problems += check_pin(p)
    return problems
