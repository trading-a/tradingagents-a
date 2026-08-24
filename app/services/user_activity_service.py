"""用户活动日志服务 — CRUD + 统计分析"""
import csv
import io
import logging
from datetime import datetime, date, timedelta
from typing import Dict, List

from fastapi import Request
from pymongo import ASCENDING, DESCENDING

from app.core.database import get_mongo_db
from app.services.ip_resolver import get_client_ip, get_ip_region
from app.models.user_activity import (
    ActivityType, ACTIVITY_TYPE_NAMES,
)

logger = logging.getLogger("webapi")


class UserActivityService:
    """用户活动日志服务"""

    COLLECTION = "user_activity_logs"

    def __init__(self):
        self._db = None

    @property
    def db(self):
        if self._db is None:
            self._db = get_mongo_db()
        return self._db

    @property
    def collection(self):
        return self.db[self.COLLECTION]

    async def ensure_indexes(self):
        """创建必要索引"""
        try:
            await self.collection.create_index(
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_user_created"
            )
            await self.collection.create_index(
                [("created_at", DESCENDING)],
                name="idx_created"
            )
            await self.collection.create_index(
                [("activity_type", ASCENDING), ("created_at", DESCENDING)],
                name="idx_type_created"
            )
            await self.collection.create_index(
                [("ip_region.province", ASCENDING)],
                name="idx_province"
            )
            # TTL 索引：180天后自动清理
            await self.collection.create_index(
                [("created_at", ASCENDING)],
                expireAfterSeconds=15552000,
                name="idx_ttl_180d"
            )
            logger.info("user_activity_logs 索引创建完成")
        except Exception as e:
            logger.warning(f"索引创建失败（可能已存在）: {e}")

    # ===== 核心埋点方法 =====

    async def log(
        self,
        activity_type: str,
        user: dict,
        request: Request,
        action: str,
        details: dict | None = None
    ):
        """记录一条用户活动日志（一行调用，IP/归属地自动解析）"""
        try:
            if request is not None:
                ip = get_client_ip(request)
                region = get_ip_region(ip)
                user_agent = request.headers.get("user-agent", "")
                session_id = getattr(request.state, "request_id", "")
            else:
                ip = "unknown"
                region = {"country": "未知", "province": "", "city": "", "isp": ""}
                user_agent = ""
                session_id = ""
            doc = {
                "user_id": str(user.get("id", user.get("_id", ""))),
                "username": user.get("username", "unknown"),
                "activity_type": activity_type,
                "action": action,
                "details": details or {},
                "ip_address": ip,
                "ip_region": region,
                "user_agent": user_agent,
                "session_id": session_id,
                "created_at": datetime.utcnow(),
            }
            await self.collection.insert_one(doc)
        except Exception as e:
            logger.error(f"记录用户活动失败: {e}", exc_info=True)

    # ===== 用户端查询（简化视图） =====

    async def get_user_activities(
        self,
        user_id: str,
        page: int = 1,
        page_size: int = 20,
        date_from: date = None,
        date_to: date = None,
        activity_type: str = None,
    ) -> dict:
        """获取用户的活动记录（简化视图）"""
        filters = {"user_id": user_id}
        if activity_type:
            filters["activity_type"] = activity_type
        if date_from or date_to:
            time_filter = {}
            if date_from:
                time_filter["$gte"] = datetime.combine(date_from, datetime.min.time())
            if date_to:
                time_filter["$lte"] = datetime.combine(date_to, datetime.max.time())
            if time_filter:
                filters["created_at"] = time_filter

        total = await self.collection.count_documents(filters)
        skip = (page - 1) * page_size
        cursor = self.collection.find(filters).sort("created_at", -1).skip(skip).limit(page_size)

        items = []
        async for doc in cursor:
            region = doc.get("ip_region", {})
            region_str = self._format_region(region)
            items.append({
                "id": str(doc["_id"]),
                "activity_type": doc.get("activity_type", ""),
                "activity_type_name": ACTIVITY_TYPE_NAMES.get(doc.get("activity_type", ""), ""),
                "action": doc.get("action", ""),
                "ip_address": doc.get("ip_address", ""),
                "ip_region_str": region_str,
                "created_at": doc["created_at"].isoformat() if doc.get("created_at") else "",
            })

        return {"items": items, "total": total, "page": page, "page_size": page_size}

    async def get_user_stats(self, user_id: str) -> dict:
        """当前用户使用统计摘要"""
        now = datetime.utcnow()
        month_start = datetime(now.year, now.month, 1)

        total = await self.collection.count_documents({"user_id": user_id})
        this_month = await self.collection.count_documents({
            "user_id": user_id,
            "created_at": {"$gte": month_start}
        })

        last = await self.collection.find_one(
            {"user_id": user_id},
            sort=[("created_at", -1)],
            projection={"created_at": 1}
        )
        return {
            "total_activities": total,
            "this_month_activities": this_month,
            "last_activity_time": last["created_at"].isoformat() if last and last.get("created_at") else None,
        }

    # ===== 管理端查询（完整视图） =====

    async def get_all_activities(self, query) -> dict:
        """获取全部用户活动记录（管理端，完整字段）"""
        from app.models.user_activity import ActivityQuery
        filters = {}
        if query.user_id:
            filters["user_id"] = query.user_id
        if query.username:
            filters["username"] = {"$regex": query.username, "$options": "i"}
        if query.activity_type:
            filters["activity_type"] = query.activity_type
        if query.ip_region:
            filters["$or"] = [
                {"ip_region.province": {"$regex": query.ip_region}},
                {"ip_region.city": {"$regex": query.ip_region}},
            ]
        if query.keyword:
            filters["action"] = {"$regex": query.keyword, "$options": "i"}
        if query.date_from or query.date_to:
            time_filter = {}
            if query.date_from:
                time_filter["$gte"] = datetime.combine(query.date_from, datetime.min.time())
            if query.date_to:
                time_filter["$lte"] = datetime.combine(query.date_to, datetime.max.time())
            if time_filter:
                filters["created_at"] = time_filter

        total = await self.collection.count_documents(filters)
        skip = (query.page - 1) * query.page_size
        cursor = self.collection.find(filters).sort("created_at", -1).skip(skip).limit(query.page_size)

        items = []
        async for doc in cursor:
            items.append(self._doc_to_admin_response(doc))

        return {"items": items, "total": total, "page": query.page, "page_size": query.page_size}

    def _doc_to_admin_response(self, doc: dict) -> dict:
        """将 MongoDB 文档转为管理端响应格式"""
        return {
            "id": str(doc["_id"]),
            "user_id": doc.get("user_id", ""),
            "username": doc.get("username", ""),
            "activity_type": doc.get("activity_type", ""),
            "activity_type_name": ACTIVITY_TYPE_NAMES.get(doc.get("activity_type", ""), ""),
            "action": doc.get("action", ""),
            "details": doc.get("details", {}),
            "ip_address": doc.get("ip_address", ""),
            "ip_region": doc.get("ip_region", {}),
            "user_agent": doc.get("user_agent", ""),
            "session_id": doc.get("session_id", ""),
            "created_at": doc["created_at"].isoformat() if doc.get("created_at") else "",
        }

    @staticmethod
    def _format_region(region: dict) -> str:
        """格式化 IP 归属地为字符串"""
        parts = []
        if region.get("country") and region["country"] not in ("未知", "内网", ""):
            parts.append(region["country"])
        for key in ("province", "city"):
            if region.get(key):
                parts.append(region[key])
        return "".join(parts) if parts else (region.get("country", "未知"))

    # ===== 统计分析 =====

    async def get_activity_stats(
        self, date_from: date, date_to: date, group_by: str = "activity_type"
    ) -> dict:
        """按维度聚合统计"""
        match_filter = {}
        if date_from:
            match_filter.setdefault("created_at", {})["$gte"] = datetime.combine(date_from, datetime.min.time())
        if date_to:
            match_filter.setdefault("created_at", {})["$lte"] = datetime.combine(date_to, datetime.max.time())

        pipeline = []
        if match_filter:
            pipeline.append({"$match": match_filter})

        if group_by == "activity_type":
            pipeline.append({"$group": {
                "_id": "$activity_type",
                "count": {"$sum": 1}
            }})
        elif group_by == "day":
            pipeline.append({"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "count": {"$sum": 1}
            }})
        elif group_by == "user":
            pipeline.append({"$group": {
                "_id": "$user_id",
                "username": {"$first": "$username"},
                "count": {"$sum": 1}
            }})

        pipeline.append({"$sort": {"count": -1}})

        result = []
        async for doc in self.collection.aggregate(pipeline):
            result.append({
                "key": doc["_id"],
                "count": doc["count"],
                "username": doc.get("username") or "",
            })

        return {"by": group_by, "data": result}

    async def get_user_growth(self, days: int = 30) -> List[dict]:
        """用户增长趋势 — 每日新增 + 每日活跃"""
        since = datetime.utcnow() - timedelta(days=days)

        # 每日新增用户（从 users 集合）
        new_pipeline = [
            {"$match": {"created_at": {"$gte": since}}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "new_users": {"$sum": 1}
            }},
            {"$sort": {"_id": 1}}
        ]
        new_users = {}
        async for doc in self.db["users"].aggregate(new_pipeline):
            new_users[doc["_id"]] = doc["new_users"]

        # 每日活跃用户（从 user_activity_logs 集合）
        active_pipeline = [
            {"$match": {"created_at": {"$gte": since}}},
            {"$group": {
                "_id": {
                    "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "user_id": "$user_id"
                }
            }},
            {"$group": {
                "_id": "$_id.date",
                "active_users": {"$sum": 1}
            }},
            {"$sort": {"_id": 1}}
        ]
        active_users = {}
        async for doc in self.collection.aggregate(active_pipeline):
            active_users[doc["_id"]] = doc["active_users"]

        # 合并结果
        result = []
        for i in range(days):
            d = (datetime.utcnow() - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d")
            result.append({
                "date": d,
                "new_users": new_users.get(d, 0),
                "active_users": active_users.get(d, 0),
            })

        return result

    async def get_retention(self, start_date: date, end_date: date) -> List[dict]:
        """用户留存率分析 — 按注册日期分组的 D1/D7/D30"""
        result = []
        # 按天遍历注册队列
        current = start_date
        while current <= end_date:
            cohort_start = datetime.combine(current, datetime.min.time())
            cohort_end = datetime.combine(current, datetime.max.time())

            # 该日期注册的用户
            users_cursor = self.db["users"].find(
                {"created_at": {"$gte": cohort_start, "$lte": cohort_end}},
                {"_id": 1}
            )
            user_ids = []
            async for u in users_cursor:
                user_ids.append(str(u["_id"]))

            if not user_ids:
                current += timedelta(days=1)
                continue

            total_users = len(user_ids)

            # 计算 D1/D7/D30 留存
            async def count_active_after(days_offset: int) -> int:
                after_date = cohort_start + timedelta(days=days_offset)
                after_end = after_date + timedelta(days=1)
                count = await self.collection.count_documents({
                    "user_id": {"$in": user_ids},
                    "created_at": {"$gte": after_date, "$lt": after_end}
                })
                return count

            d1_count = await count_active_after(1)
            d7_count = await count_active_after(7)
            d30_count = await count_active_after(30)

            result.append({
                "cohort": current.isoformat(),
                "users": total_users,
                "d1": round(d1_count / total_users, 4) if total_users > 0 else 0,
                "d7": round(d7_count / total_users, 4) if total_users > 0 else 0,
                "d30": round(d30_count / total_users, 4) if total_users > 0 else 0,
            })

            current += timedelta(days=1)

        return result

    async def get_ranking(
        self, top_n: int = 10,
        date_from: date = None, date_to: date = None,
        ranking_type: str = "feature"
    ) -> List[dict]:
        """热门排行：功能 / 股票 / 市场"""
        match_filter = {}
        if date_from:
            match_filter["created_at"] = match_filter.get("created_at", {})
            match_filter["created_at"]["$gte"] = datetime.combine(date_from, datetime.min.time())
        if date_to:
            match_filter["created_at"] = match_filter.get("created_at", {})
            match_filter["created_at"]["$lte"] = datetime.combine(date_to, datetime.max.time())

        pipeline = []
        if match_filter:
            pipeline.append({"$match": match_filter})

        if ranking_type == "feature":
            pipeline.append({"$group": {"_id": "$activity_type", "count": {"$sum": 1}}})
        elif ranking_type == "stock":
            pipeline.append({"$match": {"details.stock_code": {"$exists": True, "$ne": ""}}})
            pipeline.append({"$group": {
                "_id": "$details.stock_code",
                "stock_name": {"$first": "$details.stock_name"},
                "count": {"$sum": 1}
            }})
        elif ranking_type == "market":
            pipeline.append({"$match": {"details.market": {"$exists": True, "$ne": ""}}})
            pipeline.append({"$group": {"_id": "$details.market", "count": {"$sum": 1}}})

        pipeline.append({"$sort": {"count": -1}})
        pipeline.append({"$limit": top_n})

        result = []
        async for doc in self.collection.aggregate(pipeline):
            entry = {"key": doc["_id"], "count": doc["count"]}
            if ranking_type == "stock":
                entry["stock_name"] = doc.get("stock_name", "")
            result.append(entry)

        return result

    # ===== 用户管理增强数据 =====

    async def get_users_last_analysis(self, user_ids: List[str]) -> Dict[str, datetime]:
        """批量获取用户最后生成报告时间"""
        if not user_ids:
            return {}
        pipeline = [
            {"$match": {
                "user_id": {"$in": user_ids},
                "activity_type": {"$in": [ActivityType.SINGLE_ANALYSIS, ActivityType.BATCH_ANALYSIS]}
            }},
            {"$sort": {"created_at": -1}},
            {"$group": {
                "_id": "$user_id",
                "last_analysis": {"$first": "$created_at"}
            }}
        ]
        result = {}
        async for doc in self.collection.aggregate(pipeline):
            result[doc["_id"]] = doc["last_analysis"]
        return result

    async def get_users_last_login_info(self, user_ids: List[str]) -> Dict[str, dict]:
        """批量获取用户最后登录信息 {user_id: {time, ip, region}}"""
        if not user_ids:
            return {}
        pipeline = [
            {"$match": {
                "user_id": {"$in": user_ids},
                "activity_type": ActivityType.LOGIN
            }},
            {"$sort": {"created_at": -1}},
            {"$group": {
                "_id": "$user_id",
                "last_login": {"$first": "$created_at"},
                "ip_address": {"$first": "$ip_address"},
                "ip_region": {"$first": "$ip_region"},
            }}
        ]
        result = {}
        async for doc in self.collection.aggregate(pipeline):
            result[doc["_id"]] = {
                "time": doc["last_login"],
                "ip": doc.get("ip_address", ""),
                "region": self._format_region(doc.get("ip_region", {})),
            }
        return result

    # ===== 用户活跃度分层 =====

    async def get_user_segments(self, days: int = 30) -> dict:
        """用户活跃度分层"""
        since = datetime.utcnow() - timedelta(days=days)

        pipeline = [
            {"$match": {"created_at": {"$gte": since}}},
            {"$group": {
                "_id": "$user_id",
                "activity_count": {"$sum": 1}
            }}
        ]

        segments = {"high_active": 0, "medium_active": 0, "low_active": 0, "dormant": 0}

        active_user_ids = set()
        async for doc in self.collection.aggregate(pipeline):
            count = doc["activity_count"]
            active_user_ids.add(doc["_id"])
            if count >= 20:
                segments["high_active"] += 1
            elif count >= 5:
                segments["medium_active"] += 1
            else:
                segments["low_active"] += 1

        # 沉睡用户 = 总用户 - 活跃用户
        total_users = await self.db["users"].count_documents({"is_active": True})
        segments["dormant"] = max(0, total_users - len(active_user_ids))

        return segments

    # ===== 导出 =====

    async def export_csv(self, query) -> str:
        """导出活动日志为 CSV 字符串"""
        filters = {}
        if query.date_from:
            filters["created_at"] = filters.get("created_at", {})
            filters["created_at"]["$gte"] = datetime.combine(query.date_from, datetime.min.time())
        if query.date_to:
            filters["created_at"] = filters.get("created_at", {})
            filters["created_at"]["$lte"] = datetime.combine(query.date_to, datetime.max.time())
        if query.activity_type:
            filters["activity_type"] = query.activity_type

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["用户ID", "用户名", "行为类型", "行为描述", "IP地址", "归属地", "操作时间"])

        cursor = self.collection.find(filters).sort("created_at", -1).limit(10000)
        async for doc in cursor:
            writer.writerow([
                doc.get("user_id", ""),
                doc.get("username", ""),
                ACTIVITY_TYPE_NAMES.get(doc.get("activity_type", ""), ""),
                doc.get("action", ""),
                doc.get("ip_address", ""),
                self._format_region(doc.get("ip_region", {})),
                doc["created_at"].isoformat() if doc.get("created_at") else "",
            ])

        return output.getvalue()

    # ===== 数据清除 =====

    async def clear_activities(self, before_date: datetime = None) -> int:
        """清除用户活动日志

        Args:
            before_date: 清除此日期之前的数据。为 None 时清除所有数据。

        Returns:
            删除的记录数
        """
        try:
            if before_date is not None:
                result = await self.collection.delete_many({
                    "created_at": {"$lt": before_date}
                })
            else:
                result = await self.collection.delete_many({})
            deleted = result.deleted_count
            logger.info(f"用户活动日志已清除: {deleted} 条 (before={before_date})")
            return deleted
        except Exception as e:
            logger.error(f"清除用户活动日志失败: {e}", exc_info=True)
            raise


# 全局单例
user_activity_service = UserActivityService()
