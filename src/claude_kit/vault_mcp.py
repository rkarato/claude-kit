"""Read-only Obsidian vault MCP server (stdio).

Register in Claude Code:
  claude mcp add -s user vault -- ~/dev/claude-kit/.venv/bin/claude-kit-vault
The vault path comes from memory.vault_path in config/agent-policy.yaml (or $VAULT_PATH).
"""
from __future__ import annotations

from pathlib import Path

from .policy import load_policy
from .vault import Vault


def build_server(vault: Vault):
    from mcp.server.mcpserver import MCPServer  # optional dependency: pip install -e '.[vault]'

    server = MCPServer(
        name="vault",
        instructions=(
            "Read-only access to Rafael's Obsidian vault (his second brain). Search before reading; "
            "read only the notes you need. This server cannot write; to add a note, draft it in chat."
        ),
    )

    @server.tool(description="Folders with note counts, plus the start of Home.md. Call first to orient.")
    def vault_overview() -> str:
        return vault.overview()

    @server.tool(description="Keyword search over note titles and text. Returns path, score and a short snippet per hit.")
    def vault_search(query: str, limit: int = 8, folder: str | None = None) -> str:
        hits = vault.search(query, limit=min(limit, 25), folder=folder)
        if not hits:
            return "No matching notes."
        return "\n".join(f"- {h.path} (score {h.score}): {h.snippet}" for h in hits)

    @server.tool(description="Read one note by its vault-relative path (from vault_search). Long notes are truncated.")
    def vault_read(path: str, max_chars: int = 12000) -> str:
        return vault.read(path, max_chars=min(max_chars, 60000))

    @server.tool(description="Notes modified in the last N days, newest first.")
    def vault_recent(days: int = 7, limit: int = 20) -> str:
        rows = vault.recent(days=days, limit=min(limit, 100))
        return "\n".join(f"- {d} {p}" for d, p in rows) or "No notes changed in that period."

    @server.tool(description="Notes that link to the given note with [[wikilinks]].")
    def vault_backlinks(note: str) -> str:
        return "\n".join(f"- {p}" for p in vault.backlinks(note)) or "No backlinks."

    return server


def main() -> None:
    root = Path(load_policy()["memory"]["vault_path"]).expanduser()
    build_server(Vault(root)).run("stdio")


if __name__ == "__main__":
    main()
