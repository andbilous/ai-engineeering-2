"""Rate limit per API key.

TODO 5 (rate limit). One manager's script stuck in a loop must not burn the whole shop's OpenRouter budget.
Limit: RATE_LIMIT requests per WINDOW seconds per key (fixed window).

    key = f"rl:{api_key}:{int(time.time()) // WINDOW}"
    INCR key and EXPIRE key WINDOW in one transaction:  async with r.pipeline(transaction=True) as pipe: ...

If INCR returned more than RATE_LIMIT, raise HTTPException(429) with the header Retry-After = seconds until the
window ends. Then call it from the dependency rate_limited below: the paid endpoints (describe, stream, batch)
already depend on it. The check runs BEFORE the cache: a request answered from the cache counts too, otherwise
the limit says nothing about load.

Why a dependency and not a call inside the endpoint: the stream endpoint (TODO 3) has already sent status 200
when its body starts running, so a 429 raised there cannot reach the client. Dependencies run before that.

Why one transaction: if the process dies between INCR and EXPIRE, the key stays forever and the user is
blocked until someone deletes it by hand.
Docs: https://redis.io/docs/latest/commands/incr/ , https://www.rfc-editor.org/rfc/rfc6585#section-4
"""
import time  # noqa: F401  (you will need it)

from fastapi import Depends, HTTPException  # noqa: F401

from app.cache import get_redis  # noqa: F401
from app.deps import require_api_key

RATE_LIMIT = 10
WINDOW = 60  # seconds


async def check_rate_limit(api_key: str) -> None:
    raise NotImplementedError("TODO 5: app/ratelimit.py check_rate_limit")


async def rate_limited(api_key: str = Depends(require_api_key)) -> str:
    # TODO 5: await check_rate_limit(api_key)
    return api_key
