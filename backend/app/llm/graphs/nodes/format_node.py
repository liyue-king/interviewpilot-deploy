"""⑩ format_output：组装最终 dict，兼容 ScoringChain._normalize 输出 + 审计扩展字段。

业务层（resume_interview.handle_answer）只读 total_score/scores/feedback/follow_up_question，
扩展字段（weak_points/dimension_rationales/evidence/review_result/latency_ms）供报告与复盘。
"""
import time

from app.core.config import settings
from app.llm.graphs.scoring_config import (
    DIMENSION_KEYS,
    clamp,
    collect_weak_points,
    resolve_weights,
    rule_feedback,
    rule_followup,
)


async def format_node(state: dict) -> dict:
    dims = state.get("dimension_scores") or {}
    agg = state.get("aggregate") or {}
    review = state.get("review_result") or {}
    weights = state.get("weights") or resolve_weights(state.get("position") or "")

    # 最终维度分 = 维度 agent 分数 + 深度审查修正
    scores = {}
    for k in DIMENSION_KEYS:
        d = dims.get(k) or {}
        base = int(clamp(d.get("score", 60)))
        if k in (review.get("revised_scores") or {}):
            base = int(clamp(review["revised_scores"][k]))
        scores[k] = base

    # 用最终维度分重算加权 total（深度审查可能改动维度分）
    wsum = sum(weights.get(k, 0) for k in DIMENSION_KEYS) or 1.0
    total = clamp(round(sum(weights.get(k, 0) * scores[k] for k in DIMENSION_KEYS) / wsum, 1))

    # 最终决策：与业务层区间一致
    pass_s = settings.INTERVIEW_PASS_SCORE
    fail_s = settings.INTERVIEW_FAIL_SCORE
    next_action = 0 if (fail_s <= total < pass_s) else 1

    feedback = (agg.get("feedback") or "").strip()
    follow_up = (agg.get("follow_up_question") or "").strip() if next_action == 0 else ""
    if next_action == 0 and not follow_up:
        follow_up = rule_followup(dims)
    if not feedback:
        feedback = rule_feedback(dims, scores, total)

    # 深度审查改变了分数时，追加一句审查结论到 feedback
    if review.get("revised_scores"):
        note = (review.get("review_notes") or "").strip()
        if note:
            feedback = f"{feedback}（深度审查：{note}）"

    st = state.get("started_at")
    latency = int((time.monotonic() - st) * 1000) if st else 0

    final = {
        # ── 兼容现有业务层 ──
        "next_action": next_action,
        "follow_up_question": follow_up,
        "scores": scores,
        "total_score": total,
        "feedback": feedback,
        # ── 审计 / 可解释扩展字段 ──
        "weak_points": collect_weak_points(dims, state.get("evidence") or {}),
        "dimension_rationales": {k: (dims.get(k) or {}).get("rationale", "") for k in DIMENSION_KEYS},
        "evidence": state.get("evidence") or {},
        "review_result": review or None,
        "anchor_used": bool(state.get("anchor_docs")),
        "latency_ms": latency,
    }
    return {"final": final}