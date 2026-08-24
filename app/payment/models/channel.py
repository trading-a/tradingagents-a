"""支付渠道配置模型"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

# 渠道凭据中的敏感字段名（这些字段在管理端只读时掩码）
SENSITIVE_CREDENTIAL_KEYS = {
    "private_key", "app_private_key", "api_v3_key", "app_id",
    "alipay_public_key", "wechat_public_key", "wechat_public_key_id",
    "cert_serial_no", "secret_key",
}

MASK = "***"


def mask_credentials(creds: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """掩码凭据中的敏感字段；值为 None 表示未配置，值为 MASK 表示已配置但不可见"""
    if not creds:
        return creds
    masked = {}
    for k, v in creds.items():
        if k in SENSITIVE_CREDENTIAL_KEYS:
            if v and v != MASK:
                masked[k] = MASK
            else:
                masked[k] = v  # None 或已经是 MASK 的保持原样
        else:
            masked[k] = v  # use_sandbox 等非敏感字段透传
    return masked


def merge_credentials(
    existing: Optional[Dict[str, Any]],
    incoming: Optional[Dict[str, Any]]
) -> Dict[str, Any]:
    """合并凭据：incoming 中值为 MASK 或缺省的字段保留 existing 原值"""
    result = dict(existing or {})
    if not incoming:
        return result
    for k, v in incoming.items():
        if v is None:
            continue
        if v == MASK:
            continue  # 不修改
        result[k] = v
    return result


class PaymentChannel(BaseModel):
    """支付渠道配置（对应 MongoDB payment_channels 集合）"""
    channel_key: str = Field(..., description="唯一标识，如 wechat_native / alipay_page")
    display_name: str = Field(default="", description="显示名称")
    icon: str = Field(default="", description="前端图标标识")
    is_enabled: bool = Field(default=False, description="启用开关")
    priority: int = Field(default=0, description="优先级，数字越大越靠前")
    credentials: Dict[str, Any] = Field(default_factory=dict, description="渠道凭据")
    extra_config: Dict[str, Any] = Field(default_factory=dict, description="预留配置")
    created_at: Optional[datetime] = Field(default=None)
    updated_at: Optional[datetime] = Field(default=None)
