from collections import Counter
from sqlalchemy.orm import Session
from app.models.interview import InterviewSession, InterviewRound


class StatsService:

    @staticmethod
    def get_trend(db: Session, user_id: int) -> dict:
        sessions = db.query(InterviewSession).filter(
            InterviewSession.user_id == user_id,
            InterviewSession.status == "finished"
        ).order_by(InterviewSession.start_time.desc()).limit(7).all()

        dates = []
        scores = []
        for s in reversed(sessions):
            dates.append(s.start_time.strftime("%Y-%m-%d") if s.start_time else "")
            scores.append(float(s.total_score) if s.total_score else 0)

        return {"dates": dates, "scores": scores}

    @staticmethod
    def get_ability_radar(db: Session, user_id: int) -> dict:
        sessions = db.query(InterviewSession).filter(
            InterviewSession.user_id == user_id,
            InterviewSession.status == "finished"
        ).all()

        dimension_scores = {"technical": [], "completeness": [], "expression": [], "practical": []}
        for s in sessions:
            rounds = db.query(InterviewRound).filter(InterviewRound.session_id == s.id).order_by(InterviewRound.id).all()
            for r in rounds:
                if r.scores:
                    for key in dimension_scores:
                        if key in r.scores:
                            dimension_scores[key].append(r.scores[key])

        dimensions = ["技术正确性", "回答完整性", "逻辑表达", "实战扩展"]
        scores = []
        for key in ["technical", "completeness", "expression", "practical"]:
            if dimension_scores[key]:
                scores.append(round(sum(dimension_scores[key]) / len(dimension_scores[key]), 2))
            else:
                scores.append(0)

        return {"dimensions": dimensions, "scores": scores}

    @staticmethod
    def get_weakness_cloud(db: Session, user_id: int) -> dict:
        sessions = db.query(InterviewSession).filter(
            InterviewSession.user_id == user_id,
            InterviewSession.status == "finished"
        ).all()

        all_weak_points = []
        for s in sessions:
            rounds = db.query(InterviewRound).filter(InterviewRound.session_id == s.id).order_by(InterviewRound.id).all()
            for r in rounds:
                if r.weak_points:
                    all_weak_points.extend(r.weak_points)

        counter = Counter(all_weak_points)
        items = [{"name": name, "value": count} for name, count in counter.most_common(20)]

        return {"items": items}
