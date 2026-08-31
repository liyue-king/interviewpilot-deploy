"""
LLM 结构化输出 schema（Pydantic）
替代原先手工解析 Dify outputs 的 JSON、手工清洗 <think> 标签等脆弱逻辑。
with_structured_output 让模型直接吐可校验的结构，评分/出题结果天然可靠。
"""
from pydantic import BaseModel, Field


class QuestionSchema(BaseModel):
    """出题 Chain 输出"""
    question: str = Field(..., description="面试题目正文")
    category: str = Field(default="通用", description="考查知识点/分类")
    reference_answer: str = Field(default="", description="参考答案或评分要点")
    question_id: str = Field(default="", description="题目唯一ID（可空，动态出题时无）")


class ScoreDimensions(BaseModel):
    """四维评分，0-100 整数"""
    technical: int = Field(default=60, ge=0, le=100, description="技术正确性")
    completeness: int = Field(default=60, ge=0, le=100, description="回答完整性")
    expression: int = Field(default=60, ge=0, le=100, description="逻辑与表达")
    practical: int = Field(default=60, ge=0, le=100, description="实战/经验")


class ScoringSchema(BaseModel):
    """评分 Chain 输出"""
    next_action: int = Field(
        default=1,
        description="0=需要追问（回答不充分），1=回答合格可继续",
    )
    follow_up_question: str = Field(
        default="", description="next_action=0 时的追问内容"
    )
    scores: ScoreDimensions = Field(
        default_factory=ScoreDimensions, description="四维评分 0-100"
    )
    total_score: float = Field(
        default=0.0, description="综合分 0-100；为 0 时由四维均值回填"
    )
    feedback: str = Field(default="", description="总体评价（100字以内）")


class FollowUpSchema(BaseModel):
    """追问 Chain 输出（独立追问时使用）"""
    question: str = Field(..., description="具体的追问内容")


class ResumeQuestionItem(BaseModel):
    """从简历中提取的单道面试题"""
    question: str = Field(..., description="面试题目正文")
    category: str = Field(default="通用", description="考查知识点/技能领域")
    reference_answer: str = Field(..., description="参考答案或评分要点（150字以内）")
    question_type: str = Field(
        default="generic",
        description="题型分类：generic=通用技术题（可跨用户直接复用题+答案）/ personalized=个性化题（含简历特定经历，仅复用题目、答案需重新生成）",
    )
    tags: list[str] = Field(default_factory=list, description="3-6 个技术标签，如 ['Java','Spring','MySQL']")


class ResumeQuestionListSchema(BaseModel):
    """简历分析 + 出题 Chain 输出"""
    position: str = Field(..., description="根据简历推断的目标岗位，如「后端工程师」")
    questions: list[ResumeQuestionItem] = Field(
        ..., description="从简历内容中提取的面试题列表"
    )


# ========== 人事面试（HR面试）Schema ==========


class CompanyIntroSchema(BaseModel):
    """公司介绍 Chain 输出"""
    company_name: str = Field(..., description="公司名称")
    intro_text: str = Field(..., description="公司介绍正文，500-800 字")
    key_points: list[str] = Field(default_factory=list, description="2-4 条核心要点")


class HRQuestionItem(BaseModel):
    """HR 面试单题"""
    dimension: str = Field(
        ...,
        description="考查维度：motivation/teamwork/culture_fit/resilience/career_planning",
    )
    question: str = Field(..., description="HR 面试题正文")
    reference_answer: str = Field(..., description="参考答案要点（150 字内）")


class HRQuestionListSchema(BaseModel):
    """HR 出题 Chain 输出"""
    questions: list[HRQuestionItem] = Field(..., description="HR 面试题列表")


class HRScoreDimensions(BaseModel):
    """HR 五维评分，0-100 整数"""
    motivation: int = Field(default=60, ge=0, le=100, description="求职动机")
    teamwork: int = Field(default=60, ge=0, le=100, description="团队协作")
    culture_fit: int = Field(default=60, ge=0, le=100, description="文化契合")
    resilience: int = Field(default=60, ge=0, le=100, description="压力应对")
    career_planning: int = Field(default=60, ge=0, le=100, description="职业规划")


class HRScoringSchema(BaseModel):
    """HR 评分 Chain 输出"""
    next_action: int = Field(default=1, description="0=需要追问 1=回答合格")
    follow_up_question: str = Field(default="", description="追问内容")
    scores: HRScoreDimensions = Field(default_factory=HRScoreDimensions, description="五维评分 0-100")
    total_score: float = Field(default=0.0, description="综合分 0-100；为 0 时由五维均值回填")
    feedback: str = Field(default="", description="总体评价（100 字以内）")


# ========== 题目分类 / 个性化适配 Schema（ES 语义复用） ==========


class QuestionClassifyItem(BaseModel):
    """单题分类结果（批量分类用，历史题目回填）"""
    stem: str = Field(..., description="原题正文（与输入一致，用于回填对齐）")
    question_type: str = Field(default="generic", description="generic / personalized")
    tags: list[str] = Field(default_factory=list, description="3-6 个技术标签")


class QuestionClassifyListSchema(BaseModel):
    """批量题目分类 Chain 输出"""
    items: list[QuestionClassifyItem] = Field(..., description="分类结果，顺序与输入一致")


class PersonalizedAdaptSchema(BaseModel):
    """个性化题目适配 Chain 输出：基于目标简历重生成参考答案"""
    reference_answer: str = Field(..., description="适配目标简历后的参考答案要点（150 字以内）")


# ========== LangGraph 多链评分 Schema ==========
# 评分图拆成多次小调用：证据抽取 → 维度独立评分 → 加权汇总 → 深度审查。
# 每个 schema 只描述一次调用的输出，维度间相互隔离，避免单次大 prompt 的光环效应。


class DepthSignals(BaseModel):
    """答案深度信号（客观标记，供质量门与维度 agent 参考）"""
    has_example: bool = Field(default=False, description="是否给出具体例子/项目实例")
    has_quantified_data: bool = Field(default=False, description="是否有量化数据/数字")
    mentions_tradeoffs: bool = Field(default=False, description="是否提到权衡取舍")
    mentions_root_cause: bool = Field(default=False, description="是否分析到根本原因")
    code_or_diagram: bool = Field(default=False, description="是否给出代码/伪代码/图")
    hallucination_risk: bool = Field(default=False, description="是否存在疑似编造/夸大痕迹")


class EvidenceSchema(BaseModel):
    """证据抽取节点输出：把自由文本答案结构化为客观证据（不打分、不评价）"""
    claims: list[str] = Field(default_factory=list, description="答案中的关键断言/知识点，逐条列出，保留原话")
    hit_points: list[str] = Field(default_factory=list, description="覆盖到的参考答案要点")
    missed_points: list[str] = Field(default_factory=list, description="参考答案中被遗漏的要点")
    vague_statements: list[str] = Field(default_factory=list, description="模糊/含糊/逃避式表述")
    contradictions: list[str] = Field(default_factory=list, description="自相矛盾之处")
    depth_signals: DepthSignals = Field(default_factory=DepthSignals, description="深度信号标记")
    summary: str = Field(default="", description="答案 100 字摘要")


class DimensionResultSchema(BaseModel):
    """单个维度 subagent 输出（四维各调用一次，互不感知）"""
    score: int = Field(..., ge=0, le=100, description="该维度 0-100 分")
    rationale: str = Field(default="", description="评分依据，必须引用候选人答案中的原句")
    hit_points: list[str] = Field(default_factory=list, description="答到/表现好的点")
    miss_points: list[str] = Field(default_factory=list, description="遗漏/错误/欠缺的点")
    critical_error: bool = Field(default=False, description="是否致命错误（概念硬伤/完全答非所问）")
    suggestion: str = Field(default="", description="针对该维度的改进建议，30字内")


class DeepReviewSchema(BaseModel):
    """深度审查节点输出：仲裁争议维度，仅修正有依据的维度，其余保持原分"""
    revised_scores: dict[str, int] = Field(
        default_factory=dict,
        description="需修正的维度及修正分，如 {'technical': 55}；无争议则空 {}",
    )
    review_notes: str = Field(default="", description="审查结论，说明为何修正/为何维持，80字内")


class SynthesizeOutputSchema(BaseModel):
    """加权汇总节点输出：综合 feedback + （追问时）定向追问"""
    feedback: str = Field(default="", description="100 字以内综合评价 + 2-3 条可执行建议")
    follow_up_question: str = Field(
        default="", description="need_followup=是时，针对遗漏得分点的具体追问（只针对一个点）"
    )
