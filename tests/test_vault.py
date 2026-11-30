import asyncio
import os
import time

import pytest

from claude_kit.vault import Vault, VaultError


@pytest.fixture
def vault(tmp_path):
    v = tmp_path / "Business Take Off"
    (v / "10 Projects" / "YVOLLO").mkdir(parents=True)
    (v / "20 Areas").mkdir()
    (v / ".obsidian").mkdir()
    (v / "Home.md").write_text("# Home\n- [[YFOS plan]]\n- [[Tax plan|tax]]\n")
    (v / "10 Projects" / "YVOLLO" / "YFOS plan.md").write_text("YFOS ingests bank statements.\nOwner: Rafael (CFO).\n")
    (v / "20 Areas" / "Tax plan.md").write_text("Spain residency and the bank account. See [[YFOS plan#ingest]].\n")
    (v / ".obsidian" / "secret.md").write_text("bank statements hidden")
    old = v / "20 Areas" / "Old.md"
    old.write_text("old note about statements")
    past = time.time() - 30 * 86400
    os.utime(old, (past, past))
    return Vault(v)


def test_overview(vault):
    o = vault.overview()
    assert "10 Projects: 1" in o and "20 Areas: 2" in o and "[[YFOS plan]]" in o


def test_search_ranks_title_and_skips_hidden(vault):
    hits = vault.search("bank statements")
    assert [h.path for h in hits][0] == "10 Projects/YVOLLO/YFOS plan.md"
    assert all(".obsidian" not in h.path for h in hits)
    assert vault.search("YFOS")[0].title == "YFOS plan"
    assert vault.search("statements", folder="20 Areas")[0].path == "20 Areas/Old.md"
    with pytest.raises(VaultError):
        vault.search("!")


def test_read_and_guards(vault):
    assert vault.read("20 Areas/Tax plan.md").startswith("Spain")
    assert "[truncated" in vault.read("20 Areas/Tax plan.md", max_chars=10)
    for bad in ("../outside.md", "/etc/passwd", ".obsidian/secret.md", "Missing.md"):
        with pytest.raises(VaultError):
            vault.read(bad)


def test_recent_and_backlinks(vault):
    recent = [p for _, p in vault.recent(days=7)]
    assert "20 Areas/Old.md" not in recent and "Home.md" in recent
    assert vault.backlinks("YFOS plan") == ["20 Areas/Tax plan.md", "Home.md"]
    assert vault.backlinks("Tax plan.md") == ["Home.md"]


def test_vault_missing(tmp_path):
    with pytest.raises(VaultError):
        Vault(tmp_path / "nope")


def test_mcp_server_tools(vault):
    pytest.importorskip("mcp")
    from claude_kit.vault_mcp import build_server

    server = build_server(vault)
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert names == {"vault_overview", "vault_search", "vault_read", "vault_recent", "vault_backlinks"}
    assert not any(n.startswith(("vault_write", "vault_delete")) for n in names)
    result = asyncio.run(server.call_tool("vault_search", {"query": "YFOS"}))
    assert "YFOS plan.md" in str(result)
