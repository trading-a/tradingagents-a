"""get_current_user 扩展：JWT 失败后回退 API Token。"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.routers import auth_db


class _Prefs:
    def model_dump(self):
        return {"language": "zh-CN"}


def _fake_user():
    return SimpleNamespace(id="u1", username="alice", email="a@x.com", is_admin=False,
                           is_active=True, preferences=_Prefs())


def test_api_token_fallback_returns_user(monkeypatch):
    monkeypatch.setattr(auth_db.AuthService, "verify_token", staticmethod(lambda t: None))
    monkeypatch.setattr(auth_db.api_token_service, "find_user_by_token",
                        AsyncMock(return_value=_fake_user()))
    result = asyncio.run(auth_db.get_current_user("Bearer tasecret"))
    assert result["id"] == "u1"
    assert result["username"] == "alice"
    assert result["is_admin"] is False


def test_jwt_still_works(monkeypatch):
    token_data = SimpleNamespace(sub="alice")
    monkeypatch.setattr(auth_db.AuthService, "verify_token", staticmethod(lambda t: token_data))
    # 若走到 API Token 分支则失败
    monkeypatch.setattr(auth_db.api_token_service, "find_user_by_token",
                        AsyncMock(side_effect=AssertionError("不应走 API Token 分支")))
    monkeypatch.setattr(auth_db.user_service, "get_user_by_username",
                        AsyncMock(return_value=_fake_user()))
    result = asyncio.run(auth_db.get_current_user("Bearer jwt"))
    assert result["id"] == "u1"


def test_both_fail_returns_401(monkeypatch):
    monkeypatch.setattr(auth_db.AuthService, "verify_token", staticmethod(lambda t: None))
    monkeypatch.setattr(auth_db.api_token_service, "find_user_by_token",
                        AsyncMock(return_value=None))
    with pytest.raises(HTTPException) as exc:
        asyncio.run(auth_db.get_current_user("Bearer bad"))
    assert exc.value.status_code == 401
