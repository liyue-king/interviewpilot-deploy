"""人事面试 WebSocket 状态机（继承 ResumeInterviewService，全程零 Dify）

复用父类的 _advance / handle_skip / finish_early / _new_round / _finish，
仅覆写 start_session（生成公司介绍 + 五维度题目）/ scoring（五维）/ _fallback_result / _state_key。

流程：
1. start_session：CompanyIntroChain 生成介绍 → HRQuestionsChain 生成 6 题 → 建 InterviewSession(hr_ai) + HRInterviewSession → 缓存
2. 阅读页拉 get_intro 恢复公司介绍
3. WS 面试：复用父类 handle_answer/handle_skip/_advance/_finish（评分走 HRScoringChain 五维）
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.llm.chains.hr_intro import CompanyIntroChain
from app.llm.chains.hr_questions import HRQuestionsChain
from app.llm.chains.hr_scoring import HRScoringChain
from app.models.hr import HRInterviewSession
from app.models.interview import InterviewSession
from app.services import interview_cache
from app.services.resume_interview import ResumeInterviewService

# 五维度 → 中文标签（供 _new_round 的 category 字段，使薄弱点可读）
_DIM_LABELS = {
    "motivation": "求职动机",
    "teamwork": "团队协作",
    "culture_fit": "文化契合",
    "resilience": "压力应对",
    "career_planning": "职业规划",
}


class HRInterviewService(ResumeInterviewService):
    def __init__(self):
        self._scoring: Optional[HRScoringChain] = None

    @property
    def scoring(self) -> HRScoringChain:
        if self._scoring is None:
            self._scoring = HRScoringChain()
        return self._scoring

    # ───────────────────────── 钩子覆写 ─────────────────────────

    def _state_key(self, session_id: int) -> str:
        """HR 会话用独立的 Redis key 前缀"""
        return interview_cache.hr_session_state_key(session_id)

    def _fallback_result(self) -> dict:
        """评分异常时返回五维默认分"""
        return {
            "next_action": 1,
            "follow_up_question": "",
            "scores": {k: 65 for k in _DIM_LABELS},
            "total_score": 65.0,
            "feedback": "评分服务暂不可用，按默认分计入",
        }

    # ───────────────────────── 会话创建 ─────────────────────────

    async def start_session(
        self,
        db: Session,
        *,
        user_id: int,
        company_name: str,
        position: str,
        difficulty: str,
        resume_id: Optional[int] = None,
    ) -> dict:
        company_name = company_name or settings.HR_DEFAULT_COMPANY
        position = position or settings.HR_DEFAULT_POSITION

        # 1. 生成公司介绍
        intro = await CompanyIntroChain().generate(
            company_name=company_name, position=position
        )

        # 2. 生成 HR 五维度题目（可结合简历摘要）
        resume_summary = ""
        if resume_id:
            from app.models.resume import Resume
            resume = (
                db.query(Resume)
                .filter(Resume.id == resume_id, Resume.user_id == user_id)
                .first()
            )
            if resume and resume.raw_text:
                resume_summary = resume.raw_text[:1500]

        q_result = await HRQuestionsChain().extract(
            company_intro=intro["intro_text"],
            difficulty=difficulty,
            count=settings.HR_QUESTION_COUNT,
            resume_summary=resume_summary,
        )
        questions = q_result["questions"]
        if not questions:
            raise ValueError("HR 面试题生成失败，请重试")

        # 补齐 _new_round 所需字段：category 用维度中文标签，id 留空
        for q in questions:
            q.setdefault("id", None)
            q["category"] = _DIM_LABELS.get(q.get("dimension", ""), "HR面试")

        # 3. 建 InterviewSession（interviewer_type="hr_ai" 触发五维报告分支）
        position_label = f"{intro['company_name']}-{position}"
        session = InterviewSession(
            user_id=user_id,
            position=position_label,
            difficulty=difficulty,
            interviewer_type="hr_ai",
            status="ongoing",
            voice_enabled=True,
            question_count=len(questions),
        )
        db.add(session)
        db.commit()
        db.refresh(session)

        # 4. 建 HRInterviewSession 专属记录
        db.add(HRInterviewSession(
            session_id=session.id,
            resume_id=resume_id,
            company_name=intro["company_name"],
            company_intro=intro["intro_text"],
            key_points=intro.get("key_points", []),
        ))
        db.commit()

        # 5. 缓存公司介绍（供阅读页刷新恢复）
        await interview_cache.cache_set(
            interview_cache.hr_intro_key(session.id),
            {
                "company_name": intro["company_name"],
                "company_intro": intro["intro_text"],
                "key_points": intro.get("key_points", []),
                "position": position,
                "difficulty": difficulty,
            },
            interview_cache.SESSION_STATE_TTL,
        )

        # 6. 缓存会话状态（结构与父类一致，仅 key 前缀不同）
        state = {
            "user_id": user_id,
            "resume_id": resume_id,
            "position": position_label,
            "difficulty": difficulty,
            "questions": questions,
            "idx": 0,
            "follow_up_count": 0,
            "pending_follow_up": "",
            "current_round": self._new_round(questions[0]),
            "rounds": [],
        }
        await interview_cache.cache_set(
            self._state_key(session.id),
            state,
            interview_cache.SESSION_STATE_TTL,
        )

        return {
            "session_id": session.id,
            "company_name": intro["company_name"],
            "company_intro": intro["intro_text"],
            "key_points": intro.get("key_points", []),
            "position": position,
            "difficulty": difficulty,
            "total": len(questions),
        }

    async def get_intro(self, db: Session, session_id: int) -> Optional[dict]:
        """供阅读页刷新恢复公司介绍（hr_intro_key 缓存 → DB 兜底）"""
        cached = await interview_cache.cache_get(
            interview_cache.hr_intro_key(session_id)
        )
        if cached:
            return cached
        hr = (
            db.query(HRInterviewSession)
            .filter(HRInterviewSession.session_id == session_id)
            .first()
        )
        if hr:
            return {
                "company_name": hr.company_name,
                "company_intro": hr.company_intro,
                "key_points": hr.key_points or [],
            }
        return None


hr_interview_service = HRInterviewService()
