"""Load and validate agent-policy.yaml."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

_ENV = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POLICY = REPO_ROOT / "config" / "agent-policy.yaml"
ENV_SECTIONS = ("budgets", "memory")


class PolicyError(ValueError):
    pass


def _expand(value: Any) -> Any:
    if isinstance(value, str):
        return _ENV.sub(lambda m: os.environ.get(m.group(1), m.group(2) or ""), value)
    if isinstance(value, dict):
        return {k: _expand(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand(v) for v in value]
    return value


def load_policy(path: Path | str = DEFAULT_POLICY) -> dict[str, Any]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    policy = dict(data)
    for section in ENV_SECTIONS:  # only config values expand; prompts keep literal ${...}
        if section in policy:
            policy[section] = _expand(policy[section])
    validate(policy)
    return policy


def validate(policy: dict[str, Any]) -> None:
    tiers = policy.get("tiers") or {}
    if not tiers:
        raise PolicyError("policy has no tiers")
    for name, tier in tiers.items():
        for key in ("model", "cc_alias", "effort", "price_usd_per_mtok"):
            if key not in tier:
                raise PolicyError(f"tier {name!r} missing {key!r}")
    if policy.get("session_default_tier") not in tiers:
        raise PolicyError("session_default_tier must name a tier")
    for kind, tier in (policy.get("routing") or {}).items():
        if tier not in tiers:
            raise PolicyError(f"routing {kind!r} -> unknown tier {tier!r}")
    for name, agent in (policy.get("agents") or {}).items():
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            raise PolicyError(f"agent name {name!r} must be kebab-case")
        if agent.get("tier") not in tiers:
            raise PolicyError(f"agent {name!r} has unknown tier {agent.get('tier')!r}")
        for key in ("description", "tools", "prompt"):
            if not agent.get(key):
                raise PolicyError(f"agent {name!r} missing {key!r}")


def tier_for_model(policy: dict[str, Any], model: str) -> str | None:
    """Map a model id seen in usage logs (possibly date-suffixed) to its tier."""
    for name, tier in policy["tiers"].items():
        if model.startswith(tier["model"]):
            return name
    return None
