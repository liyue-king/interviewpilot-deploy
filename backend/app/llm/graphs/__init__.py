"""LangGraph 多链评分子包。

评分从「单次大 prompt」拆成多次小调用的图：
    preprocess → evidence_extract → 4 维并行 → synthesize → quality_gate → (deep_review) → format_output
对外仅暴露 GraphScoringChain（见 llm/chains/graph_scoring.py），业务层无感切换。
"""