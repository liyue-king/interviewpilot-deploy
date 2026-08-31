from datetime import datetime
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.interview import (
    FollowUpRecord,
    InterviewQuestion,
    InterviewRound,
    InterviewSession,
    InterviewerProfile,
)
from app.models.user import User
from app.core.config import settings
import app.services.deepseek as deepseek_mod
import app.services.dify as dify_mod
import app.services.langchain_interview as langchain_mod


class InterviewService:
    @staticmethod
    async def _get_next_question_async(db: Session, session: InterviewSession, round_count: int) -> dict | None:
        """获取下一道题目：优先使用Dify动态出题，失败则从数据库获取"""
        profile = db.query(InterviewerProfile).filter(InterviewerProfile.id == session.interviewer_type).first()
        style = profile.style_tag if profile else "严谨务实"

        # 优先走 LangChain 出题（USE_LANGCHAIN=True）
        if settings.USE_LANGCHAIN:
            try:
                lc = langchain_mod.get_langchain_interview_service()
                result = await lc.generate_question(
                    position=session.position,
                    difficulty=session.difficulty,
                    style=style,
                    round_number=round_count + 1,
                )
                if result.get("question"):
                    return {
                        "stem": result["question"],
                        "category": result.get("category", session.position),
                        "reference_answer": result.get("reference_answer", ""),
                        "source": "langchain",
                    }
            except Exception:
                pass

        # 尝试Dify出题
        if dify_mod.dify_client and settings.DIFY_INTERVIEW_API_KEY:
            try:
                result = await dify_mod.dify_client.generate_question(
                    api_key=settings.DIFY_INTERVIEW_API_KEY,
                    position=session.position,
                    difficulty=session.difficulty,
                    style=style,
                    round_number=round_count + 1,
                )
                if result.get("question"):
                    return {
                        "stem": result["question"],
                        "category": result.get("category", session.position),
                        "reference_answer": result.get("reference_answer", ""),
                        "source": "dify",
                    }
            except Exception:
                pass

        # 数据库回退
        next_q = (
            db.query(InterviewQuestion)
            .filter(InterviewQuestion.difficulty == session.difficulty)
            .offset(round_count)
            .limit(1)
            .first()
        )
        if next_q:
            return {
                "id": next_q.id,
                "stem": next_q.stem,
                "category": next_q.category,
                "reference_answer": next_q.reference_answer or "",
                "source": "database",
            }
        return None

    @staticmethod
    def get_interviewer_profiles(db: Session) -> List[InterviewerProfile]:
        profiles = db.query(InterviewerProfile).filter(InterviewerProfile.is_active.is_(True)).all()
        if profiles:
            return profiles

        fallback = [
            InterviewerProfile(
                id="strict_tech_lead",
                name="严谨技术面试官",
                avatar_url="/avatars/strict_lead.png",
                style_tag="严谨、追问细节",
                system_prompt="你是一位资深技术面试官，风格严谨务实。",
                is_active=True,
            ),
            InterviewerProfile(
                id="warm_mentor",
                name="温和导师",
                avatar_url="/avatars/warm_mentor.png",
                style_tag="鼓励、引导思考",
                system_prompt="你是一位风格温和的团队导师。",
                is_active=True,
            ),
            InterviewerProfile(
                id="startup_founder",
                name="创业CTO",
                avatar_url="/avatars/startup_cto.png",
                style_tag="实战、结果导向",
                system_prompt="你是一位创业公司的CTO，关注解决实际问题。",
                is_active=True,
            ),
        ]
        db.add_all(fallback)
        db.commit()
        for item in fallback:
            db.refresh(item)
        return fallback

    @staticmethod
    def start_interview(
        db: Session,
        user_id: int,
        position: str,
        difficulty: str,
        interviewer_type: str,
        voice_enabled: bool = True,
    ) -> dict:
        profile = db.query(InterviewerProfile).filter(InterviewerProfile.id == interviewer_type).first()
        if not profile:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的面试官类型")

        session = InterviewSession(
            user_id=user_id,
            position=position,
            difficulty=difficulty,
            interviewer_type=interviewer_type,
            status="ongoing",
            voice_enabled=voice_enabled,
        )
        db.add(session)
        db.flush()

        # 获取第一道题（从数据库，后续题目在submit_answer中优先使用Dify生成）
        first_q = (
            db.query(InterviewQuestion)
            .filter(InterviewQuestion.category == position, InterviewQuestion.difficulty == difficulty)
            .order_by(InterviewQuestion.weight.desc())
            .limit(1)
            .first()
        )
        if not first_q:
            first_q = db.query(InterviewQuestion).filter(InterviewQuestion.difficulty == difficulty).limit(1).first()
        if not first_q:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="暂无该岗位或难度的题目")

        round_record = InterviewRound(
            session_id=session.id,
            question_id=first_q.id,
            question_stem=first_q.stem,
            follow_up_level=0,
        )
        db.add(round_record)
        db.commit()
        db.refresh(session)
        db.refresh(round_record)

        return {
            "interview_id": session.id,
            "status": "opening",
            "opening_message": f"你好，我是 {profile.name}，请先做一个简短的自我介绍，然后我们开始今天的面试。",
            "question": {
                "id": first_q.id,
                "stem": first_q.stem,
                "category": first_q.category,
            },
            "round_number": 1,
            "total_rounds": 10,
        }

    @staticmethod
    async def submit_answer(
        db: Session,
        user_id: int,
        interview_id: int,
        question_stem: str,
        user_answer: str,
    ) -> dict:
        session = (
            db.query(InterviewSession)
            .filter(InterviewSession.id == interview_id, InterviewSession.user_id == user_id)
            .first()
        )
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="面试不存在")
        if session.status != "ongoing":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该面试已结束")

        from sqlalchemy import or_

        # 查找当前待处理的 round：
        # 1. 全新未回答（user_answer IS NULL）
        # 2. 有追问记录等待回答（FollowUpRecord.answer IS NULL）
        subq_pending = (
            db.query(FollowUpRecord.round_id)
            .filter(FollowUpRecord.answer.is_(None))
            .subquery()
        )
        current_round = (
            db.query(InterviewRound)
            .filter(InterviewRound.session_id == interview_id)
            .filter(
                or_(
                    InterviewRound.user_answer.is_(None),
                    InterviewRound.id.in_(subq_pending),
                )
            )
            .order_by(InterviewRound.id.desc())
            .first()
        )
        if not current_round:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="没有待回答的题目")

        # 判断是首次回答还是追问回答
        pending_follow_up = None
        if current_round.user_answer is not None:
            pending_follow_up = (
                db.query(FollowUpRecord)
                .filter(FollowUpRecord.round_id == current_round.id, FollowUpRecord.answer.is_(None))
                .order_by(FollowUpRecord.id)
                .first()
            )
            if not pending_follow_up:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="没有待回答的追问")

        if pending_follow_up:
            pending_follow_up.answer = user_answer
        else:
            current_round.user_answer = user_answer

        # ★ 先 commit 释放行锁，避免 Dify 耗时调用期间阻塞后续请求
        db.commit()

        # 获取参考答案
        reference_answer = ""
        if current_round.question_id:
            question = db.query(InterviewQuestion).filter(InterviewQuestion.id == current_round.question_id).first()
            if question and question.reference_answer:
                reference_answer = question.reference_answer

        all_rounds_before = db.query(InterviewRound).filter(
            InterviewRound.session_id == interview_id
        ).all()
        round_number = len(all_rounds_before)

        # ── 评分：优先 LangChain，其次 Dify，最后 DeepSeek 兜底 ──
        scores = {}
        total_score = 0.0
        feedback = ""
        weak_points = []
        follow_up_question = None
        is_complete = True

        scored = False

        # LangChain 评分（USE_LANGCHAIN=True 时）
        if not scored and settings.USE_LANGCHAIN:
            try:
                lc = langchain_mod.get_langchain_interview_service()
                lc_result = await lc.score_answer(
                    question=pending_follow_up.question if pending_follow_up else current_round.question_stem,
                    reference_answer=reference_answer,
                    user_answer=pending_follow_up.answer if pending_follow_up else (current_round.user_answer or user_answer),
                    round_number=round_number,
                    total_rounds=10,
                    follow_up_count=pending_follow_up.sort_order if pending_follow_up else 0,
                    position=session.position,
                )
                if lc_result["next_action"] == 0 and lc_result["follow_up_question"]:
                    follow_up_question = lc_result["follow_up_question"]
                    is_complete = False
                    if lc_result["scores"]:
                        scores = lc_result["scores"]
                        total_score = lc_result["total_score"]
                        feedback = lc_result["feedback"]
                    else:
                        scores = {"technical": 60, "completeness": 60, "expression": 60, "practical": 60}
                        total_score = 60.0
                    weak_points = ["回答不够深入，需要补充说明"]
                else:
                    scores = lc_result["scores"]
                    total_score = lc_result["total_score"]
                    feedback = lc_result["feedback"]
                    is_complete = True
                scored = True
            except Exception:
                pass

        # Dify 评分（兜底）
        dify_used = False
        if not scored and dify_mod.dify_client and settings.DIFY_SCORING_API_KEY:
            try:
                dify_result = await dify_mod.dify_client.score_answer(
                    api_key=settings.DIFY_SCORING_API_KEY,
                    question=pending_follow_up.question if pending_follow_up else current_round.question_stem,
                    reference_answer=reference_answer,
                    user_answer=pending_follow_up.answer if pending_follow_up else (current_round.user_answer or user_answer),
                    round_number=round_number,
                    total_rounds=10,
                    follow_up_count=pending_follow_up.sort_order if pending_follow_up else 0,
                )
                dify_used = True
                scored = True

                if dify_result["next_action"] == 0 and dify_result["follow_up_question"]:
                    # Dify 判定需要追问
                    follow_up_question = dify_result["follow_up_question"]
                    is_complete = False
                    if dify_result["scores"]:
                        scores = dify_result["scores"]
                        total_score = dify_result["total_score"]
                        feedback = dify_result["feedback"]
                    else:
                        scores = {"technical": 60, "completeness": 60, "expression": 60, "practical": 60}
                        total_score = 60.0
                    weak_points = ["回答不够深入，需要补充说明"]
                else:
                    # Dify 返回了评分
                    scores = dify_result["scores"]
                    total_score = dify_result["total_score"]
                    feedback = dify_result["feedback"]
                    is_complete = True
            except Exception:
                pass  # Dify 失败则回退到 DeepSeek

        if not scored and deepseek_mod.get_deepseek_service():
            # 回退：使用 DeepSeek 评分
            try:
                ai_result = await deepseek_mod.get_deepseek_service().score_answer(
                    question=pending_follow_up.question if pending_follow_up else current_round.question_stem,
                    answer=pending_follow_up.answer if pending_follow_up else (current_round.user_answer or user_answer),
                    position=session.position,
                )
            except Exception:
                ai_result = {"scores": {"technical": 70, "completeness": 70, "expression": 70, "practical": 70}, "total_score": 70.0, "feedback": "评分服务暂不可用", "weak_points": []}
            scores = ai_result["scores"]
            total_score = ai_result["total_score"]
            is_complete = len(user_answer or "") > 30
            follow_up_question = None
            if not is_complete and (current_round.follow_up_level or 0) < 2:
                follow_up_question = "你的回答可以更完整一些，能否补充说明？"

            weak_points = ai_result.get("weak_points", [])
            if scores["technical"] < 70 and "技术深度" not in weak_points:
                weak_points.append("技术深度")
            if scores["practical"] < 70 and "实战经验" not in weak_points:
                weak_points.append("实战经验")
            feedback = ai_result["feedback"]

        if pending_follow_up:
            pending_follow_up.scores = scores
            pending_follow_up.total_score = total_score
        else:
            current_round.scores = scores
            current_round.total_score = total_score
            current_round.ai_feedback = feedback
            current_round.weak_points = weak_points
        current_round.is_complete = is_complete
        db.flush()

        all_rounds = db.query(InterviewRound).filter(InterviewRound.session_id == interview_id).all()
        if all_rounds:
            valid_scores = [float(r.total_score) for r in all_rounds if r.total_score]
            if valid_scores:
                session.total_score = round(sum(valid_scores) / len(valid_scores), 2)

        needs_follow_up = not is_complete and (current_round.follow_up_level or 0) < 2
        if needs_follow_up and follow_up_question:
            new_follow_up = FollowUpRecord(
                round_id=current_round.id,
                question=follow_up_question,
                sort_order=(current_round.follow_up_level or 0) + 1,
            )
            db.add(new_follow_up)
            current_round.follow_up_level = (current_round.follow_up_level or 0) + 1

        round_count = len(all_rounds)
        next_question = None
        is_finished = False

        if not needs_follow_up:
            if round_count >= 10:
                is_finished = True
                session.status = "finished"
                session.end_time = datetime.now()
                InterviewService._generate_report(db, session)
            else:
                next_q = await InterviewService._get_next_question_async(
                    db, session, round_count
                )
                if next_q:
                    # Dify 生成的题目无 DB id，question_id 为 None（模型允许 nullable=True）
                    next_round = InterviewRound(
                        session_id=session.id,
                        question_id=next_q.get("id"),
                        question_stem=next_q["stem"],
                        follow_up_level=0,
                    )
                    db.add(next_round)
                    next_question = {
                        "id": next_q.get("id", 0),
                        "stem": next_q["stem"],
                        "category": next_q.get("category", ""),
                    }

        db.commit()

        return {
            "round_id": current_round.id,
            "scores": scores,
            "total_score": total_score,
            "feedback": feedback,
            "weak_points": weak_points,
            "is_complete": is_complete,
            "follow_up_question": follow_up_question,
            "is_finished": is_finished,
            "next_question": next_question,
            "next_round": round_count + 1 if not is_finished else round_count,
            "total_rounds": 10,
        }

    @staticmethod
    def _dim_config(interviewer_type: str) -> dict:
        """按面试类型返回维度配置：hr_ai → 五维，其余 → 四维。
        interview.py 的 _generate_report 与 report.py 的 get_report 共用此分支。
        """
        if interviewer_type == "hr_ai":
            return {
                "keys": ["motivation", "teamwork", "culture_fit", "resilience", "career_planning"],
                "labels": ["求职动机", "团队协作", "文化契合", "压力应对", "职业规划"],
                "descs": [
                    "对公司/岗位的真实兴趣与匹配理由",
                    "合作意识、沟通、冲突处理",
                    "与公司价值观、工作方式的一致性",
                    "抗压、情绪管理、问题解决",
                    "自我认知、发展路径清晰度",
                ],
            }
        return {
            "keys": ["technical", "completeness", "expression", "practical"],
            "labels": ["技术正确性", "回答完整性", "逻辑表达", "实战扩展"],
            "descs": [
                "对技术原理的掌握准确度与深度",
                "回答是否全面覆盖问题要点",
                "逻辑清晰、结构合理、表达流畅",
                "结合实际项目经验的拓展能力",
            ],
        }

    @staticmethod
    def _generate_report(db: Session, session: InterviewSession):
        rounds = (
            db.query(InterviewRound)
            .filter(InterviewRound.session_id == session.id)
            .order_by(InterviewRound.id)
            .all()
        )
        if not rounds:
            return

        dim = InterviewService._dim_config(session.interviewer_type)
        dim_keys = dim["keys"]

        round_details = []
        all_weak_points = []
        dimension_scores = {k: [] for k in dim_keys}

        for idx, r in enumerate(rounds, 1):
            if r.scores:
                for key in dimension_scores:
                    if key in r.scores:
                        dimension_scores[key].append(r.scores[key])

            reference_answer = None
            if r.question_id:
                question = db.query(InterviewQuestion).filter(InterviewQuestion.id == r.question_id).first()
                if question:
                    reference_answer = question.reference_answer

            follow_ups = (
                db.query(FollowUpRecord)
                .filter(FollowUpRecord.round_id == r.id)
                .order_by(FollowUpRecord.sort_order)
                .all()
            )
            follow_up_data = [
                {
                    "question": fu.question,
                    "answer": fu.answer,
                    "scores": fu.scores,
                    "total_score": float(fu.total_score) if fu.total_score else None,
                    "sort_order": fu.sort_order,
                }
                for fu in follow_ups
            ]

            round_details.append(
                {
                    "round": idx,
                    "question_id": r.question_id,
                    "question": r.question_stem,
                    "user_answer": r.user_answer,
                    "feedback": r.ai_feedback,
                    "scores": r.scores,
                    "total_score": float(r.total_score) if r.total_score else None,
                    "is_follow_up": r.is_follow_up,
                    "reference_answer": reference_answer,
                    "follow_ups": follow_up_data,
                }
            )

            if r.weak_points:
                all_weak_points.extend(r.weak_points)

        avg_scores = {
            k: round(sum(dimension_scores[k]) / len(dimension_scores[k]), 2)
            if dimension_scores[k]
            else 70
            for k in dim_keys
        }

        unique_weak_points = list(dict.fromkeys(all_weak_points))[:5]
        weak_points_data = [
            {
                "knowledge": wp,
                "description": f"在回答中暴露出对 {wp} 的理解不够深入。",
                "suggestion": f"建议系统学习 {wp} 相关知识，并通过实践加深理解。",
                "learned": False,
            }
            for wp in unique_weak_points
        ]

        # 动态生成摘要
        overall = float(session.total_score) if session.total_score else 0
        if overall >= 85:
            summary_text = f"本次面试总分 {overall:.1f} 分，表现优秀，技术基础扎实，表达清晰，建议继续保持。"
        elif overall >= 70:
            summary_text = f"本次面试总分 {overall:.1f} 分，整体表现良好，但在部分知识点上仍有提升空间。"
        else:
            summary_text = f"本次面试总分 {overall:.1f} 分，建议针对薄弱点加强练习，重点关注下方标记的知识领域。"

        user_score_list = [avg_scores[k] for k in dim_keys]
        abilities_data = [
            {"name": dim["labels"][i], "score": user_score_list[i], "description": dim["descs"][i]}
            for i in range(len(dim_keys))
        ]

        # 计算同岗位参考均值作为基准线
        ref_dim_scores = {k: [] for k in dimension_scores}
        all_position_rounds = db.query(InterviewRound).join(InterviewSession).filter(
            InterviewSession.position == session.position,
            InterviewSession.id != session.id,
            InterviewRound.scores.isnot(None),
        ).all()
        for ar in all_position_rounds:
            if ar.scores:
                for k in ref_dim_scores:
                    if k in ar.scores:
                        ref_dim_scores[k].append(ar.scores[k])
        ref_scores = [round(sum(ref_dim_scores[k]) / len(ref_dim_scores[k]), 1) if ref_dim_scores[k] else 70 for k in dimension_scores]

        report = {
            "interview_id": session.id,
            "position": session.position,
            "difficulty": session.difficulty,
            "start_time": session.start_time.isoformat() if session.start_time else None,
            "end_time": session.end_time.isoformat() if session.end_time else None,
            "duration_minutes": 25,
            "total_score": overall,
            "summary": summary_text,
            "radar_data": {
                "dimensions": dim["labels"],
                "user_scores": user_score_list,
                "avg_scores": ref_scores,
            },
            "abilities": abilities_data,
            "round_details": round_details,
            "weak_points": weak_points_data,
            "share_url": f"/report/{session.id}",
        }

        session.report_json = report
        db.commit()

        user = db.query(User).filter(User.id == session.user_id).first()
        if user:
            user.interview_count = (user.interview_count or 0) + 1
            current_avg = float(user.avg_score) if user.avg_score else 0
            count = user.interview_count
            user.avg_score = round(
                (current_avg * (count - 1) + (float(session.total_score) if session.total_score else 0)) / count,
                2,
            )
            if session.total_score and (user.highest_score is None or float(session.total_score) > float(user.highest_score)):
                user.highest_score = session.total_score
            db.commit()

    @staticmethod
    def end_interview(db: Session, user_id: int, interview_id: int) -> dict:
        session = (
            db.query(InterviewSession)
            .filter(InterviewSession.id == interview_id, InterviewSession.user_id == user_id)
            .first()
        )
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="面试不存在")
        if session.status != "ongoing":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该面试已结束")

        session.status = "finished"
        session.end_time = datetime.now()
        InterviewService._generate_report(db, session)
        db.commit()

        rounds = db.query(InterviewRound).filter(InterviewRound.session_id == interview_id).count()
        duration = int((session.end_time - session.start_time).total_seconds() / 60) if session.end_time and session.start_time else 0
        summary = session.report_json.get("summary", "") if session.report_json else ""

        return {
            "message": "面试已结束",
            "interview_id": session.id,
            "total_score": float(session.total_score) if session.total_score else 0,
            "duration_minutes": duration,
            "completed_rounds": rounds,
            "total_rounds": 10,
            "summary": summary,
        }
