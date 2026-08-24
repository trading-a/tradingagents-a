import pytest
from tradingagents.agents.prompt_registry import AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, AGENT_META, validate_prompt_template

def test_china_market_default_is_pure_text():
    assert AGENT_REQUIRED_PLACEHOLDERS["china_market_analyst"] == set()
    assert "中国股市分析师" in AGENT_PROMPTS["china_market_analyst"]
    assert AGENT_META["china_market_analyst"]["enabled"] is False

def test_china_market_validate():
    assert validate_prompt_template("china_market_analyst", "纯文本") == {}
    assert "extra" in validate_prompt_template("china_market_analyst", "不能有{ticker}")

def test_create_china_market_analyst_accepts_custom_prompt():
    from tradingagents.agents.analysts.china_market_analyst import create_china_market_analyst
    node = create_china_market_analyst(llm=None, toolkit=None, custom_prompt="自定义A股提示词")
    assert callable(node)
