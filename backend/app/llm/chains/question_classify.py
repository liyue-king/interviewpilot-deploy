"""
题目批量分类 Chain —— 为历史题目补充 question_type / tags（ES 语义复用回填用）

一次调用处理一批题目，输出与输入顺序对齐的分类结果。
"""
from typing import Optional

from app.llm.base import get_structured_model
from app.llm.prompts import QUESTION_CLASSIFY_PROMPT
from app.llm.schemas import QuestionClassifyListSchema


class QuestionClassifyChain:
    def __init__(self, provider: Optional[str] = None):
        self.structured = get_structured_model(
            QuestionClassifyListSchema, provider=provider, temperature=0.2
        )

    async def classify(self, stems: list[str]) -> list[dict]:
        """对一批题目正文分类。返回 [{stem, question_type, tags}]，顺序与输入对齐。"""
        if not stems:
            return []
        # 编号便于 LLM 对齐，但仍以 stem 回填
        lines = [f"{i + 1}. {s}" for i, s in enumerate(stems)]
        questions_block = "\n".join(lines)
        chain = QUESTION_CLASSIFY_PROMPT | self.structured
        result = await chain.ainvoke({"questions_block": questions_block})
        data = result.model_dump()
        items = data.get("items", [])

        # 按 stem 对齐，缺失项兜底为 generic
        by_stem = {it.get("stem"): it for it in items if it.get("stem")}
        out = []
        for s in stems:
            it = by_stem.get(s)
            if it:
                out.append({
                    "stem": s,
                    "question_type": it.get("question_type") or "generic",
                    "tags": it.get("tags") or [],
                })
            else:
                out.append({"stem": s, "question_type": "generic", "tags": []})
        return out
