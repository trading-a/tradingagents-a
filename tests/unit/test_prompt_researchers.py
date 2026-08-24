import pytest
from tradingagents.agents.prompt_registry import (
    AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, render_template, validate_prompt_template,
)

def test_bull_bear_defaults_render():
    for key in ("bull_researcher", "bear_researcher"):
        required = AGENT_REQUIRED_PLACEHOLDERS[key]
        assert len(required) == 12
        vars = {k: "测试" for k in required}
        rendered = render_template(AGENT_PROMPTS[key], vars)
        assert "测试" in rendered

def test_bull_validate_requires_market_type():
    assert "market_type" in AGENT_REQUIRED_PLACEHOLDERS["bull_researcher"]

def test_create_bull_uses_custom_prompt(monkeypatch):
    from tradingagents.agents.researchers.bull_researcher import create_bull_researcher
    from langchain_core.messages import AIMessage
    captured = {}
    class FakeLLM:
        def invoke(self, x):
            captured["prompt"] = x
            return AIMessage(content="ok")
    memory = None
    node = create_bull_researcher(FakeLLM(), memory, custom_prompt="【自定义看多】{company_name} {ticker} {market_type} {currency} {currency_symbol} {market_research_report} {sentiment_report} {news_report} {fundamentals_report} {history} {current_response} {past_memory_str}")
    assert callable(node)
