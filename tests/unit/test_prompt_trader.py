import pytest
from tradingagents.agents.prompt_registry import (
    AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, render_template, validate_prompt_template,
)

def test_trader_default_renders():
    required = AGENT_REQUIRED_PLACEHOLDERS["trader"]
    assert len(required) == 5
    assert "测试" in render_template(AGENT_PROMPTS["trader"], {k: "测试" for k in required})

def test_trader_validate():
    required = AGENT_REQUIRED_PLACEHOLDERS["trader"]
    full = "交易员 " + " ".join("{%s}" % k for k in sorted(required))
    assert validate_prompt_template("trader", full) == {}

def test_create_trader_accepts_custom_prompt():
    from tradingagents.agents.trader.trader import create_trader
    node = create_trader(llm=None, memory=None, custom_prompt="自定义交易员")
    assert callable(node)
