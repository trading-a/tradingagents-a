"""测试渠道配置服务凭据掩码与合并"""
import pytest
from app.payment.models.channel import (
    mask_credentials, merge_credentials, MASK, SENSITIVE_CREDENTIAL_KEYS
)


class TestChannelConfigMasking:
    def test_mask_sensitive_in_list_output(self):
        """模拟管理端列表输出：确保敏感字段被掩码"""
        creds = {
            "app_id": "app123",
            "mch_id": "mch456",
            "api_v3_key": "secret_key",
            "private_key": "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----",
            "cert_serial_no": "ABC123",
            "use_sandbox": False,
        }
        masked = mask_credentials(creds)
        for key in SENSITIVE_CREDENTIAL_KEYS:
            if key in creds:
                assert masked[key] == MASK or masked[key] is None
        assert masked["use_sandbox"] is False  # 非敏感透传

    def test_already_masked_preserved(self):
        creds = {"private_key": MASK}
        masked = mask_credentials(creds)
        assert masked["private_key"] == MASK

    def test_merge_with_partial_update(self):
        existing = {
            "mch_id": "old_mch",
            "api_v3_key": "old_key",
            "app_id": "old_app",
        }
        incoming = {
            "mch_id": "new_mch",
            "api_v3_key": MASK,  # 不修改
            "app_id": None,       # 不修改
        }
        merged = merge_credentials(existing, incoming)
        assert merged["mch_id"] == "new_mch"        # 明文覆盖
        assert merged["api_v3_key"] == "old_key"    # MASK 保留原值
        assert merged["app_id"] == "old_app"        # None 保留原值


class TestConnectionNoQuerySupport:
    def test_supports_query_false_skips_online_check(self):
        """supports_query=False 的渠道：凭据可创建 provider 即视为配置成功，不调 query_order"""
        from unittest.mock import MagicMock, patch
        from app.payment.channel_config_service import ChannelConfigService

        svc = ChannelConfigService.__new__(ChannelConfigService)
        mock_col = MagicMock()
        mock_col.find_one.return_value = {
            "channel_key": "scan_pay",
            "credentials": {"mid": "1000", "secret_key": "k", "gateway_urls": ["http://a.com"]},
        }

        mock_provider = MagicMock()
        mock_provider.supports_query = False

        with patch.object(ChannelConfigService, "_col", new_callable=lambda: property(lambda self: mock_col)), \
             patch("app.payment.channel_config_service.payment_registry.create_provider", return_value=mock_provider):
            result = svc.test_connection("scan_pay")

        assert result["success"] is True
        assert "无查单接口" in result["message"]
        mock_provider.query_order.assert_not_called()
