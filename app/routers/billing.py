"""用户端 Billing API — 余额查询、消费流水、定价查询"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.routers.auth_db import get_current_user
from app.billing.balance_service import balance_service
from app.billing.transaction_service import transaction_service
from app.billing.pricing_service import pricing_service
from app.services.user_activity_service import user_activity_service
from app.models.user_activity import ActivityType

router = APIRouter(prefix="/api/billing", tags=["billing"])


@router.get("/balance")
async def get_balance(user: dict = Depends(get_current_user)):
    """获取当前用户余额"""
    bal = balance_service.get_balance(user["id"])
    return {"success": True, "data": {"balance_points": bal}, "message": ""}


@router.get("/transactions")
async def list_transactions(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
):
    """用户消费流水（分页）"""
    result = transaction_service.list_user_transactions(user["id"], page, limit)
    return {"success": True, "data": result, "message": ""}


@router.get("/pricing")
async def get_pricing():
    """获取各模型当前定价（公开，无需认证）"""
    pricing = pricing_service.get_cached_pricing()
    return {"success": True, "data": pricing, "message": ""}
