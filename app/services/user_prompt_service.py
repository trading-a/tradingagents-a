"""用户自定义提示词服务：三级解析（用户自定义 > 全局默认 > 注册表默认）+ 校验"""
import logging
from typing import Dict, Optional
from app.core.database import get_mongo_db, get_mongo_db_sync
from tradingagents.agents.prompt_registry import (
    AGENT_KEYS, AGENT_META, AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS,
    validate_prompt_template,
)

logger = logging.getLogger(__name__)


class PromptValidationError(Exception):
    """提示词校验失败"""

    def __init__(self, errors: dict):
        self.errors = errors
        super().__init__(str(errors))


class UserPromptService:
    """用户提示词服务"""

    def _resolve(self, user_custom: Dict[str, str], global_defaults: Dict[str, str]) -> Dict[str, str]:
        """三级解析：有用户自定义用自定义，否则有全局默认用全局默认，否则省略（节点回落注册表）"""
        resolved = {}
        for key in AGENT_KEYS:
            if key in user_custom:
                resolved[key] = user_custom[key]
            elif key in global_defaults:
                resolved[key] = global_defaults[key]
        return resolved

    def _validate(self, agent_key: str, prompt: str) -> dict:
        """校验并抛错。返回空 dict 表示通过。"""
        errors = validate_prompt_template(agent_key, prompt)
        if errors:
            raise PromptValidationError(errors)
        return errors

    # ---------- 运行时解析（分析任务用） ----------

    async def resolve_custom_prompts_async(self, user_id: str) -> Dict[str, str]:
        """异步（motor）加载用户生效提示词（用于 execute_analysis_task）"""
        db = get_mongo_db()
        user_docs = await db.user_agent_prompts.find({"user_id": str(user_id)}).to_list(1000)
        user_custom = {d["agent_key"]: d["prompt"] for d in user_docs}
        defaults_doc = await db.agent_prompt_defaults.find_one({"_id": "global"})
        global_defaults = {k: v["prompt"] for k, v in (defaults_doc or {}).get("prompts", {}).items()}
        return self._resolve(user_custom, global_defaults)

    def resolve_custom_prompts_sync(self, user_id: str) -> Dict[str, str]:
        """同步（pymongo）加载用户生效提示词（用于线程池 _execute_analysis_sync_with_progress）"""
        db = get_mongo_db_sync()
        user_docs = list(db.user_agent_prompts.find({"user_id": str(user_id)}))
        user_custom = {d["agent_key"]: d["prompt"] for d in user_docs}
        defaults_doc = db.agent_prompt_defaults.find_one({"_id": "global"})
        global_defaults = {k: v["prompt"] for k, v in (defaults_doc or {}).get("prompts", {}).items()}
        return self._resolve(user_custom, global_defaults)

    # ---------- 用户自定义 ----------

    async def get_meta_async(self, user_id: str) -> list:
        """返回 13 个 agent 的 meta + 当前生效默认 + 自定义状态 + 自定义内容"""
        db = get_mongo_db()
        user_docs = await db.user_agent_prompts.find({"user_id": str(user_id)}).to_list(1000)
        user_map = {d["agent_key"]: d for d in user_docs}
        defaults_doc = await db.agent_prompt_defaults.find_one({"_id": "global"})
        global_defaults = {k: v["prompt"] for k, v in (defaults_doc or {}).get("prompts", {}).items()}
        result = []
        for key in sorted(AGENT_KEYS):
            meta = AGENT_META[key]
            doc = user_map.get(key)
            result.append({
                "agent_key": key,
                "name": meta["name"],
                "group": meta["group"],
                "description": meta["description"],
                "enabled": meta["enabled"],
                "default_prompt": global_defaults.get(key, AGENT_PROMPTS[key]),
                "custom_prompt": doc["prompt"] if doc else None,
                "is_customized": key in user_map,
                "custom_updated_at": doc["updated_at"].isoformat() if doc and doc.get("updated_at") else None,
            })
        return result

    async def save_custom_async(self, user_id: str, agent_key: str, prompt: str) -> None:
        if agent_key not in AGENT_KEYS:
            raise ValueError(f"未知 agent_key: {agent_key}")
        self._validate(agent_key, prompt)
        db = get_mongo_db()
        from app.utils.timezone import now_tz
        now = now_tz()
        await db.user_agent_prompts.update_one(
            {"user_id": str(user_id), "agent_key": agent_key},
            {"$set": {"prompt": prompt, "updated_at": now},
             "$setOnInsert": {"created_at": now}},
            upsert=True,
        )

    async def reset_custom_async(self, user_id: str, agent_key: str) -> None:
        db = get_mongo_db()
        await db.user_agent_prompts.delete_one({"user_id": str(user_id), "agent_key": agent_key})

    # ---------- 管理员全局默认 ----------

    async def get_defaults_async(self) -> dict:
        db = get_mongo_db()
        doc = await db.agent_prompt_defaults.find_one({"_id": "global"})
        global_defaults = (doc or {}).get("prompts", {})
        return {
            "defaults": [
                {
                    "agent_key": key,
                    "name": AGENT_META[key]["name"],
                    "group": AGENT_META[key]["group"],
                    "description": AGENT_META[key]["description"],
                    "enabled": AGENT_META[key]["enabled"],
                    "current_default": (global_defaults.get(key) or {}).get("prompt", AGENT_PROMPTS[key]),
                    "registry_prompt": AGENT_PROMPTS[key],
                    "is_modified": key in global_defaults,
                    "updated_at": (global_defaults.get(key) or {}).get("updated_at"),
                }
                for key in sorted(AGENT_KEYS)
            ]
        }

    async def save_default_async(self, agent_key: str, prompt: str) -> None:
        if agent_key not in AGENT_KEYS:
            raise ValueError(f"未知 agent_key: {agent_key}")
        self._validate(agent_key, prompt)
        db = get_mongo_db()
        from app.utils.timezone import now_tz
        await db.agent_prompt_defaults.update_one(
            {"_id": "global"},
            {"$set": {f"prompts.{agent_key}": {"prompt": prompt, "updated_at": now_tz()}},
             "$setOnInsert": {"updated_at": now_tz()}},
            upsert=True,
        )

    async def reset_default_async(self, agent_key: str) -> None:
        db = get_mongo_db()
        await db.agent_prompt_defaults.update_one(
            {"_id": "global"}, {"$unset": {f"prompts.{agent_key}": ""}}
        )


user_prompt_service = UserPromptService()
