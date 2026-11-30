"""Shared test setup: a fake model and fakeredis. Tests never call OpenRouter and never need Docker.

    cd backend && pytest                         # everything
    pytest tests/test_todo3_stream.py -v         # one TODO
"""
import os

os.environ.setdefault("OPENROUTER_API_KEY", "test-key-not-used")
os.environ["API_KEYS"] = "dev-key-1,dev-key-2,dev-key-3"
os.environ["USE_FAKEREDIS"] = "1"

import fakeredis  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import cache  # noqa: E402
from app.deps import get_llm  # noqa: E402
from app.llm import LLMError, LLMResult  # noqa: E402
from app.main import app  # noqa: E402

KEY = {"X-API-Key": "dev-key-1"}
PRODUCT = {"name": "Термос Тиса Pro 4", "category": "Термоси", "attributes": {"об'єм_л": 0.5, "колір": "хакі"}}


class _Result(LLMResult):
    """Works both before and after TODO 2: `llm.describe(p).text` and `(await llm.describe(p)).text`."""

    def __await__(self):
        if False:
            yield
        return self


class FakeLLM:
    def __init__(self):
        self.calls = 0
        self.fail = False

    def describe(self, product):
        self.calls += 1
        if self.fail:
            raise LLMError("fake provider is down")
        return _Result(f"Опис №{self.calls}: {product.name}.", {"prompt_tokens": 50, "completion_tokens": 20})

    async def stream(self, product):
        self.calls += 1
        if self.fail:
            raise LLMError("fake provider is down")
        for word in f"Опис №{self.calls}: {product.name}.".split(" "):
            yield word + " "

    async def aclose(self):
        pass


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def client(fake_llm):
    cache._redis = fakeredis.FakeAsyncRedis(server=fakeredis.FakeServer(), decode_responses=True)
    app.dependency_overrides[get_llm] = lambda: fake_llm
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    cache._redis = None


def not_todo(r, n):
    """A clear failure message instead of a bare `assert 501 == 200`."""
    assert r.status_code != 501, f"TODO {n} ще не зроблено: {r.json()['detail']['where']}"
