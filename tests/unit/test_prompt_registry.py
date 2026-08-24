import pytest
from tradingagents.agents.prompt_registry import (
    AGENT_KEYS, AGENT_META,
    extract_placeholders, validate_prompt_template, render_template, render_for_template,
)

def test_agent_keys_count():
    assert len(AGENT_KEYS) == 13

def test_agent_meta_has_required_fields():
    for key, meta in AGENT_META.items():
        assert meta["name"]
        assert meta["group"] in {"分析师", "研究员", "决策", "风控"}
        assert "description" in meta
        assert isinstance(meta["enabled"], bool)

def test_extract_placeholders():
    assert extract_placeholders("你好 {company_name} {ticker}") == {"company_name", "ticker"}
    assert extract_placeholders("纯文本") == set()

def test_validate_missing_required():
    # market_analyst 必需 8 个占位符（Task 2 填入后才可用；先用注册表里存在的 key）
    from tradingagents.agents.prompt_registry import AGENT_REQUIRED_PLACEHOLDERS
    AGENT_REQUIRED_PLACEHOLDERS["__test_key__"] = {"a", "b"}
    err = validate_prompt_template("__test_key__", "只有 {a}")
    assert "missing" in err and "b" in err["missing"]
    err = validate_prompt_template("__test_key__", "有 {a} {b} 还有 {c}")
    assert "extra" in err and "c" in err["extra"]
    err = validate_prompt_template("__test_key__", "有 {a} {b}")
    assert err == {}
    del AGENT_REQUIRED_PLACEHOLDERS["__test_key__"]

def test_validate_length():
    err = validate_prompt_template("market_analyst", "x" * 20001)
    assert "length" in err

def test_render_template_with_fallback():
    assert render_template("你好{name}", {"name": "世界"}) == "你好世界"
    assert render_template("你好{name}", {}) == "你好"  # 缺失兜底为空串

def test_render_template_uses_defaultdict():
    # 模板含多个占位符、部分缺失
    assert render_template("{a}-{b}", {"a": "1"}) == "1-"

def test_render_template_safe_on_weird_input():
    # 孤立 {、{0}、{0:.2f} 不抛异常且原样保留
    assert render_template("{a} {0} {0:.2f} {", {"a": "1"}) == "1 {0} {0:.2f} {"
    assert render_template("你好{name}", {"name": "世界"}) == "你好世界"

def test_render_for_template_escapes_braces():
    out = render_for_template("{a} {", {"a": "X"})
    assert out == "X {{"
