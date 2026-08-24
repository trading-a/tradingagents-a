"""MCP 服务端入口与 ASGI 应用组装。"""
import logging

import uvicorn
from mcp.server.fastmcp import FastMCP

from app.mcp_server.auth import TokenASGIMiddleware
from app.mcp_server.config import MCP_SERVER_HOST, MCP_SERVER_PORT
from app.mcp_server.tools import register_tools

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

# host=MCP_SERVER_HOST（回环地址）触发 FastMCP 自动启用 DNS rebinding 防护，
# allowed_hosts 含 127.0.0.1:* / localhost:* / [::1]:*。
mcp = FastMCP(
    "tradingagents-mcp",
    json_response=True,
    host=MCP_SERVER_HOST,
    instructions=(
        "本 MCP 服务提供股票多智能体分析能力。分析是异步的：调用 analyze_stock(symbol=...) "
        "会立即返回 task_id（不阻塞）；随后用 get_analysis_status(task_id) 轮询状态"
        "（pending/processing/completed/failed/cancelled）；任务 completed 后调用 "
        "get_analysis_result(task_id) 获取完整报告。"
        "参数约定：symbol 为 A股 6 位数字代码（如 601398），港股加 .HK，美股为字母代码；"
        "market_type 取 A股/港股/美股；research_depth 取 快速/基础/标准/深度/全面。"
        "其他能力：list_analysis_history 查历史任务；list_reports_by_date(date='YYYY-MM-DD') 查某日报告。"
    ),
)


def build_app():
    register_tools(mcp)
    return TokenASGIMiddleware(mcp.streamable_http_app())


def main():
    uvicorn.run(build_app(), host=MCP_SERVER_HOST, port=MCP_SERVER_PORT)


if __name__ == "__main__":
    main()
