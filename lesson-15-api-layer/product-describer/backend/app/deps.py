"""FastAPI dependencies.

Endpoints get the model client through Depends(get_llm), so tests can swap it for a fake one
with app.dependency_overrides[get_llm].
"""
from fastapi import Request

from app.llm import LLM

_llm = LLM()


def get_llm(request: Request):
    return _llm
