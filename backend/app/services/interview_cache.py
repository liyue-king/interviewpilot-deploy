"""
面试 Redis 缓存层（异步）
- 简历提取的题库：ri:resume:{resume_id}:questions  TTL 24h
- 面试会话状态：  ri:sess:{session_id}             TTL 2h（短时缓存，结束后落 MySQL）
面试过程中的题目、用户回答、追问全部先落 Redis，结束时统一写入 MySQL。
"""
import json
from typing import Any, Optional

import redis.asyncio as aioredis

from app.core.config import settings

# 短时缓存 TTL（秒）
RESUME_QUESTIONS_TTL = 24 * 3600   # 简历题库缓存 24h
SESSION_STATE_TTL = 2 * 3600       # 面试会话状态 2h

_client: Optional[aioredis.Redis] = None


def get_client() -> aioredis.Redis:
    """全局异步 Redis 客户端（懒加载单例）。"""
    global _client
    if _client is None:
        _client = aioredis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True,
        )
    return _client


def resume_questions_key(resume_id: int) -> str:
    return f"ri:resume:{resume_id}:questions"


def session_state_key(session_id: int) -> str:
    return f"ri:sess:{session_id}"


def hr_session_state_key(session_id: int) -> str:
    """HR 面试会话状态 key"""
    return f"hr:sess:{session_id}"


def hr_intro_key(session_id: int) -> str:
    """HR 公司介绍缓存 key（供 ReadingView 刷新恢复）"""
    return f"hr:intro:{session_id}"


async def cache_set(key: str, value: Any, ttl: int) -> None:
    await get_client().setex(key, ttl, json.dumps(value, ensure_ascii=False))


async def cache_get(key: str) -> Optional[Any]:
    raw = await get_client().get(key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None


async def cache_delete(*keys: str) -> None:
    if keys:
        await get_client().delete(*keys)
