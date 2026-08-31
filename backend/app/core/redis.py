import redis
from .config import settings

_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    decode_responses=True,
    max_connections=10,
)
_pool = _client.connection_pool


def get_redis():
    r = redis.Redis(connection_pool=_pool, decode_responses=True)
    try:
        yield r
    finally:
        r.close()
