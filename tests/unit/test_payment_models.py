"""测试 payment models — 订单号、掩码、凭据合并"""
import pytest
from app.payment.models.order import generate_order_no
from app.payment.models.channel import mask_credentials, merge_credentials, MASK


class TestGenerateOrderNo:
    def test_format(self):
        no = generate_order_no()
        assert no.startswith("R")
        assert len(no) == 21  # R + 14 (timestamp) + 6 (hex)

    def test_uniqueness(self):
        nos = {generate_order_no() for _ in range(100)}
        assert len(nos) == 100


class TestMaskCredentials:
    def test_masks_sensitive_keys(self):
        creds = {"private_key": "sk-abc", "mch_id": "123", "use_sandbox": True}
        masked = mask_credentials(creds)
        assert masked["private_key"] == MASK
        assert masked["mch_id"] == "123"  # 非敏感透传
        assert masked["use_sandbox"] is True

    def test_none_credentials(self):
        assert mask_credentials(None) is None


class TestMergeCredentials:
    def test_mask_preserves_original(self):
        existing = {"api_v3_key": "real_key_123"}
        incoming = {"api_v3_key": MASK}
        merged = merge_credentials(existing, incoming)
        assert merged["api_v3_key"] == "real_key_123"

    def test_new_value_overwrites(self):
        existing = {"mch_id": "old"}
        incoming = {"mch_id": "new"}
        merged = merge_credentials(existing, incoming)
        assert merged["mch_id"] == "new"

    def test_none_skipped(self):
        existing = {"mch_id": "old"}
        incoming = {"mch_id": None}
        merged = merge_credentials(existing, incoming)
        assert merged["mch_id"] == "old"


def test_mask_secret_key():
    """扫码支付通讯密钥 secret_key 必须掩码，mid/gateway_urls 透传"""
    masked = mask_credentials({
        "secret_key": "abc123",
        "mid": "1000",
        "gateway_urls": ["http://a.com"],
    })
    assert masked["secret_key"] == "***"
    assert masked["mid"] == "1000"
    assert masked["gateway_urls"] == ["http://a.com"]
