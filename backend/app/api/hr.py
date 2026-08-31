"""
人事面试模块 API
- POST /api/v1/hr/start                       生成公司介绍 + 五维度题目 + 建会话
- GET  /api/v1/hr/{session_id}/intro          读取公司介绍（阅读页刷新恢复）
- POST /api/v1/hr/{session_id}/reading-complete  标记阅读完成
- WS   /api/v1/hr/ws/{session_id}             面试长连接（评分/追问/跳过/结束）

WS 协议与简历面试完全一致：
客户端 → 服务端：{type:"answer", text} / {type:"skip"} / {type:"finish"} / {type:"ping"}
服务端 → 客户端：{type:"question",...} / {type:"answer_result",...} / {type:"error",...}
"""
from fastapi import (
    APIRouter,
    Depends,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, get_db
from app.core.dependencies import get_current_user
from app.core.security import decode_access_token
from app.models.user import User
from app.schemas.user import ApiResponse
from app.services.hr_interview import hr_interview_service

router = APIRouter(prefix="/api/v1/hr", tags=["人事面试"])


@router.post("/start", response_model=ApiResponse)
async def start_hr_interview(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """生成公司介绍 + 五维度题目，建会话。返回介绍供阅读页展示。"""
    company_name = data.get("company_name") or ""
    position = data.get("position") or ""
    difficulty = data.get("difficulty") or "中级"
    resume_id = data.get("resume_id")
    try:
        result = await hr_interview_service.start_session(
            db,
            user_id=current_user.id,
            company_name=company_name,
            position=position,
            difficulty=difficulty,
            resume_id=int(resume_id) if resume_id else None,
        )
    except ValueError as e:
        return ApiResponse(code=400, message=str(e), data=None)
    except Exception as e:
        return ApiResponse(code=500, message=f"人事面试初始化失败: {str(e)}", data=None)
    return ApiResponse(code=0, message="success", data=result)


@router.get("/{session_id}/intro", response_model=ApiResponse)
async def get_hr_intro(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """读取公司介绍（缓存 → DB 兜底），供阅读页刷新恢复。"""
    intro = await hr_interview_service.get_intro(db, session_id)
    if not intro:
        return ApiResponse(code=404, message="公司介绍不存在或已过期", data=None)
    return ApiResponse(code=0, message="success", data=intro)


@router.post("/{session_id}/reading-complete", response_model=ApiResponse)
async def complete_hr_reading(
    session_id: int,
    current_user: User = Depends(get_current_user),
):
    """标记阅读完成（埋点 hr_reading_complete），前端随后连 WS 开始面试。"""
    # 仅校验会话状态存在且属于当前用户
    state = await hr_interview_service.get_state(session_id)
    if not state or state.get("user_id") != current_user.id:
        return ApiResponse(code=404, message="会话不存在或已过期", data=None)
    return ApiResponse(
        code=0,
        message="success",
        data={"session_id": session_id, "total": len(state["questions"])},
    )


@router.websocket("/ws/{session_id}")
async def hr_interview_ws(
    websocket: WebSocket,
    session_id: int,
    token: str = Query(...),
):
    """人事面试 WebSocket 长连接（协议同简历面试）。

    客户端 → 服务端：{type:"answer", text} / {type:"skip"} / {type:"finish"} / {type:"ping"}
    服务端 → 客户端：{type:"question",...} / {type:"answer_result",...} / {type:"error",...}
    """
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
    except Exception:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    db = SessionLocal()
    try:
        state = await hr_interview_service.get_state(session_id)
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
                resp = await hr_interview_service.handle_answer(db, session_id, text)
                await websocket.send_json(resp)
                if resp.get("action") == "finished":
                    await websocket.close()
                    break

            elif mtype == "skip":
                resp = await hr_interview_service.handle_skip(db, session_id)
                await websocket.send_json(resp)
                if resp.get("action") == "finished":
                    await websocket.close()
                    break

            elif mtype == "finish":
                try:
                    summary = await hr_interview_service.finish_early(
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
