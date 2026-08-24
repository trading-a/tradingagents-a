"""API Token 服务单测：不依赖真实 MongoDB（用假 collection 注入）。"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.services import api_token_service as svc_mod
from app.services.api_token_service import api_token_service, TOKEN_PREFIX


class _FakeCol:
    """最小异步 collection 替身：记录插入/查询/删除。"""

    def __init__(self):
        self.docs = []
        self.inserted = []

    async def create_index(self, key, **kw):
        return None

    async def insert_one(self, doc):
        doc = dict(doc)
        doc["_id"] = f"id{len(self.docs) + 1}"
        self.docs.append(doc)
        self.inserted.append(doc)
        return SimpleNamespace(inserted_id=doc["_id"])

    async def find(self, query):
        return _FakeCursor([d for d in self.docs if _match(d, query)])

    async def find_one(self, query):
        for d in self.docs:
            if _match(d, query):
                return d
        return None

    async def update_one(self, query, update):
        for d in self.docs:
            if _match(d, query):
                d.update(update.get("$set", {}))
                return SimpleNamespace(modified_count=1)
        return SimpleNamespace(modified_count=0)

    async def delete_one(self, query):
        for i, d in enumerate(self.docs):
            if _match(d, query):
                del self.docs[i]
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)


class _FakeCursor:
    def __init__(self, docs):
        self._docs = docs

    def sort(self, key, direction):
        return self

    async def to_list(self, n):
        return self._docs


def _match(doc, query):
    # 用 str() 归一化比较，兼容 ObjectId 与字符串（删除/吊销查询用 ObjectId 构造 _id）
    for k, v in query.items():
        if isinstance(v, dict):
            for op, vv in v.items():
                if op == "$ne" and str(doc.get(k)) == str(vv):
                    return False
        else:
            if str(doc.get(k)) != str(v):
                return False
    return True


def _fake_db(col):
    """fake db 必须支持 [collection_name] 下标访问（服务用 get_mongo_db()[名称] 取集合）"""
    return {api_token_service._collection_name(): col}


def test_generate_token_has_prefix():
    tok = api_token_service.generate_token()
    assert tok.startswith(TOKEN_PREFIX)
    assert len(tok) > 10


def test_create_stores_plaintext(monkeypatch):
    col = _FakeCol()
    monkeypatch.setattr(svc_mod, "get_mongo_db", lambda: _fake_db(col))
    result = asyncio.run(api_token_service.create("u1", "我的工具"))
    assert result["token"].startswith(TOKEN_PREFIX)
    assert result["name"] == "我的工具"
    stored = col.docs[0]
    assert stored["token"] == result["token"]  # 明文入库，可随时查看
    assert "token_hash" not in stored


def test_find_user_by_token_finds_user(monkeypatch):
    col = _FakeCol()
    token = api_token_service.generate_token()
    col.docs.append({"_id": "507f1f77bcf86cd799439011", "token": token, "user_id": "u1", "name": ""})
    monkeypatch.setattr(svc_mod, "get_mongo_db", lambda: _fake_db(col))
    fake_user = SimpleNamespace(id="u1", username="alice")
    monkeypatch.setattr(svc_mod.user_service, "get_user_by_id", AsyncMock(return_value=fake_user))
    user = asyncio.run(api_token_service.find_user_by_token(token))
    assert user is fake_user
    assert col.docs[0]["last_used_at"] is not None  # 顺手更新 last_used_at


def test_find_user_by_token_missing_returns_none(monkeypatch):
    col = _FakeCol()
    monkeypatch.setattr(svc_mod, "get_mongo_db", lambda: _fake_db(col))
    assert asyncio.run(api_token_service.find_user_by_token("ta_不存在的")) is None


def test_revoke_deletes_record(monkeypatch):
    col = _FakeCol()
    col.docs.append({"_id": "507f1f77bcf86cd799439011", "token": "ta_x", "user_id": "u1", "name": ""})
    monkeypatch.setattr(svc_mod, "get_mongo_db", lambda: _fake_db(col))
    ok = asyncio.run(api_token_service.revoke("u1", "507f1f77bcf86cd799439011"))
    assert ok is True
    assert col.docs == []  # 记录被直接删除
    # 别人不能删除
    col.docs.append({"_id": "507f1f77bcf86cd799439011", "token": "ta_x", "user_id": "u1", "name": ""})
    bad = asyncio.run(api_token_service.revoke("other", "507f1f77bcf86cd799439011"))
    assert bad is False
    assert len(col.docs) == 1
