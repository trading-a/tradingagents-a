"""MCP 工具定义与编排（薄适配：提交→跟进→查询）。"""
import json
import logging
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from app.mcp_server.auth import get_token
from app.mcp_server.client import BackendClient
from app.mcp_server.config import (
    MCP_RESULT_MAX_BYTES,
)

logger = logging.getLogger(__name__)

_client_var: BackendClient = BackendClient()


class McpToolError(Exception):
    """可读错误，message 直接返回给 AI 助手。"""


class MissingTokenError(McpToolError):
    pass


def _get_client() -> BackendClient:
    return _client_var


def _require_token() -> str:
    token = get_token()
    if not token:
        raise MissingTokenError(
            "缺少 Bearer Token。请在 MCP 客户端配置中加入 Authorization: Bearer <你的 API Token>。"
        )
    return token


def _truncate(text: str, limit: int = MCP_RESULT_MAX_BYTES) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...(已截断，可调小分页或改用 get_analysis_result)"


def _format_analysis_result(data: dict) -> str:
    decision = data.get("decision") or {}
    reports = data.get("reports") or {}
    parts = [
        f"股票: {data.get('stock_symbol')}",
        f"分析日期: {data.get('analysis_date')}",
    ]
    if decision:
        parts.append(
            "决策: 操作={} 目标价={} 置信度={}".format(
                decision.get("action", ""),
                decision.get("target_price", ""),
                decision.get("confidence", ""),
            )
        )
    parts.append(f"风险等级: {data.get('risk_level')}")
    parts.append(f"\n## 摘要\n{(data.get('summary') or '').strip()}")
    if data.get("recommendation"):
        parts.append(f"\n## 投资建议\n{str(data['recommendation']).strip()}")
    if reports:
        parts.append("\n## 完整报告")
        for key, content in reports.items():
            if isinstance(content, str) and content.strip():
                parts.append(f"\n### {key}\n{content}")
    return _truncate("\n".join(parts))


async def _analyze_stock_impl(client: BackendClient, token: str, symbol: str, parameters: dict) -> str:
    """提交分析任务并立即返回 task_id（异步，不阻塞）。"""
    # 同时传 symbol 与 stock_code：后端执行用 request.stock_code 作为 ticker（Web 契约即如此）
    submit = await client.submit_analysis(
        token, {"symbol": symbol, "stock_code": symbol, "parameters": parameters}
    )
    task_id = (submit.get("data") or {}).get("task_id")
    if not task_id:
        raise McpToolError(f"提交分析失败: {submit}")
    return json.dumps(
        {
            "task_id": task_id,
            "status": "submitted",
            "symbol": symbol,
            "message": "已提交，请用 get_analysis_status 轮询状态、get_analysis_result 获取完整报告",
        },
        ensure_ascii=False,
    )


async def _list_reports_by_date_impl(client: BackendClient, token: str, date: str, page: int, page_size: int) -> str:
    listing = await client.list_reports_by_date(token, date, page, page_size)
    meta = listing.get("data") or {}
    full = []
    for item in meta.get("reports", []):
        rid = item.get("id") or item.get("task_id")
        try:
            detail = await client.get_report_detail(token, rid)
            full.append(detail.get("data") or item)
        except Exception as e:
            full.append({**item, "detail_error": str(e)})
    return json.dumps(
        {"date": date, "total": meta.get("total", 0), "reports": full},
        ensure_ascii=False,
    )


def register_tools(mcp: FastMCP) -> None:
    client = _get_client()

    @mcp.tool()
    async def analyze_stock(
        symbol: Annotated[str, Field(description="股票代码：A股 6 位数字（如 601398）；港股加 .HK（如 00700.HK）；美股字母代码（如 AAPL）")],
        market_type: Annotated[str, Field(description="市场类型：A股 / 港股 / 美股")] = "A股",
        research_depth: Annotated[str, Field(description="研究深度：快速 / 基础 / 标准 / 深度 / 全面")] = "标准",
        quick_analysis_model: Annotated[str, Field(description="快速分析模型名")] = "qwen-turbo",
        deep_analysis_model: Annotated[str, Field(description="深度分析模型名")] = "qwen-max",
        language: Annotated[str, Field(description="输出语言，如 zh-CN")] = "zh-CN",
        custom_prompt: Annotated[str | None, Field(description="自定义提示词（可选）")] = None,
    ) -> str:
        """提交单股多智能体分析任务，立即返回 task_id（不阻塞）。提交后请用 get_analysis_status 轮询任务状态，任务 completed 后用 get_analysis_result 获取完整报告。"""
        parameters = {
            "market_type": market_type,
            "research_depth": research_depth,
            "quick_analysis_model": quick_analysis_model,
            "deep_analysis_model": deep_analysis_model,
            "language": language,
        }
        if custom_prompt:
            parameters["custom_prompt"] = custom_prompt
        return await _analyze_stock_impl(client, _require_token(), symbol, parameters)

    @mcp.tool()
    async def get_analysis_result(
        task_id: Annotated[str, Field(description="分析任务 ID（由 analyze_stock 返回）")],
    ) -> str:
        """获取指定分析任务的完整结果与报告。"""
        return _format_analysis_result(
            (await client.get_task_result(_require_token(), task_id)).get("data") or {}
        )

    @mcp.tool()
    async def get_analysis_status(
        task_id: Annotated[str, Field(description="分析任务 ID（由 analyze_stock 返回）")],
    ) -> str:
        """查询指定分析任务的状态（pending/processing/completed/failed/cancelled）与进度。"""
        data = (await client.get_task_status(_require_token(), task_id)).get("data") or {}
        return json.dumps(
            {
                "task_id": task_id,
                "status": data.get("status"),
                "progress": data.get("progress"),
                "message": data.get("message", ""),
            },
            ensure_ascii=False,
        )

    @mcp.tool()
    async def list_analysis_history(
        status: Annotated[str | None, Field(description="按状态过滤：pending/processing/completed/failed/cancelled")] = None,
        symbol: Annotated[str | None, Field(description="按股票代码过滤（可选）")] = None,
        page: Annotated[int, Field(description="页码，从 1 开始")] = 1,
        page_size: Annotated[int, Field(description="每页数量（1-100）")] = 20,
    ) -> str:
        """列出当前用户的分析历史任务。"""
        params = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status
        if symbol:
            params["symbol"] = symbol
        result = await client.list_history(_require_token(), params)
        return json.dumps(result.get("data") or {}, ensure_ascii=False)

    @mcp.tool()
    async def list_reports_by_date(
        date: Annotated[str, Field(description="日期，YYYY-MM-DD 格式")],
        page: Annotated[int, Field(description="页码，从 1 开始")] = 1,
        page_size: Annotated[int, Field(description="每页数量，默认 10（报告正文可能很大，如需精简请调小）")] = 10,
    ) -> str:
        """按日期查询某一天生成的所有分析报告，返回每份报告的完整全文。"""
        return await _list_reports_by_date_impl(client, _require_token(), date, page, page_size)
