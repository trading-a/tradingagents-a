import pytest
from tradingagents.agents.prompt_registry import (
    AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, render_template, validate_prompt_template,
)

def test_managers_defaults_render():
    for key in ("research_manager", "risk_manager"):
        required = AGENT_REQUIRED_PLACEHOLDERS[key]
        vars = {k: "测试" for k in required}
        assert "测试" in render_template(AGENT_PROMPTS[key], vars)

def test_research_manager_placeholders():
    assert AGENT_REQUIRED_PLACEHOLDERS["research_manager"] == {
        "past_memory_str", "instrument_context", "market_research_report",
        "sentiment_report", "news_report", "fundamentals_report", "history",
    }

def test_create_managers_accept_custom_prompt():
    from tradingagents.agents.managers.research_manager import create_research_manager
    from tradingagents.agents.managers.risk_manager import create_risk_manager
    assert callable(create_research_manager(llm=None, memory=None, custom_prompt="自定义研究经理"))
    assert callable(create_risk_manager(llm=None, memory=None, custom_prompt="自定义风控经理"))
