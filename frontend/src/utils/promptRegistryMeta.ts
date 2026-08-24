// frontend/src/utils/promptRegistryMeta.ts
/** 与后端 tradingagents/agents/prompt_registry.py 的 AGENT_REQUIRED_PLACEHOLDERS 保持一致 */
export const AGENT_REQUIRED_PLACEHOLDERS: Record<string, string[]> = {
  market_analyst: ['company_name', 'ticker', 'market_name', 'currency_name', 'currency_symbol', 'current_date', 'instrument_context', 'tool_names'],
  fundamentals_analyst: ['company_name', 'ticker', 'market_name', 'instrument_context', 'start_date', 'current_date', 'currency_name', 'currency_symbol'],
  news_analyst: [],
  social_media_analyst: [],
  china_market_analyst: [],
  bull_researcher: ['company_name', 'ticker', 'market_type', 'currency', 'currency_symbol', 'market_research_report', 'sentiment_report', 'news_report', 'fundamentals_report', 'history', 'current_response', 'past_memory_str'],
  bear_researcher: ['company_name', 'ticker', 'market_name', 'currency', 'currency_symbol', 'market_research_report', 'sentiment_report', 'news_report', 'fundamentals_report', 'history', 'current_response', 'past_memory_str'],
  research_manager: ['past_memory_str', 'instrument_context', 'market_research_report', 'sentiment_report', 'news_report', 'fundamentals_report', 'history'],
  risk_manager: ['trader_plan', 'past_memory_str', 'instrument_context', 'history'],
  aggressive_debator: ['trader_decision', 'market_research_report', 'sentiment_report', 'news_report', 'fundamentals_report', 'history', 'current_safe_response', 'current_neutral_response'],
  conservative_debator: ['trader_decision', 'market_research_report', 'sentiment_report', 'news_report', 'fundamentals_report', 'history', 'current_risky_response', 'current_neutral_response'],
  neutral_debator: ['trader_decision', 'market_research_report', 'sentiment_report', 'news_report', 'fundamentals_report', 'history', 'current_risky_response', 'current_safe_response'],
  trader: ['company_name', 'currency', 'currency_symbol', 'instrument_context', 'past_memory_str'],
}
