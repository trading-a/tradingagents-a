"""MCP 服务端配置：复用 app.core.config.settings（读取 .env）"""
from app.core.config import settings

MCP_SERVER_HOST = settings.MCP_SERVER_HOST
MCP_SERVER_PORT = settings.MCP_SERVER_PORT
MCP_BACKEND_BASE_URL = settings.MCP_BACKEND_BASE_URL.rstrip("/")
MCP_RESULT_MAX_BYTES = settings.MCP_RESULT_MAX_BYTES
