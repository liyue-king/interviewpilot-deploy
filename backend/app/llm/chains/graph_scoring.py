"""LangGraph 多链评分 —— 对外接口（与 ScoringChain.score 签名/返回完全一致）。

业务层把 scoring 从 ScoringChain 换成 GraphScoringChain 即可，调用参数不变。
内部跑 10 节点评分图（证据抽取→4维并行→加权汇总→质量门→深度审查），
图执行异常时自动降级到旧 ScoringChain 单次调用，永不白屏。
"""
import time
from typing import Optional

from app.llm.chains.scoring import ScoringChain
from app.llm.graphs.scoring_graph import get_scoring_graph


class GraphScoringChain:
    """多链评分入口：接口与 ScoringChain.score() 一致，输出 dict 兼容（含审计扩展字段）。"""

    def __init__(self, provider: Optional[str] = None):
        self.graph = get_scoring_graph()
        self._fallback = ScoringChain(provider=provider)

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
        **extra,
    ) -> dict:
        t0 = time.monotonic()
        try:
            result = await self.graph.ainvoke({
                "position": position,
                "question": question,
                "reference_answer": reference_answer,
                "user_answer": user_answer,
                "round_number": round_number,
                "total_rounds": total_rounds,
                "follow_up_count": follow_up_count,
                "started_at": t0,
            })
            final = result.get("final")
            if not final:
                raise RuntimeError("评分图未产出 final")
            return final
        except Exception as e:
            print(f"[LangGraph评分] 图执行失败，降级单chain: {e}")
            return await self._fallback.score(
                position=position,
                question=question,
                reference_answer=reference_answer,
                user_answer=user_answer,
                round_number=round_number,
                total_rounds=total_rounds,
                follow_up_count=follow_up_count,
            )