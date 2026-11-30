"""FastAPI dependencies: who is calling and which model client to use.

Endpoints get the LLM through Depends(get_llm), so tests swap it for a fake one with
app.dependency_overrides[get_llm] and never touch the network or your OpenRouter balance.
Docs: https://fastapi.tiangolo.com/advanced/testing-dependencies/
"""
import os

from fastapi import Header, HTTPException, Request

from app.llm import LLM

_llm = LLM()


def get_llm(request: Request):
    # TODO 2 (async): return the client created once in lifespan: `return request.app.state.llm`.
    return _llm


def allowed_keys() -> set[str]:
    return {k.strip() for k in os.getenv("API_KEYS", "").split(",") if k.strip()}


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    # TODO 1 (auth). Right now the service lets anyone in, and every request is paid from your OpenRouter key.
    # A request without the X-API-Key header, or with a key that is not in API_KEYS (.env), must get 401.
    # Return the key: the rate limit (TODO 5) counts requests per key.
    #     raise HTTPException(status_code=401, detail="...")
    return x_api_key or "anonymous"
