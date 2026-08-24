"""API Token 路由单测：直接调用路由协程函数（沿用仓库模式）。"""
import asyncio
from unittest.mock import AsyncMock, patch

from app.routers import api_tokens as mod

USER = {"id": "u1", "username": "alice"}


def test_create_token_returns_plaintext():
    created = {"id": "a", "token": "ta_secret", "name": "我的", "created_at": None}
    with patch.object(mod.api_token_service, "create", new=AsyncMock(return_value=created)):
        req = mod.CreateTokenRequest(name="我的")
        resp = asyncio.run(mod.create_api_token(req, USER))
    assert resp["success"] is True
    assert resp["data"]["token"] == "ta_secret"


def test_list_tokens_includes_plaintext():
    items = [{"id": "a", "token": "ta_secret", "name": "", "created_at": None, "last_used_at": None}]
    with patch.object(mod.api_token_service, "list_user_tokens", new=AsyncMock(return_value=items)):
        resp = asyncio.run(mod.list_api_tokens(USER))
    assert resp["data"]["tokens"][0]["token"] == "ta_secret"  # 用户可随时查看


def test_revoke_own_token():
    with patch.object(mod.api_token_service, "revoke", new=AsyncMock(return_value=True)):
        resp = asyncio.run(mod.revoke_api_token("a", USER))
    assert resp["success"] is True


def test_revoke_foreign_or_missing_404():
    from fastapi import HTTPException
    with patch.object(mod.api_token_service, "revoke", new=AsyncMock(return_value=False)):
        try:
            asyncio.run(mod.revoke_api_token("zz", USER))
            assert False, "应当抛出 404"
        except HTTPException as e:
            assert e.status_code == 404
