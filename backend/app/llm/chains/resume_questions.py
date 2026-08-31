"""
简历出题 Chain —— 分析简历并提取针对性面试题（含参考答案与推断岗位）
一次调用完成"简历分析 + 出题"，替代原先 Dify 的固定题库出题方式。
"""
from typing import Optional

from app.core.config import settings
from app.llm.base import get_structured_model
from app.llm.prompts import RESUME_QUESTION_PROMPT
from app.llm.schemas import ResumeQuestionListSchema

# 简历全文过长时截断，避免超 token
MAX_RESUME_CHARS = 8000


class ResumeQuestionsChain:
    def __init__(self, provider: Optional[str] = None):
        self.structured = get_structured_model(
            ResumeQuestionListSchema, provider=provider, temperature=0.6
        )

    async def extract(
        self,
        *,
        resume_text: str,
        difficulty: str,
        count: Optional[int] = None,
    ) -> dict:
        count = count or settings.RESUME_QUESTION_COUNT
        text = (resume_text or "").strip()[:MAX_RESUME_CHARS]
        if len(text) < 20:
            raise ValueError("简历内容过少，无法提取面试题")

        chain = RESUME_QUESTION_PROMPT | self.structured
        result = await chain.ainvoke(
            {
                "resume_text": text,
                "difficulty": difficulty,
                "count": count,
            }
        )
        data = result.model_dump()
        questions = [q for q in data.get("questions", []) if q.get("question")]
        if not questions:
            raise ValueError("LLM 未能从简历中提取到有效面试题")
        # 透传 question_type / tags（缺失给默认值，保证下游 ES 写入/检索字段完整）
        for q in questions:
            q.setdefault("question_type", "generic")
            q.setdefault("tags", [])
            if not isinstance(q.get("tags"), list):
                q["tags"] = []
        return {
            "position": data.get("position") or "通用技术岗位",
            "questions": questions[:count],
        }
