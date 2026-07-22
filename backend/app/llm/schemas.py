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


class ResumeQuestionListSchema(BaseModel):
    """简历分析 + 出题 Chain 输出"""
    position: str = Field(..., description="根据简历推断的目标岗位，如「后端工程师」")
    questions: list[ResumeQuestionItem] = Field(
        ..., description="从简历内容中提取的面试题列表"
    )
