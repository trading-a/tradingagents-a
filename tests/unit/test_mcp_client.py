"""MCP 后端客户端单测：用 httpx.MockTransport 验证请求与透传 Bearer。"""
import asyncio
import json

import httpx
import pytest

from app.mcp_server import client as cli_mod
from app.mcp_server.client import BackendClient


def _make_client(handler):
    return BackendClient(base_url="http://backend:8000", transport=httpx.MockTransport(handler))


def test_submit_analysis_posts_payload_with_bearer():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"success": True, "data": {"task_id": "t1"}, "message": ""})

    resp = asyncio.run(_make_client(handler).submit_analysis("tok123", {"symbol": "600519"}))
    assert captured["method"] == "POST"
    assert captured["url"] == "http://backend:8000/api/analysis/single"
    assert captured["auth"] == "Bearer tok123"
    assert captured["body"]["symbol"] == "600519"
    assert resp["data"]["task_id"] == "t1"


def test_get_task_status_path():
    def handler(request):
        return httpx.Response(200, json={"data": {"status": "processing"}})

    resp = asyncio.run(_make_client(handler).get_task_status("tok", "abc"))
    assert resp["data"]["status"] == "processing"


def test_list_reports_by_date_params():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        return httpx.Response(200, json={"data": {"total": 0, "reports": []}})

    asyncio.run(_make_client(handler).list_reports_by_date("tok", "2026-08-10", 1, 10))
    assert "start_date=2026-08-10" in captured["url"]
    assert "end_date=2026-08-10" in captured["url"]
    assert "page_size=10" in captured["url"]


def test_http_error_raises_backend_error_with_detail():
    def handler(request):
        return httpx.Response(402, json={"detail": "余额不足"})

    with pytest.raises(cli_mod.BackendError) as excinfo:
        asyncio.run(_make_client(handler).submit_analysis("tok", {"symbol": "x"}))
    msg = str(excinfo.value)
    assert "402" in msg
    assert "余额不足" in msg


def test_http_error_raises_backend_error_without_detail():
    def handler(request):
        return httpx.Response(500, json={})

    with pytest.raises(cli_mod.BackendError) as excinfo:
        asyncio.run(_make_client(handler).get_task_status("tok", "abc"))
    assert "500" in str(excinfo.value)
    assert "后端返回 HTTP 500" == str(excinfo.value)
