"""用户 API Token 服务：生成 / 列表 / 删除 / 校验。

安全模型：Token 以明文存储，用户可随时查看/复制自己的 Token；
吊销 = 直接从集合删除该记录（无 revoked_at 状态）。
日志中仍不打印 Token 明文。
"""
import secrets
from typing import Optional

from bson import ObjectId

from app.core.database import get_mongo_db
from app.services.user_service import user_service
from app.utils.timezone import now_tz

TOKEN_PREFIX = "ta_"


class ApiTokenService:
    """用户 API Token 服务"""

    @staticmethod
    def _collection_name() -> str:
        return "user_api_tokens"

    @staticmethod
    def generate_token() -> str:
        return TOKEN_PREFIX + secrets.token_urlsafe(32)

    async def ensure_indexes(self) -> None:
        col = get_mongo_db()[self._collection_name()]
        # 清理旧版哈希存储的遗留文档（无 token 明文字段，无法再认证），避免列表出现空 Token
        await col.delete_many({"token": {"$exists": False}})
        # 删除旧版遗留唯一索引（token_hash 唯一索引会与"无该字段=null"的明文文档冲突，导致第二个用户创建 500）
        for legacy in ("token_hash_1", "token_prefix_1", "token_1"):
            try:
                await col.drop_index(legacy)
            except Exception:
                pass  # 索引不存在则忽略
        # sparse unique：允许历史文档无 token 字段共存，新 token 强制唯一
        await col.create_index("token", unique=True, sparse=True)
        await col.create_index("user_id")

    async def create(self, user_id: str, name: str) -> dict:
        token = self.generate_token()
        doc = {
            "token": token,
            "user_id": str(user_id),
            "name": name,
            "created_at": now_tz(),
            "last_used_at": None,
        }
        res = await get_mongo_db()[self._collection_name()].insert_one(doc)
        return {
            "id": str(res.inserted_id),
            "token": token,
            "name": name,
            "created_at": doc["created_at"],
        }

    async def list_user_tokens(self, user_id: str) -> list:
        docs = await get_mongo_db()[self._collection_name()] \
            .find({"user_id": str(user_id)}).sort("created_at", -1).to_list(100)
        return [
            {
                "id": str(d["_id"]),
                "token": d.get("token", ""),
                "name": d.get("name", ""),
                "created_at": d.get("created_at"),
                "last_used_at": d.get("last_used_at"),
            }
            for d in docs
        ]

    async def revoke(self, user_id: str, token_id: str) -> bool:
        """吊销 = 直接删除该记录。"""
        res = await get_mongo_db()[self._collection_name()].delete_one(
            {"_id": ObjectId(token_id), "user_id": str(user_id)}
        )
        return res.deleted_count > 0

    async def find_user_by_token(self, token: str) -> Optional[object]:
        """用明文 token 查找所属用户；未命中返回 None。"""
        doc = await get_mongo_db()[self._collection_name()].find_one({"token": token})
        if not doc:
            return None
        user = await user_service.get_user_by_id(str(doc.get("user_id", "")))
        if not user:
            return None
        try:
            await get_mongo_db()[self._collection_name()].update_one(
                {"_id": doc["_id"]}, {"$set": {"last_used_at": now_tz()}}
            )
        except Exception:
            pass  # 非关键路径
        return user


api_token_service = ApiTokenService()
