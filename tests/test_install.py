import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(home: Path, **env):
    import os
    e = {**os.environ, "CLAUDE_HOME": str(home), **env}
    return subprocess.run(["bash", str(ROOT / "install.sh")], cwd=ROOT, env=e, capture_output=True, text=True)


def test_install_keeps_existing_claude_md(tmp_path):
    home = tmp_path / ".claude"
    home.mkdir()
    (home / "CLAUDE.md").write_text("# Chief of Staff\nmy rules\n")
    (home / "agents").mkdir()
    (home / "agents" / "builder.md").write_text("old builder")
    r = _run(home, INSTALL_CLAUDE_MD="1")
    assert r.returncode == 0, r.stdout + r.stderr
    md = (home / "CLAUDE.md").read_text()
    assert md.startswith("# Chief of Staff\nmy rules\n")
    assert md.count("@claude-kit-rules.md") == 1
    assert (home / "claude-kit-rules.md").exists()
    assert list(home.glob("backup-claude-kit-*/agents/builder.md"))
    r2 = _run(home, INSTALL_CLAUDE_MD="1")  # idempotent
    assert (home / "CLAUDE.md").read_text().count("@claude-kit-rules.md") == 1


def test_install_without_flag_leaves_claude_md(tmp_path):
    home = tmp_path / ".claude"
    home.mkdir()
    r = _run(home)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (home / "CLAUDE.md").exists()
    assert len(list((home / "agents").glob("*.md"))) == 5
