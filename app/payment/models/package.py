"""充值套餐模型"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class RechargePackage(BaseModel):
    """充值套餐（对应 MongoDB recharge_packages 集合）"""
    name: str = Field(..., description="套餐名称")
    amount_fen: int = Field(..., description="支付金额（分）")
    points: int = Field(..., description="到账积分")
    bonus_points: int = Field(default=0, description="赠送积分")
    is_enabled: bool = Field(default=True, description="启用开关")
    sort_order: int = Field(default=1, description="展示顺序")
    tag: str = Field(default="", description="角标文案")
    created_at: Optional[datetime] = Field(default=None)
    updated_at: Optional[datetime] = Field(default=None)
