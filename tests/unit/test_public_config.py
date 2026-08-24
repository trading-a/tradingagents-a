"""公开配置端点单测：MCP Server URL 暴露。"""
import asyncio
import app.routers.public_config as mod
from app.core.config import settings


def test_settings_have_mcp_fields():
    assert settings.MCP_SERVER_PUBLIC_URL == "http://localhost:8100"
    assert settings.MCP_BACKEND_BASE_URL == "http://localhost:8000"


def test_public_config_returns_mcp_url(monkeypatch):
    monkeypatch.setattr(mod.settings, "MCP_SERVER_PUBLIC_URL", "http://mcptest:9100")
    resp = asyncio.run(mod.get_public_config())
    assert resp["success"] is True
    assert resp["data"]["mcp_server_url"] == "http://mcptest:9100"
    assert resp["data"]["mcp_transport"] == "streamable-http"
