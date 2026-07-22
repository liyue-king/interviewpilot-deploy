from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.interview import FollowUpRecord, InterviewSession, InterviewRound, InterviewQuestion


class ReportService:

    @staticmethod
    def get_report(db: Session, user_id: int, interview_id: int) -> dict:
        session = db.query(InterviewSession).filter(
            InterviewSession.id == interview_id,
            InterviewSession.user_id == user_id
        ).first()

        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="报告不存在")

        if session.report_json:
            report = session.report_json
            rounds = db.query(InterviewRound).filter(
                InterviewRound.session_id == interview_id
            ).order_by(InterviewRound.id).all()
            ref_map = {}
            follow_up_map = {}
            for r in rounds:
                if r.question_id and r.question_id not in ref_map:
                    q = db.query(InterviewQuestion).filter(InterviewQuestion.id == r.question_id).first()
                    ref_map[r.question_id] = q.reference_answer if q else None
                if r.id not in follow_up_map:
                    follow_ups = (
                        db.query(FollowUpRecord)
                        .filter(FollowUpRecord.round_id == r.id)
                        .order_by(FollowUpRecord.sort_order)
                        .all()
                    )
                    follow_up_map[r.id] = [
                        {
                            "question": fu.question,
                            "answer": fu.answer,
                            "scores": fu.scores,
                            "total_score": float(fu.total_score) if fu.total_score else None,
                            "sort_order": fu.sort_order,
                        }
                        for fu in follow_ups
                    ]
            for i, rd in enumerate(report.get("round_details", [])):
                if i < len(rounds):
                    rd["question_id"] = rounds[i].question_id
                    rd["follow_ups"] = follow_up_map.get(rounds[i].id, [])
                    if rounds[i].question_id:
                        rd["reference_answer"] = ref_map.get(rounds[i].question_id)
                if "reference_answer" not in rd:
                    rd["reference_answer"] = None
                if "question_id" not in rd:
                    rd["question_id"] = None
                if "follow_ups" not in rd:
                    rd["follow_ups"] = []
            return report

        # 如果没有预生成的报告，实时生成
        rounds = db.query(InterviewRound).filter(
            InterviewRound.session_id == interview_id
        ).order_by(InterviewRound.id).all()
        round_details = []
        for idx, r in enumerate(rounds, 1):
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
            round_details.append({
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
            })

        # 从实际轮次计算雷达分数
        dim_keys = ["technical", "completeness", "expression", "practical"]
        dim_labels = ["技术正确性", "回答完整性", "逻辑表达", "实战扩展"]
        dim_scores = {k: [] for k in dim_keys}
        for r in rounds:
            if r.scores:
                for k in dim_keys:
                    if k in r.scores:
                        dim_scores[k].append(r.scores[k])
        user_scores = [round(sum(dim_scores[k]) / len(dim_scores[k]), 2) if dim_scores[k] else 0 for k in dim_keys]

        # 计算同岗位所有用户的平均分作为参考线
        all_rounds = db.query(InterviewRound).join(InterviewSession).filter(
            InterviewSession.position == session.position,
            InterviewRound.scores.isnot(None),
        ).all()
        all_dim_scores = {k: [] for k in dim_keys}
        for r in all_rounds:
            if r.scores:
                for k in dim_keys:
                    if k in r.scores:
                        all_dim_scores[k].append(r.scores[k])
        avg_defaults = [round(sum(all_dim_scores[k]) / len(all_dim_scores[k]), 1) if all_dim_scores[k] else 70 for k in dim_keys]

        overall = float(session.total_score) if session.total_score else 0
        if overall >= 85:
            summary_text = f"本次面试总分 {overall:.1f} 分，表现优秀，技术基础扎实，表达清晰。"
        elif overall >= 70:
            summary_text = f"本次面试总分 {overall:.1f} 分，整体表现良好，部分知识点仍有提升空间。"
        else:
            summary_text = f"本次面试总分 {overall:.1f} 分，建议针对薄弱点加强练习。"

        dim_descs = [
            "对技术原理的掌握准确度与深度",
            "回答是否全面覆盖问题要点",
            "逻辑清晰、结构合理、表达流畅",
            "结合实际项目经验的拓展能力",
        ]
        abilities_data = [
            {"name": dim_labels[i], "score": user_scores[i], "description": dim_descs[i]}
            for i in range(4)
        ]

        return {
            "interview_id": session.id,
            "position": session.position,
            "difficulty": session.difficulty,
            "start_time": session.start_time.isoformat() if session.start_time else None,
            "end_time": session.end_time.isoformat() if session.end_time else None,
            "duration_minutes": 25,
            "total_score": overall,
            "summary": summary_text,
            "radar_data": {
                "dimensions": dim_labels,
                "user_scores": user_scores,
                "avg_scores": avg_defaults,
            },
            "abilities": abilities_data,
            "round_details": round_details,
            "weak_points": [],
            "share_url": f"/report/{session.id}",
        }

    @staticmethod
    def get_history_list(db: Session, user_id: int, page: int = 1, size: int = 10, position: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
        query = db.query(InterviewSession).filter(InterviewSession.user_id == user_id)

        if position:
            query = query.filter(InterviewSession.position == position)
        if start_date:
            query = query.filter(InterviewSession.start_time >= start_date)
        if end_date:
            query = query.filter(InterviewSession.start_time <= end_date)

        total = query.count()
        sessions = query.order_by(InterviewSession.start_time.desc()).offset((page - 1) * size).limit(size).all()

        items = []
        for s in sessions:
            duration = 0
            if s.end_time and s.start_time:
                duration = int((s.end_time - s.start_time).total_seconds() / 60)
            items.append({
                "interview_id": s.id,
                "position": s.position,
                "difficulty": s.difficulty,
                "total_score": float(s.total_score) if s.total_score else None,
                "start_time": s.start_time.isoformat() if s.start_time else None,
                "duration_minutes": duration,
                "status": s.status,
            })

        return {
            "total": total,
            "page": page,
            "size": size,
            "items": items,
        }

    @staticmethod
    def mark_weak_point_learned(db: Session, user_id: int, interview_id: int, index: int):
        session = db.query(InterviewSession).filter(
            InterviewSession.id == interview_id,
            InterviewSession.user_id == user_id
        ).first()
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="报告不存在")
        if not session.report_json or "weak_points" not in session.report_json:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="报告中没有薄弱知识点")

        weak_points = session.report_json["weak_points"]
        if index < 0 or index >= len(weak_points):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的薄弱知识点索引")

        weak_points[index]["learned"] = True
        session.report_json["weak_points"] = weak_points
        db.commit()
        return {"weak_points": weak_points}

    @staticmethod
    def delete_report(db: Session, user_id: int, interview_id: int):
        print(f"[DEBUG] 开始删除面试记录: interview_id={interview_id}, user_id={user_id}")

        session = db.query(InterviewSession).filter(
            InterviewSession.id == interview_id,
            InterviewSession.user_id == user_id
        ).first()
        if not session:
            print(f"[DEBUG] 面试记录不存在: interview_id={interview_id}")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="报告不存在")

        print(f"[DEBUG] 找到面试记录，开始删除关联的面试轮次...")
        # 真正删除：先删除关联的面试轮次，再删除面试会话
        round_count = db.query(InterviewRound).filter(InterviewRound.session_id == interview_id).delete(synchronize_session=False)
        print(f"[DEBUG] 删除了 {round_count} 个面试轮次")

        db.delete(session)
        print(f"[DEBUG] 标记删除面试会话: id={session.id}")

        db.commit()
        print(f"[DEBUG] 删除成功提交到数据库")
        return {"message": "删除成功"}
