"""⑧ quality_gate：纯规则质量门，决定是否触发 deep_review 深度审查。零 LLM 成本。

触发条件（任一命中）：
  1. 任一维度 critical_error=True（致命错误）
  2. 维度分极差 max-min > SCORE_SPREAD_THRESHOLD（维度间严重分歧）
  3. 综合分落在决策敏感带 [55, 75]（差几分决定过/不过）
  4. 证据 depth_signals.hallucination_risk=True（疑似编造）
"""
from app.core.config import settings
from app.llm.graphs.scoring_config import DIMENSION_KEYS, border_zone


async def quality_gate_node(state: dict) -> dict:
    if not settings.SCORE_DEEP_REVIEW_ENABLED:
        return {"needs_review": False, "gate_reason": ""}

    dims = state.get("dimension_scores") or {}
    agg = state.get("aggregate") or {}
    total = float(agg.get("total_score") or 0)
    scores = [int((dims.get(k) or {}).get("score", 60)) for k in DIMENSION_KEYS]
    evidence = state.get("evidence") or {}
    depth = evidence.get("depth_signals") or {}

    reasons = []
    if any((dims.get(k) or {}).get("critical_error") for k in DIMENSION_KEYS):
        reasons.append("存在致命错误维度")
    if scores:
        spread = max(scores) - min(scores)
        if spread > settings.SCORE_SPREAD_THRESHOLD:
            reasons.append(f"维度分极差 {spread} 超阈值")
    lo, hi = border_zone()
    if lo <= total <= hi:
        reasons.append(f"综合分 {total} 落在决策敏感带[{lo},{hi}]")
    if depth.get("hallucination_risk"):
        reasons.append("证据疑似编造，需深度核验")

    return {"needs_review": bool(reasons), "gate_reason": "；".join(reasons)}