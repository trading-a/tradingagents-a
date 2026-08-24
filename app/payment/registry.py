"""支付渠道注册表"""
import logging
from typing import Dict, Type, Optional, List
from .base import PaymentProvider

logger = logging.getLogger("webapi")


class PaymentRegistry:
    """渠道注册表单例"""

    def __init__(self):
        self._providers: Dict[str, Type[PaymentProvider]] = {}

    def register(self, channel_key: str, provider_cls: Type[PaymentProvider]):
        self._providers[channel_key] = provider_cls

    def get(self, channel_key: str) -> Optional[Type[PaymentProvider]]:
        return self._providers.get(channel_key)

    def list_keys(self) -> List[str]:
        return list(self._providers.keys())

    def create_provider(self, channel_key: str, credentials: dict) -> Optional[PaymentProvider]:
        """根据渠道 key 和凭据创建 Provider 实例；缺依赖/凭据不足返回 None"""
        cls = self.get(channel_key)
        if cls is None:
            return None
        try:
            return cls(credentials)
        except Exception as e:
            logger.warning(f"创建支付渠道实例失败 [{channel_key}]: {e}")
            return None


payment_registry = PaymentRegistry()
