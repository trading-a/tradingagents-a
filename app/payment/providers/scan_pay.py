"""扫码支付 Provider — 个人付款码聚合平台（form POST 下单 + GET 异步通知，无查单接口）"""
import hashlib
import logging
import secrets
from datetime import datetime
from typing import Dict, Any, Optional, Union
from urllib.parse import parse_qs

from fastapi.responses import Response

from app.payment.base import (
    PaymentProvider, ChannelOrderStatus, NotifyResult, PaymentError
)
from app.payment.registry import payment_registry

logger = logging.getLogger("webapi")

REQUIRED_CREDENTIALS = ["mid", "secret_key", "gateway_urls"]


def _format_price(amount_fen: int) -> str:
    """分转元，最简小数格式：10000→'100'，10→'0.1'，1050→'10.5'，1→'0.01'"""
    s = f"{amount_fen / 100:.2f}".rstrip("0").rstrip(".")
    return s or "0"


class ScanPayProvider(PaymentProvider):
    """扫码支付（第三方个人码聚合平台）"""

    channel_key = "scan_pay"
    supports_query = False  # 平台无查单接口，轮询仅依赖本地订单状态

    def __init__(self, credentials: Dict[str, Any]):
        super().__init__(credentials)
        self._validate_credentials()

    def _validate_credentials(self):
        missing = [k for k in REQUIRED_CREDENTIALS if not self.credentials.get(k)]
        if missing:
            raise PaymentError(
                f"扫码支付凭据缺失: {', '.join(missing)}",
                channel_key=self.channel_key,
            )
        urls = self.credentials["gateway_urls"]
        if not isinstance(urls, list) or not any(str(u).strip() for u in urls):
            raise PaymentError(
                "扫码支付凭据 gateway_urls 必须为非空域名数组",
                channel_key=self.channel_key,
            )

    def _pick_gateway(self) -> str:
        """随机选择一个平台域名（容错末尾斜杠）"""
        urls = [str(u).strip().rstrip("/") for u in self.credentials["gateway_urls"] if str(u).strip()]
        return secrets.choice(urls)

    def create_order(self, order_no: str, amount_fen: int, description: str,
                     expire_time: datetime, notify_url: str,
                     extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        extra = extra or {}
        scan_type = int(extra.get("scan_type", 1))
        if scan_type not in (1, 2):
            raise PaymentError(f"无效的扫码方式: {scan_type}", channel_key=self.channel_key)

        # 回调地址：凭据中配置优先（生产环境多域名场景），否则回落调用方传入的推导值
        notify_url = str(self.credentials.get("notify_url") or "").strip() or notify_url
        return_url = str(self.credentials.get("return_url") or "").strip() or extra.get("return_url", "")

        mid = str(self.credentials["mid"])
        key = str(self.credentials["secret_key"])
        price = _format_price(amount_fen)
        param = ""  # 固定空串，参与签名
        sign = hashlib.md5(
            f"{mid}{order_no}{param}{scan_type}{price}{key}".encode("utf-8")
        ).hexdigest()

        return {
            "pay_mode": "form_post",
            "action_url": f"{self._pick_gateway()}/createOrder",
            "fields": {
                "mid": mid,
                "payId": order_no,
                "type": scan_type,
                "price": price,
                "sign": sign,
                "param": param,
                "isHtml": 1,
                "notifyUrl": notify_url,
                "returnUrl": return_url,
            },
        }

    def query_order(self, out_trade_no: str) -> ChannelOrderStatus:
        # 平台无查单接口，恒返回 pending（订单由异步通知翻转或超时过期）
        return ChannelOrderStatus(state="pending")

    def verify_notify(self, headers: Dict[str, str], body: bytes) -> NotifyResult:
        """
        回调验签。body 为 GET 回调的 query string bytes。
        sign = md5(mid + payId + param + type + price + reallyPrice + 通讯密钥)，
        其中 mid 取渠道配置值（平台回调实际不携带 mid），
        其余用回调原始字符串拼接，缺省键按空串处理。
        """
        try:
            params = {
                k: v[0] for k, v in
                parse_qs(body.decode("utf-8"), keep_blank_values=True).items()
            }
        except Exception as e:
            raise PaymentError(
                f"扫码支付回调参数解析失败: {e}", channel_key=self.channel_key
            ) from e

        pay_id = params.get("payId", "")
        param = params.get("param", "")
        type_ = params.get("type", "")
        price = params.get("price", "")
        really_price = params.get("reallyPrice", "")
        sign = params.get("sign", "")

        # 平台回调实际不携带 mid，验签串中的 mid 取渠道配置值；
        # 若回调携带了 mid 且与配置不符，仍视为伪造拒绝
        mid = str(self.credentials["mid"])
        callback_mid = params.get("mid")
        if callback_mid is not None and callback_mid != mid:
            raise PaymentError(
                f"扫码支付回调 mid 不匹配: {callback_mid}",
                channel_key=self.channel_key, raw=params,
            )

        key = str(self.credentials["secret_key"])
        expected = hashlib.md5(
            f"{mid}{pay_id}{param}{type_}{price}{really_price}{key}".encode("utf-8")
        ).hexdigest()
        if sign.lower() != expected:
            raise PaymentError("扫码支付回调验签失败", channel_key=self.channel_key, raw=params)

        # 金额以 price（订单金额）为准交给 mark_paid 强校验；reallyPrice 留 raw 备查
        try:
            amount_fen = int(round(float(price) * 100))
        except Exception:
            raise PaymentError(
                f"扫码支付回调金额非法: {price}",
                channel_key=self.channel_key, raw=params,
            )

        return NotifyResult(
            out_trade_no=pay_id,
            channel_trade_no="",  # 平台不返回自身交易号
            amount_fen=amount_fen,
            paid_at=datetime.utcnow(),
            raw=params,
        )

    def notify_response(self, success: bool) -> Response:
        return Response(content="success" if success else "error_sign", media_type="text/plain")

    def close_order(self, out_trade_no: str) -> bool:
        # 平台无关单接口，本地 no-op
        return True


# 注册到全局注册表
try:
    payment_registry.register("scan_pay", ScanPayProvider)
except Exception:
    pass
