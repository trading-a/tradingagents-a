"""Balance management — atomic MongoDB operations for point balance."""
from datetime import datetime
from typing import Optional

from bson import ObjectId
from pymongo import MongoClient

from app.core.config import settings


class BalanceService:

    def __init__(self):
        self._client = MongoClient(settings.MONGO_URI)
        self._db = self._client[settings.MONGO_DB]
        self._users = self._db.users
        self._transactions = self._db.transactions

    def get_balance(self, user_id: str) -> int:
        doc = self._users.find_one({"_id": ObjectId(user_id)}, {"balance_points": 1})
        return doc.get("balance_points", 0) if doc else 0

    def check_sufficient(self, user_id: str, min_points: int = None) -> tuple:
        """返回 (是否充足, 当前余额)"""
        if min_points is None:
            min_points = settings.MIN_ANALYSIS_BALANCE
        balance = self.get_balance(user_id)
        return balance >= min_points, balance

    def deduct(self, user_id: str, points: int, analysis_id: str,
               breakdown: list = None) -> int:
        """原子扣减余额，允许负余额（分析不中断）"""
        result = self._users.find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$inc": {"balance_points": -points, "total_consumed_points": points}},
            return_document=True,
        )
        balance_after = result["balance_points"] if result else 0

        self._transactions.insert_one({
            "user_id": user_id,
            "type": "deduct",
            "amount_points": -points,
            "balance_after": balance_after,
            "reason": "分析扣费",
            "analysis_id": analysis_id,
            "breakdown": breakdown,
            "created_at": datetime.utcnow(),
        })
        return balance_after

    def topup(self, user_id: str, points: int, reason: str, operator: str) -> int:
        """充值（管理后台操作）"""
        result = self._users.find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$inc": {"balance_points": points, "total_topup_points": points}},
            return_document=True,
        )
        balance_after = result["balance_points"] if result else 0

        self._transactions.insert_one({
            "user_id": user_id,
            "type": "topup",
            "amount_points": points,
            "balance_after": balance_after,
            "reason": reason,
            "operator": operator,
            "created_at": datetime.utcnow(),
        })
        return balance_after

    def gift(self, user_id: str, points: int, reason: str) -> int:
        """赠送（注册、运营活动，不计入 total_topup）"""
        result = self._users.find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$inc": {"balance_points": points}},
            return_document=True,
        )
        balance_after = result["balance_points"] if result else 0

        self._transactions.insert_one({
            "user_id": user_id,
            "type": "gift",
            "amount_points": points,
            "balance_after": balance_after,
            "reason": reason,
            "created_at": datetime.utcnow(),
        })
        return balance_after

    def recharge(self, user_id: str, points: int, order_no: str,
                 amount_fen: int, channel_key: str) -> int:
        """在线支付充值（积分到账 + 流水）"""
        result = self._users.find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$inc": {"balance_points": points, "total_topup_points": points}},
            return_document=True,
        )
        balance_after = result["balance_points"] if result else 0

        self._transactions.insert_one({
            "user_id": user_id,
            "type": "recharge",
            "amount_points": points,
            "balance_after": balance_after,
            "reason": f"在线充值 [{channel_key}]",
            "order_no": order_no,
            "amount_fen": amount_fen,
            "channel_key": channel_key,
            "created_at": datetime.utcnow(),
        })
        return balance_after


balance_service = BalanceService()
