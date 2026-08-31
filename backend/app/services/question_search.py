"""
题目语义检索服务（基于 ES kNN + embedding）

职责：
- search_similar：用文本/向量做语义检索，叠加 filter + 混合排序(相似度×0.7 + 热度×0.3) + 时间衰减
- increment_usage：复用命中后累加热度（ES usage_count + MySQL QuestionReuseStats）
- record_reuse_score：面试结束后回写复用题得分，触发自动降权

全部 best-effort：ES/embedding 异常返回空列表，不阻塞面试主流程。
"""
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.llm.embedding import embedding_service
from app.models.interview import InterviewQuestion, QuestionReuseStats
from app.services import es_question_store


class QuestionSearchService:
    def __init__(self):
        self._embed = embedding_service

    # ───────────────────────── 语义检索 ─────────────────────────

    async def search_similar(
        self,
        *,
        query_text: Optional[str] = None,
        query_vector: Optional[list[float]] = None,
        difficulty: Optional[str] = None,
        position: Optional[str] = None,
        question_type: Optional[str] = "generic",
        min_score: Optional[float] = None,
        top_k: Optional[int] = None,
        exclude_ids: Optional[list[int]] = None,
    ) -> list[dict]:
        """语义检索相似题目。返回 [{question_id, stem, reference_answer, category, tags,
        difficulty, cosine_sim, source_resume_id, is_generic, usage_count}]。"""
        try:
            if query_vector is None:
                if not query_text or not query_text.strip():
                    return []
                query_vector = self._embed.embed(query_text)
            if not query_vector:
                return []
        except Exception as e:
            print(f"[检索] embedding 失败，降级返回空: {e}")
            return []

        top_k = top_k or settings.ES_MAX_SIMILAR_RESULTS
        hits = es_question_store.search_similar(
            query_vector,
            difficulty=difficulty,
            position=position,
            question_type=question_type,
            min_score=min_score,
            top_k=top_k * 2,  # 多取用于混合排序后裁剪
            exclude_ids=exclude_ids,
        )
        if not hits:
            return []

        # 混合排序：相似度 70% + 热度 30%；叠加时间衰减
        now = datetime.utcnow()
        max_usage = max((h.get("usage_count", 0) for h in hits), default=1) or 1
        for h in hits:
            sim = float(h.get("cosine_sim", 0.0))
            usage = float(h.get("usage_count", 0)) / max_usage
            h["_rank"] = sim * 0.7 + usage * 0.3
            h["_rank"] *= self._time_decay(h.get("create_time"), now)

        hits.sort(key=lambda h: h.get("_rank", 0.0), reverse=True)
        return hits[:top_k]

    @staticmethod
    def _time_decay(create_time, now: datetime) -> float:
        """时间衰减：近7天×1.0 / 7-30天×0.9 / 30-90天×0.7 / >90天×0.5。"""
        if not create_time:
            return 0.7
        try:
            ct = create_time
            if isinstance(create_time, str):
                ct = datetime.fromisoformat(create_time.replace("Z", ""))
            age_days = (now - ct).days
        except Exception:
            return 0.7
        if age_days <= 7:
            return 1.0
        if age_days <= 30:
            return 0.9
        if age_days <= 90:
            return 0.7
        return 0.5

    # ───────────────────────── 热度 / 质量回写 ─────────────────────────

    async def increment_usage(self, db: Session, question_id: int) -> None:
        """复用命中后：ES usage_count++ + MySQL QuestionReuseStats upsert。"""
        try:
            es_question_store.increment_usage(question_id)
        except Exception:
            pass
        try:
            stats = (
                db.query(QuestionReuseStats)
                .filter(QuestionReuseStats.question_id == question_id)
                .first()
            )
            if stats:
                stats.reuse_count = (stats.reuse_count or 0) + 1
                stats.last_reused_at = datetime.now()
            else:
                db.add(QuestionReuseStats(
                    question_id=question_id,
                    reuse_count=1,
                    last_reused_at=datetime.now(),
                ))
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"[检索] usage 统计更新失败 (question_id={question_id}): {e}")

    async def record_reuse_score(self, db: Session, question_id: int, score: float) -> None:
        """面试结束后回写复用题得分，滚动更新 avg_score / positive_rate 并自动降权。"""
        try:
            es_question_store.increment_usage(question_id)  # 复用次数 +1
        except Exception:
            pass
        try:
            stats = (
                db.query(QuestionReuseStats)
                .filter(QuestionReuseStats.question_id == question_id)
                .first()
            )
            positive = 1.0 if score >= 60.0 else 0.0
            if stats:
                n = (stats.reuse_count or 0) + 1
                prev_avg = float(stats.avg_score or 0.0)
                prev_pos = float(stats.positive_feedback_rate or 0.0)
                stats.reuse_count = n
                stats.avg_score = round((prev_avg * (n - 1) + score) / n, 2)
                stats.positive_feedback_rate = round((prev_pos * (n - 1) + positive) / n, 4)
                stats.last_reused_at = datetime.now()
            else:
                stats = QuestionReuseStats(
                    question_id=question_id,
                    reuse_count=1,
                    avg_score=round(score, 2),
                    positive_feedback_rate=round(positive, 4),
                    last_reused_at=datetime.now(),
                )
                db.add(stats)
            db.flush()

            # 自动降权
            pos_rate = float(stats.positive_feedback_rate or 0.0)
            if pos_rate < 0.2:
                stats.quality_flag = "bad"
            elif pos_rate < 0.4:
                stats.quality_flag = "warning"
            else:
                stats.quality_flag = "good"
            db.commit()

            try:
                es_question_store.update_quality_flag(question_id, stats.quality_flag)
            except Exception:
                pass
        except Exception as e:
            db.rollback()
            print(f"[检索] 复用得分回写失败 (question_id={question_id}): {e}")


question_search_service = QuestionSearchService()
