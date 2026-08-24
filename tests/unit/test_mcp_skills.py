"""mcp-skills 端点单测：返回两个 skill 且内容非空。"""
import asyncio

from app.routers import mcp_skills as mod

USER = {"id": "u1", "username": "alice"}


def test_mcp_skills_returns_two_skills_in_order():
    resp = asyncio.run(mod.get_mcp_skills(USER))
    assert resp["success"] is True
    names = [s["name"] for s in resp["data"]["skills"]]
    assert names == ["tradingagents-analysis", "tradingagents-reports"]
    for s in resp["data"]["skills"]:
        assert s["content_md"].strip()
        assert s["filename"].endswith(".md")
        assert "name:" in s["content_md"]  # frontmatter 完整
        assert "description:" in s["content_md"]
