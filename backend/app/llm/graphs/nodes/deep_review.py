"""⑨ deep_review：深度仲裁（deepagent 范式）。

不是重新打分，而是对可疑结果（分歧大/边界分/疑似编造）核验依据：
对照参考答案 + 锚点库 + 证据，找出某维度 agent 是否误判，仅修正有依据的维度。
失败 → 空修正（保持原分），不阻塞输出。
"""
import json

from app.llm.base import get_structured_model
from app.llm.graphs.scoring_config import (
    DIMENSION_KEYS,
    clamp,
    fmt_anchors,
    fmt_dimension_summary,
)
from app.llm.prompts import DEEP_REVIEW_PROMPT
from app.llm.schemas import DeepReviewSchema


async def deep_review_node(state: dict) -> dict:
    dims = state.get("dimension_scores") or {}
    agg = state.get("aggregate") or {}
    try:
        chain = DEEP_REVIEW_PROMPT | get_structured_model(DeepReviewSchema, temperature=0.2)
        res = await chain.ainvoke({
            "gate_reason": state.get("gate_reason") or "",
            "question": state.get("question") or "",
            "reference_answer": (state.get("reference_answer") or "").strip() or "（无参考答案）",
            "anchor_block": fmt_anchors(state.get("anchor_docs") or []),
            "evidence": json.dumps(state.get("evidence") or {}, ensure_ascii=False),
            "user_answer": state.get("cleaned_answer") or state.get("user_answer") or "",
            "dimension_summary": fmt_dimension_summary(dims, agg.get("scores") or {}, agg.get("total_score") or 0),
        })
        revised_raw = res.revised_scores or {}
        revised = {}
        for k, v in revised_raw.items():
            if k in DIMENSION_KEYS:
                revised[k] = int(clamp(v))
        return {"review_result": {
            "revised_scores": revised,
            "review_notes": (res.review_notes or "").strip(),
        }}
    except Exception as e:
        print(f"[深度审查] 失败，保持原分: {e}")
        return {"review_result": {"revised_scores": {}, "review_notes": f"深度审查失败：{e}"}}