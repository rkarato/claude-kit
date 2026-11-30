# CrewAI template (M6)

Copy this folder to start a crew. Rules baked in:
- Every agent in `config/agents.yaml` has `llm: ${TIER_CHEAP|DEFAULT|JUDGMENT}`.
- `crewai` stays pinned `<1.16`.
- Run `uv run claude-kit lint-crews <your repo>` (from claude-kit) in CI or before deploy; it exits 1 on any violation.
- Test with mocked LLMs first, then a small live sample before any full run.
