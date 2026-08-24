"""测试扫码支付 Provider（下单部分）"""
import hashlib
from datetime import datetime, timedelta

import pytest

from app.payment.base import PaymentError
from app.payment.providers.scan_pay import ScanPayProvider, _format_price

CREDS = {
    "mid": "1000",
    "secret_key": "testkey",
    "gateway_urls": ["http://apidev.weimapay.com"],
}


def _make(creds=None):
    return ScanPayProvider(creds or dict(CREDS))


def _create(provider, scan_type=1, amount_fen=10, notify_url="https://x.com/api/payment/notify/scan_pay",
            return_url="https://x.com/payment/result"):
    return provider.create_order(
        order_no="R20260716120000abcdef",
        amount_fen=amount_fen,
        description="充值套餐: 体验",
        expire_time=datetime.utcnow() + timedelta(minutes=120),
        notify_url=notify_url,
        extra={"scan_type": scan_type, "return_url": return_url},
    )


class TestFormatPrice:
    def test_integer_yuan(self):
        assert _format_price(10000) == "100"

    def test_one_jiao(self):
        assert _format_price(10) == "0.1"

    def test_half_yuan(self):
        assert _format_price(1050) == "10.5"

    def test_one_fen(self):
        assert _format_price(1) == "0.01"


class TestCreateOrder:
    def test_returns_form_post_structure(self):
        result = _create(_make())
        assert result["pay_mode"] == "form_post"
        assert result["action_url"] == "http://apidev.weimapay.com/createOrder"
        f = result["fields"]
        assert f["mid"] == "1000"
        assert f["payId"] == "R20260716120000abcdef"
        assert f["type"] == 1
        assert f["price"] == "0.1"
        assert f["param"] == ""
        assert f["isHtml"] == 1
        assert f["notifyUrl"] == "https://x.com/api/payment/notify/scan_pay"
        assert f["returnUrl"] == "https://x.com/payment/result"

    def test_sign_matches_doc_formula(self):
        """sign = md5(mid + payId + param + type + price + 通讯密钥)"""
        f = _create(_make())["fields"]
        expected = hashlib.md5(
            f"1000R20260716120000abcdef10.1testkey".encode("utf-8")
        ).hexdigest()
        assert f["sign"] == expected

    def test_alipay_type_changes_sign(self):
        f = _create(_make(), scan_type=2)["fields"]
        assert f["type"] == 2
        expected = hashlib.md5(
            f"1000R20260716120000abcdef20.1testkey".encode("utf-8")
        ).hexdigest()
        assert f["sign"] == expected

    def test_invalid_scan_type_raises(self):
        with pytest.raises(PaymentError):
            _create(_make(), scan_type=3)

    def test_gateway_trailing_slash_tolerated(self):
        creds = dict(CREDS)
        creds["gateway_urls"] = ["http://apidev.weimapay.com/"]
        result = _create(_make(creds))
        assert result["action_url"] == "http://apidev.weimapay.com/createOrder"

    def test_gateway_random_choice_among_list(self):
        creds = dict(CREDS)
        creds["gateway_urls"] = ["http://a.com", "http://b.com/"]
        seen = {_create(_make(creds))["action_url"] for _ in range(50)}
        assert seen <= {"http://a.com/createOrder", "http://b.com/createOrder"}

    def test_credential_urls_override_derived(self):
        # 凭据中配置了 notify_url/return_url 时，优先于调用方传入的推导值
        creds = dict(CREDS)
        creds["notify_url"] = "https://prod.example.com/api/payment/notify/scan_pay"
        creds["return_url"] = "https://prod.example.com/payment/result"
        f = _create(_make(creds))["fields"]
        assert f["notifyUrl"] == "https://prod.example.com/api/payment/notify/scan_pay"
        assert f["returnUrl"] == "https://prod.example.com/payment/result"

    def test_derived_urls_used_when_credentials_absent(self):
        # 凭据未配置（或为空串）时回落调用方传入值，行为不回归
        creds = dict(CREDS)
        creds["notify_url"] = ""  # 空串视同未配置
        f = _create(_make(creds))["fields"]
        assert f["notifyUrl"] == "https://x.com/api/payment/notify/scan_pay"
        assert f["returnUrl"] == "https://x.com/payment/result"


class TestCredentials:
    def test_missing_mid_raises(self):
        with pytest.raises(PaymentError):
            _make({"secret_key": "k", "gateway_urls": ["http://a.com"]})

    def test_missing_secret_key_raises(self):
        with pytest.raises(PaymentError):
            _make({"mid": "1000", "gateway_urls": ["http://a.com"]})

    def test_gateway_urls_not_list_raises(self):
        with pytest.raises(PaymentError):
            _make({"mid": "1000", "secret_key": "k", "gateway_urls": "http://a.com"})

    def test_gateway_urls_empty_raises(self):
        with pytest.raises(PaymentError):
            _make({"mid": "1000", "secret_key": "k", "gateway_urls": []})


def _notify_query(mid=None, pay_id="R20260716120000abcdef", param="",
                  type_="1", price="0.1", really_price="0.1", key="testkey",
                  sign=None) -> bytes:
    """构造回调 query string（平台实际不携带 mid）；sign 按配置 mid=1000 计算"""
    if sign is None:
        sign = hashlib.md5(
            f"1000{pay_id}{param}{type_}{price}{really_price}{key}".encode("utf-8")
        ).hexdigest()
    qs = (
        f"payId={pay_id}&param={param}&type={type_}"
        f"&price={price}&reallyPrice={really_price}&sign={sign}"
    )
    if mid is not None:
        qs = f"mid={mid}&{qs}"
    return qs.encode("utf-8")


class TestVerifyNotify:
    def test_valid_sign_returns_result(self):
        """平台真实回调不携带 mid，验签串中的 mid 取渠道配置值"""
        result = _make().verify_notify({}, _notify_query())
        assert result.out_trade_no == "R20260716120000abcdef"
        assert result.channel_trade_no == ""
        assert result.amount_fen == 10  # price 0.1 元 → 10 分
        assert result.raw["reallyPrice"] == "0.1"

    def test_wrong_sign_raises(self):
        with pytest.raises(PaymentError):
            _make().verify_notify({}, _notify_query(sign="0" * 32))

    def test_mid_mismatch_raises(self):
        # 回调若携带 mid 且与配置 mid=1000 不符，视为伪造拒绝
        with pytest.raises(PaymentError):
            _make().verify_notify({}, _notify_query(mid="2000"))

    def test_callback_with_matching_mid_ok(self):
        """回调携带 mid 且与配置一致时正常通过"""
        result = _make().verify_notify({}, _notify_query(mid="1000"))
        assert result.out_trade_no == "R20260716120000abcdef"

    def test_missing_param_treated_as_empty(self):
        """回调缺 param 键时按空串参与拼接（与 PHP 示例一致）"""
        sign = hashlib.md5("1000R2026071612000010.10.1testkey".encode("utf-8")).hexdigest()
        body = (
            "payId=R20260716120000&type=1"
            f"&price=0.1&reallyPrice=0.1&sign={sign}"
        ).encode("utf-8")
        result = _make().verify_notify({}, body)
        assert result.out_trade_no == "R20260716120000"

    def test_really_price_participates_in_sign(self):
        """reallyPrice 与 price 不同（金额浮动）时，签名按各自原始值拼接仍可通过"""
        result = _make().verify_notify({}, _notify_query(price="0.1", really_price="0.11"))
        assert result.amount_fen == 10  # 金额校验用 price（订单金额）

    def test_invalid_price_raises(self):
        with pytest.raises(PaymentError):
            _make().verify_notify({}, _notify_query(price="abc", really_price="abc"))


class TestNoOpMethods:
    def test_query_order_always_pending(self):
        assert _make().query_order("R123").state == "pending"

    def test_close_order_noop_true(self):
        assert _make().close_order("R123") is True

    def test_supports_query_false(self):
        assert ScanPayProvider.supports_query is False

    def test_notify_response_texts(self):
        assert _make().notify_response(True).body == b"success"
        assert _make().notify_response(False).body == b"error_sign"
