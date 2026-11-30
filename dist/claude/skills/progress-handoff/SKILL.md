---
name: progress-handoff
description: Write or update PROGRESS.md and tasks.json so a fresh session can continue long work. Use when context passes ~150K tokens, before /clear, or at the end of a work session on a multi-day job.
---

# Progress handoff

Long jobs continue best from files, not from a long context.

1. In the project root, update `PROGRESS.md` with these sections, newest entry on top:
   - **Date** and a one-line goal of the job.
   - **Done this session**: bullets, with commit hashes if any.
   - **Next step**: exactly one item to do first next time.
   - **Open questions** for Rafael.
   - **How to resume**: commands to run (for example `uv sync && uv run pytest`).
2. Keep `tasks.json` as a list of `{"id", "title", "passes": false|true}`. Only flip `passes`; never delete or reword items to make them pass.
3. Keep PROGRESS.md under 150 lines: move entries older than 2 weeks to `docs/progress-archive.md`.
4. Tell the user the file is updated and suggest `/clear`.

On session start in a project with PROGRESS.md: read it and `git log --oneline -10`, run the resume commands, then do the **Next step** only.
