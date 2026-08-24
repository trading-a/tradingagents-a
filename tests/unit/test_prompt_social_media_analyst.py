import pytest
from tradingagents.agents.prompt_registry import AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, validate_prompt_template

def test_social_media_default_is_pure_text():
    assert AGENT_REQUIRED_PLACEHOLDERS["social_media_analyst"] == set()
    assert "社交媒体" in AGENT_PROMPTS["social_media_analyst"]

def test_social_media_validate():
    assert validate_prompt_template("social_media_analyst", "纯文本") == {}
    assert "extra" in validate_prompt_template("social_media_analyst", "不能有{ticker}")

def test_create_social_media_analyst_accepts_custom_prompt():
    from tradingagents.agents.analysts.social_media_analyst import create_social_media_analyst
    node = create_social_media_analyst(llm=None, toolkit=None, custom_prompt="自定义社交提示词")
    assert callable(node)
