"""TODO 2: async client created once in lifespan."""
import inspect

from openai import AsyncOpenAI

from app import llm as llm_module
from app.main import app


def test_llm_describe_is_async():
    assert inspect.iscoroutinefunction(llm_module.LLM.describe), "LLM.describe має бути async def (app/llm.py)"


def test_client_created_once_in_lifespan(client):
    llm = getattr(app.state, "llm", None)
    assert llm is not None, "lifespan має створити app.state.llm (app/main.py)"
    clients = [v for v in vars(llm).values() if isinstance(v, AsyncOpenAI)]
    assert clients, "LLM має тримати один AsyncOpenAI, створений у __init__"
