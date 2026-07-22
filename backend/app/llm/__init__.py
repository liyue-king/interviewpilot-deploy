"""
LangChain LLM 抽象层包
统一封装出题 / 评分 / 对话的 Chain 与 provider 工厂，替代 Dify 工作流。
"""
from app.llm.base import get_chat_model
from app.llm.schemas import (
    QuestionSchema,
    ScoringSchema,
    ScoreDimensions,
    FollowUpSchema,
)
from app.llm.prompts import QUESTION_PROMPT, SCORING_PROMPT

__all__ = [
    "get_chat_model",
    "QuestionSchema",
    "ScoringSchema",
    "ScoreDimensions",
    "FollowUpSchema",
    "QUESTION_PROMPT",
    "SCORING_PROMPT",
]
