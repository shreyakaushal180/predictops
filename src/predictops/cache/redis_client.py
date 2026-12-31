
from functools import lru_cache

from redis import Redis

from predictops.core.config import get_settings


@lru_cache(maxsize=1)
def get_redis_client() -> Redis:
    settings = get_settings()

    return Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
        health_check_interval=30,
    )


def check_redis_connection() -> bool:
    return bool(get_redis_client().ping())
