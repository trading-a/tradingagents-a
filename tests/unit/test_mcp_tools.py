"""MCP 工具单测：编排逻辑（提交→轮询→结果）、全文拼接、Token 缺失。"""
import asyncio
import json

import pytest

from app.mcp_server import tools as tools_mod
from app.mcp_server.auth import get_token, _token_var
from app.mcp_server.tools import MissingTokenError, McpToolError


class _FakeClient:
    """最小后端客户端替身：按脚本返回提交/状态/结果。"""

    def __init__(self, statuses, result=None, submit=None, reports=None, detail=None):
        self._statuses = list(statuses)
        self._result = result or {}
        self._submit = submit or {"data": {"task_id": "t1"}}
        self._reports = reports or {}
        self._detail = detail or {}

    async def submit_analysis(self, token, payload):
        assert token == "tok"
        return self._submit

    async def get_task_status(self, token, task_id):
        assert task_id == "t1"
        s = self._statuses.pop(0)
        return {"data": {"status": s, "progress": 50, "error_message": None if s != "failed" else "模型出错"}}

    async def get_task_result(self, token, task_id):
        return {"data": self._result}

    async def list_reports_by_date(self, token, date, page, page_size):
        return {"data": {"total": len(self._reports), "reports": list(self._reports.values())}}

    async def get_report_detail(self, token, report_id):
        return {"data": self._detail.get(report_id, {})}


def _params(**kw):
    base = {"market_type": "A股", "research_depth": "标准", "quick_analysis_model": "qwen-turbo",
            "deep_analysis_model": "qwen-max", "language": "zh-CN"}
    base.update(kw)
    return base


def test_analyze_stock_submits_and_returns_task_id():
    _token_var.set("tok")
    try:
        result = asyncio.run(tools_mod._analyze_stock_impl(
            _FakeClient(["completed"]), "tok", "601398", _params()))
        data = json.loads(result)
        assert data["task_id"] == "t1"
        assert data["status"] == "submitted"
        assert data["symbol"] == "601398"
        assert "get_analysis_status" in data["message"]
        assert "get_analysis_result" in data["message"]
    finally:
        _token_var.set(None)


def test_list_reports_by_date_returns_full_text():
    _token_var.set("tok")
    try:
        reports = {
            "r1": {"id": "r1", "stock_code": "600519", "stock_name": "贵州茅台", "summary": "s1"},
            "r2": {"id": "r2", "stock_code": "000001", "stock_name": "平安银行", "summary": "s2"},
        }
        detail = {
            "r1": {"id": "r1", "stock_code": "600519", "reports": {"market_report": "完整技术分析全文"}},
            "r2": {},  # 模拟详情失败兜底
        }
        fake = _FakeClient([], reports=reports, detail=detail)
        out = asyncio.run(tools_mod._list_reports_by_date_impl(fake, "tok", "2026-08-10", 1, 10))
        assert "完整技术分析全文" in out  # 完整全文已拼接
        assert '"total": 2' in out
    finally:
        _token_var.set(None)


def test_missing_token_raises():
    _token_var.set(None)
    with pytest.raises(MissingTokenError):
        tools_mod._require_token()
