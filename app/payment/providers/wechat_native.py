"""微信支付 Native（扫码支付）Provider — 基于 wechatpayv3 SDK"""
import json
import logging
from datetime import datetime
from typing import Dict, Any

from fastapi.responses import Response, JSONResponse

from app.payment.base import (
    PaymentProvider, ChannelOrderStatus, NotifyResult, PaymentError
)
from app.payment.registry import payment_registry

logger = logging.getLogger("webapi")

REQUIRED_CREDENTIALS = ["mch_id", "app_id", "api_v3_key", "cert_serial_no", "private_key"]


class WechatNativeProvider(PaymentProvider):
    """微信 Native 支付（APIv3 直连模式）"""

    channel_key = "wechat_native"

    def __init__(self, credentials: Dict[str, Any]):
        super().__init__(credentials)
        self._validate_credentials()
        self._client = None  # 延迟初始化

    def _validate_credentials(self):
        missing = [k for k in REQUIRED_CREDENTIALS if not self.credentials.get(k)]
        if missing:
            raise PaymentError(
                f"微信支付凭据缺失: {', '.join(missing)}",
                channel_key=self.channel_key
            )

    def _get_client(self):
        if self._client is None:
            try:
                from wechatpayv3 import WeChatPay, WeChatPayType
            except ImportError:
                raise PaymentError(
                    "wechatpayv3 未安装，请运行 pip install wechatpayv3",
                    channel_key=self.channel_key
                )

            self._client = WeChatPay(
                wechatpay_type=WeChatPayType.NATIVE,
                mchid=self.credentials["mch_id"],
                appid=self.credentials["app_id"],
                apiv3_key=self.credentials["api_v3_key"],
                cert_serial_no=self.credentials["cert_serial_no"],
                private_key=self.credentials["private_key"],
                # 微信支付公钥模式（优先），兼容平台证书模式
                notify_url=None,  # 每次下单时动态传
            )
        return self._client

    def create_order(
        self, order_no: str, amount_fen: int, description: str,
        expire_time: datetime, notify_url: str, extra=None
    ) -> str:
        client = self._get_client()
        body = {
            "appid": self.credentials["app_id"],
            "mchid": self.credentials["mch_id"],
            "description": description[:127],  # 微信限制 127 字符
            "out_trade_no": order_no,
            "time_expire": expire_time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
            "notify_url": notify_url or "",
            "amount": {
                "total": amount_fen,
                "currency": "CNY",
            },
        }
        try:
            response = client.post("/v3/pay/transactions/native", json=body)
            resp_json = response.json() if hasattr(response, 'json') else json.loads(response.text)
            code_url = resp_json.get("code_url", "")
            if not code_url:
                raise PaymentError(
                    f"微信下单未返回 code_url: {resp_json}",
                    channel_key=self.channel_key,
                    raw=resp_json,
                )
            return code_url
        except PaymentError:
            raise
        except Exception as e:
            raise PaymentError(f"微信下单失败: {e}", channel_key=self.channel_key) from e

    def query_order(self, out_trade_no: str) -> ChannelOrderStatus:
        client = self._get_client()
        try:
            url = f"/v3/pay/transactions/out-trade-no/{out_trade_no}?mchid={self.credentials['mch_id']}"
            response = client.get(url)
            resp_json = response.json() if hasattr(response, 'json') else json.loads(response.text)

            trade_state = resp_json.get("trade_state", "")
            state = "pending"
            if trade_state == "SUCCESS":
                state = "paid"
            elif trade_state in ("CLOSED", "PAYERROR", "REVOKED"):
                state = "closed"

            amount_fen = 0
            amount_info = resp_json.get("amount", {})
            if amount_info:
                amount_fen = int(amount_info.get("total", 0))

            paid_at = None
            if resp_json.get("success_time"):
                try:
                    paid_at = datetime.fromisoformat(resp_json["success_time"].replace("+08:00", ""))
                except Exception:
                    pass

            return ChannelOrderStatus(
                state=state,
                channel_trade_no=resp_json.get("transaction_id", ""),
                amount_fen=amount_fen,
                paid_at=paid_at,
                raw=resp_json,
            )
        except PaymentError:
            raise
        except Exception as e:
            raise PaymentError(f"微信查单失败: {e}", channel_key=self.channel_key) from e

    def verify_notify(self, headers: Dict[str, str], body: bytes) -> NotifyResult:
        try:
            from wechatpayv3 import WeChatPayValidator
        except ImportError:
            raise PaymentError("wechatpayv3 未安装", channel_key=self.channel_key)

        client = self._get_client()

        try:
            # wechatpayv3 SDK 的验签+解密方法
            decrypted = client.decrypt_notify(
                headers=headers,
                body=body.decode("utf-8"),
            )
            resp_json = decrypted if isinstance(decrypted, dict) else json.loads(decrypted)

            out_trade_no = resp_json.get("out_trade_no", "")
            channel_trade_no = resp_json.get("transaction_id", "")
            trade_state = resp_json.get("trade_state", "")

            if trade_state != "SUCCESS":
                raise PaymentError(
                    f"微信回调非支付成功状态: {trade_state}",
                    channel_key=self.channel_key,
                    raw=resp_json,
                )

            amount_info = resp_json.get("amount", {})
            amount_fen = int(amount_info.get("total", 0))

            paid_at = datetime.utcnow()
            if resp_json.get("success_time"):
                try:
                    paid_at = datetime.fromisoformat(
                        resp_json["success_time"].replace("+08:00", "")
                    )
                except Exception:
                    pass

            return NotifyResult(
                out_trade_no=out_trade_no,
                channel_trade_no=channel_trade_no,
                amount_fen=amount_fen,
                paid_at=paid_at,
                raw=resp_json,
            )
        except PaymentError:
            raise
        except Exception as e:
            raise PaymentError(f"微信回调验证失败: {e}", channel_key=self.channel_key) from e

    def notify_response(self, success: bool) -> Response:
        if success:
            return Response(status_code=200)
        else:
            return JSONResponse(
                content={"code": "FAIL", "message": "验签失败"},
                status_code=500,
            )

    def close_order(self, out_trade_no: str) -> bool:
        client = self._get_client()
        try:
            body = {"mchid": self.credentials["mch_id"]}
            url = f"/v3/pay/transactions/out-trade-no/{out_trade_no}/close"
            client.post(url, json=body)
            return True
        except Exception as e:
            logger.warning(f"微信关单失败 [{out_trade_no}]: {e}")
            return False


# 注册到全局注册表
try:
    payment_registry.register("wechat_native", WechatNativeProvider)
except Exception:
    pass  # 未安装 SDK 时静默跳过，渠道显示不可用
