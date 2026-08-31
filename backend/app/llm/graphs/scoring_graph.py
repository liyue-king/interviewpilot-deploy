"""评分图构建与编译（单例，进程内复用）。

图结构：
    START → preprocess → evidence_extract
          → (technical | completeness | expression | practical)  [fan-out 并行]
          → synthesize → quality_gate
          → (条件边) needs_review ? deep_review : 直接
          → format_output → END

四个维度节点各写 dimension_scores 的不同 key，`operator.or_` reducer 合并，无覆盖冲突。
"""
from langgraph.graph import END, START, StateGraph

from app.llm.graphs.nodes import (
    deep_review_node,
    evidence_node,
    format_node,
    make_dimension_node,
    preprocess_node,
    quality_gate_node,
    synthesize_node,
)
from app.llm.graphs.scoring_config import DIMENSION_KEYS
from app.llm.graphs.scoring_state import ScoringState

_compiled = None


def _route_after_gate(state: dict) -> str:
    return "review" if state.get("needs_review") else "ok"


def build_scoring_graph():
    g = StateGraph(ScoringState)

    g.add_node("preprocess", preprocess_node)
    g.add_node("evidence_extract", evidence_node)
    for dim in DIMENSION_KEYS:
        g.add_node(dim, make_dimension_node(dim))
    g.add_node("synthesize", synthesize_node)
    g.add_node("quality_gate", quality_gate_node)
    g.add_node("deep_review", deep_review_node)
    g.add_node("format_output", format_node)

    g.add_edge(START, "preprocess")
    g.add_edge("preprocess", "evidence_extract")
    for dim in DIMENSION_KEYS:
        g.add_edge("evidence_extract", dim)   # fan-out
        g.add_edge(dim, "synthesize")         # fan-in
    g.add_edge("synthesize", "quality_gate")
    g.add_conditional_edges(
        "quality_gate",
        _route_after_gate,
        {"review": "deep_review", "ok": "format_output"},
    )
    g.add_edge("deep_review", "format_output")
    g.add_edge("format_output", END)
    return g.compile()


def get_scoring_graph():
    """懒加载单例，避免重复编译。"""
    global _compiled
    if _compiled is None:
        _compiled = build_scoring_graph()
    return _compiled