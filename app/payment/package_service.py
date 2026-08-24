"""充值套餐服务（MongoDB recharge_packages）"""
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from pymongo import MongoClient
from bson import ObjectId

from app.core.config import settings

logger = logging.getLogger("webapi")


class PackageService:
    """充值套餐 CRUD"""

    COLLECTION = "recharge_packages"

    def __init__(self):
        self._client = MongoClient(settings.MONGO_URI)
        self._db = self._client[settings.MONGO_DB]

    @property
    def _col(self):
        return self._db[self.COLLECTION]

    def ensure_indexes(self):
        self._col.create_index("sort_order")

    def list_enabled(self) -> List[Dict[str, Any]]:
        docs = []
        cursor = self._col.find({"is_enabled": True}).sort("sort_order", 1)
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            docs.append(doc)
        return docs

    def list_all(self) -> List[Dict[str, Any]]:
        docs = []
        cursor = self._col.find({}).sort("sort_order", 1)
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            docs.append(doc)
        return docs

    def get(self, pkg_id: str) -> Optional[Dict[str, Any]]:
        doc = self._col.find_one({"_id": ObjectId(pkg_id)})
        if doc:
            doc["_id"] = str(doc["_id"])
        return doc

    def create(self, data: Dict[str, Any]) -> str:
        doc = {
            "name": data["name"],
            "amount_fen": int(data["amount_fen"]),
            "points": int(data["points"]),
            "bonus_points": int(data.get("bonus_points", 0)),
            "is_enabled": bool(data.get("is_enabled", True)),
            "sort_order": int(data.get("sort_order", 1)),
            "tag": str(data.get("tag", "")),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        result = self._col.insert_one(doc)
        return str(result.inserted_id)

    def update(self, pkg_id: str, data: Dict[str, Any]) -> bool:
        update_fields: Dict[str, Any] = {}
        for field in ("name", "amount_fen", "points", "bonus_points", "is_enabled", "sort_order", "tag"):
            if field in data:
                if field in ("amount_fen", "points", "bonus_points", "sort_order"):
                    update_fields[field] = int(data[field])
                elif field == "is_enabled":
                    update_fields[field] = bool(data[field])
                else:
                    update_fields[field] = str(data[field])
        if update_fields:
            update_fields["updated_at"] = datetime.utcnow()
            result = self._col.update_one(
                {"_id": ObjectId(pkg_id)},
                {"$set": update_fields}
            )
            return result.modified_count > 0
        return False

    def delete(self, pkg_id: str) -> bool:
        result = self._col.delete_one({"_id": ObjectId(pkg_id)})
        return result.deleted_count > 0


package_service = PackageService()
