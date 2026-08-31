"""评分图 State 定义（LangGraph TypedDict）。

四个维度 subagent 并行 fan-out、fan-in 汇合到 synthesize。
`dimension_scores` 用 `Annotated[dict, operator.or_]` 实现无冲突合并：
每个维度节点只 `return {"dimension_scores": {维度名: {...}}}`，reducer 自动合并，互不覆盖。
"""
from typing import Annotated, TypedDict

import operator


class ScoringState(TypedDict, total=False):
    # ── 输入（业务层传入，兼容 ScoringChain.score 的入参）──
    position: str
    question: str
    reference_answer: str
    user_answer: str
    round_number: int
    total_rounds: int
    follow_up_count: int
    started_at: float  # 链路起始 monotonic 时间戳（算 latency）

    # ── ① preprocess 产出 ──
    cleaned_answer: str  # 清洗后的答案（去思维链标签、压缩空白、截断）
    weights: dict  # 岗位 → 四维权重
    anchor_docs: list  # RAG 检索到的同类高分题 [{stem, reference_answer, ...}]

    # ── ② evidence_extract 产出 ──
    evidence: dict  # EvidenceSchema.model_dump()

    # ── ③④⑤⑥ 维度 subagent 产出（Annotated + operator.or_ fan-in 合并）──
    dimension_scores: Annotated[dict, operator.or_]  # {维度名: DimensionResultSchema dict}

    # ── ⑦ synthesize 产出 ──
    aggregate: dict  # {scores, total_score, next_action, feedback, follow_up_question}

    # ── ⑧ quality_gate 产出 ──
    needs_review: bool
    gate_reason: str

    # ── ⑨ deep_review 产出 ──
    review_result: dict  # {revised_scores, review_notes}

    # ── ⑩ 最终输出 ──
    final: dict  # 兼容 ScoringChain._normalize 输出 + 审计扩展字段