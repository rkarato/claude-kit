"""Read-only access to the Obsidian vault (M4).

Plain functions so they can be tested without MCP; vault_mcp.py exposes them as tools.
Every result is kept short on purpose: snippets, limits and truncation keep vault
lookups cheap in tokens. Nothing here writes to the vault.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".obsidian", ".trash", ".git", "node_modules"}
NOTE_SUFFIXES = {".md"}
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]")


class VaultError(ValueError):
    pass


@dataclass
class Hit:
    path: str
    title: str
    score: int
    snippet: str


class Vault:
    def __init__(self, root: Path | str):
        self.root = Path(root).expanduser().resolve()
        if not self.root.is_dir():
            raise VaultError(f"vault not found: {self.root}")

    # -- helpers ---------------------------------------------------------
    def notes(self, folder: str | None = None):
        base = self._resolve(folder) if folder else self.root
        for p in sorted(base.rglob("*")):
            if p.suffix in NOTE_SUFFIXES and p.is_file() and not (SKIP_DIRS & set(p.relative_to(self.root).parts)):
                yield p

    def _rel(self, p: Path) -> str:
        return p.relative_to(self.root).as_posix()

    def _resolve(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if p != self.root and self.root not in p.parents:
            raise VaultError("path is outside the vault")
        if SKIP_DIRS & set(p.relative_to(self.root).parts):
            raise VaultError("path is in a hidden vault folder")
        return p

    @staticmethod
    def _text(p: Path) -> str:
        return p.read_text(encoding="utf-8", errors="replace")

    # -- tools -----------------------------------------------------------
    def overview(self, home_chars: int = 1500) -> str:
        counts: dict[str, int] = {}
        for p in self.notes():
            top = p.relative_to(self.root).parts
            key = top[0] if len(top) > 1 else "(root)"
            counts[key] = counts.get(key, 0) + 1
        lines = [f"Vault: {self.root.name}", "Folders (notes):"]
        lines += [f"- {k}: {v}" for k, v in sorted(counts.items())]
        home = self.root / "Home.md"
        if home.exists():
            text = self._text(home)
            lines += ["", "Home.md:", text[:home_chars] + ("\n[truncated]" if len(text) > home_chars else "")]
        return "\n".join(lines)

    def search(self, query: str, limit: int = 8, folder: str | None = None, snippet_chars: int = 240) -> list[Hit]:
        terms = [t for t in re.findall(r"\w+", query.lower()) if len(t) > 1]
        if not terms:
            raise VaultError("query has no searchable words")
        hits: list[Hit] = []
        for p in self.notes(folder):
            text = self._text(p)
            low = text.lower()
            title = p.stem.lower()
            score = sum(low.count(t) + 5 * title.count(t) for t in terms)
            if not score or not all(t in low or t in title for t in terms):
                continue
            first = min((low.find(t) for t in terms if t in low), default=0)
            start = max(0, first - snippet_chars // 3)
            snippet = " ".join(text[start:start + snippet_chars].split())
            hits.append(Hit(self._rel(p), p.stem, score, snippet))
        hits.sort(key=lambda h: (-h.score, h.path))
        return hits[:limit]

    def read(self, path: str, max_chars: int = 12000) -> str:
        p = self._resolve(path)
        if not p.is_file() or p.suffix not in NOTE_SUFFIXES:
            raise VaultError(f"not a note: {path}")
        text = self._text(p)
        if len(text) > max_chars:
            return text[:max_chars] + f"\n\n[truncated: {len(text) - max_chars} more characters; ask with a larger max_chars]"
        return text

    def recent(self, days: int = 7, limit: int = 20) -> list[tuple[str, str]]:
        cutoff = time.time() - days * 86400
        found = [(p.stat().st_mtime, p) for p in self.notes() if p.stat().st_mtime >= cutoff]
        found.sort(key=lambda x: -x[0])
        return [(time.strftime("%Y-%m-%d", time.localtime(m)), self._rel(p)) for m, p in found[:limit]]

    def backlinks(self, note: str, limit: int = 30) -> list[str]:
        target = Path(note).stem.lower()
        out = []
        for p in self.notes():
            if any(Path(m).stem.lower() == target for m in WIKILINK.findall(self._text(p))):
                out.append(self._rel(p))
        return out[:limit]
