"""从入站 HTTP 请求提取 Bearer Token 并注入 MCP 工具上下文。"""
import asyncio
import contextvars
from typing import Optional

_token_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "mcp_bearer_token", default=None
)


def get_token() -> Optional[str]:
    return _token_var.get()


class TokenASGIMiddleware:
    """读取 Authorization 头中的 Bearer token，放入 contextvar。

    用 contextvars.copy_context() 包裹下游调用，保证同一请求生命周期内
    创建的所有子任务（含 MCP 工具协程）都能读到 token，且并发请求互不串扰。

    注：不能直接 `await ctx.run(self.app, ...)`——在 Python 3.10 中该写法
    创建的协程在被外部 await 时运行于调用方上下文，token 不会进入 ASGI 应用。
    需在目标上下文里用 asyncio.create_task 创建任务，使 MCP 工具协程能读到 token。
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {
            k.decode("latin-1").lower(): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }
        auth = headers.get("authorization", "")
        token = auth[7:].strip() or None if auth.lower().startswith("bearer ") else None

        ctx = contextvars.copy_context()
        ctx.run(_token_var.set, token)
        task = ctx.run(asyncio.create_task, self.app(scope, receive, send))
        await task
