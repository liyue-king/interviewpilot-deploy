"""⑦ synthesize：岗位权重加权 → total_score + 确定性决策 + feedback 生成。

决策区间与业务层（resume_interview.handle_answer）保持一致，双保险：
    total <  PASS  且 total >= FAIL  → next_action=0（追问）
    其余                              → next_action=1
feedback 优先 LLM 生成（可配置降级），失败/关闭则纯规则拼接维度 rationale。
"""
from app.core.config import settings
from app.llm.base import get_structured_model
from app.llm.graphs.scoring_config import (
    DIMENSION_KEYS,
    clamp,
    fmt_dimension_summary,
    resolve_weights,
    rule_feedback,
    rule_followup,
)
from app.llm.prompts import SYNTHESIZE_PROMPT
from app.llm.schemas import SynthesizeOutputSchema


async def synthesize_node(state: dict) -> dict:
    dims = state.get("dimension_scores") or {}
    weights = state.get("weights") or resolve_weights(state.get("position") or "")
    position = (state.get("position") or "技术").strip()

    # 补齐缺失维度（节点级失败已给中性分，这里再保险一次）
    for k in DIMENSION_KEYS:
        if not isinstance(dims.get(k), dict):
            dims[k] = {"score": 60, "rationale": "缺失", "hit_points": [], "miss_points": [],
                       "critical_error": False, "suggestion": ""}
    scores = {k: int(clamp((dims[k] or {}).get("score", 60))) for k in DIMENSION_KEYS}

    wsum = sum(weights.get(k, 0) for k in DIMENSION_KEYS) or 1.0
    total = clamp(round(sum(weights.get(k, 0) * scores[k] for k in DIMENSION_KEYS) / wsum, 1))

    pass_s = settings.INTERVIEW_PASS_SCORE
    fail_s = settings.INTERVIEW_FAIL_SCORE
    need_follow = fail_s <= total < pass_s
    next_action = 0 if need_follow else 1

    dim_summary = fmt_dimension_summary(dims, scores, total)
    feedback, follow_up = "", ""

    if settings.SYNTHESIZE_LLM:
        try:
            chain = SYNTHESIZE_PROMPT | get_structured_model(SynthesizeOutputSchema, temperature=0.3)
            res = await chain.ainvoke({
                "position": position,
                "question": state.get("question") or "",
                "dimension_summary": dim_summary,
                "total_score": str(total),
                "need_followup": "是" if need_follow else "否",
            })
            feedback = (res.feedback or "").strip()
            follow_up = (res.follow_up_question or "").strip() if need_follow else ""
        except Exception as e:
            print(f"[汇总] feedback 生成失败，降级规则拼接: {e}")

    if not feedback:
        feedback = rule_feedback(dims, scores, total)
    if need_follow and not follow_up:
        follow_up = rule_followup(dims)

    return {"aggregate": {
        "scores": scores,
        "total_score": total,
        "next_action": next_action,
        "feedback": feedback,
        "follow_up_question": follow_up,
    }}