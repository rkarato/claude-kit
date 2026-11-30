---
name: vault-refresh
description: Sync notes between Rafael's Obsidian vault and the Claude project copy, or file a new report into the vault. Use when asked to update, refresh or save to the vault / Obsidian.
---

# Vault refresh

Vault (master): `~/Library/CloudStorage/OneDrive-Personal/Apps/remotely-save/Business Take Off/`. Never move or rename it: the iPhone syncs through the Remotely Save plugin and needs this exact path.

Layout: `00 Inbox`, `10 Projects`, `20 Areas`, `90 Templates`, `Home.md` index.

To file a new note:
1. Put it under `10 Projects/<project>/` (or `20 Areas/<area>/`) as markdown with frontmatter `date`, `source`, `tags`.
2. Add a `[[link]]` to it from `Home.md` under the right heading.
3. Do not edit notes Rafael wrote unless asked; append a dated section instead.

To refresh the project copy (`/mnt/project-files/obsidian/Business Take Off/` in Claude projects): copy only files changed since the last refresh, newest wins, and report which files changed.

Use the `librarian` subagent (Haiku) for searches across the vault instead of reading many notes in the main session.
