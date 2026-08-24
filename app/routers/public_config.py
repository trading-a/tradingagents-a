"""公开只读配置端点（无鉴权，不含敏感信息）"""
from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(prefix="/api/system", tags=["system-public"])


@router.get("/public-config")
async def get_public_config():
    return {
        "success": True,
        "data": {
            "mcp_server_url": settings.MCP_SERVER_PUBLIC_URL,
            "mcp_transport": "streamable-http",
        },
        "message": "",
    }
