import pytest
from tradingagents.agents.prompt_registry import (
    AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, render_template,
)

def test_debators_defaults_render():
    for key in ("aggressive_debator", "conservative_debator", "neutral_debator"):
        required = AGENT_REQUIRED_PLACEHOLDERS[key]
        assert len(required) == 8
        assert "测试" in render_template(AGENT_PROMPTS[key], {k: "测试" for k in required})

def test_debators_placeholders_distinct():
    assert "current_safe_response" in AGENT_REQUIRED_PLACEHOLDERS["aggressive_debator"]
    assert "current_risky_response" in AGENT_REQUIRED_PLACEHOLDERS["conservative_debator"]
    assert "current_safe_response" in AGENT_REQUIRED_PLACEHOLDERS["neutral_debator"]

def test_create_debators_accept_custom_prompt():
    from tradingagents.agents.risk_mgmt.aggresive_debator import create_risky_debator
    from tradingagents.agents.risk_mgmt.conservative_debator import create_safe_debator
    from tradingagents.agents.risk_mgmt.neutral_debator import create_neutral_debator
    assert callable(create_risky_debator(llm=None, custom_prompt="自定义激进"))
    assert callable(create_safe_debator(llm=None, custom_prompt="自定义保守"))
    assert callable(create_neutral_debator(llm=None, custom_prompt="自定义中性"))
