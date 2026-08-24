"""PaymentProvider 抽象基类 + 统一数据结构"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, Literal, Union
from fastapi.responses import Response, JSONResponse

ChannelOrderState = Literal["paid", "pending", "closed"]


@dataclass
class ChannelOrderStatus:
    """渠道查单返回的标准化状态"""
    state: ChannelOrderState
    channel_trade_no: str = ""
    amount_fen: int = 0
    paid_at: Optional[datetime] = None
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NotifyResult:
    """回调验签解密后的标准化结果"""
    out_trade_no: str
    channel_trade_no: str
    amount_fen: int
    paid_at: datetime
    raw: Dict[str, Any] = field(default_factory=dict)


class PaymentProvider(ABC):
    """支付渠道抽象基类"""

    channel_key: str = ""

    def __init__(self, credentials: Dict[str, Any]):
        self.credentials = credentials

    @abstractmethod
    def create_order(self, order_no: str, amount_fen: int, description: str,
                     expire_time: datetime, notify_url: str,
                     extra: Optional[Dict[str, Any]] = None) -> "Union[str, Dict[str, Any]]":
        """
        渠道预下单。
        返回 str：二维码内容（微信 code_url / 支付宝二维码链接）；
        返回 dict：结构化下单产物（如 form POST 参数，含 pay_mode 字段）。
        extra：渠道特定参数（如 scan_type、return_url），不需要的渠道忽略。
        失败抛 PaymentError。
        """

    @abstractmethod
    def query_order(self, out_trade_no: str) -> ChannelOrderStatus:
        """主动查单。失败抛 PaymentError。"""

    @abstractmethod
    def verify_notify(self, headers: Dict[str, str], body: bytes) -> NotifyResult:
        """回调验签/解密。失败抛 PaymentError。"""

    @abstractmethod
    def notify_response(self, success: bool) -> Response:
        """构造渠道要求的回调应答"""

    @abstractmethod
    def close_order(self, out_trade_no: str) -> bool:
        """渠道关单。失败抛 PaymentError；返回 True 表示关闭成功。"""


class PaymentError(Exception):
    """支付错误（渠道接口层）"""
    def __init__(self, message: str, channel_key: str = "", raw: Any = None):
        super().__init__(message)
        self.channel_key = channel_key
        self.raw = raw
