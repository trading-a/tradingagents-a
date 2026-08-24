import pytest
from tradingagents.agents.prompt_registry import AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, validate_prompt_template

def test_news_default_is_pure_text():
    assert AGENT_REQUIRED_PLACEHOLDERS["news_analyst"] == set()
    template = AGENT_PROMPTS["news_analyst"]
    assert "财经新闻分析师" in template

def test_news_validate_rejects_placeholders():
    assert validate_prompt_template("news_analyst", "纯文本") == {}
    assert "extra" in validate_prompt_template("news_analyst", "不能有{ticker}")

def test_create_news_analyst_accepts_custom_prompt():
    from tradingagents.agents.analysts.news_analyst import create_news_analyst
    node = create_news_analyst(llm=None, toolkit=None, custom_prompt="自定义新闻提示词")
    assert callable(node)
