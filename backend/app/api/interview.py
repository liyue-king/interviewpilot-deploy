from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.user import ApiResponse
from app.services.interview import InterviewService
import app.services.iflytek as iflytek_mod

router = APIRouter(prefix="/api/v1/interview", tags=["面试"])


@router.get("/profiles", response_model=ApiResponse)
def get_profiles(db: Session = Depends(get_db)):
    profiles = InterviewService.get_interviewer_profiles(db)
    return ApiResponse(
        code=0,
        message="success",
        data=[
            {
                "id": p.id,
                "name": p.name,
                "avatar_url": p.avatar_url,
                "style_tag": p.style_tag,
            }
            for p in profiles
        ],
    )


@router.post("/start", response_model=ApiResponse)
def start_interview(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = InterviewService.start_interview(
        db,
        user_id=current_user.id,
        position=data.get("position"),
        difficulty=data.get("difficulty"),
        interviewer_type=data.get("interviewer_type"),
        voice_enabled=data.get("voice_enabled", True),
    )
    return ApiResponse(code=0, message="success", data=result)


@router.post("/answer", response_model=ApiResponse)
async def submit_answer(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        result = await InterviewService.submit_answer(
            db,
            user_id=current_user.id,
            interview_id=data.get("interview_id"),
            question_stem=data.get("question_stem"),
            user_answer=data.get("user_answer"),
        )
        return ApiResponse(code=0, message="success", data=result)
    except HTTPException as e:
        return ApiResponse(code=e.status_code, message=e.detail, data=None)


@router.get("/status/{interview_id}", response_model=ApiResponse)
def get_status(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.interview import InterviewSession, InterviewRound

    session = db.query(InterviewSession).filter(
        InterviewSession.id == interview_id,
        InterviewSession.user_id == current_user.id,
    ).first()
    if not session:
        return ApiResponse(code=404, message="面试不存在", data=None)

    rounds = db.query(InterviewRound).filter(
        InterviewRound.session_id == interview_id
    ).order_by(InterviewRound.id).all()

    current_round = None
    question_titles = []
    for r in rounds:
        question_titles.append(r.question_stem[:30] if r.question_stem else None)
        if r.question_stem:
            current_round = {
                "round": len([x for x in rounds if x.id <= r.id]),
                "question_id": r.question_id,
                "stem": r.question_stem,
                "category": "",
            }

    duration = 0
    if session.end_time and session.start_time:
        duration = int((session.end_time - session.start_time).total_seconds() / 60)
    summary_text = session.report_json.get("summary", "") if session.report_json else ""

    return ApiResponse(
        code=0,
        message="success",
        data={
            "interview_id": session.id,
            "status": session.status,
            "position": session.position,
            "difficulty": session.difficulty,
            "total_score": float(session.total_score) if session.total_score else None,
            "duration_minutes": duration,
            "completed_rounds": len(rounds),
            "total_rounds": 10,
            "summary": summary_text,
            "current_round": current_round,
            "question_titles": question_titles,
        },
    )


@router.post("/end/{interview_id}", response_model=ApiResponse)
def end_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        result = InterviewService.end_interview(db, current_user.id, interview_id)
        return ApiResponse(code=0, message="success", data=result)
    except HTTPException as e:
        return ApiResponse(code=e.status_code, message=e.detail, data=None)


@router.post("/transcribe", response_model=ApiResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    if not iflytek_mod.iflytek_service:
        return ApiResponse(code=500, message="语音服务未初始化", data=None)

    try:
        audio_data = await file.read()
        text = await iflytek_mod.iflytek_service.recognize_from_wav(audio_data)
        return ApiResponse(
            code=0,
            message="success",
            data={"text": text, "language": "zh_cn"},
        )
    except Exception as e:
        return ApiResponse(code=500, message=f"语音识别失败: {str(e)}", data=None)


@router.post("/synthesize", response_model=ApiResponse)
async def synthesize_speech(
    data: dict,
    current_user: User = Depends(get_current_user),
):
    if not iflytek_mod.iflytek_service:
        return ApiResponse(code=500, message="语音服务未初始化", data=None)

    text = data.get("text", "").strip()
    if not text:
        return ApiResponse(code=400, message="文本不能为空", data=None)

    try:
        audio_data = await iflytek_mod.iflytek_service.synthesize(text)
        wav_data = iflytek_mod.iflytek_service.pcm_to_wav(audio_data)

        import base64

        audio_b64 = base64.b64encode(wav_data).decode("utf-8")
        return ApiResponse(
            code=0,
            message="success",
            data={"audio": audio_b64, "format": "wav", "text": text},
        )
    except Exception as e:
        return ApiResponse(code=500, message=f"语音合成失败: {str(e)}", data=None)
