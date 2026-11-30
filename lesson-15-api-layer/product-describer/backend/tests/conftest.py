"""Shared test setup: a fake model, so tests never call OpenRouter.

    cd backend && pytest                         # everything
"""
import os

os.environ.setdefault("OPENROUTER_API_KEY", "test-key-not-used")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.deps import get_llm  # noqa: E402
from app.llm import LLMError, LLMResult  # noqa: E402
from app.main import app  # noqa: E402

KEY = {"X-API-Key": "dev-key-1"}
PRODUCT = {"name": "Термос Тиса Pro 4", "category": "Термоси", "attributes": {"об'єм_л": 0.5, "колір": "хакі"}}


class FakeLLM:
    def __init__(self):
        self.calls = 0
        self.fail = False

    def describe(self, product):
        self.calls += 1
        if self.fail:
            raise LLMError("fake provider is down")
        return LLMResult(f"Опис №{self.calls}: {product.name}.", {"prompt_tokens": 50, "completion_tokens": 20})


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def client(fake_llm):
    app.dependency_overrides[get_llm] = lambda: fake_llm
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

