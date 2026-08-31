"""HR 出题 Chain —— 基于公司介绍生成 6 道五维度 HR 面试题"""
from typing import Optional

from app.core.config import settings
from app.llm.base import get_structured_model
from app.llm.prompts import HR_QUESTION_PROMPT
from app.llm.schemas import HRQuestionListSchema


_HR_DIMENSIONS = {"motivation", "teamwork", "culture_fit", "resilience", "career_planning"}


class HRQuestionsChain:
    def __init__(self, provider: Optional[str] = None):
        self.structured = get_structured_model(
            HRQuestionListSchema, provider=provider, temperature=0.6
        )

    async def extract(
        self,
        *,
        company_intro: str,
        difficulty: str,
        count: Optional[int] = None,
        resume_summary: str = "",
    ) -> dict:
        count = count or settings.HR_QUESTION_COUNT
        resume_hint = (
            f"【候选人简历摘要（可结合其经历出题）】\n{resume_summary[:1500]}\n"
            if resume_summary and resume_summary.strip()
            else ""
        )
        chain = HR_QUESTION_PROMPT | self.structured
        result = await chain.ainvoke(
            {
                "company_intro": company_intro,
                "resume_hint": resume_hint,
                "difficulty": difficulty,
                "count": count,
            }
        )
        questions = [q.model_dump() for q in result.questions if q.question]
        if not questions:
            raise ValueError("LLM 未能生成有效 HR 面试题")

        # 五维度覆盖性兜底：把非标准维度的题改成缺失维度
        seen_dims = {q.get("dimension") for q in questions}
        missing = _HR_DIMENSIONS - seen_dims
        if missing:
            for q in questions:
                if q.get("dimension") not in _HR_DIMENSIONS:
                    q["dimension"] = missing.pop()
                    if not missing:
                        break

        return {"questions": questions[:count]}
