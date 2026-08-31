"""
面试流程 Chain 集合（替代 Dify 工作流）
- QuestionGenChain：出题
- ScoringChain：评分 + 追问决策
- ResumeQuestionsChain：简历分析 + 针对性出题
"""
from app.llm.chains.question_gen import QuestionGenChain
from app.llm.chains.scoring import ScoringChain
from app.llm.chains.resume_questions import ResumeQuestionsChain

__all__ = ["QuestionGenChain", "ScoringChain", "ResumeQuestionsChain"]
