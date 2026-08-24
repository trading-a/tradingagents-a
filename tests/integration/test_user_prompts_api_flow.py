"""用户自定义 agent 提示词功能集成测试：保存/解析/还原全流程。

覆盖两条链路（需真实 MongoDB，本机 DB 不可用时自动 skip，不 mock）：
1. 用户自定义：save_custom_async → get_meta_async 显示已自定义且内容正确 →
   reset_custom_async → 回到默认状态。
2. 管理员全局默认：save_default_async → get_defaults_async 显示新默认 →
   resolve_custom_prompts_async 三级解析返回全局默认 → reset_default_async →
   is_modified 回到 False。
"""
import pytest
import pytest_asyncio

from app.services.user_prompt_service import user_prompt_service

pytestmark = pytest.mark.integration

# 测试专用唯一用户 id，不会污染真实用户数据
TEST_USER_ID = "__prompt_test_user__"


@pytest_asyncio.fixture(autouse=True)
async def _mongo_available():
    """确保真实 MongoDB 可用，否则跳过测试。

    使用函数级 fixture，在 pytest-asyncio 分配给每个测试的事件循环内
    创建独立的 Motor 客户端（同 loop），避免"Future attached to a different
    loop"错误；仅依赖 MongoDB，不依赖 Redis；连接/探活失败则 pytest.skip。
    """
    from motor.motor_asyncio import AsyncIOMotorClient
    from app.core import database as db_mod
    from app.core.config import settings
    client = None
    try:
        client = AsyncIOMotorClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )
        # 探活：确认连接真实可用
        await client.admin.command("ping")
        # 将客户端挂到 app 数据库全局，使 get_mongo_db() 返回它
        db_mod.mongo_client = client
        db_mod.mongo_db = client[settings.MONGO_DB]
    except Exception as e:  # noqa: BLE001
        if client is not None:
            client.close()
        pytest.skip(f"MongoDB 不可用，跳过集成测试: {e}")

    yield

    # 清理：还原测试用户的自定义与全局默认（即使用例中途失败也不残留污染）
    try:
        await user_prompt_service.reset_custom_async(TEST_USER_ID, "market_analyst")
        await user_prompt_service.reset_custom_async(TEST_USER_ID, "news_analyst")
        await user_prompt_service.reset_default_async("news_analyst")
    except Exception:  # noqa: BLE001
        pass

    if client is not None:
        client.close()


@pytest.mark.asyncio
async def test_user_prompt_save_get_reset_flow():
    """需要真实 MongoDB（开发库）。验证 保存→meta 显示已自定义→还原→显示默认"""
    user_id = "__prompt_test_user__"
    await user_prompt_service.save_custom_async(user_id, "market_analyst",
        "自定义市场提示词 {company_name} {ticker} {market_name} {currency_name} {currency_symbol} {current_date} {instrument_context} {tool_names}")
    meta = await user_prompt_service.get_meta_async(user_id)
    market = next(i for i in meta if i["agent_key"] == "market_analyst")
    assert market["is_customized"] is True
    assert "自定义市场提示词" in market.get("custom_prompt", "")

    await user_prompt_service.reset_custom_async(user_id, "market_analyst")
    meta2 = await user_prompt_service.get_meta_async(user_id)
    market2 = next(i for i in meta2 if i["agent_key"] == "market_analyst")
    assert market2["is_customized"] is False


@pytest.mark.asyncio
async def test_default_save_reset_flow():
    user_id = "__prompt_test_user__"
    await user_prompt_service.save_default_async("news_analyst", "全局默认新闻提示词")
    defaults = await user_prompt_service.get_defaults_async()
    news = next(i for i in defaults["defaults"] if i["agent_key"] == "news_analyst")
    assert news["current_default"] == "全局默认新闻提示词"

    # 三级解析：用户无自定义时用全局默认
    resolved = await user_prompt_service.resolve_custom_prompts_async(user_id)
    assert resolved.get("news_analyst") == "全局默认新闻提示词"

    await user_prompt_service.reset_default_async("news_analyst")
    defaults2 = await user_prompt_service.get_defaults_async()
    news2 = next(i for i in defaults2["defaults"] if i["agent_key"] == "news_analyst")
    assert news2["is_modified"] is False
