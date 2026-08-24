"""用户 API Token 数据模型（库中存明文，用户可随时查看/复制）"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.utils.timezone import now_tz


class UserApiToken(BaseModel):
    """用户 API Token 记录"""
    id: Optional[str] = Field(default=None, alias="_id")
    token: str
    user_id: str
    name: str = ""
    created_at: datetime = Field(default_factory=now_tz)
    last_used_at: Optional[datetime] = None

    model_config = {"populate_by_name": True, "arbitrary_types_allowed": True}


class CreateApiTokenRequest(BaseModel):
    name: str = Field(default="", max_length=50)


class ApiTokenCreated(BaseModel):
    """创建响应"""
    id: str
    token: str
    name: str
    created_at: datetime
