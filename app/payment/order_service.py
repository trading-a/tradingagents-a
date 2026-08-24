"""支付订单服务 — 创建/状态机/幂等到账"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from bson import ObjectId
from pymongo import MongoClient, ReturnDocument

from app.core.config import settings
from app.payment.models.order import generate_order_no, PaymentOrder
from app.payment.base import PaymentError
from app.payment.registry import payment_registry
from app.payment.channel_config_service import channel_config_service
from app.billing.balance_service import balance_service

logger = logging.getLogger("webapi")


class OrderService:
    """支付订单 CRUD + 状态机"""

    COLLECTION = "payment_orders"

    def __init__(self):
        self._client = MongoClient(settings.MONGO_URI)
        self._db = self._client[settings.MONGO_DB]
        self._users = self._db.users

    @property
    def _col(self):
        return self._db[self.COLLECTION]

    def ensure_indexes(self):
        """确保索引"""
        self._col.create_index("order_no", unique=True)
        self._col.create_index([("user_id", 1), ("created_at", -1)])
        self._col.create_index([("status", 1), ("expired_at", 1)])
        self._col.create_index("channel_trade_no", sparse=True)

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

    def create(
        self, user_id: str, channel_key: str, package: Dict[str, Any],
        base_url: str, scan_type: Optional[int] = None,
        frontend_base_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """创建订单并调用渠道预下单，返回 {order_no, pay_mode, qr_content, action_url, fields, expired_at}"""
        # 校验渠道
        channel = channel_config_service.get_raw(channel_key)
        if not channel or not channel.get("is_enabled"):
            raise PaymentError(f"支付渠道 {channel_key} 不可用")

        provider = payment_registry.create_provider(channel_key, channel.get("credentials", {}))
        if provider is None:
            raise PaymentError(f"支付渠道 {channel_key} Provider 不可用（缺少依赖或凭据不全）")

        order_no = generate_order_no()
        amount_fen = int(package["amount_fen"])
        points = int(package["points"])
        bonus_points = int(package.get("bonus_points", 0))
        expired_at = PaymentOrder.default_expire_time()
        description = f"充值套餐: {package.get('name', '积分充值')}"

        # 渠道回调 URL — channel_key 映射到路由路径（scan_pay 走缺省：/notify/scan_pay）
        _notify_suffix = {"wechat_native": "wechat", "alipay_page": "alipay"}.get(channel_key, channel_key)
        notify_url = f"{base_url}/api/payment/notify/{_notify_suffix}" if base_url else ""

        # 渠道特定参数（扫码支付需要 scan_type 与同步跳转地址）
        # return_url 指向前端 SPA 页面，与 notify_url（后端 API）的 base 可能不同（开发环境前后端分离）
        _front_base = frontend_base_url or base_url
        extra = {
            "scan_type": scan_type or 1,
            "return_url": f"{_front_base}/payment/result" if _front_base else "",
        }

        # 渠道预下单：str → 二维码内容；dict → 结构化产物（form POST）
        try:
            raw_result = provider.create_order(
                order_no=order_no,
                amount_fen=amount_fen,
                description=description,
                expire_time=expired_at,
                notify_url=notify_url,
                extra=extra,
            )
        except Exception as e:
            logger.error(f"渠道预下单失败 [{channel_key}]: {e}")
            raise PaymentError(f"创建支付订单失败: {e}", channel_key=channel_key)

        if isinstance(raw_result, dict):
            pay_mode = raw_result.get("pay_mode", "form_post")
            qr_content = ""
            pay_data = {
                "action_url": raw_result.get("action_url", ""),
                "fields": raw_result.get("fields", {}),
            }
        else:
            pay_mode = "qrcode"
            qr_content = raw_result
            pay_data = {}

        # 入库
        doc = {
            "order_no": order_no,
            "user_id": user_id,
            "channel_key": channel_key,
            "package_id": str(package.get("_id", "")),
            "package_snapshot": {
                "name": package.get("name", ""),
                "amount_fen": amount_fen,
                "points": points,
                "bonus_points": bonus_points,
            },
            "amount_fen": amount_fen,
            "points": points,
            "bonus_points": bonus_points,
            "status": "pending",
            "qr_content": qr_content,
            "pay_data": pay_data,
            "channel_trade_no": "",
            "paid_at": None,
            "notify_raw": {},
            "expired_at": expired_at,
            "credited": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        self._col.insert_one(doc)

        return {
            "order_no": order_no,
            "pay_mode": pay_mode,
            "qr_content": qr_content,
            "action_url": pay_data.get("action_url", ""),
            "fields": pay_data.get("fields", {}),
            "expired_at": expired_at.isoformat() if expired_at else None,
        }

    def mark_paid(
        self, order_no: str, channel_trade_no: str,
        amount_fen: int, paid_at: datetime, notify_raw: Dict[str, Any]
    ) -> bool:
        """
        原子标记支付成功 + 到账。
        只有从 pending→paid 翻转成功的调用才执行加分（幂等）。
        金额不一致拒绝到账并告警。
        """
        # 原子翻转
        now = datetime.utcnow()
        result = self._col.find_one_and_update(
            {"order_no": order_no, "status": "pending"},
            {"$set": {
                "status": "paid",
                "channel_trade_no": channel_trade_no,
                "paid_at": paid_at,
                "notify_raw": notify_raw,
                "updated_at": now,
            }},
            return_document=ReturnDocument.AFTER,
        )

        if result is None:
            # 已支付（重复回调/并发）或订单不存在
            existing = self._col.find_one({"order_no": order_no})
            if existing and existing.get("status") == "paid":
                logger.info(f"重复通知/已到账，忽略: {order_no}")
                return True  # 已有到账，应答应答
            logger.warning(
                f"订单翻转失败（非 pending 状态）: {order_no}, "
                f"status={existing.get('status') if existing else 'not_found'}"
            )
            return False

        # 金额校验
        expected_amount = result["amount_fen"]
        if amount_fen != expected_amount:
            logger.error(
                f"金额校验失败 {order_no}: expected={expected_amount}, got={amount_fen}. "
                f"不计到账，需人工处理。"
            )
            # 将订单回退为 pending 等待人工（不执行加分）
            self._col.update_one(
                {"order_no": order_no},
                {"$set": {"status": "pending", "credited": False, "notify_raw": notify_raw}},
            )
            return False

        # 执行到账
        try:
            total_points = result["points"] + result["bonus_points"]
            balance_service.recharge(
                user_id=result["user_id"],
                points=total_points,
                order_no=order_no,
                amount_fen=amount_fen,
                channel_key=result["channel_key"],
            )
            # 标记到账完成
            self._col.update_one(
                {"order_no": order_no},
                {"$set": {"credited": True, "updated_at": datetime.utcnow()}},
            )
            logger.info(f"到账成功: {order_no}, user={result['user_id']}, points={total_points}")
        except Exception as e:
            logger.error(f"到账失败（已标记 paid 但加分异常）: {order_no}, error={e}", exc_info=True)
            # 订单已标记 paid 但加分失败，需运维介入；不抛异常以正确应答渠道回调
            # 补偿：记录未加分的 paid 订单供定时任务重试

        return True

    def get_status(self, order_no: str, user_id: str, base_url: str) -> Dict[str, Any]:
        """轮询订单状态（含 30s 后主动查单兜底）"""
        doc = self._col.find_one({"order_no": order_no})
        if not doc:
            return {"status": "not_found", "message": "订单不存在"}
        if doc["user_id"] != user_id:
            return {"status": "forbidden", "message": "无权查看此订单"}

        status = doc["status"]
        if status == "pending":
            # 检查是否过期
            expired_at = doc.get("expired_at")
            if expired_at:
                if isinstance(expired_at, str):
                    from dateutil.parser import parse as date_parse
                    expired_at = date_parse(expired_at)
                if datetime.utcnow() > expired_at:
                    # 先主动查单兜底（防边缘时刻已支付）
                    created_at = doc.get("created_at")
                    age_seconds = 99999
                    if isinstance(created_at, datetime):
                        age_seconds = (datetime.utcnow() - created_at).total_seconds()
                    if age_seconds > 30:
                        try:
                            channel = channel_config_service.get_raw(doc["channel_key"])
                            if channel:
                                provider = payment_registry.create_provider(
                                    doc["channel_key"], channel.get("credentials", {})
                                )
                                if provider:
                                    channel_status = provider.query_order(order_no)
                                    if channel_status.state == "paid":
                                        self.mark_paid(
                                            order_no, channel_status.channel_trade_no,
                                            channel_status.amount_fen,
                                            channel_status.paid_at or datetime.utcnow(),
                                            channel_status.raw,
                                        )
                                        return {
                                            "status": "paid",
                                            "message": "支付成功",
                                            "points": doc["points"] + doc["bonus_points"],
                                        }
                        except Exception as e:
                            logger.warning(f"主动查单失败 [{order_no}]: {e}")
                            # 查单异常不标记过期，留待下次重试
                            return {"status": "pending", "message": "等待支付"}
                    # 确认过期
                    self._col.update_one(
                        {"order_no": order_no, "status": "pending"},
                        {"$set": {"status": "expired", "updated_at": datetime.utcnow()}}
                    )
                    status = "expired"

        return {
            "status": status,
            "message": {"pending": "等待支付", "paid": "支付成功", "expired": "已过期", "closed": "已关闭"}.get(status, status),
            "points": doc.get("points", 0) + doc.get("bonus_points", 0) if status == "paid" else 0,
        }

    def get(self, order_no: str) -> Optional[Dict[str, Any]]:
        """按订单号查询"""
        doc = self._col.find_one({"order_no": order_no})
        if doc:
            doc["_id"] = str(doc["_id"])
        return doc

    def list_user_orders(self, user_id: str, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """用户订单列表"""
        skip = (page - 1) * limit
        cursor = self._col.find({"user_id": user_id}).sort("created_at", -1).skip(skip).limit(limit)
        items = []
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            items.append(doc)
        total = self._col.count_documents({"user_id": user_id})
        return {"items": items, "total": total, "page": page, "limit": limit}

    def list_all_orders(self, filters: Dict[str, Any], page: int = 1, limit: int = 50) -> Dict[str, Any]:
        """管理端订单列表（支持多维筛选）"""
        query: Dict[str, Any] = {}
        if filters.get("user_id"):
            query["user_id"] = filters["user_id"]
        if filters.get("status"):
            query["status"] = filters["status"]
        if filters.get("channel_key"):
            query["channel_key"] = filters["channel_key"]
        if filters.get("start_date") or filters.get("end_date"):
            query["created_at"] = {}
            if filters.get("start_date"):
                query["created_at"]["$gte"] = filters["start_date"]
            if filters.get("end_date"):
                query["created_at"]["$lte"] = filters["end_date"]

        skip = (page - 1) * limit
        cursor = self._col.find(query).sort("created_at", -1).skip(skip).limit(limit)
        items = []
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            items.append(doc)
        total = self._col.count_documents(query)
        # 批量附加 username
        username_map = self._batch_fetch_usernames(items)
        for item in items:
            item["username"] = username_map.get(item.get("user_id", ""), "")
        return {"items": items, "total": total, "page": page, "limit": limit}

    def close_expired(self):
        """定时任务：关闭过期 pending 订单（关单前先查单）"""
        now = datetime.utcnow()
        cursor = self._col.find({"status": "pending", "expired_at": {"$lt": now}}).limit(100)
        closed = 0
        for doc in cursor:
            order_no = doc["order_no"]
            # 关单前先查单（防边缘时刻已支付）
            try:
                channel = channel_config_service.get_raw(doc["channel_key"])
                if channel:
                    provider = payment_registry.create_provider(
                        doc["channel_key"], channel.get("credentials", {})
                    )
                    if provider:
                        channel_status = provider.query_order(order_no)
                        if channel_status.state == "paid":
                            self.mark_paid(
                                order_no, channel_status.channel_trade_no,
                                channel_status.amount_fen,
                                channel_status.paid_at or datetime.utcnow(),
                                channel_status.raw,
                            )
                            continue
            except Exception as e:
                logger.warning(f"关单前查单失败 [{order_no}]: {e}")
                continue  # 查单异常时不关单，留待下次重试

            # 确认未支付，关闭
            try:
                channel = channel_config_service.get_raw(doc["channel_key"])
                if channel:
                    provider = payment_registry.create_provider(
                        doc["channel_key"], channel.get("credentials", {})
                    )
                    if provider:
                        provider.close_order(order_no)
            except Exception as e:
                logger.warning(f"渠道关单失败 [{order_no}]: {e}")

            self._col.update_one(
                {"order_no": order_no, "status": "pending"},
                {"$set": {"status": "expired", "updated_at": now}}
            )
            closed += 1

        if closed:
            logger.info(f"定时关单：关闭 {closed} 个过期订单")


order_service = OrderService()
