"""
简历面试 WebSocket 状态机（全程零 Dify）

流程：
1. start_session：建 InterviewSession(MySQL) + 会话状态(Redis 短时缓存)
2. handle_answer：LLM 评分 → 合格下一题 / 过低直接过 / 中间则追问（追问与回答都缓存 Redis）
3. handle_skip：主动跳过 → 低分计入总分，下一题
4. finish：Redis 中的题目/回答/追问统一写入 MySQL，复用 _generate_report 生成总结
   （总分、错误点、每题含用户答案/标准答案/得分/追问组），并清除 Redis 缓存
"""
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.llm.chains.scoring import ScoringChain
from app.models.interview import (
    FollowUpRecord,
    InterviewQuestion,
    InterviewRound,
    InterviewSession,
)
from app.models.resume import Resume
from app.services import interview_cache


class ResumeInterviewService:
    def __init__(self):
        self._scoring: Optional[ScoringChain] = None

    @property
    def scoring(self) -> ScoringChain:
        if self._scoring is None:
            self._scoring = ScoringChain()
        return self._scoring

    # ───────────────────────── 会话创建 ─────────────────────────

    async def start_session(
        self,
        db: Session,
        *,
        user_id: int,
        resume_id: int,
    ) -> dict:
        resume = (
            db.query(Resume)
            .filter(Resume.id == resume_id, Resume.user_id == user_id)
            .first()
        )
        if not resume:
            raise ValueError("简历不存在，请先上传简历")

        questions = await self._load_questions(db, resume)
        if not questions:
            raise ValueError("该简历尚未提取面试题，请重新上传")

        session = InterviewSession(
            user_id=user_id,
            position=resume.position or "简历面试",
            difficulty=resume.difficulty,
            interviewer_type="resume_ai",
            status="ongoing",
            voice_enabled=True,
            question_count=len(questions),
        )
        db.add(session)
        db.commit()
        db.refresh(session)

        state = {
            "user_id": user_id,
            "resume_id": resume_id,
            "position": resume.position or "简历面试",
            "difficulty": resume.difficulty,
            "questions": questions,
            "idx": 0,
            "follow_up_count": 0,
            "pending_follow_up": "",
            "current_round": self._new_round(questions[0]),
            "rounds": [],
        }
        await interview_cache.cache_set(
            interview_cache.session_state_key(session.id),
            state,
            interview_cache.SESSION_STATE_TTL,
        )

        return {
            "session_id": session.id,
            "position": state["position"],
            "difficulty": resume.difficulty,
            "total": len(questions),
            "question": {
                "round": 1,
                "total": len(questions),
                "question": questions[0]["question"],
                "is_follow_up": False,
            },
        }

    async def _load_questions(self, db: Session, resume: Resume) -> list:
        """优先读 Redis 缓存，miss 则从题库按 id 读，再 miss 则从 ES 分片重建题库。"""
        cached = await interview_cache.cache_get(
            interview_cache.resume_questions_key(resume.id)
        )
        if cached:
            return cached

        # MySQL 题库
        questions = []
        if resume.question_ids:
            rows = (
                db.query(InterviewQuestion)
                .filter(InterviewQuestion.id.in_(resume.question_ids))
                .all()
            )
            by_id = {q.id: q for q in rows}
            questions = [
                {
                    "id": qid,
                    "question": by_id[qid].stem,
                    "category": by_id[qid].category,
                    "reference_answer": by_id[qid].reference_answer or "",
                }
                for qid in resume.question_ids
                if qid in by_id
            ]
        if questions:
            await interview_cache.cache_set(
                interview_cache.resume_questions_key(resume.id),
                questions,
                interview_cache.RESUME_QUESTIONS_TTL,
            )
            return questions

        # ES 兜底：从分片拼接简历文本 → 重新 LLM 提取题库
        try:
            from app.services import es_store
            chunks = es_store.fetch_resume_chunks(resume.id)
            if chunks:
                text = "\n".join(c.get("content", "") for c in chunks)
                if len(text.strip()) > 50:
                    from app.llm.chains.resume_questions import ResumeQuestionsChain
                    extracted = await ResumeQuestionsChain().extract(
                        resume_text=text, difficulty=resume.difficulty
                    )
                    # 持久化回 MySQL 题库
                    ids = []
                    for q in extracted["questions"]:
                        row = InterviewQuestion(
                            category=q.get("category") or "简历面试",
                            subcategory="简历ES重建",
                            stem=q["question"],
                            reference_answer=q.get("reference_answer", ""),
                            difficulty=resume.difficulty,
                            weight=1,
                        )
                        db.add(row)
                        db.flush()
                        ids.append(row.id)
                        q["id"] = row.id
                    resume.question_ids = ids
                    db.commit()
                    questions = extracted["questions"]
                    await interview_cache.cache_set(
                        interview_cache.resume_questions_key(resume.id),
                        questions,
                        interview_cache.RESUME_QUESTIONS_TTL,
                    )
                    return questions
        except Exception as e:
            print(f"[ES 兜底] 从 ES 重建题库失败 (resume_id={resume.id}): {e}")

        return []

    @staticmethod
    def _new_round(q: dict) -> dict:
        return {
            "question_id": q.get("id"),
            "question": q["question"],
            "category": q.get("category", "通用"),
            "reference_answer": q.get("reference_answer", ""),
            "answers": [],
            "skipped": False,
            "score": None,
            "feedback": "",
        }

    # ───────────────────────── 状态读写 ─────────────────────────

    async def get_state(self, session_id: int) -> Optional[dict]:
        return await interview_cache.cache_get(
            interview_cache.session_state_key(session_id)
        )

    async def _save_state(self, session_id: int, state: dict) -> None:
        await interview_cache.cache_set(
            interview_cache.session_state_key(session_id),
            state,
            interview_cache.SESSION_STATE_TTL,
        )

    # ───────────────────────── 回答处理 ─────────────────────────

    async def handle_answer(self, db: Session, session_id: int, text: str) -> dict:
        state = await self.get_state(session_id)
        if not state:
            return {"type": "error", "message": "会话已过期，请重新开始面试"}

        idx = state["idx"]
        questions = state["questions"]
        cur = state["current_round"]
        is_follow_up = bool(state["pending_follow_up"])
        answered_question = state["pending_follow_up"] or cur["question"]

        # LLM 评分（复用评分 Chain；参考答案始终用主问题的）
        try:
            result = await self.scoring.score(
                position=state["position"],
                question=answered_question,
                reference_answer=cur["reference_answer"],
                user_answer=text,
                round_number=idx + 1,
                total_rounds=len(questions),
                follow_up_count=state["follow_up_count"],
            )
        except Exception:
            result = {
                "next_action": 1,
                "follow_up_question": "",
                "scores": {"technical": 65, "completeness": 65, "expression": 65, "practical": 65},
                "total_score": 65.0,
                "feedback": "评分服务暂不可用，按默认分计入",
            }

        score = float(result["total_score"])
        cur["answers"].append(
            {
                "type": "followup" if is_follow_up else "main",
                "question": answered_question,
                "answer": text,
                "score": score,
                "scores": result["scores"],
                "feedback": result["feedback"],
            }
        )
        cur["score"] = score
        cur["feedback"] = result["feedback"]

        pass_score = settings.INTERVIEW_PASS_SCORE
        fail_score = settings.INTERVIEW_FAIL_SCORE
        max_followup = settings.INTERVIEW_MAX_FOLLOWUP

        # 分数区间确定性决策（不再依赖模型 next_action，消除乱评分）
        if score >= pass_score:
            # 合格 → 直接下一题
            return await self._advance(db, session_id, state, {
                "score": score, "feedback": result["feedback"], "action": "pass",
            })

        if score < fail_score:
            # 过低（答不出来）→ 下一题，记低分
            return await self._advance(db, session_id, state, {
                "score": score, "feedback": result["feedback"], "action": "fail",
            })

        # 中等分数 → 尝试追问
        follow_up_q = (result.get("follow_up_question") or "").strip()
        if follow_up_q and state["follow_up_count"] < max_followup:
            state["follow_up_count"] += 1
            state["pending_follow_up"] = follow_up_q
            await self._save_state(session_id, state)
            return {
                "type": "answer_result",
                "action": "follow_up",
                "round": idx + 1,
                "total": len(questions),
                "score": score,
                "feedback": result["feedback"],
                "next": {
                    "round": idx + 1,
                    "total": len(questions),
                    "question": follow_up_q,
                    "is_follow_up": True,
                },
            }

        # 无追问内容 / 追问已耗尽 → 下一题
        return await self._advance(db, session_id, state, {
            "score": score, "feedback": result["feedback"], "action": "next",
        })

    # ───────────────────────── 跳过处理 ─────────────────────────

    async def handle_skip(self, db: Session, session_id: int) -> dict:
        state = await self.get_state(session_id)
        if not state:
            return {"type": "error", "message": "会话已过期，请重新开始面试"}

        cur = state["current_round"]
        cur["skipped"] = True
        cur["score"] = settings.INTERVIEW_SKIP_SCORE
        cur["feedback"] = "本题已跳过，计入低分"
        return await self._advance(db, session_id, state, {
            "score": settings.INTERVIEW_SKIP_SCORE,
            "feedback": "已跳过本题",
            "action": "skip",
        })

    # ───────────────────────── 推进到下一题/结束 ─────────────────────────

    async def _advance(self, db: Session, session_id: int, state: dict, last: dict) -> dict:
        questions = state["questions"]
        # 收掉当前题
        state["rounds"].append(state["current_round"])
        state["idx"] += 1
        state["follow_up_count"] = 0
        state["pending_follow_up"] = ""

        if state["idx"] >= len(questions):
            # 全部完成 → 落库 + 总结
            summary = await self._finish(db, session_id, state)
            return {
                "type": "answer_result",
                "action": "finished",
                "round": len(questions),
                "total": len(questions),
                "score": last["score"],
                "feedback": last["feedback"],
                "result_action": last["action"],
                "interview_id": summary["interview_id"],
                "total_score": summary["total_score"],
                "next": None,
            }

        next_q = questions[state["idx"]]
        state["current_round"] = self._new_round(next_q)
        await self._save_state(session_id, state)
        return {
            "type": "answer_result",
            "action": "next",
            "result_action": last["action"],
            "round": state["idx"] + 1,
            "total": len(questions),
            "score": last["score"],
            "feedback": last["feedback"],
            "next": {
                "round": state["idx"] + 1,
                "total": len(questions),
                "question": next_q["question"],
                "is_follow_up": False,
            },
        }

    # ───────────────────────── 结束与持久化 ─────────────────────────

    async def finish_early(self, db: Session, session_id: int, user_id: int) -> dict:
        """用户主动结束：已答的落库，未答的按跳过低分处理。"""
        state = await self.get_state(session_id)
        if not state or state["user_id"] != user_id:
            raise ValueError("会话不存在或已结束")

        cur = state["current_round"]
        if cur and (cur["answers"] or not cur["skipped"]):
            if not cur["answers"]:
                cur["skipped"] = True
                cur["score"] = settings.INTERVIEW_SKIP_SCORE
                cur["feedback"] = "未作答，面试提前结束"
            state["rounds"].append(cur)
        # 未开始的题按跳过计
        for q in state["questions"][state["idx"] + 1:]:
            skipped = self._new_round(q)
            skipped["skipped"] = True
            skipped["score"] = settings.INTERVIEW_SKIP_SCORE
            skipped["feedback"] = "未作答，面试提前结束"
            state["rounds"].append(skipped)

        return await self._finish(db, session_id, state)

    async def _finish(self, db: Session, session_id: int, state: dict) -> dict:
        """把 Redis 中的题目/回答/追问统一写入 MySQL，并生成总结报告。"""
        from app.services.interview import InterviewService

        session = (
            db.query(InterviewSession)
            .filter(InterviewSession.id == session_id)
            .first()
        )
        if not session:
            raise ValueError("面试会话不存在")

        for r in state["rounds"]:
            main = next((a for a in r["answers"] if a["type"] == "main"), None)
            followups = [a for a in r["answers"] if a["type"] == "followup"]

            round_score = r["score"] if r["score"] is not None else settings.INTERVIEW_SKIP_SCORE
            weak_points = []
            if r["skipped"]:
                weak_points = [f"{r['category']}（未作答）"]
            elif round_score < settings.INTERVIEW_PASS_SCORE:
                weak_points = [r["category"]]

            db_round = InterviewRound(
                session_id=session_id,
                question_id=r["question_id"],
                question_stem=r["question"],
                user_answer=main["answer"] if main else ("（已跳过）" if r["skipped"] else ""),
                ai_feedback=r["feedback"],
                scores=main["scores"] if main else {},
                total_score=round_score,
                weak_points=weak_points,
                is_complete=True,
                follow_up_level=len(followups),
            )
            db.add(db_round)
            db.flush()

            for i, fu in enumerate(followups, 1):
                db.add(
                    FollowUpRecord(
                        round_id=db_round.id,
                        question=fu["question"],
                        answer=fu["answer"],
                        scores=fu["scores"],
                        total_score=fu["score"],
                        sort_order=i,
                    )
                )

        totals = [float(r["score"]) for r in state["rounds"] if r["score"] is not None]
        session.total_score = round(sum(totals) / len(totals), 2) if totals else 0.0
        session.status = "finished"
        session.end_time = datetime.now()
        db.commit()
        db.refresh(session)

        # 复用现有报告生成：总分、错误点、每题(用户答案/标准答案/得分/追问组)
        InterviewService._generate_report(db, session)

        # 清除 Redis 会话缓存（题库缓存保留）
        await interview_cache.cache_delete(
            interview_cache.session_state_key(session_id)
        )

        return {
            "interview_id": session_id,
            "total_score": float(session.total_score or 0),
        }


resume_interview_service = ResumeInterviewService()
