from datetime import datetime
from typing import Optional, Literal, List
from pydantic import BaseModel, Field

TransactionType = Literal["topup", "deduct", "gift", "refund", "recharge"]


class TokenBreakdownItem(BaseModel):
    """单模型 token 消耗明细"""
    provider: str
    model_name: str
    input_tokens: int
    output_tokens: int
    points: int


class Transaction(BaseModel):
    """交易流水 MongoDB 文档模型（不可变）"""
    user_id: str
    type: TransactionType
    amount_points: int               # 变动点数（正=入账，负=出账）
    balance_after: int               # 交易后余额
    reason: str = ""                 # 描述
    analysis_id: Optional[str] = None   # 关联分析（deduct 时）
    operator: Optional[str] = None      # 操作人（topup/gift 时）
    breakdown: Optional[List[TokenBreakdownItem]] = None  # 扣费明细
    created_at: datetime = Field(default_factory=datetime.utcnow)
