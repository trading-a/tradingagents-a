"""Token-to-points converter — tokens -> points using pricing config."""
from __future__ import annotations

from typing import TYPE_CHECKING

from .pricing_service import pricing_service

if TYPE_CHECKING:
    from tradingagents.llm_clients.callbacks import TokenUsage


class TokenConverter:

    def tokens_to_points(self, input_tokens: int, output_tokens: int,
                         provider: str, model_name: str) -> dict:
        """单次调用：tokens -> 点数"""
        pricing = pricing_service.get_pricing(provider, model_name)
        if not pricing:
            # 未配置定价的模型，用 deepseek-v4-flash 作为默认参考价
            pricing = pricing_service.get_pricing("deepseek", "deepseek-v4-flash") or {
                "points_input_per_1k": 0.26, "points_output_per_1k": 1.04,
            }

        input_pts = (input_tokens / 1000) * pricing["points_input_per_1k"]
        output_pts = (output_tokens / 1000) * pricing["points_output_per_1k"]
        total = round(input_pts + output_pts)

        return {
            "provider": provider,
            "model_name": model_name,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "input_points": round(input_pts, 2),
            "output_points": round(output_pts, 2),
            "total_points": total,
        }

    def aggregate_session_cost(self, session_usage: dict) -> dict:
        """汇总整个分析 session 的开销。

        session_usage 格式: {"provider:model_name": TokenUsage(...), ...}
        """
        breakdown = []
        total_points = 0
        total_input = 0
        total_output = 0

        for key, usage in session_usage.items():
            provider, model_name = key.split(":", 1) if ":" in key else ("unknown", key)
            # 兼容 TokenUsage dataclass 和 plain dict（经序列化后）
            if isinstance(usage, dict):
                inp, out = usage.get("input_tokens", 0), usage.get("output_tokens", 0)
            else:
                inp, out = usage.input_tokens, usage.output_tokens
            item = self.tokens_to_points(inp, out, provider, model_name)
            breakdown.append(item)
            total_points += item["total_points"]
            total_input += inp
            total_output += out

        return {
            "total_points": total_points,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "breakdown": breakdown,
        }


token_converter = TokenConverter()
