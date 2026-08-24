"""
用户服务测试：按邮箱查询与重置密码
"""

import asyncio
from unittest.mock import MagicMock

from bson import ObjectId

from app.services.user_service import UserService


def _make_service():
    # 绕过 __init__ 以避免真实 Mongo 连接
    svc = UserService.__new__(UserService)
    svc.users_collection = MagicMock()
    return svc


def test_get_user_by_email_found():
    svc = _make_service()
    svc.users_collection.find_one.return_value = {
        "_id": ObjectId(),
        "username": "alice",
        "email": "a@test.com",
        "hashed_password": "x" * 64,
    }
    user = asyncio.run(svc.get_user_by_email("a@test.com"))
    assert user is not None
    assert user.email == "a@test.com"
    svc.users_collection.find_one.assert_called_once_with({"email": "a@test.com"})


def test_get_user_by_email_not_found():
    svc = _make_service()
    svc.users_collection.find_one.return_value = None
    assert asyncio.run(svc.get_user_by_email("none@test.com")) is None


def test_reset_password_by_email_updates_hash():
    svc = _make_service()
    result_mock = MagicMock()
    result_mock.modified_count = 1
    svc.users_collection.update_one.return_value = result_mock

    ok = asyncio.run(svc.reset_password_by_email("a@test.com", "newpass1"))
    assert ok is True

    call = svc.users_collection.update_one.call_args
    assert call[0][0] == {"email": "a@test.com"}
    set_fields = call[0][1]["$set"]
    assert set_fields["hashed_password"] == UserService.hash_password("newpass1")


def test_reset_password_by_email_no_match():
    svc = _make_service()
    result_mock = MagicMock()
    result_mock.modified_count = 0
    svc.users_collection.update_one.return_value = result_mock
    assert asyncio.run(svc.reset_password_by_email("none@test.com", "newpass1")) is False
