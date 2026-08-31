"""
个性化题目适配 Chain —— 跨用户复用 personalized 题时，基于目标简历重生成参考答案

保留题目结构不变，把原答案中的项目/技术栈/数据替换为目标候选人的实际经历。
"""
from typing import Optional

from app.llm.base import get_structured_model
from app.llm.prompts import PERSONALIZED_ADAPT_PROMPT
from app.llm.schemas import PersonalizedAdaptSchema


class PersonalizedAdaptChain:
    def __init__(self, provider: Optional[str] = None):
        self.structured = get_structured_model(
            PersonalizedAdaptSchema, provider=provider, temperature=0.4
        )

    async def adapt(
        self,
        *,
        question_stem: str,
        original_answer: str,
        target_resume_text: str,
    ) -> str:
        """基于目标简历重生成参考答案。失败时回退原答案，保证不阻塞复用流程。"""
        chain = PERSONALIZED_ADAPT_PROMPT | self.structured
        try:
            result = await chain.ainvoke(
                {
                    "question_stem": question_stem,
                    "original_answer": original_answer or "",
                    "target_resume_text": (target_resume_text or "")[:4000],
                }
            )
            return result.model_dump().get("reference_answer") or original_answer
        except Exception as e:
            print(f"[适配] 个性化题答案重生成失败，回退原答案: {e}")
            return original_answer
