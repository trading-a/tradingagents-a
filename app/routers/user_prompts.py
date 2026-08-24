"""用户自定义提示词路由"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from tradingagents.agents.prompt_registry import AGENT_KEYS
from app.services.user_prompt_service import user_prompt_service, PromptValidationError
from app.routers.auth_db import get_current_user

router = APIRouter(prefix="/api", tags=["user-prompts"])


def require_admin(user: dict = Depends(get_current_user)):
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user


class PromptPayload(BaseModel):
    prompt: str


def _check_agent_key(agent_key: str) -> None:
    if agent_key not in AGENT_KEYS:
        raise HTTPException(status_code=404, detail=f"未知 agent: {agent_key}")


# ---------- 普通用户 ----------

@router.get("/user-prompts/meta")
async def get_user_prompts_meta(current_user: dict = Depends(get_current_user)):
    return {"success": True, "data": await user_prompt_service.get_meta_async(current_user["id"]), "message": "获取成功"}


@router.put("/user-prompts/{agent_key}")
async def save_user_prompt(agent_key: str, payload: PromptPayload,
                           current_user: dict = Depends(get_current_user)):
    _check_agent_key(agent_key)
    try:
        await user_prompt_service.save_custom_async(current_user["id"], agent_key, payload.prompt)
    except PromptValidationError as e:
        raise HTTPException(status_code=422, detail={"message": "提示词校验失败", **e.errors})
    return {"success": True, "data": {"ok": True}, "message": "已保存，将于下一次分析生效"}


@router.delete("/user-prompts/{agent_key}")
async def reset_user_prompt(agent_key: str, current_user: dict = Depends(get_current_user)):
    _check_agent_key(agent_key)
    await user_prompt_service.reset_custom_async(current_user["id"], agent_key)
    return {"success": True, "data": {"ok": True}, "message": "已还原系统默认提示词"}


# ---------- 管理员 ----------

@router.get("/prompt-defaults")
async def get_prompt_defaults(admin: dict = Depends(require_admin)):
    return {"success": True, "data": await user_prompt_service.get_defaults_async(), "message": "获取成功"}


@router.put("/prompt-defaults/{agent_key}")
async def save_prompt_default(agent_key: str, payload: PromptPayload,
                              admin: dict = Depends(require_admin)):
    _check_agent_key(agent_key)
    try:
        await user_prompt_service.save_default_async(agent_key, payload.prompt)
    except PromptValidationError as e:
        raise HTTPException(status_code=422, detail={"message": "提示词校验失败", **e.errors})
    return {"success": True, "data": {"ok": True}, "message": "系统默认提示词已更新，全局生效（不覆盖已自定义用户）"}


@router.post("/prompt-defaults/{agent_key}/reset")
async def reset_prompt_default(agent_key: str, admin: dict = Depends(require_admin)):
    _check_agent_key(agent_key)
    await user_prompt_service.reset_default_async(agent_key)
    return {"success": True, "data": {"ok": True}, "message": "已重置为注册表代码默认提示词"}
