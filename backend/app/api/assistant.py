from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import json

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.user import ApiResponse
from app.services.deepseek import get_deepseek_service

router = APIRouter(prefix="/api/v1/assistant", tags=["AI助手"])

_sessions: dict[int, list[dict]] = {}
MAX_HISTORY = 20


def _get_history(user_id: int) -> list[dict]:
    if user_id not in _sessions:
        _sessions[user_id] = []
    return _sessions[user_id]


@router.post("/chat", response_model=ApiResponse)
async def chat_with_assistant(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """与AI面试助手对话"""
    svc = get_deepseek_service()
    if not svc:
        return ApiResponse(code=500, message="AI助手服务未初始化，请检查 DEEPSEEK_API_KEY 配置", data=None)

    query = data.get("query", "").strip()
    if not query:
        return ApiResponse(code=400, message="消息不能为空", data=None)

    history = _get_history(current_user.id)
    history.append({"role": "user", "content": query})

    try:
        answer = await svc.chat(history)
        history.append({"role": "assistant", "content": answer})
        if len(history) > MAX_HISTORY:
            del history[:2]
        return ApiResponse(code=0, message="success", data={"answer": answer})
    except Exception as e:
        return ApiResponse(code=500, message=f"AI助手请求失败: {str(e)}", data=None)


@router.post("/chat/stream")
async def chat_stream(
    data: dict,
    current_user: User = Depends(get_current_user),
):
    """与AI面试助手对话（流式）"""
    svc = get_deepseek_service()
    if not svc:
        raise HTTPException(status_code=500, detail="AI助手服务未初始化")

    query = data.get("query", "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="消息不能为空")

    history = _get_history(current_user.id)
    history.append({"role": "user", "content": query})

    async def event_stream():
        full_answer = ""
        try:
            async for chunk in svc.chat_stream(history):
                full_answer += chunk
                yield f"data: {json.dumps({'content': chunk})}\n\n"
            history.append({"role": "assistant", "content": full_answer})
            if len(history) > MAX_HISTORY:
                del history[:2]
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/history", response_model=ApiResponse)
async def get_history(
    current_user: User = Depends(get_current_user),
):
    """获取当前会话的对话历史"""
    history = _get_history(current_user.id)
    return ApiResponse(code=0, message="success", data=history)


@router.delete("/history", response_model=ApiResponse)
async def clear_history(
    current_user: User = Depends(get_current_user),
):
    """清空当前会话"""
    _sessions[current_user.id] = []
    return ApiResponse(code=0, message="已清空对话历史", data=None)
