"""管理端 Billing API — 用户管理、充值、定价配置、运营概览"""
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pymongo import MongoClient
from bson import ObjectId

from app.routers.auth_db import get_current_user
from app.billing.balance_service import balance_service
from app.billing.transaction_service import transaction_service
from app.billing.pricing_service import pricing_service
from app.core.config import settings
from app.services.user_activity_service import user_activity_service
from app.models.user_activity import ActivityType

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(user: dict = Depends(get_current_user)):
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="权限不足")
    return user


@router.get("/pricing")
async def list_pricing(user: dict = Depends(require_admin)):
    pricing = pricing_service.get_all_pricing()
    return {"success": True, "data": pricing, "message": ""}


@router.post("/pricing")
async def create_pricing(data: dict, user: dict = Depends(require_admin)):
    result = pricing_service.upsert_pricing(data)
    return {"success": True, "data": result, "message": "定价配置已保存"}


@router.put("/pricing/{pricing_id}")
async def update_pricing(pricing_id: str, data: dict, user: dict = Depends(require_admin)):
    data["_id"] = pricing_id
    result = pricing_service.upsert_pricing(data)
    return {"success": True, "data": result, "message": "定价配置已更新"}


@router.delete("/pricing/{pricing_id}")
async def delete_pricing(pricing_id: str, user: dict = Depends(require_admin)):
    ok = pricing_service.delete_pricing(pricing_id)
    return {"success": ok, "data": {}, "message": "已删除" if ok else "未找到"}


@router.get("/users")
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: dict = Depends(require_admin),
):
    """用户列表（含余额信息）"""
    client = MongoClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB]
    cursor = db.users.find({}, {
        "username": 1, "email": 1, "is_active": 1, "is_admin": 1,
        "balance_points": 1, "total_topup_points": 1, "total_consumed_points": 1,
        "created_at": 1, "last_login": 1, "total_analyses": 1,
    }).skip(skip).limit(limit).sort("created_at", -1)
    users = []
    for doc in cursor:
        doc["_id"] = str(doc["_id"])
        if "created_at" in doc:
            doc["created_at"] = doc["created_at"].isoformat() if hasattr(doc["created_at"], "isoformat") else str(doc["created_at"])
        if "last_login" in doc and doc["last_login"]:
            doc["last_login"] = doc["last_login"].isoformat() if hasattr(doc["last_login"], "isoformat") else str(doc["last_login"])
        users.append(doc)
    total = db.users.count_documents({})

    # 批量获取最后分析时间和最后登录信息
    if users:
        user_ids = [u["_id"] for u in users]
        last_analysis_map = await user_activity_service.get_users_last_analysis(user_ids)
        last_login_map = await user_activity_service.get_users_last_login_info(user_ids)

        for u in users:
            uid = u["_id"]
            analysis_time = last_analysis_map.get(uid)
            u["last_analysis_time"] = analysis_time.isoformat() if analysis_time else None
            login_info = last_login_map.get(uid, {})
            u["last_login_time"] = login_info.get("time").isoformat() if login_info.get("time") else u.get("last_login")
            u["last_login_ip"] = login_info.get("ip", "")
            u["last_login_ip_region"] = login_info.get("region", "")

    return {"success": True, "data": {"users": users, "total": total}, "message": ""}


@router.get("/users/{user_id}/balance")
async def user_balance_detail(user_id: str, user: dict = Depends(require_admin)):
    client = MongoClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB]
    doc = db.users.find_one({"_id": ObjectId(user_id)}, {
        "username": 1, "email": 1, "balance_points": 1,
        "total_topup_points": 1, "total_consumed_points": 1,
    })
    if not doc:
        raise HTTPException(status_code=404, detail="用户不存在")
    doc["_id"] = str(doc["_id"])
    txns = transaction_service.list_user_transactions(user_id, page=1, limit=10)
    doc["recent_transactions"] = txns["items"]
    return {"success": True, "data": doc, "message": ""}


@router.post("/users/{user_id}/topup")
async def topup_user(user_id: str, data: dict, request: Request, user: dict = Depends(require_admin)):
    points = int(data.get("points", 0))
    reason = data.get("reason", "管理员充值")
    if points <= 0:
        raise HTTPException(status_code=400, detail="充值点数必须大于0")
    new_balance = balance_service.topup(user_id, points, reason, user["username"])

    # 记录用户行为埋点
    await user_activity_service.log(
        ActivityType.BALANCE_RECHARGE,
        {"id": user_id, "username": ""},
        request,
        action=f"管理员充值：{points}点",
        details={"operator": user["username"], "points": points, "reason": reason}
    )

    return {"success": True, "data": {"balance_after": new_balance}, "message": f"已充值 {points} 点"}


@router.post("/users/{user_id}/gift")
async def gift_user(user_id: str, data: dict, user: dict = Depends(require_admin)):
    points = int(data.get("points", 0))
    reason = data.get("reason", "管理员赠送")
    if points <= 0:
        raise HTTPException(status_code=400, detail="赠送点数必须大于0")
    new_balance = balance_service.gift(user_id, points, reason)
    return {"success": True, "data": {"balance_after": new_balance}, "message": f"已赠送 {points} 点"}


@router.get("/transactions")
async def list_all_transactions(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    user_id: str = Query(None),
    tx_type: str = Query(None),
    user: dict = Depends(require_admin),
):
    filters = {}
    if user_id:
        filters["user_id"] = user_id
    if tx_type:
        filters["type"] = tx_type
    result = transaction_service.list_all_transactions(filters, page, limit)
    return {"success": True, "data": result, "message": ""}


@router.get("/dashboard")
async def admin_dashboard(user: dict = Depends(require_admin)):
    client = MongoClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB]

    # 基础统计
    total_users = db.users.count_documents({})
    today_start = datetime.combine(date.today(), datetime.min.time())
    new_users_today = db.users.count_documents({"created_at": {"$gte": today_start}})
    active_users_7d = db.users.count_documents({
        "last_login": {"$gte": datetime.utcnow() - timedelta(days=7)}
    })
    active_users_30d = db.users.count_documents({
        "last_login": {"$gte": datetime.utcnow() - timedelta(days=30)}
    })

    # 交易统计
    agg = list(db.transactions.aggregate([
        {"$group": {"_id": "$type", "total_points": {"$sum": "$amount_points"}, "count": {"$sum": 1}}}
    ]))
    tx_stats = {}
    for row in agg:
        t = row["_id"]
        tx_stats[f"{t}_points"] = abs(row["total_points"]) if row["total_points"] and row["total_points"] < 0 else (row["total_points"] or 0)
        tx_stats[f"{t}_count"] = row["count"]

    # 用户增长趋势（近30天）
    user_growth = await user_activity_service.get_user_growth(days=30)

    # 日活趋势（复用 user_growth 数据）
    daily_active = user_growth

    # 留存率
    thirty_days_ago = (datetime.utcnow() - timedelta(days=30)).date()
    retention_table = await user_activity_service.get_retention(thirty_days_ago, date.today())

    # 行为分布
    stats_result = await user_activity_service.get_activity_stats(
        date_from=thirty_days_ago, date_to=date.today(), group_by="activity_type"
    )

    # 用户分层
    user_segments = await user_activity_service.get_user_segments(days=30)

    # 功能排行
    function_ranking = await user_activity_service.get_ranking(
        top_n=10, date_from=thirty_days_ago, date_to=date.today(), ranking_type="feature"
    )

    # 股票排行
    stock_ranking = await user_activity_service.get_ranking(
        top_n=10, date_from=thirty_days_ago, date_to=date.today(), ranking_type="stock"
    )

    # 7日留存率
    retention_d7 = retention_table[-1]["d7"] if retention_table else 0.0

    return {
        "success": True,
        "data": {
            "stats": {
                "total_users": total_users,
                "new_users_today": new_users_today,
                "active_users_7d": active_users_7d,
                "active_users_30d": active_users_30d,
                "retention_rate_d7": round(retention_d7, 4),
                "total_topup_points": tx_stats.get("topup_points", 0),
                "total_consumed_points": tx_stats.get("deduct_points", 0),
                "transaction_count": sum([tx_stats.get(f"{t}_count", 0) for t in ["topup", "deduct", "gift", "refund", "recharge"]]),
            },
            "user_growth": user_growth,
            "daily_active": daily_active,
            "retention_table": retention_table,
            "activity_distribution": stats_result.get("data", []),
            "user_segments": user_segments,
            "function_ranking": function_ranking,
            "stock_ranking": stock_ranking,
        },
        "message": "",
    }
