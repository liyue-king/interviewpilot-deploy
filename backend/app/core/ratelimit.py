"""基于 Redis 的简易限流（固定窗口 + 最小动作间隔）

用于登录、发验证码等敏感接口防刷：
- check_rate_limit: 窗口内最大次数（如登录 5 次/分/账号）
- check_action_interval: 同一动作最小间隔（如发验证码 60s 一次）
"""
import redis as redis_lib
from fastapi import HTTPException

from .redis import _pool


def check_rate_limit(key: str, max_count: int, window_seconds: int,
                     message: str = "请求过于频繁，请稍后再试") -> None:
    """固定窗口计数限流，超限抛 429。"""
    r = redis_lib.Redis(connection_pool=_pool, decode_responses=True)
    try:
        k = f"rl:{key}"
        count = r.incr(k)
        if count == 1:
            r.expire(k, window_seconds)
        if count > max_count:
            raise HTTPException(status_code=429, detail=message)
    finally:
        r.close()


def check_action_interval(key: str, interval_seconds: int,
                          message: str = "操作过于频繁，请稍后再试") -> None:
    """同一动作的最小间隔（SET NX EX），间隔内重复调用抛 429。"""
    r = redis_lib.Redis(connection_pool=_pool, decode_responses=True)
    try:
        ok = r.set(f"rl:iv:{key}", "1", ex=interval_seconds, nx=True)
        if not ok:
            raise HTTPException(status_code=429, detail=message)
    finally:
        r.close()
