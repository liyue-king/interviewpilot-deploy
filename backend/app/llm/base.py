"""
LLM 抽象层 —— 基于 LangChain 的 provider 工厂
统一驱动 DeepSeek / OpenAI / Ollama，切换零成本。

DeepSeek 本身是 OpenAI 兼容接口，直接用 langchain-openai 的 ChatOpenAI 即可，
无需任何中间件。以后想换 GPT-4o / Claude / 本地 Ollama，只改配置或入参。
"""
from typing import Optional

from langchain_openai import ChatOpenAI

from app.core.config import settings


def get_chat_model(
    provider: Optional[str] = None,
    *,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    **kwargs,
) -> ChatOpenAI:
    """返回配置好的 LangChain ChatModel 实例。

    provider 优先级：入参 > 配置 LLM_PROVIDER > "deepseek"。
    """
    provider = (provider or getattr(settings, "LLM_PROVIDER", None) or "deepseek").lower()

    if provider == "openai":
        return ChatOpenAI(
            model=getattr(settings, "OPENAI_MODEL", "gpt-4o"),
            api_key=settings.OPENAI_API_KEY,
            base_url=getattr(settings, "OPENAI_BASE_URL", None),
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

    if provider == "ollama":
        return ChatOpenAI(
            model=settings.OLLAMA_MODEL,
            api_key="ollama",
            base_url=settings.OLLAMA_BASE_URL.rstrip("/") + "/v1",
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

    # 默认 deepseek（OpenAI 兼容）
    return ChatOpenAI(
        model=settings.DEEPSEEK_MODEL,
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        temperature=temperature,
        max_tokens=max_tokens,
        **kwargs,
    )


def get_structured_model(
    schema,
    *,
    provider: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    **kwargs,
):
    """返回 with_structured_output(schema, method="function_calling") 后的 Runnable。
    当主 provider 是 deepseek 且 Qwen 已配置时，自动附加 Qwen 作为回退：
    DeepSeek 抛异常 → 自动重试 Qwen。
    """
    provider = (provider or getattr(settings, "LLM_PROVIDER", None) or "deepseek").lower()
    primary = get_chat_model(provider, temperature=temperature, max_tokens=max_tokens, **kwargs)
    primary_s = primary.with_structured_output(schema, method="function_calling")

    # DeepSeek 不稳定时自动回退 Qwen
    if provider == "deepseek" and settings.QWEN_API_KEY:
        fallback = ChatOpenAI(
            model=settings.QWEN_MODEL,
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_BASE_URL,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        fallback_s = fallback.with_structured_output(schema, method="function_calling")
        return primary_s.with_fallbacks([fallback_s])

    return primary_s
