"""用户自定义提示词数据模型"""
from datetime import datetime
from typing import Dict, Optional, Any
from pydantic import BaseModel, ConfigDict, Field
from bson import ObjectId
from .user import PyObjectId
from app.utils.timezone import now_tz


class UserAgentPrompt(BaseModel):
    """用户对某个 agent 的自定义提示词"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: str = Field(...)
    agent_key: str = Field(...)
    prompt: str = Field(...)
    created_at: datetime = Field(default_factory=now_tz)
    updated_at: datetime = Field(default_factory=now_tz)

    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)


class AgentPromptDefaults(BaseModel):
    """系统全局默认提示词（管理员维护），单文档"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    prompts: Dict[str, Dict[str, Any]] = Field(default_factory=dict)  # agent_key -> {prompt, updated_at}
    updated_at: datetime = Field(default_factory=now_tz)

    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)
