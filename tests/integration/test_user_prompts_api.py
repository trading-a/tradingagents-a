import pytest
pytestmark = pytest.mark.integration


def _flatten_route_paths(routes) -> list:
    """递归展开路由表，兼容新版本 FastAPI 的 _IncludedRouter 包装结构"""
    paths = []
    for r in routes:
        if type(r).__name__ == "_IncludedRouter":
            # 新版 FastAPI/Starlette 将 include_router 的入口包装为 _IncludedRouter
            paths.extend(_flatten_route_paths(r.original_router.routes))
        elif hasattr(r, "path"):
            paths.append(r.path)
        else:
            paths.extend(_flatten_route_paths(getattr(r, "routes", [])))
    return paths


@pytest.mark.asyncio
async def test_user_prompts_routes_registered():
    from app.main import app
    # 路由表存在即可（完整链路需 DB，由冒烟覆盖）
    paths = _flatten_route_paths(app.routes)
    assert "/api/user-prompts/meta" in paths
    assert "/api/user-prompts/{agent_key}" in paths
    assert "/api/prompt-defaults" in paths
    assert "/api/prompt-defaults/{agent_key}" in paths
    assert "/api/prompt-defaults/{agent_key}/reset" in paths
