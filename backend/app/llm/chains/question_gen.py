"""
出题 Chain —— 替代 Dify 出题工作流
直接吐结构化 QuestionSchema，不再手工解析 JSON、不再清洗 <think> 标签。
"""
from typing import Optional

from app.llm.base import get_structured_model
from app.llm.prompts import QUESTION_PROMPT
from app.llm.schemas import QuestionSchema


class QuestionGenChain:
    def __init__(self, provider: Optional[str] = None):
        self.structured = get_structured_model(
            QuestionSchema, provider=provider, temperature=0.8
        )

    async def generate(
        self,
        *,
        position: str,
        difficulty: str,
        style: str,
        round_number: int,
        exclude_ids: str = "",
        category: str = "",
    ) -> dict:
        exclude_hint = f"已出题目（请勿重复）：{exclude_ids}\n" if exclude_ids else ""
        category_hint = f"限定考查知识点：{category}\n" if category else ""

        chain = QUESTION_PROMPT | self.structured
        result = await chain.ainvoke(
            {
                "position": position,
                "difficulty": difficulty,
                "style": style,
                "round_number": round_number,
                "exclude_hint": exclude_hint,
                "category_hint": category_hint,
            }
        )
        data = result.model_dump()
        if not data.get("question"):
            raise ValueError("出题 Chain 未返回有效题目")
        return data
