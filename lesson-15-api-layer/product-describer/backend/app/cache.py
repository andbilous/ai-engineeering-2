"""Redis connection and the description cache.

get_redis() is ready: real Redis from REDIS_URL, or fakeredis in memory when USE_FAKEREDIS=1 (no Docker needed,
same commands). The client is asynchronous (redis.asyncio), so every call is awaited.
Docs: https://redis.io/docs/latest/develop/clients/redis-py/ , https://github.com/cunla/fakeredis-py
"""
import os

from app.schemas import Product

CACHE_TTL = 3600  # seconds

_redis = None


def get_redis():
    global _redis
    if _redis is None:
        if os.getenv("USE_FAKEREDIS") == "1":
            import fakeredis

            _redis = fakeredis.FakeAsyncRedis(decode_responses=True)
        else:
            import redis.asyncio as redis

            _redis = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    return _redis


# TODO 4 (cache). Two managers open the same product and press «Згенерувати»: the model is paid twice
# for the same text. Implement the three functions below and use them in POST /api/describe (app/main.py).
#
# cache_key: the key must contain everything the answer depends on. Normalise the product so that
# attribute order and extra spaces do not change the key: json.dumps(..., sort_keys=True, ensure_ascii=False),
# then sha256. Add model and prompt_version: after a prompt change old descriptions must not be served.
#
# cache_get / cache_set: SET with EX=CACHE_TTL. Cache only successful answers, never errors.
# fresh=true («Ще варіант») skips cache_get but still writes the new text with cache_set.
# Docs: https://redis.io/docs/latest/commands/set/


def cache_key(product: Product, model: str, prompt_version: str) -> str:
    raise NotImplementedError("TODO 4: app/cache.py cache_key")


async def cache_get(key: str) -> dict | None:
    """Return {"description": ..., "usage": {...}} or None."""
    raise NotImplementedError("TODO 4: app/cache.py cache_get")


async def cache_set(key: str, value: dict) -> None:
    raise NotImplementedError("TODO 4: app/cache.py cache_set")
