"""① preprocess：清洗答案 + 解析岗位权重 + best-effort 检索评分锚点（RAG grounding）。"""
import re
import time

from app.core.config import settings
from app.llm.graphs.scoring_config import resolve_weights

_THINK_RE = re.compile(r"<\s*think[^>]*>.*?<\s*/\s*think[^>]*>", re.DOTALL | re.IGNORECASE)
_ANSWER_CAP = 4000


async def preprocess_node(state: dict) -> dict:
    raw = state.get("user_answer") or ""
    cleaned = _THINK_RE.sub("", raw)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > _ANSWER_CAP:
        cleaned = cleaned[:_ANSWER_CAP]

    position = (state.get("position") or "").strip()
    weights = resolve_weights(position)

    anchors = []
    if settings.SCORE_RAG_ANCHOR_ENABLED:
        anchors = await _fetch_anchors(state, position)

    return {
        "cleaned_answer": cleaned,
        "weights": weights,
        "anchor_docs": anchors,
        "started_at": state.get("started_at") or time.monotonic(),
    }


async def _fetch_anchors(state: dict, position: str) -> list:
    """best-effort：用「岗位 + 题目」检索同岗位高分相似题作技术正确性比对基准。
    ES/embedding 异常或不可达 → 返回空，图照常评分（降级不阻塞）。"""
    try:
        from app.services.question_search import question_search_service

        q = (state.get("question") or "").strip()
        if not q:
            return []
        hits = await question_search_service.search_similar(
            query_text=f"{position} {q}" if position else q,
            position=position or None,
            question_type="generic",
            top_k=settings.SCORE_ANCHOR_TOP_K,
        )
        return [
            {
                "stem": h.get("stem"),
                "reference_answer": h.get("reference_answer"),
                "category": h.get("category"),
                "cosine_sim": h.get("cosine_sim"),
            }
            for h in (hits or [])
        ]
    except Exception as e:
        print(f"[评分锚点] 检索失败，降级空锚点: {e}")
        return []