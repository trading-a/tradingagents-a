"""Transaction log query service."""
from bson import ObjectId
from pymongo import MongoClient

from app.core.config import settings


class TransactionService:

    def __init__(self):
        self._client = MongoClient(settings.MONGO_URI)
        self._db = self._client[settings.MONGO_DB]
        self._transactions = self._db.transactions
        self._users = self._db.users

    def _serialize(self, doc: dict) -> dict:
        if doc and "_id" in doc:
            doc["_id"] = str(doc["_id"])
        if doc and "created_at" in doc:
            doc["created_at"] = doc["created_at"].isoformat() if hasattr(doc["created_at"], "isoformat") else str(doc["created_at"])
        return doc

    def _batch_fetch_usernames(self, items: list) -> dict:
        """批量查询 user_id → username 映射"""
        if not items:
            return {}
        user_ids = set()
        for item in items:
            uid = item.get("user_id")
            if uid:
                user_ids.add(uid)
        if not user_ids:
            return {}
        # 将字符串 user_id 转为 ObjectId（跳过无效值）
        object_ids = []
        str_to_oid = {}
        for uid in user_ids:
            try:
                oid = ObjectId(uid)
                object_ids.append(oid)
                str_to_oid[str(oid)] = uid
            except Exception:
                continue
        if not object_ids:
            return {}
        username_map = {}
        for doc in self._users.find({"_id": {"$in": object_ids}}, {"username": 1}):
            oid_str = str(doc["_id"])
            uid = str_to_oid.get(oid_str, oid_str)
            username_map[uid] = doc.get("username", "")
        return username_map

    def list_user_transactions(self, user_id: str, page: int = 1, limit: int = 20) -> dict:
        skip = (page - 1) * limit
        cursor = self._transactions.find({"user_id": user_id}).sort("created_at", -1).skip(skip).limit(limit)
        items = [self._serialize(doc) for doc in cursor]
        total = self._transactions.count_documents({"user_id": user_id})
        return {"items": items, "total": total, "page": page, "limit": limit}

    def list_all_transactions(self, filters: dict = None, page: int = 1, limit: int = 50) -> dict:
        filters = filters or {}
        skip = (page - 1) * limit
        cursor = self._transactions.find(filters).sort("created_at", -1).skip(skip).limit(limit)
        items = [self._serialize(doc) for doc in cursor]
        total = self._transactions.count_documents(filters)
        # 批量附加 username
        username_map = self._batch_fetch_usernames(items)
        for item in items:
            item["username"] = username_map.get(item.get("user_id", ""), "")
        return {"items": items, "total": total, "page": page, "limit": limit}

    def list_by_type(self, user_id: str = None, tx_type: str = None,
                     page: int = 1, limit: int = 50) -> dict:
        filters = {}
        if user_id:
            filters["user_id"] = user_id
        if tx_type:
            filters["type"] = tx_type
        return self.list_all_transactions(filters, page, limit)


transaction_service = TransactionService()
