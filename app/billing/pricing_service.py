"""Pricing engine - cost-plus pricing with per-model markup support."""
import json
from datetime import datetime
from typing import Optional

import redis as sync_redis
from pymongo import MongoClient

from app.core.config import settings


class PricingService:

    CACHE_KEY = "pricing_cache"
    CACHE_TTL = 300  # 5 minutes

    def __init__(self):
        self._client = MongoClient(settings.MONGO_URI)
        self._db = self._client[settings.MONGO_DB]
        self._redis: Optional[sync_redis.Redis] = None

    def _get_redis(self) -> Optional[sync_redis.Redis]:
        if self._redis is not None:
            return self._redis
        try:
            self._redis = sync_redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
            self._redis.ping()
        except Exception:
            return None
        return self._redis

    def _collection(self):
        return self._db.pricing_configs

    def _compute_points(self, cost_per_1k: float, markup: float) -> float:
        """RMB cost/1k -> points/1k"""
        user_rmb_per_1k = cost_per_1k * markup       # cost -> user price (both RMB)
        return round(user_rmb_per_1k * 100, 4)         # RMB -> points

    def _enrich_pricing(self, doc: dict) -> dict:
        """计算并填充 points_input_per_1k 和 points_output_per_1k"""
        markup = doc.get("markup_ratio") or settings.DEFAULT_MARKUP_RATIO
        doc["points_input_per_1k"] = self._compute_points(
            doc["cost_input_per_1k"], markup
        )
        doc["points_output_per_1k"] = self._compute_points(
            doc["cost_output_per_1k"], markup
        )
        return doc

    def get_pricing(self, provider: str, model_name: str) -> Optional[dict]:
        col = self._collection()
        if col is None:
            return None
        doc = col.find_one({"provider": provider, "model_name": model_name, "enabled": True})
        if doc:
            doc["_id"] = str(doc["_id"])
            return self._enrich_pricing(doc)
        return None

    def get_all_pricing(self) -> list:
        col = self._collection()
        if col is None:
            return []
        results = []
        for doc in col.find({"enabled": True}):
            doc["_id"] = str(doc["_id"])
            results.append(self._enrich_pricing(doc))
        return results

    def get_cached_pricing(self) -> list:
        """带缓存的获取全量定价（供 token_converter 高频调用）"""
        r = self._get_redis()
        if r:
            cached = r.get(self.CACHE_KEY)
            if cached:
                return json.loads(cached)
        pricing = self.get_all_pricing()
        if r:
            r.setex(self.CACHE_KEY, self.CACHE_TTL, json.dumps(pricing, default=str))
        return pricing

    def upsert_pricing(self, data: dict) -> dict:
        col = self._collection()
        data.setdefault("enabled", True)
        data.setdefault("currency", "RMB")
        data["updated_at"] = datetime.utcnow()
        col.update_one(
            {"provider": data["provider"], "model_name": data["model_name"]},
            {"$set": data},
            upsert=True,
        )
        r = self._get_redis()
        if r:
            r.delete(self.CACHE_KEY)
        return self.get_pricing(data["provider"], data["model_name"])

    def delete_pricing(self, pricing_id: str) -> bool:
        col = self._collection()
        from bson import ObjectId
        result = col.delete_one({"_id": ObjectId(pricing_id)})
        r = self._get_redis()
        if r:
            r.delete(self.CACHE_KEY)
        return result.deleted_count > 0


pricing_service = PricingService()
