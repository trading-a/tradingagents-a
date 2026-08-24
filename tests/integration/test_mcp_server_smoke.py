"""MCP 服务端冒烟：ASGI 应用能应答 MCP initialize 握手（不需要真实后端/DB）。

注：本测试适配了 mcp 1.28 的实际行为——
- 路由路径为 /mcp（FastMCP.streamable_http_path 默认值），非 "/"；
- 服务端启用 json_response（请求需携带 Accept: application/json）；
- Streamable HTTP 应用依赖 lifespan 初始化会话管理器，httpx ASGITransport 不会运行
  lifespan，故用 _serving() 手动进入；
- Token 端到端透传：MCP SDK 在 initialize 请求期间为会话创建常驻 run_server 后台
  任务，工具协程在该任务上下文中执行，因此 Authorization 头必须在 initialize 时一并
  携带，token 才能进入工具协程上下文（真实 MCP 客户端同样在每次请求都携带凭据）；
- DNS rebinding 防护：服务端 host 为回环地址时 FastMCP 自动启用防护，allowed_hosts
  为 127.0.0.1:* / localhost:* / [::1]:*，故测试 base_url 用 http://127.0.0.1:8100
  使 Host 头匹配 127.0.0.1:*，避免 421。
"""
import asyncio
import contextlib

import httpx
import pytest

pytestmark = pytest.mark.integration

from app.mcp_server.server import build_app

INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "smoke", "version": "0.0.1"},
    },
}

JSON_HEADERS = {"Accept": "application/json"}


@contextlib.asynccontextmanager
async def _serving(app):
    """运行 Streamable HTTP 应用的 lifespan（会话管理器需在任务组中运行）。"""
    inner = app.app if hasattr(app, "app") else app
    async with inner.router.lifespan_context(inner):
        yield


def test_initialize_handshake():
    async def _run():
        app = build_app()
        transport = httpx.ASGITransport(app=app)
        async with _serving(app):
            async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8100") as client:
                r = await client.post("/mcp", json=INITIALIZE, headers=JSON_HEADERS)
        return r

    r = asyncio.run(_run())
    assert r.status_code == 200
    body = r.json()
    assert body.get("jsonrpc") == "2.0"
    assert "result" in body
    assert body["result"]["serverInfo"]["name"] == "tradingagents-mcp"
    assert body["result"].get("instructions")  # server instructions 非空


def test_token_propagates_to_mcp_tool():
    """端到端验证 Token 从 Authorization 头经 TokenASGIMiddleware 传入 MCP 工具协程。"""
    from mcp.server.fastmcp import FastMCP

    from app.mcp_server.auth import TokenASGIMiddleware, get_token

    # 与服务端一致：host 为回环地址触发 FastMCP 自动 DNS rebinding 防护，
    # allowed_hosts 匹配 127.0.0.1:*（对应下方 base_url 的 Host: 127.0.0.1:8100）。
    probe_mcp = FastMCP("token-probe", json_response=True, host="127.0.0.1")

    @probe_mcp.tool()
    async def probe() -> str:
        return get_token() or "NO_TOKEN"

    wrapped = TokenASGIMiddleware(probe_mcp.streamable_http_app())

    async def _run():
        transport = httpx.ASGITransport(app=wrapped)
        async with _serving(wrapped):
            async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8100") as client:
                # initialize 时即携带 Authorization，使会话后台任务继承 token 上下文
                init_resp = await client.post(
                    "/mcp",
                    json=INITIALIZE,
                    headers={**JSON_HEADERS, "Authorization": "Bearer tok123"},
                )
                session_id = init_resp.headers.get("mcp-session-id")
                assert session_id, "initialize 应返回 mcp-session-id 头"
                headers = {
                    "Authorization": "Bearer tok123",
                    "mcp-session-id": session_id,
                    **JSON_HEADERS,
                }
                # 通知会话已初始化（通知无响应体）
                await client.post(
                    "/mcp",
                    json={"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
                    headers=headers,
                )
                call = await client.post(
                    "/mcp",
                    json={
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {"name": "probe", "arguments": {}},
                    },
                    headers=headers,
                )
                return call

    resp = asyncio.run(_run())
    assert resp.status_code == 200
    body = resp.json()
    content = body["result"]["content"]
    text = content[0].get("text", "") if content else ""
    assert text == "tok123", f"工具未读到 Token，得到: {text!r}"
