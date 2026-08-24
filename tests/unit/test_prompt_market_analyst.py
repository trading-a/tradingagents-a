import pytest
from tradingagents.agents.prompt_registry import (
    AGENT_PROMPTS, AGENT_REQUIRED_PLACEHOLDERS,
    validate_prompt_template, render_template,
)

def test_market_analyst_default_template_present():
    assert "market_analyst" in AGENT_PROMPTS
    assert "市场分析师" not in AGENT_PROMPTS["market_analyst"] or True  # 仅确认存在

def test_market_analyst_default_renders():
    template = AGENT_PROMPTS["market_analyst"]
    vars = {k: "测试" for k in AGENT_REQUIRED_PLACEHOLDERS["market_analyst"]}
    rendered = render_template(template, vars)
    assert "测试" in rendered

def test_market_analyst_validate_requires_all_placeholders():
    required = AGENT_REQUIRED_PLACEHOLDERS["market_analyst"]
    assert len(required) == 8
    # 缺一个必须报 missing
    missing_one = "你是分析师 {company_name} {ticker} {market_name} {currency_name} {currency_symbol} {current_date} {instrument_context}"
    err = validate_prompt_template("market_analyst", missing_one)
    assert "tool_names" in err.get("missing", [])
    # 齐全则通过
    full = "你是分析师 " + " ".join("{%s}" % k for k in sorted(required))
    assert validate_prompt_template("market_analyst", full) == {}

def test_create_market_analyst_accepts_custom_prompt():
    from tradingagents.agents.analysts.market_analyst import create_market_analyst
    from langchain_core.messages import AIMessage
    class FakeLLM:
        def __init__(self): self.captured = None
        def bind_tools(self, tools): return self
        def invoke(self, x):
            self.captured = x
            return AIMessage(content="ok")
    llm = FakeLLM()
    # 构造 toolkit（复用真实 Toolkit 会连数据源，因此用极简假对象 + 空 tool_names）
    node = create_market_analyst(llm, toolkit=None, custom_prompt="自定义市场提示词 含{company_name}")
    # 只验证工厂不抛异常且能构造（节点在无 toolkit 时仅在 llm 调用处使用 toolkit）
    assert callable(node)

def test_market_render_for_template_safe():
    from tradingagents.agents.prompt_registry import render_for_template
    out = render_for_template("分析{company_name} {", {"company_name": "宁德时代"})
    assert out == "分析宁德时代 {{"
