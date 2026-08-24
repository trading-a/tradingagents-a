"""薄适配层：MCP 工具 → 现有后端 REST API 的 HTTP 客户端。"""
import httpx

from app.mcp_server.config import MCP_BACKEND_BASE_URL


class BackendError(Exception):
    """后端 HTTP 错误，message 为可读描述（直接返回给 AI 助手）。"""


class BackendClient:
    """封装对后端 REST 的调用；Bearer token 由调用方传入。"""

    def __init__(self, base_url: str = MCP_BACKEND_BASE_URL, transport: httpx.AsyncBaseTransport | None = None):
        self.base_url = base_url.rstrip("/")
        self._transport = transport

    def _headers(self, token: str) -> dict:
        return {"Authorization": f"Bearer {token}"}

    def _url(self, path: str) -> str:
        return self.base_url + path

    async def _post(self, token: str, path: str, json: dict) -> dict:
        # trust_env=False：直连后端，避免 Windows 系统代理拦截 localhost（MCP_BACKEND_BASE_URL 是内部地址）
        async with httpx.AsyncClient(timeout=60, transport=self._transport, trust_env=False) as c:
            r = await c.post(self._url(path), json=json, headers=self._headers(token))
            try:
                r.raise_for_status()
            except httpx.HTTPStatusError as e:
                detail = ""
                try:
                    body = r.json()
                    detail = body.get("detail") or body.get("message") or ""
                except Exception:
                    pass
                raise BackendError(f"后端返回 HTTP {r.status_code}" + (f": {detail}" if detail else "")) from e
            return r.json()

    async def _get(self, token: str, path: str, params: dict | None = None) -> dict:
        # trust_env=False：直连后端，避免 Windows 系统代理拦截 localhost（MCP_BACKEND_BASE_URL 是内部地址）
        async with httpx.AsyncClient(timeout=60, transport=self._transport, trust_env=False) as c:
            r = await c.get(self._url(path), params=params, headers=self._headers(token))
            try:
                r.raise_for_status()
            except httpx.HTTPStatusError as e:
                detail = ""
                try:
                    body = r.json()
                    detail = body.get("detail") or body.get("message") or ""
                except Exception:
                    pass
                raise BackendError(f"后端返回 HTTP {r.status_code}" + (f": {detail}" if detail else "")) from e
            return r.json()

    async def submit_analysis(self, token: str, payload: dict) -> dict:
        return await self._post(token, "/api/analysis/single", payload)

    async def get_task_status(self, token: str, task_id: str) -> dict:
        return await self._get(token, f"/api/analysis/tasks/{task_id}/status")

    async def get_task_result(self, token: str, task_id: str) -> dict:
        return await self._get(token, f"/api/analysis/tasks/{task_id}/result")

    async def list_history(self, token: str, params: dict) -> dict:
        return await self._get(token, "/api/analysis/user/history", params)

    async def list_reports_by_date(self, token: str, date: str, page: int, page_size: int) -> dict:
        return await self._get(
            token,
            "/api/reports/list",
            {"start_date": date, "end_date": date, "page": page, "page_size": page_size},
        )

    async def get_report_detail(self, token: str, report_id: str) -> dict:
        return await self._get(token, f"/api/reports/{report_id}/detail")
