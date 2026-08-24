"""支付宝电脑网站支付 Provider — 基于 python-alipay-sdk"""
import json
import logging
from datetime import datetime
from typing import Dict, Any

from fastapi.responses import Response

from app.payment.base import (
    PaymentProvider, ChannelOrderStatus, NotifyResult, PaymentError
)
from app.payment.registry import payment_registry

logger = logging.getLogger("webapi")

REQUIRED_CREDENTIALS = ["app_id", "app_private_key", "alipay_public_key"]


class AlipayPageProvider(PaymentProvider):
    """支付宝电脑网站支付（qr_pay_mode=4 内嵌二维码）"""

    channel_key = "alipay_page"

    def __init__(self, credentials: Dict[str, Any]):
        super().__init__(credentials)
        self._validate_credentials()
        self._client = None

    def _validate_credentials(self):
        missing = [k for k in REQUIRED_CREDENTIALS if not self.credentials.get(k)]
        if missing:
            raise PaymentError(
                f"支付宝凭据缺失: {', '.join(missing)}",
                channel_key=self.channel_key
            )

    def _get_client(self):
        if self._client is None:
            try:
                from alipay import AliPay, AliPayConfig
            except ImportError:
                raise PaymentError(
                    "python-alipay-sdk 未安装，请运行 pip install python-alipay-sdk",
                    channel_key=self.channel_key,
                )

            use_sandbox = self.credentials.get("use_sandbox", False)
            gateway = "https://openapi-sandbox.dl.alipaydev.com/gateway.do" if use_sandbox else "https://openapi.alipay.com/gateway.do"

            self._client = AliPay(
                appid=self.credentials["app_id"],
                app_notify_url=None,  # 每次下单时动态传
                app_private_key_string=self.credentials["app_private_key"],
                alipay_public_key_string=self.credentials["alipay_public_key"],
                sign_type="RSA2",
                debug=use_sandbox,
                config=AliPayConfig(gateway_url=gateway),
            )
        return self._client

    def create_order(
        self, order_no: str, amount_fen: int, description: str,
        expire_time: datetime, notify_url: str, extra=None
    ) -> str:
        client = self._get_client()

        # 分转元（两位小数）
        amount_yuan = f"{amount_fen / 100:.2f}"

        # alipay.trade.page.pay
        order_str = client.api_alipay_trade_page_pay(
            out_trade_no=order_no,
            total_amount=amount_yuan,
            subject=description[:256],
            product_code="FAST_INSTANT_TRADE_PAY",
            qr_pay_mode="4",  # 返回内嵌二维码链接
            qrcode_width=200,
            timeout_express=f"{int((expire_time - datetime.utcnow()).total_seconds() / 60)}m",
            notify_url=notify_url,
        )
        # order_str 是完整的 URL 或表单；对 PC 扫码场景，提取二维码链接
        # python-alipay-sdk 返回的是完整的请求 URL（构造好的支付宝 gateway URL）
        return order_str

    def query_order(self, out_trade_no: str) -> ChannelOrderStatus:
        client = self._get_client()
        try:
            result = client.api_alipay_trade_query(out_trade_no=out_trade_no)
            resp = result.get("alipay_trade_query_response", {})
            code = resp.get("code", "")

            if code != "10000":
                return ChannelOrderStatus(state="closed", raw=resp)

            trade_status = resp.get("trade_status", "")
            state = "pending"
            if trade_status in ("TRADE_SUCCESS", "TRADE_FINISHED"):
                state = "paid"
            elif trade_status == "TRADE_CLOSED":
                state = "closed"

            amount_fen = 0
            total_amount = resp.get("total_amount", "0")
            try:
                amount_fen = int(round(float(total_amount) * 100))
            except Exception:
                pass

            paid_at = None
            if resp.get("send_pay_date"):
                try:
                    paid_at = datetime.fromisoformat(resp["send_pay_date"])
                except Exception:
                    pass

            return ChannelOrderStatus(
                state=state,
                channel_trade_no=resp.get("trade_no", ""),
                amount_fen=amount_fen,
                paid_at=paid_at,
                raw=resp,
            )
        except Exception as e:
            raise PaymentError(f"支付宝查单失败: {e}", channel_key=self.channel_key) from e

    def verify_notify(self, headers: Dict[str, str], body: bytes) -> NotifyResult:
        client = self._get_client()

        try:
            # 支付宝回调 body 是表单格式（application/x-www-form-urlencoded）
            body_str = body.decode("utf-8")
            from urllib.parse import parse_qs
            params = parse_qs(body_str)
            data = {k: v[0] for k, v in params.items()}

            # 验签
            sign = data.pop("sign", "")
            sign_type = data.pop("sign_type", "RSA2")
            verified = client.verify(data, sign, sign_type=sign_type)
            if not verified:
                raise PaymentError("支付宝回调验签失败", channel_key=self.channel_key)

            trade_status = data.get("trade_status", "")
            if trade_status not in ("TRADE_SUCCESS", "TRADE_FINISHED"):
                raise PaymentError(
                    f"支付宝回调非支付成功状态: {trade_status}",
                    channel_key=self.channel_key,
                    raw=data,
                )

            out_trade_no = data.get("out_trade_no", "")
            channel_trade_no = data.get("trade_no", "")

            amount_fen = 0
            total_amount = data.get("total_amount", "0")
            try:
                amount_fen = int(round(float(total_amount) * 100))
            except Exception:
                pass

            paid_at = datetime.utcnow()
            if data.get("gmt_payment"):
                try:
                    paid_at = datetime.fromisoformat(data["gmt_payment"])
                except Exception:
                    pass

            return NotifyResult(
                out_trade_no=out_trade_no,
                channel_trade_no=channel_trade_no,
                amount_fen=amount_fen,
                paid_at=paid_at,
                raw=data,
            )
        except PaymentError:
            raise
        except Exception as e:
            raise PaymentError(f"支付宝回调处理失败: {e}", channel_key=self.channel_key) from e

    def notify_response(self, success: bool) -> Response:
        return Response(content="success" if success else "fail", media_type="text/plain")

    def close_order(self, out_trade_no: str) -> bool:
        client = self._get_client()
        try:
            result = client.api_alipay_trade_close(out_trade_no=out_trade_no)
            resp = result.get("alipay_trade_close_response", {})
            return resp.get("code") == "10000"
        except Exception as e:
            logger.warning(f"支付宝关单失败 [{out_trade_no}]: {e}")
            return False


# 注册到全局注册表
try:
    payment_registry.register("alipay_page", AlipayPageProvider)
except Exception:
    pass
