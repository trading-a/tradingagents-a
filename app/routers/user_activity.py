"""用户活动日志 API 路由"""
from datetime import date, datetime, timedelta
from typing import Optional, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app.routers.auth_db import get_current_user
from app.services.user_activity_service import user_activity_service
from app.models.user_activity import ActivityQuery, ActivityType

router = APIRouter(prefix="/api", tags=["user_activity"])


def require_admin(user: dict = Depends(get_current_user)):
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="权限不足")
    return user


# ===== 用户端 API =====

@router.get("/user/activities")
async def get_my_activities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    activity_type: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
):
    """获取当前用户的使用记录（简化视图）"""
    result = await user_activity_service.get_user_activities(
        user_id=str(user["id"]),
        page=page,
        page_size=page_size,
        date_from=date_from,
        date_to=date_to,
        activity_type=activity_type,
    )
    return {"success": True, "data": result, "message": ""}


@router.get("/user/activities/stats")
async def get_my_activity_stats(user: dict = Depends(get_current_user)):
    """获取当前用户的使用统计摘要"""
    stats = await user_activity_service.get_user_stats(str(user["id"]))
    return {"success": True, "data": stats, "message": ""}


# ===== 管理端 API =====

@router.get("/admin/activities/list")
async def get_all_activities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: Optional[str] = Query(None),
    username: Optional[str] = Query(None),
    activity_type: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    ip_region: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    admin: dict = Depends(require_admin),
):
    """获取全部用户活动记录（管理端，完整字段）"""
    query = ActivityQuery(
        page=page, page_size=page_size,
        user_id=user_id, username=username,
        activity_type=activity_type,
        date_from=date_from, date_to=date_to,
        ip_region=ip_region, keyword=keyword,
    )
    result = await user_activity_service.get_all_activities(query)
    return {"success": True, "data": result, "message": ""}


@router.get("/admin/activities/stats")
async def get_activity_stats(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    group_by: str = Query("activity_type"),
    admin: dict = Depends(require_admin),
):
    """活动聚合统计"""
    result = await user_activity_service.get_activity_stats(
        date_from=date_from, date_to=date_to, group_by=group_by
    )
    return {"success": True, "data": result, "message": ""}


@router.get("/admin/activities/user-growth")
async def get_user_growth(
    days: int = Query(30, ge=7, le=365),
    admin: dict = Depends(require_admin),
):
    """用户增长趋势"""
    result = await user_activity_service.get_user_growth(days=days)
    return {"success": True, "data": result, "message": ""}


@router.get("/admin/activities/retention")
async def get_retention(
    date_from: date = Query(...),
    date_to: date = Query(...),
    admin: dict = Depends(require_admin),
):
    """用户留存率分析"""
    result = await user_activity_service.get_retention(date_from, date_to)
    return {"success": True, "data": result, "message": ""}


@router.get("/admin/activities/ranking")
async def get_ranking(
    top_n: int = Query(10, ge=5, le=50),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    ranking_type: str = Query("feature"),
    admin: dict = Depends(require_admin),
):
    """热门排行"""
    result = await user_activity_service.get_ranking(
        top_n=top_n, date_from=date_from, date_to=date_to, ranking_type=ranking_type
    )
    return {"success": True, "data": result, "message": ""}


@router.get("/admin/activities/export")
async def export_activities(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    activity_type: Optional[str] = Query(None),
    admin: dict = Depends(require_admin),
):
    """导出活动日志为 CSV"""
    query = ActivityQuery(
        date_from=date_from, date_to=date_to, activity_type=activity_type
    )
    csv_content = await user_activity_service.export_csv(query)
    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": "attachment; filename=user_activities.csv"}
    )


# ===== 数据清除 =====

@router.delete("/admin/activities/clear")
async def clear_activities(
    range: str = Query("all", description="清除范围: all / year / month / week"),
    admin: dict = Depends(require_admin),
):
    """清除用户活动日志数据（需管理员权限）

    - all: 清除所有数据
    - year: 清除一年前的数据
    - month: 清除一个月前的数据
    - week: 清除一周前的数据
    """
    if range == "all":
        before_date = None
        label = "所有"
    elif range == "year":
        before_date = datetime.utcnow() - timedelta(days=365)
        label = "一年前"
    elif range == "month":
        before_date = datetime.utcnow() - timedelta(days=30)
        label = "一个月前"
    elif range == "week":
        before_date = datetime.utcnow() - timedelta(days=7)
        label = "一周前"
    else:
        raise HTTPException(status_code=400, detail=f"无效的清除范围: {range}，可选值: all / year / month / week")

    try:
        deleted = await user_activity_service.clear_activities(before_date)
        return {
            "success": True,
            "data": {"deleted": deleted, "range": range, "label": label},
            "message": f"已清除 {label} 的数据，共 {deleted} 条"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清除失败: {str(e)}")
