from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from redis import Redis
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.redis import get_redis
from app.models.interview import InterviewQuestion, InterviewSession
from app.models.user import User
from app.schemas.user import ApiResponse
from app.services.interview import InterviewService
from app.services.report import ReportService

router = APIRouter(prefix="/api/v1/report", tags=["报告"])


@router.get("/history", response_model=ApiResponse)
def get_history_list(
    page: int = 1,
    size: int = 10,
    position: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = ReportService.get_history_list(db, current_user.id, page, size, position, start_date, end_date)
    return ApiResponse(code=0, message="success", data=result)


@router.get("/share/{interview_id}", response_model=ApiResponse)
def get_shared_report(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """查看分享的报告（需登录）"""
    report = ReportService.get_report(db, current_user.id, interview_id)
    return ApiResponse(code=0, message="success", data=report)


@router.get("/{interview_id}", response_model=ApiResponse)
def get_report(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    report = ReportService.get_report(db, current_user.id, interview_id)
    return ApiResponse(code=0, message="success", data=report)


@router.post("/{interview_id}/retrain", response_model=ApiResponse)
def retrain_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """复制相同配置开始新面试"""
    session = db.query(InterviewSession).filter(
        InterviewSession.id == interview_id,
        InterviewSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="面试记录不存在")

    result = InterviewService.start_interview(
        db, current_user.id,
        position=session.position,
        difficulty=session.difficulty,
        interviewer_type=session.interviewer_type,
        voice_enabled=session.voice_enabled
    )
    return ApiResponse(code=0, message="success", data=result)


@router.put("/{interview_id}/weak-point/{index}/learned", response_model=ApiResponse)
def mark_weak_point_learned(
    interview_id: int,
    index: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """标记薄弱知识点为已学习"""
    result = ReportService.mark_weak_point_learned(db, current_user.id, interview_id, index)
    return ApiResponse(code=0, message="success", data=result)


@router.delete("/{interview_id}", response_model=ApiResponse)
def delete_report(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    print(f"[API] 收到删除请求: interview_id={interview_id}, user_id={current_user.id}")
    result = ReportService.delete_report(db, current_user.id, interview_id)
    print(f"[API] 删除处理完成: {result}")
    return ApiResponse(code=0, message="success", data=result)


@router.get("/question/{question_id}/answer", response_model=ApiResponse)
def get_question_answer(
    question_id: int,
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(get_current_user),
):
    """获取指定题目的参考答案（优先从缓存取）"""
    cache_key = f"answer:{question_id}"
    cached = redis.get(cache_key)
    if cached:
        return ApiResponse(code=0, message="success", data={"question_id": question_id, "reference_answer": cached})

    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        return ApiResponse(code=404, message="题目不存在", data=None)

    answer = question.reference_answer or ""
    redis.setex(cache_key, 3600, answer)
    return ApiResponse(code=0, message="success", data={"question_id": question_id, "reference_answer": answer})
