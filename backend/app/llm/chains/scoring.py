"""
评分 Chain —— 替代 Dify 评分工作流
结构化四维评分 + next_action 决策，结果天然可靠，无需正则清洗。
"""
import re
from typing import Optional

from app.llm.base import get_structured_model
from app.llm.prompts import SCORING_PROMPT
from app.llm.schemas import ScoringSchema


class ScoringChain:
    def __init__(self, provider: Optional[str] = None):
        self.structured = get_structured_model(
            ScoringSchema, provider=provider, temperature=0.4
        )

    async def score(
        self,
        *,
        position: str,
        question: str,
        reference_answer: str,
        user_answer: str,
        round_number: int,
        total_rounds: int = 10,
        follow_up_count: int = 0,
    ) -> dict:
        chain = SCORING_PROMPT | self.structured
        result = await chain.ainvoke(
            {
                "position": position,
                "question": question,
                "reference_answer": reference_answer,
                "user_answer": user_answer,
                "round_number": round_number,
                "total_rounds": total_rounds,
                "follow_up_count": follow_up_count,
            }
        )
        return self._normalize(result)

    @staticmethod
    def _normalize(result: ScoringSchema) -> dict:
        next_action = int(result.next_action) if result.next_action else 1
        if next_action not in (0, 1):
            next_action = 1

        raw = result.scores.model_dump() if result.scores else {}
        if not raw:
            raw = {"technical": 60, "completeness": 60, "expression": 60, "practical": 60}

        # 检测 1-5 分制（Dify/旧模型习惯）→ 自动归一化到百分制
        if all(v <= 5 for v in raw.values()):
            raw = {k: int(v * 20) for k, v in raw.items()}

        # 钳制到 [0, 100]
        scores = {k: max(0, min(100, int(v))) for k, v in raw.items()}

        total = result.total_score
        if not total:
            total = round(sum(scores.values()) / len(scores), 2)
        # total 若是 1-5 分制 → 放大
        if 0 < total <= 5 and any(v > 5 for v in scores.values()):
            total = round(sum(scores.values()) / len(scores), 2)
        total = max(0, min(100, float(total)))

        follow_up = re.sub(
            r"<think>.*?</think>", "", result.follow_up_question or "", flags=re.DOTALL
        ).strip()

        return {
            "next_action": next_action,
            "follow_up_question": follow_up,
            "scores": scores,
            "total_score": total,
            "feedback": result.feedback or "",
        }
