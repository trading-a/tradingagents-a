"""authenticate_user：用户名 / 邮箱双模式登录"""

import asyncio
from unittest.mock import MagicMock

from bson import ObjectId

from app.services.user_service import UserService


def _make_service():
    # 绕过 __init__ 以避免真实 Mongo 连接
    svc = UserService.__new__(UserService)
    svc.users_collection = MagicMock()
    return svc


def _user_doc(username="alice", email="a@test.com", password="pw123456", is_active=True):
    return {
        "_id": ObjectId(),
        "username": username,
        "email": email,
        "hashed_password": UserService.hash_password(password),
        "is_active": is_active,
    }


def test_login_by_username_success():
    svc = _make_service()
    svc.users_collection.find_one.return_value = _user_doc()
    user = asyncio.run(svc.authenticate_user("alice", "pw123456"))
    assert user is not None and user.username == "alice"
    # 不含 @ → 按用户名精确查询，无 collation
    svc.users_collection.find_one.assert_called_once_with({"username": "alice"})


def test_login_by_email_success():
    svc = _make_service()
    svc.users_collection.find_one.return_value = _user_doc()
    user = asyncio.run(svc.authenticate_user("a@test.com", "pw123456"))
    assert user is not None and user.email == "a@test.com"
    svc.users_collection.find_one.assert_called_once_with(
        {"email": "a@test.com"},
        collation={"locale": "en", "strength": 2},
    )


def test_login_by_email_case_insensitive():
    svc = _make_service()
    svc.users_collection.find_one.return_value = _user_doc(email="a@test.com")
    # 输入大写，库存小写 → 依赖 collation 命中
    user = asyncio.run(svc.authenticate_user("A@Test.com", "pw123456"))
    assert user is not None
    svc.users_collection.find_one.assert_called_once_with(
        {"email": "A@Test.com"},
        collation={"locale": "en", "strength": 2},
    )


def test_login_email_not_found_no_username_fallback():
    svc = _make_service()
    svc.users_collection.find_one.return_value = None
    user = asyncio.run(svc.authenticate_user("ghost@test.com", "pw123456"))
    assert user is None
    # 只查一次（邮箱），不回退到用户名查询
    svc.users_collection.find_one.assert_called_once_with(
        {"email": "ghost@test.com"},
        collation={"locale": "en", "strength": 2},
    )


def test_login_wrong_password():
    svc = _make_service()
    svc.users_collection.find_one.return_value = _user_doc(password="right-pass")
    assert asyncio.run(svc.authenticate_user("alice", "wrong-pass")) is None


def test_login_inactive_user():
    svc = _make_service()
    svc.users_collection.find_one.return_value = _user_doc(is_active=False)
    assert asyncio.run(svc.authenticate_user("alice", "pw123456")) is None
