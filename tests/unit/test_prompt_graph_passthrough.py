# 测试 TradingAgentsGraph / GraphSetup 对 custom_prompts 的运行时透传链路
import pytest
from unittest.mock import MagicMock, patch

from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.graph.setup import GraphSetup


# 最小可用的 LLM 相关配置，避免 __init__ 内走到真实 LLM 创建分支时缺键
def _min_cfg(custom_prompts=None):
    cfg = {
        "llm_provider": "openai",
        "project_dir": "tests/tmp_proj",
        "backend_url": "https://api.example.com",
        "quick_think_llm": "gpt-4o-mini",
        "deep_think_llm": "gpt-4o",
    }
    if custom_prompts is not None:
        cfg["custom_prompts"] = custom_prompts
    return cfg


def test_trading_graph_reads_custom_prompts_from_config():
    # 用极简 fake 阻止 __init__ 重链（只验证 custom_prompts 被保存并传给 GraphSetup）
    cfg = _min_cfg({"market_analyst": "自定义"})
    with patch("tradingagents.graph.trading_graph.create_llm_by_provider", return_value=MagicMock()), \
         patch("tradingagents.graph.trading_graph._create_provider_pair", return_value=(MagicMock(), MagicMock())), \
         patch("tradingagents.graph.trading_graph.GraphSetup") as FakeGraphSetup:
        FakeGraphSetup.return_value.setup_graph.return_value = MagicMock()
        g = TradingAgentsGraph(selected_analysts=["market"], config=cfg)
        # GraphSetup 应收到 custom_prompts
        kwargs = FakeGraphSetup.call_args.kwargs
        assert kwargs.get("custom_prompts") == {"market_analyst": "自定义"}
        # 同时 self.custom_prompts 被保存
        assert g.custom_prompts == {"market_analyst": "自定义"}


def test_trading_graph_custom_prompts_arg_direct():
    # 直接通过 custom_prompts 参数传入（优先于 config）
    cfg = _min_cfg({"market_analyst": "来自config"})
    with patch("tradingagents.graph.trading_graph.create_llm_by_provider", return_value=MagicMock()), \
         patch("tradingagents.graph.trading_graph._create_provider_pair", return_value=(MagicMock(), MagicMock())), \
         patch("tradingagents.graph.trading_graph.GraphSetup") as FakeGraphSetup:
        FakeGraphSetup.return_value.setup_graph.return_value = MagicMock()
        g = TradingAgentsGraph(
            selected_analysts=["market"],
            config=cfg,
            custom_prompts={"market_analyst": "来自参数"},
        )
        kwargs = FakeGraphSetup.call_args.kwargs
        assert kwargs.get("custom_prompts") == {"market_analyst": "来自参数"}


def test_trading_graph_default_custom_prompts_empty():
    # 未提供 custom_prompts / config 未含时，默认空 dict
    cfg = _min_cfg()
    with patch("tradingagents.graph.trading_graph.create_llm_by_provider", return_value=MagicMock()), \
         patch("tradingagents.graph.trading_graph._create_provider_pair", return_value=(MagicMock(), MagicMock())), \
         patch("tradingagents.graph.trading_graph.GraphSetup") as FakeGraphSetup:
        FakeGraphSetup.return_value.setup_graph.return_value = MagicMock()
        g = TradingAgentsGraph(selected_analysts=["market"], config=cfg)
        assert g.custom_prompts == {}


def test_graph_setup_stores_custom_prompts_default_empty():
    # GraphSetup 保存 custom_prompts，未传时默认空 dict
    setup = GraphSetup(
        MagicMock(), MagicMock(), MagicMock(), {},
        MagicMock(), MagicMock(), MagicMock(), MagicMock(),
        MagicMock(), MagicMock(), None, None,
    )
    assert setup.custom_prompts == {}

    setup2 = GraphSetup(
        MagicMock(), MagicMock(), MagicMock(), {},
        MagicMock(), MagicMock(), MagicMock(), MagicMock(),
        MagicMock(), MagicMock(), None, None,
        custom_prompts={"trader": "自定义交易员"},
    )
    assert setup2.custom_prompts == {"trader": "自定义交易员"}


def test_setup_graph_passes_custom_prompt_to_each_factory():
    # 验证 setup_graph 内各 create_* 工厂收到正确的 custom_prompt key 映射
    cp = {
        "market_analyst": "A", "social_media_analyst": "B", "news_analyst": "C",
        "fundamentals_analyst": "D", "bull_researcher": "E", "bear_researcher": "F",
        "research_manager": "G", "trader": "H",
        "aggressive_debator": "I", "neutral_debator": "J", "conservative_debator": "K",
        "risk_manager": "L",
    }
    setup = GraphSetup(
        MagicMock(), MagicMock(), MagicMock(),
        {"market": MagicMock(), "social": MagicMock(), "news": MagicMock(), "fundamentals": MagicMock()},
        MagicMock(), MagicMock(), MagicMock(), MagicMock(),
        MagicMock(), MagicMock(), None, None,
        custom_prompts=cp,
    )
    # 构造一次全量调用，避免 patch 桩在上下文管理器外
    calls = _capture_factory_calls(setup)
    assert calls == {
        "market": "A", "social": "B", "news": "C", "fundamentals": "D",
        "bull": "E", "bear": "F",
        "research_manager": "G", "trader": "H",
        "risky": "I", "neutral": "J", "safe": "K", "risk_manager": "L",
    }


def _capture_factory_calls(setup):
    """在 setup.py 模块命名空间内 patch 各 create_* 工厂，记录 custom_prompt 参数。"""
    captured = {}
    factory_patchers = {
        "create_market_analyst": "market",
        "create_social_media_analyst": "social",
        "create_news_analyst": "news",
        "create_fundamentals_analyst": "fundamentals",
        "create_bull_researcher": "bull",
        "create_bear_researcher": "bear",
        "create_research_manager": "research_manager",
        "create_trader": "trader",
        "create_risky_debator": "risky",
        "create_neutral_debator": "neutral",
        "create_safe_debator": "safe",
        "create_risk_manager": "risk_manager",
    }
    patches = []
    for fn_name, key in factory_patchers.items():
        patcher = patch(f"tradingagents.graph.setup.{fn_name}")
        mock = patcher.start()
        patches.append(patcher)
        # 记录该工厂最后一次被调用时收到的 custom_prompt
        def _record(key=key, mock=mock):
            def side_effect(*args, **kwargs):
                captured[key] = kwargs.get("custom_prompt")
                return MagicMock()
            return side_effect
        mock.side_effect = _record()
    try:
        # 触发 setup_graph，覆盖全部 4 个分析师 + 研究员/经理/风控
        setup.setup_graph(selected_analysts=["market", "social", "news", "fundamentals"])
    finally:
        for p in patches:
            p.stop()
    return captured
