#!/usr/bin/env bash
# Install rendered subagents, skills and global rules into ~/.claude.
# Backs up anything it would replace. Does NOT edit settings.json: it prints the keys to merge.
set -euo pipefail
cd "$(dirname "$0")"
uv run claude-kit check || { echo "dist/ is stale: run 'uv run claude-kit render' first"; exit 1; }
DEST="${CLAUDE_HOME:-$HOME/.claude}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$DEST/backup-claude-kit-$STAMP"
mkdir -p "$DEST/agents" "$DEST/skills"
backup() { if [ -e "$1" ]; then mkdir -p "$BACKUP/$(dirname "${1#$DEST/}")"; cp -R "$1" "$BACKUP/${1#$DEST/}"; fi; }
for f in dist/claude/agents/*.md; do t="$DEST/agents/$(basename "$f")"; backup "$t"; cp "$f" "$t"; echo "agent  $(basename "$f")"; done
for d in dist/claude/skills/*/; do n="$(basename "$d")"; t="$DEST/skills/$n"; backup "$t"; rm -rf "$t"; cp -R "$d" "$t"; echo "skill  $n"; done
if [ "${INSTALL_CLAUDE_MD:-0}" = "1" ]; then
  # Never replace the user's CLAUDE.md: install the kit rules as their own file and import them.
  cp dist/claude/CLAUDE.md "$DEST/claude-kit-rules.md"; echo "rules  claude-kit-rules.md"
  touch "$DEST/CLAUDE.md"
  if ! grep -qxF "@claude-kit-rules.md" "$DEST/CLAUDE.md"; then
    backup "$DEST/CLAUDE.md"; printf '\n@claude-kit-rules.md\n' >> "$DEST/CLAUDE.md"; echo "rules  import line added to CLAUDE.md"
  fi
else echo "skipped rules (set INSTALL_CLAUDE_MD=1 to add claude-kit-rules.md and import it from CLAUDE.md)"; fi
[ -d "$BACKUP" ] && echo "backup: $BACKUP"
echo; echo "Merge into $DEST/settings.json:"; cat dist/claude/settings.fragment.json
