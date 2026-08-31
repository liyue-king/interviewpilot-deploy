"""
简历面试模块 API
- POST /api/v1/resume/upload          上传简历 + 选择难度 → LLM 提取题目（题库复用）
- GET  /api/v1/resume/list            我的简历列表
- GET  /api/v1/resume/{id}/chunks     简历正文分片（从 ES 读取）
- POST /api/v1/resume/interview/start 开始简历面试（建会话 + Redis 状态）
- WS   /api/v1/resume/ws/{session_id} 面试长连接（评分/追问/跳过/结束）
"""
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Query,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, get_db
from app.core.dependencies import get_current_user
from app.core.security import decode_access_token
from app.models.user import User
from app.schemas.user import ApiResponse
from app.services.resume import resume_service
from app.services.resume_interview import resume_interview_service
from app.services import es_store

router = APIRouter(prefix="/api/v1/resume", tags=["简历面试"])


@router.post("/upload", response_model=ApiResponse)
async def upload_resume(
    file: UploadFile = File(...),
    difficulty: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """上传简历并提取面试题。同简历+同难度直接复用题库，不调 LLM。"""
    content = await file.read()
    if not content:
        return ApiResponse(code=400, message="文件内容为空", data=None)
    try:
        result = await resume_service.process_upload(
            db,
            user_id=current_user.id,
            filename=file.filename or "resume",
            content=content,
            difficulty=difficulty,
        )
    except ValueError as e:
        return ApiResponse(code=400, message=str(e), data=None)
    except Exception as e:
        return ApiResponse(code=500, message=f"简历分析失败: {str(e)}", data=None)

    return ApiResponse(
        code=0,
        message="success",
        data={
            "resume_id": result["resume_id"],
            "position": result["position"],
            "difficulty": result["difficulty"],
            "reused": result["reused"],
            "question_count": len(result["questions"]),
            "questions": [
                {"id": q.get("id"), "question": q["question"], "category": q.get("category", "")}
                for q in result["questions"]
            ],
        },
    )


@router.get("/list", response_model=ApiResponse)
def list_resumes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ApiResponse(
        code=0,
        message="success",
        data=resume_service.list_resumes(db, current_user.id),
    )


@router.get("/{resume_id}/chunks", response_model=ApiResponse)
def get_resume_chunks(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取简历正文分片（从 Elasticsearch 读取，供直接访问与分析）。"""
    resume = resume_service.get_resume(db, resume_id, current_user.id)
    if not resume:
        return ApiResponse(code=404, message="简历不存在", data=None)
    chunks = es_store.fetch_resume_chunks(resume_id)
    if not chunks:
        return ApiResponse(code=0, message="该简历暂无分片数据", data=[])
    return ApiResponse(
        code=0,
        message="success",
        data={k: v for k, v in chunks[0].items() if k != "content"}
        if False else chunks,  # 返回完整分片
    )


@router.post("/interview/start", response_model=ApiResponse)
async def start_resume_interview(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume_id = data.get("resume_id")
    if not resume_id:
        return ApiResponse(code=400, message="缺少 resume_id", data=None)
    try:
        result = await resume_interview_service.start_session(
            db, user_id=current_user.id, resume_id=int(resume_id)
        )
    except ValueError as e:
        return ApiResponse(code=400, message=str(e), data=None)
    return ApiResponse(code=0, message="success", data=result)


@router.websocket("/ws/{session_id}")
async def resume_interview_ws(
    websocket: WebSocket,
    session_id: int,
    token: str = Query(...),
):
    """面试 WebSocket 长连接。

    客户端 → 服务端：{type:"answer", text} / {type:"skip"} / {type:"finish"} / {type:"ping"}
    服务端 → 客户端：{type:"question",...} / {type:"answer_result",...} / {type:"error",...}
    """
    # 鉴权：浏览器 WS 无法带 Header，token 走 query
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
    except Exception:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    db = SessionLocal()
    try:
        state = await resume_interview_service.get_state(session_id)
        if not state or state["user_id"] != user_id:
            await websocket.send_json({"type": "error", "message": "会话不存在或已过期"})
            await websocket.close()
            return

        # 连接即下发当前题（支持断线重连恢复进度）
        idx = state["idx"]
        questions = state["questions"]
        await websocket.send_json(
            {
                "type": "question",
                "round": idx + 1,
                "total": len(questions),
                "question": state["pending_follow_up"] or state["current_round"]["question"],
                "is_follow_up": bool(state["pending_follow_up"]),
                "position": state["position"],
                "difficulty": state["difficulty"],
            }
        )

        while True:
            msg = await websocket.receive_json()
            mtype = msg.get("type")

            if mtype == "answer":
                text = (msg.get("text") or "").strip()
                if not text:
                    await websocket.send_json({"type": "error", "message": "回答内容为空"})
                    continue
                resp = await resume_interview_service.handle_answer(db, session_id, text)
                await websocket.send_json(resp)
                if resp.get("action") == "finished":
                    await websocket.close()
                    break

            elif mtype == "skip":
                resp = await resume_interview_service.handle_skip(db, session_id)
                await websocket.send_json(resp)
                if resp.get("action") == "finished":
                    await websocket.close()
                    break

            elif mtype == "finish":
                try:
                    summary = await resume_interview_service.finish_early(
                        db, session_id, user_id
                    )
                    await websocket.send_json(
                        {"type": "answer_result", "action": "finished", **summary}
                    )
                except ValueError as e:
                    await websocket.send_json({"type": "error", "message": str(e)})
                await websocket.close()
                break

            elif mtype == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await websocket.close(code=1011)
        except Exception:
            pass
    finally:
        db.close()
