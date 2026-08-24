"""支付渠道配置服务（MongoDB payment_channels）"""
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from pymongo import MongoClient
from bson import ObjectId

from app.core.config import settings
from app.payment.models.channel import mask_credentials, merge_credentials
from app.payment.registry import payment_registry

logger = logging.getLogger("webapi")

# seed 时按渠道预置的默认凭据（仅在渠道记录首次创建时写入）
DEFAULT_CREDENTIALS: Dict[str, Dict[str, Any]] = {
    "scan_pay": {
        "notify_url": "http://localhost:8000/api/payment/notify/scan_pay",
        "return_url": "http://localhost:3000/payment/result",
    },
}


class ChannelConfigService:
    """支付渠道配置 CRUD"""

    COLLECTION = "payment_channels"

    def __init__(self):
        self._client = MongoClient(settings.MONGO_URI)
        self._db = self._client[settings.MONGO_DB]

    @property
    def _col(self):
        return self._db[self.COLLECTION]

    def ensure_indexes(self):
        """确保索引"""
        self._col.create_index("channel_key", unique=True)

    def list_all(self) -> List[Dict[str, Any]]:
        """所有渠道（含掩码凭据），管理端用"""
        docs = []
        cursor = self._col.find({}).sort("priority", -1)
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            doc["credentials"] = mask_credentials(doc.get("credentials"))
            docs.append(doc)
        return docs

    def list_enabled(self) -> List[Dict[str, Any]]:
        """启用的渠道（无凭据），用户端用，按 priority 降序"""
        docs = []
        cursor = self._col.find(
            {"is_enabled": True},
            {"channel_key": 1, "display_name": 1, "icon": 1, "priority": 1, "extra_config": 1}
        ).sort("priority", -1)
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            docs.append(doc)
        return docs

    def get_raw(self, channel_key: str) -> Optional[Dict[str, Any]]:
        """获取渠道原始凭据（内部调用，不解码掩码）"""
        return self._col.find_one({"channel_key": channel_key})

    def update(self, channel_key: str, data: Dict[str, Any]) -> bool:
        """更新渠道配置（含凭据合并）"""
        existing = self._col.find_one({"channel_key": channel_key})
        if not existing:
            return False

        update_fields: Dict[str, Any] = {}
        if "is_enabled" in data:
            update_fields["is_enabled"] = bool(data["is_enabled"])
        if "priority" in data:
            update_fields["priority"] = int(data["priority"])
        if "display_name" in data:
            update_fields["display_name"] = str(data["display_name"])
        if "extra_config" in data:
            update_fields["extra_config"] = data["extra_config"]

        # 凭据合并：incoming 中 MASK/缺省保留原值
        if "credentials" in data:
            merged = merge_credentials(existing.get("credentials"), data["credentials"])
            update_fields["credentials"] = merged

        if update_fields:
            update_fields["updated_at"] = datetime.utcnow()
            self._col.update_one(
                {"channel_key": channel_key},
                {"$set": update_fields}
            )
        return True

    def seed(self):
        """启动时补齐 registry 中已注册但 DB 中缺失的渠道记录（默认禁用）"""
        for channel_key in payment_registry.list_keys():
            existing = self._col.find_one({"channel_key": channel_key})
            if not existing:
                self._col.insert_one({
                    "channel_key": channel_key,
                    "display_name": channel_key,
                    "icon": "",
                    "is_enabled": False,
                    "priority": 0,
                    "credentials": dict(DEFAULT_CREDENTIALS.get(channel_key, {})),
                    "extra_config": {},
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                })
                logger.info(f"Seed payment channel: {channel_key} (disabled)")

    def test_connection(self, channel_key: str) -> Dict[str, Any]:
        """连通性测试：用当前配置尝试向渠道发起一次查询调用"""
        doc = self._col.find_one({"channel_key": channel_key})
        if not doc:
            return {"success": False, "message": f"渠道 {channel_key} 未配置"}
        credentials = doc.get("credentials", {})
        provider = payment_registry.create_provider(channel_key, credentials)
        if provider is None:
            return {"success": False, "message": f"渠道 {channel_key} Provider 不可用（缺少依赖或凭据不全）"}

        if getattr(provider, "supports_query", True) is False:
            return {"success": True, "message": "凭据已配置（该渠道无查单接口，无法在线验证）"}

        try:
            # 用一条不存在的订单号查单，验证凭据/网络连通性
            result = provider.query_order("TEST_CONNECTION_000000")
            return {"success": True, "message": f"连接成功（渠道返回: {result.state}）", "data": {"state": result.state}}
        except Exception as e:
            return {"success": False, "message": f"连接测试失败: {e}"}


channel_config_service = ChannelConfigService()
