"""评分图共享配置与纯规则辅助函数（无 LLM 调用）。

集中放：维度清单、岗位权重表、各维度 prompt 映射，以及汇总/规则兜底用的文本拼装。
把这些从节点里抽出来，节点只负责「调 LLM + 写 state」，规则逻辑可单测。
"""
from app.core.config import settings
from app.llm.prompts import (
    DEEP_REVIEW_PROMPT,  # noqa: F401  (导出便于节点引用，保持单一来源)
    DIMENSION_COMPLETENESS_PROMPT,
    DIMENSION_EXPRESSION_PROMPT,
    DIMENSION_PRACTICAL_PROMPT,
    DIMENSION_TECHNICAL_PROMPT,
)

# 四维顺序固定，报告雷达图/前端依赖该顺序
DIMENSION_KEYS = ["technical", "completeness", "expression", "practical"]

DIMENSION_LABELS = {
    "technical": "技术正确性",
    "completeness": "回答完整性",
    "expression": "逻辑表达",
    "practical": "实战经验",
}

# 仅这两维需要「参考答案 + 锚点」作比对基准；expression/practical 故意不喂参考答案，避免偏科
_REF_DIMS = ("technical", "completeness")

# 各维度 prompt（expression/practical 的 prompt 不含 reference_answer/anchor_block 占位符）
DIMENSION_PROMPT_MAP = {
    "technical": DIMENSION_TECHNICAL_PROMPT,
    "completeness": DIMENSION_COMPLETENESS_PROMPT,
    "expression": DIMENSION_EXPRESSION_PROMPT,
    "practical": DIMENSION_PRACTICAL_PROMPT,
}

# 岗位 → 四维权重（和为 1，synthesize 加权合成 total_score）
_WEIGHT_PRESETS = {
    "tech": {"technical": 0.40, "completeness": 0.25, "practical": 0.25, "expression": 0.10},
    "fe": {"technical": 0.35, "completeness": 0.25, "practical": 0.25, "expression": 0.15},
    "product": {"technical": 0.30, "completeness": 0.25, "practical": 0.20, "expression": 0.25},
    "default": {"technical": 0.30, "completeness": 0.25, "practical": 0.25, "expression": 0.20},
}
_TECH_KW = ("后端", "backend", "算法", "架构", "服务端", "java", "go", "python 开发", "大数据")
_FE_KW = ("前端", "frontend", "测试", "运维", "qa", "devops", "web", "小程序")
_PRODUCT_KW = ("产品", "运营", "数据", "pm", "数据分析师")


def resolve_weights(position: str) -> dict:
    """按岗位关键词返回四维权重，未知岗位用默认权重。"""
    p = (position or "").lower()
    if any(k in p for k in _TECH_KW):
        return dict(_WEIGHT_PRESETS["tech"])
    if any(k in p for k in _FE_KW):
        return dict(_WEIGHT_PRESETS["fe"])
    if any(k in p for k in _PRODUCT_KW):
        return dict(_WEIGHT_PRESETS["product"])
    return dict(_WEIGHT_PRESETS["default"])


# ───────────────────────── 文本辅助 ─────────────────────────

def fmt_anchors(anchors: list) -> str:
    """把检索到的锚点题拼成 prompt 用的文本块；空则返回占位。"""
    if not anchors:
        return "（无同类参考）"
    parts = []
    for i, a in enumerate(anchors, 1):
        stem = (a.get("stem") or "").strip()
        ref = (a.get("reference_answer") or "").strip()
        if not stem and not ref:
            continue
        parts.append(f"参考题{i}：{stem}\n  参考答案：{ref}")
    return "\n".join(parts) if parts else "（无同类参考）"


def fmt_dimension_summary(dims: dict, scores: dict, total) -> str:
    """把各维度评分摘要拼成文本块，供 synthesize/deep_review 参考。"""
    lines = []
    for k in DIMENSION_KEYS:
        d = dims.get(k) or {}
        sc = scores.get(k) if scores else d.get("score", 60)
        rationale = (d.get("rationale") or "").strip().replace("\n", " ")
        hit = "；".join(d.get("hit_points") or []) or "（无）"
        miss = "；".join(d.get("miss_points") or []) or "（无）"
        crit = "【致命错误】" if d.get("critical_error") else ""
        lines.append(f"[{DIMENSION_LABELS[k]}] {sc} 分 {crit}\n  依据：{rationale}\n  亮点：{hit}\n  欠缺：{miss}")
    return "\n".join(lines) + f"\n加权综合分：{total}"


def rule_feedback(dims: dict, scores: dict, total) -> str:
    """SYNTHESIZE_LLM 关闭或 LLM 失败时，用规则拼一段评价。"""
    ordered = sorted(DIMENSION_KEYS, key=lambda k: scores.get(k, 60))
    weakest, strongest = ordered[0], ordered[-1]
    w_score, s_score = scores.get(weakest, 60), scores.get(strongest, 60)
    if total >= 85:
        tone = "整体表现优秀，技术扎实、表达清晰。"
    elif total >= 70:
        tone = "整体表现良好，个别知识点仍有提升空间。"
    else:
        tone = "表现偏弱，建议针对薄弱点加强练习。"
    return (
        f"{tone}相对较强：{DIMENSION_LABELS[strongest]}（{s_score}分）；"
        f"相对薄弱：{DIMENSION_LABELS[weakest]}（{w_score}分），建议重点补齐。"
    )


def rule_followup(dims: dict) -> str:
    """追问兜底：取得分最低维度的第一个「欠缺点」生成定向追问。"""
    ordered = sorted(DIMENSION_KEYS, key=lambda k: (dims.get(k) or {}).get("score", 60))
    for k in ordered:
        for miss in (dims.get(k) or {}).get("miss_points") or []:
            miss = (miss or "").strip()
            if miss:
                return f"关于「{miss}」，你能再具体展开讲讲吗？"
    return "你刚才的回答可以再深入一些，能否补充更具体的细节或例子？"


def collect_weak_points(dims: dict, evidence: dict) -> list:
    """从各维度 miss_points + 证据 contradictions 汇总薄弱点（供报告展示），去重限 3 条。"""
    out = []
    for k in DIMENSION_KEYS:
        for miss in (dims.get(k) or {}).get("miss_points") or []:
            m = (miss or "").strip()
            if m and m not in out:
                out.append(m)
    for c in (evidence or {}).get("contradictions") or []:
        m = (c or "").strip()
        if m and m not in out:
            out.append(m)
    return out[:3]


def clamp(v, lo=0, hi=100):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return lo


def border_zone() -> tuple:
    """从 settings 读决策敏感带（用于质量门）。"""
    return settings.SCORE_BORDER_ZONE