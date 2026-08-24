"""测试订单状态机幂等逻辑（mock MongoDB）"""

"""注意：mark_paid 是同步方法，_col 是 @property（无 setter）。
   使用 PropertyMock 模拟 _col 属性，用 MagicMock（非 AsyncMock）mock 集合操作。"""
import pytest
from unittest.mock import patch, MagicMock, PropertyMock
from datetime import datetime
from app.payment.order_service import OrderService


class TestMarkPaidIdempotent:
    """模拟 pending→paid 原子翻转 + 幂等"""

    def _setup_svc(self, mock_col):
        """创建 OrderService 实例，并用 PropertyMock 替换 _col"""
        svc = OrderService()
        p = PropertyMock(return_value=mock_col)
        # 在 class 上替换 _col property，使 svc._col 返回 mock_col
        patcher = patch.object(OrderService, '_col', p)
        patcher.start()
        self.addCleanup(patcher.stop)
        return svc

    def addCleanup(self, fn):
        """Register cleanup in case of missing pytest fixture"""
        pass

    # ------ first_mark_paid_succeeds ------

    def test_first_mark_paid_succeeds(self):
        svc = OrderService()
        mock_col = MagicMock()
        # 模拟 find_one_and_update 成功
        mock_col.find_one_and_update.return_value = {
            "order_no": "R20260715000000000001",
            "user_id": "user1",
            "channel_key": "wechat_native",
            "amount_fen": 1000,
            "points": 100,
            "bonus_points": 10,
        }
        mock_col.find_one.return_value = None

        with patch.object(OrderService, '_col', new_callable=PropertyMock) as prop:
            prop.return_value = mock_col
            with patch('app.payment.order_service.balance_service.recharge') as mock_credit:
                mock_credit.return_value = 200
                result = svc.mark_paid(
                    "R20260715000000000001", "ch_001", 1000,
                    datetime.utcnow(), {"raw": "test"}
                )
        assert result is True
        mock_credit.assert_called_once()

    # ------ duplicate_mark_paid_no_double_credit ------

    def test_duplicate_mark_paid_no_double_credit(self):
        svc = OrderService()
        mock_col = MagicMock()
        # 第一次返回 None（已非 pending），find_one 返回已 paid+credited
        mock_col.find_one_and_update.return_value = None
        mock_col.find_one.return_value = {
            "order_no": "R20260715000000000001",
            "status": "paid",
            "credited": True,
        }

        with patch.object(OrderService, '_col', new_callable=PropertyMock) as prop:
            prop.return_value = mock_col
            with patch('app.payment.order_service.balance_service.recharge') as mock_credit:
                mock_credit.return_value = 200
                result = svc.mark_paid(
                    "R20260715000000000001", "ch_001", 1000,
                    datetime.utcnow(), {"raw": "test"}
                )
        assert result is True  # 幂等应答成功
        mock_credit.assert_not_called()  # 不加分

    # ------ amount_mismatch_rejects_credit ------

    def test_amount_mismatch_rejects_credit(self):
        svc = OrderService()
        mock_col = MagicMock()
        mock_col.find_one_and_update.return_value = {
            "order_no": "R20260715000000000001",
            "user_id": "user1",
            "channel_key": "wechat_native",
            "amount_fen": 1000,  # 期望 1000
            "points": 100,
            "bonus_points": 10,
        }

        with patch.object(OrderService, '_col', new_callable=PropertyMock) as prop:
            prop.return_value = mock_col
            with patch('app.payment.order_service.balance_service.recharge') as mock_credit:
                mock_credit.return_value = 200
                result = svc.mark_paid(
                    "R20260715000000000001", "ch_001",
                    500,  # 实际只有 500，不匹配
                    datetime.utcnow(), {"raw": "test"}
                )
        assert result is False
        mock_credit.assert_not_called()


class TestCreateOrderPayModes:
    """create 对 str/dict 两种 provider 返回值的包装"""

    def _setup(self, provider_result):
        from unittest.mock import MagicMock, patch
        from app.payment.order_service import OrderService

        mock_col = MagicMock()
        svc = OrderService.__new__(OrderService)  # 跳过 __init__（不连 Mongo）

        col_patcher = patch.object(OrderService, "_col", new_callable=lambda: property(lambda self: mock_col))
        col_patcher.start()

        mock_provider = MagicMock()
        mock_provider.create_order.return_value = provider_result

        registry_patcher = patch(
            "app.payment.order_service.payment_registry.create_provider",
            return_value=mock_provider,
        )
        registry_patcher.start()

        channel_patcher = patch(
            "app.payment.order_service.channel_config_service.get_raw",
            return_value={"channel_key": "x", "is_enabled": True, "credentials": {}},
        )
        channel_patcher.start()

        self._patchers = [col_patcher, registry_patcher, channel_patcher]
        return svc, mock_provider, mock_col

    def teardown_method(self):
        for p in getattr(self, "_patchers", []):
            p.stop()

    PACKAGE = {"_id": "pkg1", "name": "体验", "amount_fen": 10, "points": 100, "bonus_points": 0}

    def test_str_result_wrapped_as_qrcode(self):
        svc, _, mock_col = self._setup("weixin://wxpay/xxx")
        result = svc.create("u1", "wechat_native", dict(self.PACKAGE), "https://x.com")
        assert result["pay_mode"] == "qrcode"
        assert result["qr_content"] == "weixin://wxpay/xxx"
        assert result["action_url"] == ""
        assert result["fields"] == {}
        doc = mock_col.insert_one.call_args[0][0]
        assert doc["qr_content"] == "weixin://wxpay/xxx"
        assert doc["pay_data"] == {}

    def test_dict_result_passed_through_as_form_post(self):
        provider_result = {
            "pay_mode": "form_post",
            "action_url": "http://a.com/createOrder",
            "fields": {"mid": "1000", "isHtml": 1},
        }
        svc, mock_provider, mock_col = self._setup(provider_result)
        result = svc.create("u1", "scan_pay", dict(self.PACKAGE), "https://x.com", scan_type=2)
        assert result["pay_mode"] == "form_post"
        assert result["qr_content"] == ""
        assert result["action_url"] == "http://a.com/createOrder"
        assert result["fields"]["mid"] == "1000"
        doc = mock_col.insert_one.call_args[0][0]
        assert doc["pay_data"]["action_url"] == "http://a.com/createOrder"
        # extra 透传：scan_type 与 return_url
        extra = mock_provider.create_order.call_args.kwargs["extra"]
        assert extra["scan_type"] == 2
        assert extra["return_url"] == "https://x.com/payment/result"
