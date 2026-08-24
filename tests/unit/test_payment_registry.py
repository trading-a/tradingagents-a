"""测试 PaymentRegistry"""
import pytest
from app.payment.base import PaymentProvider, ChannelOrderStatus, NotifyResult, PaymentError
from app.payment.registry import PaymentRegistry, payment_registry
from fastapi.responses import Response
from datetime import datetime
from typing import Dict, Any


class MockProvider(PaymentProvider):
    """用于测试的 mock Provider"""
    channel_key = "mock_pay"

    def __init__(self, credentials):
        super().__init__(credentials)

    def create_order(self, order_no, amount_fen, description, expire_time, notify_url):
        return "mock://code_url"

    def query_order(self, out_trade_no):
        return ChannelOrderStatus(state="pending")

    def verify_notify(self, headers, body):
        return NotifyResult(
            out_trade_no="test_order",
            channel_trade_no="ch_123",
            amount_fen=1000,
            paid_at=datetime.utcnow(),
        )

    def notify_response(self, success):
        return Response(content="ok")

    def close_order(self, out_trade_no):
        return True


class TestRegistry:
    def setup_method(self):
        self.reg = PaymentRegistry()

    def test_register_and_get(self):
        self.reg.register("mock_pay", MockProvider)
        assert self.reg.get("mock_pay") is MockProvider

    def test_get_unknown(self):
        assert self.reg.get("unknown") is None

    def test_list_keys(self):
        self.reg.register("mock_pay", MockProvider)
        assert "mock_pay" in self.reg.list_keys()

    def test_create_provider(self):
        self.reg.register("mock_pay", MockProvider)
        p = self.reg.create_provider("mock_pay", {})
        assert p is not None
        assert isinstance(p, MockProvider)
        assert p.create_order("no", 100, "desc", datetime.utcnow(), "") == "mock://code_url"

    def test_create_provider_unknown_returns_none(self):
        assert self.reg.create_provider("unknown", {}) is None
