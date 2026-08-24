"""找回密码端点单测 —— 直接调用路由协程函数"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from app.routers import auth_db


class _Req:
    """最小 Request 替身"""
    client = SimpleNamespace(host="127.0.0.1")
    headers = {"user-agent": "pytest"}


def test_send_code_unregistered_email_returns_400():
    with patch.object(auth_db.user_service, "get_user_by_email",
                      new=AsyncMock(return_value=None)):
        payload = auth_db.ForgotPasswordSendCodeRequest(email="none@test.com")
        with pytest.raises(HTTPException) as exc:
            asyncio.run(auth_db.forgot_password_send_code(payload, _Req()))
    assert exc.value.status_code == 400
    assert exc.value.detail == "该邮箱未注册"


def test_send_code_cooldown_returns_429():
    fake_user = SimpleNamespace(id="x", username="alice")
    with patch.object(auth_db.user_service, "get_user_by_email",
                      new=AsyncMock(return_value=fake_user)), \
         patch.object(auth_db.password_reset_service, "is_in_cooldown",
                      new=AsyncMock(return_value=True)):
        payload = auth_db.ForgotPasswordSendCodeRequest(email="a@test.com")
        with pytest.raises(HTTPException) as exc:
            asyncio.run(auth_db.forgot_password_send_code(payload, _Req()))
    assert exc.value.status_code == 429
    assert exc.value.detail == "验证码发送过于频繁，请稍后再试"


def test_send_code_success():
    fake_user = SimpleNamespace(id="x", username="alice")
    with patch.object(auth_db.user_service, "get_user_by_email",
                      new=AsyncMock(return_value=fake_user)), \
         patch.object(auth_db.password_reset_service, "is_in_cooldown",
                      new=AsyncMock(return_value=False)), \
         patch.object(auth_db.password_reset_service, "store_code",
                      new=AsyncMock()), \
         patch.object(auth_db, "send_reset_code", new=AsyncMock()) as send_mock, \
         patch.object(auth_db, "generate_code", return_value="123456"):
        payload = auth_db.ForgotPasswordSendCodeRequest(email="a@test.com")
        res = asyncio.run(auth_db.forgot_password_send_code(payload, _Req()))
    assert res["success"] is True
    send_mock.assert_awaited_once_with("a@test.com", "123456")


def test_send_code_email_not_configured_returns_500():
    fake_user = SimpleNamespace(id="x", username="alice")
    clear_code_mock = AsyncMock()
    with patch.object(auth_db.user_service, "get_user_by_email",
                      new=AsyncMock(return_value=fake_user)), \
         patch.object(auth_db.password_reset_service, "is_in_cooldown",
                      new=AsyncMock(return_value=False)), \
         patch.object(auth_db.password_reset_service, "store_code",
                      new=AsyncMock()), \
         patch.object(auth_db.password_reset_service, "clear_code",
                      new=clear_code_mock), \
         patch.object(auth_db, "generate_code", return_value="123456"), \
         patch.object(auth_db, "send_reset_code",
                      new=AsyncMock(side_effect=auth_db.EmailNotConfiguredError())):
        payload = auth_db.ForgotPasswordSendCodeRequest(email="a@test.com")
        with pytest.raises(HTTPException) as exc:
            asyncio.run(auth_db.forgot_password_send_code(payload, _Req()))
    assert exc.value.status_code == 500
    clear_code_mock.assert_awaited_once_with("a@test.com")


def test_send_code_generic_exception_returns_500_and_clears_code():
    fake_user = SimpleNamespace(id="x", username="alice")
    clear_code_mock = AsyncMock()
    with patch.object(auth_db.user_service, "get_user_by_email",
                      new=AsyncMock(return_value=fake_user)), \
         patch.object(auth_db.password_reset_service, "is_in_cooldown",
                      new=AsyncMock(return_value=False)), \
         patch.object(auth_db.password_reset_service, "store_code",
                      new=AsyncMock()), \
         patch.object(auth_db.password_reset_service, "clear_code",
                      new=clear_code_mock), \
         patch.object(auth_db, "generate_code", return_value="123456"), \
         patch.object(auth_db, "send_reset_code",
                      new=AsyncMock(side_effect=Exception("SMTP timeout"))):
        payload = auth_db.ForgotPasswordSendCodeRequest(email="a@test.com")
        with pytest.raises(HTTPException) as exc:
            asyncio.run(auth_db.forgot_password_send_code(payload, _Req()))
    assert exc.value.status_code == 500
    clear_code_mock.assert_awaited_once_with("a@test.com")


def test_reset_success():
    fake_user = SimpleNamespace(id="uid", username="alice")
    reset_by_email_mock = AsyncMock(return_value=True)
    with patch.object(auth_db.password_reset_service, "verify_code",
                      new=AsyncMock(return_value=(True, "验证成功"))), \
         patch.object(auth_db.user_service, "reset_password_by_email",
                      new=reset_by_email_mock), \
         patch.object(auth_db.user_service, "get_user_by_email",
                      new=AsyncMock(return_value=fake_user)), \
         patch.object(auth_db, "log_operation", new=AsyncMock()):
        payload = auth_db.ForgotPasswordResetRequest(
            email="a@test.com", code="123456",
            new_password="newpass1", confirm_password="newpass1")
        res = asyncio.run(auth_db.forgot_password_reset(payload, _Req()))
    assert res["success"] is True
    reset_by_email_mock.assert_awaited_once_with("a@test.com", "newpass1")


def test_reset_password_mismatch_returns_400():
    payload = auth_db.ForgotPasswordResetRequest(
        email="a@test.com", code="123456",
        new_password="newpass1", confirm_password="different")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(auth_db.forgot_password_reset(payload, _Req()))
    assert exc.value.status_code == 400
    assert exc.value.detail == "两次密码不一致"


def test_reset_wrong_code_returns_400():
    with patch.object(auth_db.password_reset_service, "verify_code",
                      new=AsyncMock(return_value=(False, "验证码错误"))):
        payload = auth_db.ForgotPasswordResetRequest(
            email="a@test.com", code="000000",
            new_password="newpass1", confirm_password="newpass1")
        with pytest.raises(HTTPException) as exc:
            asyncio.run(auth_db.forgot_password_reset(payload, _Req()))
    assert exc.value.status_code == 400
    assert exc.value.detail == "验证码错误"
