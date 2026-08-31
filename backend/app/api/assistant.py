from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import json

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.interview import InterviewSession, InterviewRound
from app.models.resume import Resume
from app.schemas.user import ApiResponse
from app.services.deepseek import get_deepseek_service
from app.services import es_store

router = APIRouter(prefix="/api/v1/assistant", tags=["AI助手"])

_sessions: dict[int, list[dict]] = {}
MAX_HISTORY = 20

SYSTEM_PROMPT = """你是 InterviewPilot 的 AI 面试助手，帮助用户准备面试、分析简历、复盘面试表现。

你会收到以下用户上下文（如果用户已有数据）：
- 用户上传的简历信息（岗位、难度）
- 用户最近的面试记录（岗位、得分、薄弱点）

请基于这些信息提供针对性的建议。如果用户问你关于ta的简历或面试表现，请引用上下文中的具体数据回答。
如果用户的信息为空，请友好地建议ta先上传简历或进行一次面试。"""


def _get_history(user_id: int) -> list[dict]:
    if user_id not in _sessions:
        _sessions[user_id] = []
    return _sessions[user_id]


def _build_context(db: Session, user_id: int) -> str:
    """聚合用户简历 + 近期面试记录为上下文文本"""
    parts = []
    # 简历
    resumes = db.query(Resume).filter(Resume.user_id == user_id).order_by(Resume.id.desc()).limit(3).all()
    if resumes:
        parts.append("【用户简历】")
        for r in resumes:
            parts.append(f"- 岗位: {r.position or '未知'} | 难度: {r.difficulty} | 文件名: {r.filename}")
            # 从 ES 分片拼接完整简历文本（MySQL raw_text 只存了前 20000 字且复用路径为 None）
            full_text = ""
            try:
                chunks = es_store.fetch_resume_chunks(r.id)
                if chunks:
                    full_text = "\n".join(c.get("content", "") for c in chunks)
            except Exception:
                pass
            # 回退：ES 不可用时用 MySQL raw_text
            if not full_text and r.raw_text:
                full_text = r.raw_text
            if full_text:
                # 保留足够的上下文让 LLM 能回答问题（上限 3000 字）
                parts.append(f"  简历内容: {full_text[:3000]}")
            else:
                parts.append(f"  简历内容: （暂未解析，请先上传简历）")
    # 近期面试
    sessions = db.query(InterviewSession).filter(
        InterviewSession.user_id == user_id
    ).order_by(InterviewSession.id.desc()).limit(5).all()
    if sessions:
        parts.append("")
        parts.append("【近期面试记录】")
        for s in sessions:
            score_str = f"{float(s.total_score):.1f}" if s.total_score else "未评分"
            status = "进行中" if s.status == "ongoing" else "已完成"
            weak = s.report_json.get("weak_points", []) if s.report_json else []
            weak_str = "、".join(wp.get("knowledge", wp) if isinstance(wp, dict) else str(wp) for wp in weak[:3])
            parts.append(f"- {s.position}({s.difficulty}) | {status} | 得分: {score_str} | 薄弱点: {weak_str or '无'}")

    if not parts:
        return "用户暂未上传简历或参加面试，可建议ta开始。"
    return "\n".join(parts)


@router.post("/chat", response_model=ApiResponse)
async def chat_with_assistant(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """与AI面试助手对话（自动注入用户简历+面试上下文）"""
    svc = get_deepseek_service()
    if not svc:
        return ApiResponse(code=500, message="AI助手服务未初始化，请检查 DEEPSEEK_API_KEY 配置", data=None)

    query = data.get("query", "").strip()
    if not query:
        return ApiResponse(code=400, message="消息不能为空", data=None)

    history = _get_history(current_user.id)

    # 新会话：注入系统提示 + 用户上下文
    if not history:
        ctx = _build_context(db, current_user.id)
        history.append({"role": "system", "content": SYSTEM_PROMPT + "\n\n" + ctx})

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
