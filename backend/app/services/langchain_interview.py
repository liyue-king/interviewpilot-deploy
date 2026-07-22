"""
LangChain 面试服务 —— 对外接口，签名与 dify.DifyClient 对齐
interview.py 按 USE_LANGCHAIN 开关分发到本服务或 dify_client。
本服务只是对 llm/chains 的薄封装，方便业务层无感切换。
"""
from typing import Optional

from app.llm.chains.question_gen import QuestionGenChain
from app.llm.chains.scoring import ScoringChain


class LangChainInterviewService:
    def __init__(self):
        self._question_chain: Optional[QuestionGenChain] = None
        self._scoring_chain: Optional[ScoringChain] = None

    @property
    def question_chain(self) -> QuestionGenChain:
        if self._question_chain is None:
            self._question_chain = QuestionGenChain()
        return self._question_chain

    @property
    def scoring_chain(self) -> ScoringChain:
        if self._scoring_chain is None:
            self._scoring_chain = ScoringChain()
        return self._scoring_chain

    async def generate_question(
        self,
        api_key: str = "",
        position: str = "",
        difficulty: str = "",
        style: str = "",
        round_number: int = 1,
        exclude_ids: str = "",
        category: str = "",
    ) -> dict:
        """替代 dify.generate_question。api_key 占位以兼容旧签名。"""
        data = await self.question_chain.generate(
            position=position or "通用技术岗位",
            difficulty=difficulty or "medium",
            style=style or "严谨务实",
            round_number=round_number,
            exclude_ids=exclude_ids,
            category=category,
        )
        return {
            "question_id": data.get("question_id", ""),
            "question": data["question"],
            "category": data.get("category", category or position),
            "difficulty": difficulty,
            "reference_answer": data.get("reference_answer", ""),
        }

    async def score_answer(
        self,
        api_key: str = "",
        question: str = "",
        reference_answer: str = "",
        user_answer: str = "",
        round_number: int = 1,
        total_rounds: int = 10,
        follow_up_count: int = 0,
        position: str = "",  # 新增：提升评分针对性（Dify 签名无此参，默认空）
    ) -> dict:
        """替代 dify.score_answer，返回结构一致。"""
        return await self.scoring_chain.score(
            position=position or "通用技术岗位",
            question=question,
            reference_answer=reference_answer,
            user_answer=user_answer,
            round_number=round_number,
            total_rounds=total_rounds,
            follow_up_count=follow_up_count,
        )


# 全局单例（懒加载，调用时才联网）
langchain_interview_service: Optional[LangChainInterviewService] = None


def get_langchain_interview_service() -> LangChainInterviewService:
    global langchain_interview_service
    if langchain_interview_service is None:
        langchain_interview_service = LangChainInterviewService()
    return langchain_interview_service
