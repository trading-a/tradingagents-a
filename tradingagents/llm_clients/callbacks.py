"""LangChain callback for unified token tracking across all LLM providers."""
from dataclasses import dataclass, field
from typing import Any, Dict

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
from pymongo import MongoClient


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0


class TokenTrackingCallbackHandler(BaseCallbackHandler):
    """统一 Token 追踪回调 — 所有 LLM 调用自动捕获，与 provider 无关。

    双重职责:
    1. 每次 LLM 调用写入 MongoDB usage_records（历史追溯）
    2. 内存中累加 session 用量（分析结束后供 billing 计费）
    """

    def __init__(self, mongo_uri: str, db_name: str):
        self._sync_mongo = MongoClient(mongo_uri)
        self._db = self._sync_mongo[db_name]
        self._analysis_id: str | None = None
        self._session_usage: dict[str, TokenUsage] = {}

    def set_analysis_id(self, analysis_id: str):
        self._analysis_id = analysis_id

    def get_session_usage(self) -> dict[str, TokenUsage]:
        return dict(self._session_usage)

    def clear_session(self):
        self._session_usage.clear()
        self._analysis_id = None

    def on_llm_end(self, response: LLMResult, **kwargs) -> None:
        input_tokens, output_tokens = self._extract_tokens(response)

        # 尝试从 response 中推断 provider/model 信息
        model_name = self._get_model_name(response)
        provider = self._infer_provider(model_name)
        key = f"{provider}:{model_name}"

        # 累加 session
        if key not in self._session_usage:
            self._session_usage[key] = TokenUsage()
        self._session_usage[key].input_tokens += input_tokens
        self._session_usage[key].output_tokens += output_tokens

        # 写入 MongoDB usage_records
        try:
            self._db.usage_records.insert_one({
                "timestamp": __import__("datetime").datetime.utcnow(),
                "provider": provider,
                "model_name": model_name,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "analysis_id": self._analysis_id,
            })
        except Exception:
            pass  # 不影响分析流程

    def _extract_tokens(self, response: LLMResult) -> tuple[int, int]:
        """从 LLMResult 中提取 input/output tokens。

        优先级：
        1. llm_output['token_usage']
        2. response_metadata 中的 usage 字段
        3. 按字符数估算
        """
        input_tokens, output_tokens = 0, 0

        # 路径 1: llm_output
        if response.llm_output and "token_usage" in response.llm_output:
            usage = response.llm_output["token_usage"]
            if isinstance(usage, dict):
                input_tokens = usage.get("prompt_tokens", 0)
                output_tokens = usage.get("completion_tokens", 0)

        # 路径 2: generations 中的 response_metadata
        if not input_tokens and not output_tokens:
            for gen_list in response.generations:
                for gen in gen_list:
                    meta = getattr(gen, "response_metadata", {}) or {}
                    if "token_usage" in meta:
                        u = meta["token_usage"]
                        input_tokens += u.get("prompt_tokens", 0) or u.get("input_tokens", 0) or 0
                        output_tokens += u.get("completion_tokens", 0) or u.get("output_tokens", 0) or 0
                    elif "usage" in meta:
                        u = meta["usage"]
                        input_tokens += u.get("prompt_tokens", 0) or u.get("input_tokens", 0) or 0
                        output_tokens += u.get("completion_tokens", 0) or u.get("output_tokens", 0) or 0

        # 路径 3: 按字符数估算
        if not input_tokens:
            total_text = ""
            for gen_list in response.generations:
                for gen in gen_list:
                    total_text += gen.text if hasattr(gen, "text") else str(gen.message.content if hasattr(gen, "message") else "")
            input_tokens = max(1, len(total_text) // 2)

        return input_tokens, output_tokens

    def _get_model_name(self, response: LLMResult) -> str:
        """从 LLMResult 中推断模型名称"""
        if response.llm_output and "model_name" in response.llm_output:
            return response.llm_output["model_name"]
        for gen_list in response.generations:
            for gen in gen_list:
                meta = getattr(gen, "response_metadata", {}) or {}
                if "model_name" in meta:
                    return meta["model_name"]
                if "model" in meta:
                    return meta["model"]
        return "unknown"

    def _infer_provider(self, model_name: str) -> str:
        """从模型名推断 provider"""
        if "deepseek" in model_name.lower():
            return "deepseek"
        if "qwen" in model_name.lower() or "dashscope" in model_name.lower():
            return "qwen"
        if "gpt" in model_name.lower():
            return "openai"
        if "gemini" in model_name.lower():
            return "google"
        if "claude" in model_name.lower():
            return "anthropic"
        if "glm" in model_name.lower():
            return "glm"
        return "unknown"
