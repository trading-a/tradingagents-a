"""分析服务自定义提示词注入测试：图缓存 key 对 custom_prompts 做 md5 签名。

不依赖真实 MongoDB / Redis：通过 AnalysisService.__new__ 绕过 __init__，
只测内部 hash 逻辑 _make_config_key（不建图）。
"""
import pytest
from app.services.analysis_service import AnalysisService


def test_get_trading_graph_cache_key_hashes_custom_prompts():
    svc = AnalysisService.__new__(AnalysisService)  # 绕过 __init__
    cfg1 = {"llm_provider": "x", "custom_prompts": {"market_analyst": "AAAA"}}
    cfg2 = {"llm_provider": "x", "custom_prompts": {"market_analyst": "BBBB"}}
    # 直接测内部 hash 逻辑（不建图）：断言两个 config 生成不同 key 且 key 不含明文
    k1 = svc._make_config_key(cfg1)
    k2 = svc._make_config_key(cfg2)
    assert k1 != k2
    assert "AAAA" not in k1 and "BBBB" not in k2


def test_make_config_key_md5_replaces_custom_prompts():
    """custom_prompts 值被替换为固定长度 md5 十六进制摘要，其他字段保留"""
    import json
    svc = AnalysisService.__new__(AnalysisService)
    cfg = {"llm_provider": "x", "quick_model": "qwen-turbo", "custom_prompts": {"market_analyst": "长文本提示词内容"}}
    key = svc._make_config_key(cfg)
    # 反序列化 key，custom_prompts 应为 32 位 md5 摘要
    parsed = json.loads(key)
    assert parsed["llm_provider"] == "x"
    assert parsed["quick_model"] == "qwen-turbo"
    assert len(parsed["custom_prompts"]) == 32
    assert "长文本" not in key
    # 与原 config 的 hash 值一致（回归校验算法）
    expected = __import__("hashlib").md5(
        json.dumps(cfg["custom_prompts"], ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    assert parsed["custom_prompts"] == expected
    # 原 config 不被修改（拷贝语义）
    assert cfg["custom_prompts"] == {"market_analyst": "长文本提示词内容"}


def test_make_config_key_without_custom_prompts():
    """无 custom_prompts 时 key 等价于原 json.dumps(sort_keys)"""
    import json
    svc = AnalysisService.__new__(AnalysisService)
    cfg = {"llm_provider": "x", "quick_model": "qwen-turbo"}
    assert svc._make_config_key(cfg) == json.dumps(cfg, sort_keys=True)
