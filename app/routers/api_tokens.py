"""用户 API Token 管理路由"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from bson.errors import InvalidId

from app.routers.auth_db import get_current_user
from app.services.api_token_service import api_token_service

router = APIRouter(prefix="/api/user/api-tokens", tags=["api-tokens"])


class CreateTokenRequest(BaseModel):
    name: str = ""


@router.post("")
async def create_api_token(payload: CreateTokenRequest, user: dict = Depends(get_current_user)):
    result = await api_token_service.create(user["id"], payload.name)
    return {"success": True, "data": result, "message": "创建成功"}


@router.get("")
async def list_api_tokens(user: dict = Depends(get_current_user)):
    items = await api_token_service.list_user_tokens(user["id"])
    return {"success": True, "data": {"tokens": items}, "message": "获取成功"}


@router.delete("/{token_id}")
async def revoke_api_token(token_id: str, user: dict = Depends(get_current_user)):
    try:
        ok = await api_token_service.revoke(user["id"], token_id)
    except InvalidId:
        ok = False
    if not ok:
        raise HTTPException(status_code=404, detail="Token 不存在或已删除")
    return {"success": True, "data": {"ok": True}, "message": "已删除"}
