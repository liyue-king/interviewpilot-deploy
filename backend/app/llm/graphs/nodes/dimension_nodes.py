"""③④⑤⑥ 四个维度 subagent（工厂函数生成）。

每个维度 = 独立 prompt + 独立 schema + 独立调用，互不感知 → 维度天然隔离。
- technical / completeness：注入参考答案 + 检索锚点（作比对基准）
- expression / practical：故意不喂参考答案，避免表达分被内容正确性带偏

单维度失败不阻塞整体：给中性分 60 + 标记，synthesize 会按权重纳入。
"""
import json

from app.llm.base import get_structured_model
from app.llm.graphs.scoring_config import DIMENSION_PROMPT_MAP, _REF_DIMS, fmt_anchors
from app.llm.schemas import DimensionResultSchema

_NEUTRAL = {
    "score": 60, "rationale": "评分节点异常，按中性分处理",
    "hit_points": [], "miss_points": [], "critical_error": False, "suggestion": "",
}


def make_dimension_node(dim: str):
    """返回维度节点协程。每个维度在图构建时各实例化一个结构化模型。"""
    prompt = DIMENSION_PROMPT_MAP[dim]
    model = get_structured_model(DimensionResultSchema, temperature=0.2)

    async def node(state: dict) -> dict:
        evidence = state.get("evidence") or {}
        cleaned = state.get("cleaned_answer") or state.get("user_answer") or ""
        inputs = {
            "question": state.get("question") or "",
            "evidence": json.dumps(evidence, ensure_ascii=False),
            "user_answer": cleaned,
        }
        if dim == "technical":
            inputs["position"] = state.get("position") or "技术"
        if dim in _REF_DIMS:
            inputs["reference_answer"] = (state.get("reference_answer") or "").strip() or "（无参考答案）"
            inputs["anchor_block"] = fmt_anchors(state.get("anchor_docs") or [])
        try:
            res = await (prompt | model).ainvoke(inputs)
            return {"dimension_scores": {dim: res.model_dump()}}
        except Exception as e:
            print(f"[评分维度 {dim}] 异常，按中性分处理: {e}")
            return {"dimension_scores": {dim: dict(_NEUTRAL)}}

    node.__name__ = f"dimension_{dim}"
    return node