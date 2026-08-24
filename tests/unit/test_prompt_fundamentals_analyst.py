import pytest
from tradingagents.agents.prompt_registry import (
    AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS, render_template, validate_prompt_template,
)

def test_fundamentals_default_renders():
    template = AGENT_PROMPTS["fundamentals_analyst"]
    required = AGENT_REQUIRED_PLACEHOLDERS["fundamentals_analyst"]
    assert len(required) == 8
    vars = {k: "测试" for k in required}
    assert "测试" in render_template(template, vars)

def test_fundamentals_validate():
    required = AGENT_REQUIRED_PLACEHOLDERS["fundamentals_analyst"]
    full = "分析师 " + " ".join("{%s}" % k for k in sorted(required))
    assert validate_prompt_template("fundamentals_analyst", full) == {}
    missing_one = full.replace("{%s}" % sorted(required)[0], "")
    assert "missing" in validate_prompt_template("fundamentals_analyst", missing_one)

def test_create_fundamentals_analyst_accepts_custom_prompt():
    from tradingagents.agents.analysts.fundamentals_analyst import create_fundamentals_analyst
    node = create_fundamentals_analyst(llm=None, toolkit=None, custom_prompt="自定义基本面提示词")
    assert callable(node)
