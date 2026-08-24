"""支付订单模型"""
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Literal
from pydantic import BaseModel, Field

# 订单过期时间（分钟），与渠道 time_expire 一致
ORDER_EXPIRE_MINUTES = 120

OrderStatus = Literal["pending", "paid", "expired", "closed", "refunded"]


def generate_order_no() -> str:
    """生成订单号：R + yyyyMMddHHmmss + 6位随机字符（不含用户信息）"""
    ts = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    rand = secrets.token_hex(3)  # 6 hex chars
    return f"R{ts}{rand}"


class PaymentOrder(BaseModel):
    """支付订单（对应 MongoDB payment_orders 集合）"""
    order_no: str = Field(default_factory=generate_order_no, description="唯一订单号")
    user_id: str = Field(..., description="下单用户 ID")
    channel_key: str = Field(..., description="支付渠道标识")
    package_id: str = Field(default="", description="套餐 ID")
    package_snapshot: Dict[str, Any] = Field(default_factory=dict, description="下单时套餐快照")
    amount_fen: int = Field(default=0, description="支付金额（分）")
    points: int = Field(default=0, description="到账积分")
    bonus_points: int = Field(default=0, description="赠送积分")
    status: OrderStatus = Field(default="pending", description="订单状态")
    qr_content: str = Field(default="", description="二维码内容")
    channel_trade_no: str = Field(default="", description="渠道交易号")
    paid_at: Optional[datetime] = Field(default=None, description="支付时间")
    notify_raw: Dict[str, Any] = Field(default_factory=dict, description="回调原文")
    expired_at: Optional[datetime] = Field(default=None, description="过期时间")
    credited: bool = Field(default=False, description="是否已到账")
    created_at: Optional[datetime] = Field(default=None)
    updated_at: Optional[datetime] = Field(default=None)

    @classmethod
    def default_expire_time(cls) -> datetime:
        return datetime.utcnow() + timedelta(minutes=ORDER_EXPIRE_MINUTES)
