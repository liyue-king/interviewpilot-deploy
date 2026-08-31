"""② evidence_extract：把自由文本答案结构化为客观证据（不打分、不评价）。

这是多维评分的地基：维度 agent 基于抽取好的证据作答，大幅提升维度独立性、去光环效应。
失败 → 空证据结构，图照常评分（退化为维度 agent 直接读原文）。
"""
import json

from app.llm.base import get_structured_model
from app.llm.prompts import EVIDENCE_EXTRACT_PROMPT
from app.llm.schemas import EvidenceSchema

_EMPTY_EVIDENCE = {
    "claims": [], "hit_points": [], "missed_points": [],
    "vague_statements": [], "contradictions": [],
    "depth_signals": {}, "summary": "",
}


async def evidence_node(state: dict) -> dict:
    try:
        chain = EVIDENCE_EXTRACT_PROMPT | get_structured_model(EvidenceSchema, temperature=0.1)
        res = await chain.ainvoke({
            "question": state.get("question") or "",
            "reference_answer": (state.get("reference_answer") or "").strip() or "（无参考答案）",
            "user_answer": state.get("cleaned_answer") or state.get("user_answer") or "",
        })
        ev = res.model_dump()
        if not isinstance(ev.get("depth_signals"), dict):
            ev["depth_signals"] = {}
        return {"evidence": ev}
    except Exception as e:
        print(f"[证据抽取] 失败，降级空证据: {e}")
        return {"evidence": dict(_EMPTY_EVIDENCE)}


def evidence_to_text(state: dict) -> str:
    """把 state 里的 evidence 序列化成维度 prompt 用的 JSON 文本。"""
    ev = state.get("evidence") or {}
    if not ev:
        return "（无结构化证据）"
    return json.dumps(ev, ensure_ascii=False)