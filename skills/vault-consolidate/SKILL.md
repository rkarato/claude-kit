---
name: vault-consolidate
description: Weekly digest of the Obsidian vault - turns the week's new and changed notes into a short draft of facts, decisions and open items. Use when asked to consolidate, digest or review the vault, or by the weekly scheduled run.
---

# Vault consolidate (weekly, cheap)

Run on the cheap tier (Haiku). Use the `vault` MCP tools; if they are missing, use the `librarian` subagent.

1. `vault_recent` with days=7. Skip `90 Templates` and digests from earlier weeks.
2. Read each changed note with `vault_read` (max_chars 6000). Do not read unchanged notes.
3. Extract only:
   - **Decisions** made (who, what, date)
   - **Facts** that later work will need (numbers, names, paths, deadlines)
   - **Open items** and who owns them
   Each line ends with the source note as a `[[wikilink]]`.
4. Write the digest in chat as markdown titled `Weekly digest YYYY-Www`, under 60 lines.
5. The vault is read-only for agents. Offer to save the digest as a NEW note in `00 Inbox/` (never edit existing notes) and wait for Rafael's yes.
6. List facts that belong in project memory or a CLAUDE.md as suggestions; don't write them.
