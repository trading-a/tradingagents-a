"""管理端支付 API — 渠道配置、套餐 CRUD、订单管理"""
import logging
from fastapi import APIRouter, Depends, HTTPException, Query

from app.routers.auth_db import get_current_user
from app.payment.channel_config_service import channel_config_service
from app.payment.package_service import package_service
from app.payment.order_service import order_service
from app.services.operation_log_service import log_operation
from app.models.operation_log import ActionType

router = APIRouter(prefix="/api/admin/payment", tags=["admin-payment"])
logger = logging.getLogger("webapi")


def require_admin(user: dict = Depends(get_current_user)):
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="权限不足")
    return user


# ── 渠道管理 ──


@router.get("/channels")
async def list_channels(user: dict = Depends(require_admin)):
    """渠道列表（凭据掩码）"""
    channels = channel_config_service.list_all()
    return {"success": True, "data": channels, "message": ""}


@router.put("/channels/{channel_key}")
async def update_channel(channel_key: str, data: dict, user: dict = Depends(require_admin)):
    """更新渠道（启用/优先级/凭据）"""
    ok = channel_config_service.update(channel_key, data)
    if not ok:
        raise HTTPException(status_code=404, detail="渠道未找到")

    await log_operation(
        user_id=user.get("id", ""),
        username=user.get("username", "unknown"),
        action_type=ActionType.CONFIG_MANAGEMENT,
        action=f"更新支付渠道配置: {channel_key}",
        details={"channel_key": channel_key, "fields": [k for k in data.keys()]},
        ip_address="",
        user_agent="",
    )
    return {"success": True, "data": {}, "message": "配置已保存"}


@router.post("/channels/{channel_key}/test")
async def test_channel(channel_key: str, user: dict = Depends(require_admin)):
    """连通性测试"""
    result = channel_config_service.test_connection(channel_key)
    return {"success": result["success"], "data": result.get("data", {}), "message": result["message"]}


# ── 套餐管理 ──


@router.get("/packages")
async def list_packages(user: dict = Depends(require_admin)):
    """全部套餐"""
    pkgs = package_service.list_all()
    return {"success": True, "data": pkgs, "message": ""}


@router.post("/packages")
async def create_package(data: dict, user: dict = Depends(require_admin)):
    """新增套餐"""
    pkg_id = package_service.create(data)
    await log_operation(
        user_id=user.get("id", ""),
        username=user.get("username", "unknown"),
        action_type=ActionType.CONFIG_MANAGEMENT,
        action=f"新增充值套餐: {data.get('name', '')}",
        details=data,
        ip_address="",
        user_agent="",
    )
    return {"success": True, "data": {"_id": pkg_id}, "message": "套餐已创建"}


@router.put("/packages/{package_id}")
async def update_package(package_id: str, data: dict, user: dict = Depends(require_admin)):
    """更新套餐"""
    ok = package_service.update(package_id, data)
    if not ok:
        raise HTTPException(status_code=404, detail="套餐未找到")

    await log_operation(
        user_id=user.get("id", ""),
        username=user.get("username", "unknown"),
        action_type=ActionType.CONFIG_MANAGEMENT,
        action=f"更新充值套餐: {data.get('name', '')}",
        details={"package_id": package_id, "fields": [k for k in data.keys()]},
        ip_address="",
        user_agent="",
    )
    return {"success": True, "data": {}, "message": "套餐已更新"}


@router.delete("/packages/{package_id}")
async def delete_package(package_id: str, user: dict = Depends(require_admin)):
    """删除套餐"""
    ok = package_service.delete(package_id)
    if not ok:
        raise HTTPException(status_code=404, detail="套餐未找到")

    await log_operation(
        user_id=user.get("id", ""),
        username=user.get("username", "unknown"),
        action_type=ActionType.CONFIG_MANAGEMENT,
        action=f"删除充值套餐: {package_id}",
        details={"package_id": package_id},
        ip_address="",
        user_agent="",
    )
    return {"success": True, "data": {}, "message": "已删除"}


# ── 订单管理 ──


@router.get("/orders")
async def list_orders(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    user_id: str = Query(None),
    status: str = Query(None),
    channel_key: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
    user: dict = Depends(require_admin),
):
    """全部订单（按条件筛选，分页）"""
    filters = {}
    if user_id:
        filters["user_id"] = user_id
    if status:
        filters["status"] = status
    if channel_key:
        filters["channel_key"] = channel_key
    if start_date:
        filters["start_date"] = start_date
    if end_date:
        filters["end_date"] = end_date
    result = order_service.list_all_orders(filters, page, limit)
    return {"success": True, "data": result, "message": ""}
