import asyncio
import json
from unittest.mock import AsyncMock, patch

from app.services import password_reset_service as prs


def test_generate_code_is_six_digits():
    for _ in range(50):
        code = prs.generate_code()
        assert len(code) == 6 and code.isdigit()


def test_store_code_sets_code_and_cooldown():
    r = AsyncMock()
    with patch.object(prs, "get_redis_client", return_value=r):
        svc = prs.PasswordResetService()
        asyncio.run(svc.store_code("a@test.com", "123456"))
    assert r.setex.await_count == 2


def test_is_in_cooldown_true():
    r = AsyncMock()
    r.exists.return_value = 1
    with patch.object(prs, "get_redis_client", return_value=r):
        svc = prs.PasswordResetService()
        assert asyncio.run(svc.is_in_cooldown("a@test.com")) is True


def test_verify_code_success_deletes_keys():
    r = AsyncMock()
    r.get.return_value = json.dumps({"code": "123456", "attempts": 0})
    with patch.object(prs, "get_redis_client", return_value=r):
        svc = prs.PasswordResetService()
        ok, msg = asyncio.run(svc.verify_code("a@test.com", "123456"))
    assert ok is True
    assert r.delete.await_count == 2


def test_verify_code_wrong_increments_attempts():
    r = AsyncMock()
    r.get.return_value = json.dumps({"code": "123456", "attempts": 0})
    r.ttl.return_value = 300
    with patch.object(prs, "get_redis_client", return_value=r):
        svc = prs.PasswordResetService()
        ok, msg = asyncio.run(svc.verify_code("a@test.com", "000000"))
    assert ok is False and msg == "验证码错误"
    assert r.setex.await_count == 1
    saved = json.loads(r.setex.await_args[0][2])
    assert saved["attempts"] == 1


def test_verify_code_expired_or_missing():
    r = AsyncMock()
    r.get.return_value = None
    with patch.object(prs, "get_redis_client", return_value=r):
        svc = prs.PasswordResetService()
        ok, msg = asyncio.run(svc.verify_code("a@test.com", "123456"))
    assert ok is False and "过期" in msg


def test_verify_code_max_attempts_invalidates():
    r = AsyncMock()
    r.get.return_value = json.dumps({"code": "123456", "attempts": 5})
    with patch.object(prs, "get_redis_client", return_value=r):
        svc = prs.PasswordResetService()
        ok, msg = asyncio.run(svc.verify_code("a@test.com", "123456"))
    assert ok is False and "次数过多" in msg
    assert r.delete.await_count == 1


def test_clear_code_deletes_both_keys():
    r = AsyncMock()
    with patch.object(prs, "get_redis_client", return_value=r):
        svc = prs.PasswordResetService()
        asyncio.run(svc.clear_code("a@test.com"))
    assert r.delete.await_count == 2
