from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class PricingConfig(BaseModel):
    """定价配置 MongoDB 文档模型"""
    provider: str
    model_name: str
    cost_input_per_1k: float        # API 实际成本（人民币/1k input tokens）
    cost_output_per_1k: float       # API 实际成本（人民币/1k output tokens）
    currency: str = "RMB"
    markup_ratio: Optional[float] = None  # None = 用全局默认
    points_input_per_1k: Optional[float] = None   # 计算缓存
    points_output_per_1k: Optional[float] = None  # 计算缓存
    enabled: bool = True
    updated_at: datetime = Field(default_factory=datetime.utcnow)
