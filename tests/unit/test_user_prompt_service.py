"""用户提示词服务单测：三级解析 + 校验 + 存储模型。

不依赖真实 MongoDB：
- 纯逻辑测试（模型字段、_resolve）直接运行；
- 校验路径（save_custom_async）在调用 get_mongo_db() 之前即抛 PromptValidationError，
  因此无需 DB；仅当校验通过后才会触达 DB，本测试不覆盖该分支。
"""
import asyncio

import pytest

import app.services.user_prompt_service as svc_mod
from app.models.user_prompt import UserAgentPrompt, AgentPromptDefaults
from app.services.user_prompt_service import user_prompt_service, PromptValidationError


def test_models_fields():
    p = UserAgentPrompt(user_id="u1", agent_key="market_analyst", prompt="x")
    assert p.agent_key == "market_analyst" and p.prompt == "x"
    d = AgentPromptDefaults(prompts={"market_analyst": {"prompt": "y", "updated_at": None}})
    assert d.prompts["market_analyst"]["prompt"] == "y"


def test_resolve_three_levels():
    user_custom = {"market_analyst": "用户自定义"}
    global_defaults = {"news_analyst": "全局默认"}
    resolved = user_prompt_service._resolve(user_custom, global_defaults)
    assert resolved["market_analyst"] == "用户自定义"
    assert resolved["news_analyst"] == "全局默认"
    assert "trader" not in resolved  # 无自定义无全局默认 → 省略（节点回落注册表）


def test_resolve_global_does_not_override_user():
    user_custom = {"market_analyst": "用户自定义"}
    global_defaults = {"market_analyst": "全局默认"}
    resolved = user_prompt_service._resolve(user_custom, global_defaults)
    assert resolved["market_analyst"] == "用户自定义"


def test_validation_error_raised(monkeypatch):
    # 让注册表校验函数返回错误 → 真实 _validate 抛出 PromptValidationError
    monkeypatch.setattr(svc_mod, "validate_prompt_template", lambda k, p: {"missing": ["tool_names"]})
    with pytest.raises(PromptValidationError) as ei:
        asyncio.run(user_prompt_service.save_custom_async("u1", "market_analyst", "坏的"))
    assert ei.value.errors == {"missing": ["tool_names"]}
