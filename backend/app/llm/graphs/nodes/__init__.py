"""评分图节点集合。

preprocess → evidence_extract → (4 维并行) → synthesize → quality_gate → deep_review → format_output
每个节点是 async 函数，接收/返回 ScoringState 的部分字段（LangGraph 自动合并）。
"""
from app.llm.graphs.nodes.preprocess import preprocess_node
from app.llm.graphs.nodes.evidence import evidence_node
from app.llm.graphs.nodes.dimension_nodes import make_dimension_node
from app.llm.graphs.nodes.synthesize import synthesize_node
from app.llm.graphs.nodes.quality_gate import quality_gate_node
from app.llm.graphs.nodes.deep_review import deep_review_node
from app.llm.graphs.nodes.format_node import format_node

__all__ = [
    "preprocess_node",
    "evidence_node",
    "make_dimension_node",
    "synthesize_node",
    "quality_gate_node",
    "deep_review_node",
    "format_node",
]