"""Minimal Flow + Crew skeleton. Deterministic code decides the path; the LLM only runs inside the Crew.

Run `claude-kit lint-crews .` before every deploy. No LLM call is made at import time.
"""
from __future__ import annotations

from pathlib import Path

from claude_kit.crewcfg import load_agents  # resolves ${TIER_*} from dist/crewai.env

CONFIG = Path(__file__).resolve().parents[2] / "config"


def build_crew():
    from crewai import Agent, Crew, Process, Task  # imported lazily so tests run without crewai
    import yaml

    agents_cfg = load_agents(CONFIG / "agents.yaml")
    tasks_cfg = yaml.safe_load((CONFIG / "tasks.yaml").read_text(encoding="utf-8"))
    agents = {name: Agent(**cfg) for name, cfg in agents_cfg.items()}
    tasks = {}
    for name, cfg in tasks_cfg.items():
        cfg = dict(cfg)
        cfg["agent"] = agents[cfg["agent"]]
        cfg["context"] = [tasks[c] for c in cfg.get("context", [])]
        tasks[name] = Task(**cfg)
    return Crew(agents=list(agents.values()), tasks=list(tasks.values()), process=Process.sequential)


if __name__ == "__main__":
    print(build_crew().kickoff(inputs={"topic": "example"}))
