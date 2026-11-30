"""claude-kit command line: render | check | usage."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import crewcfg, render, usage
from .policy import DEFAULT_POLICY, REPO_ROOT, load_policy

DIST = REPO_ROOT / "dist"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="claude-kit")
    ap.add_argument("--policy", default=str(DEFAULT_POLICY))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("render", help="write dist/ from the policy")
    sub.add_parser("check", help="fail if dist/ is out of date with the policy")
    c = sub.add_parser("lint-crews", help="fail if a CrewAI agents.yaml has no tier-pinned llm, or crewai is not pinned <1.16")
    c.add_argument("paths", nargs="*", default=["."])
    u = sub.add_parser("usage", help="token usage report from Claude Code transcripts")
    u.add_argument("--root", default=str(Path.home() / ".claude" / "projects"))
    u.add_argument("--since", help="YYYY-MM-DD")
    u.add_argument("--csv", help="write per-day CSV here")
    args = ap.parse_args(argv)

    policy = load_policy(args.policy)
    if args.cmd == "render":
        files = render.render_all(policy)
        render.write(files, DIST)
        print(f"rendered {len(files)} files to {DIST}")
        return 0
    if args.cmd == "check":
        problems = render.diff(render.render_all(policy), DIST)
        for p in problems:
            print(f"out of date: dist/{p}")
        return 1 if problems else 0
    if args.cmd == "lint-crews":
        problems = [p for path in args.paths for p in crewcfg.lint(Path(path))]
        for p in problems:
            print(p)
        print("crews ok" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    if args.cmd == "usage":
        root = Path(args.root).expanduser()
        if not root.exists():
            print(f"no transcripts at {root}", file=sys.stderr)
            return 2
        rows = usage.aggregate(policy, usage.iter_entries(root), since=args.since)
        if args.csv:
            Path(args.csv).write_text(usage.to_csv(rows), encoding="utf-8")
        print(usage.summary(rows))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
