"""Calling the model through OpenRouter.

The prompt and the result format are ready. The calling code is deliberately naive: a synchronous client
created anew on every request. It works for one manager clicking a button, and that is exactly what
TODO 2 and TODO 3 fix.
"""
import os
from dataclasses import dataclass, field

from openai import OpenAI, OpenAIError

from app.schemas import Product

MODEL = os.getenv("MODEL", "openai/gpt-4o-mini")
OPENROUTER_URL = "https://openrouter.ai/api/v1"

# Change the version whenever you change the prompt: it is part of the cache key (TODO 4),
# otherwise after a prompt change the cache keeps serving descriptions written by the old prompt.
PROMPT_VERSION = "v1"

SYSTEM_PROMPT = (
    "Ти пишеш описи товарів для українського інтернет-магазину. Пиши українською, 60–90 слів, двома абзацами: "
    "перший — для кого товар і яку проблему він вирішує, другий — ключові характеристики людською мовою. "
    "Використовуй лише характеристики з запиту, нічого не вигадуй. Без заголовків, списків і емодзі."
)


class LLMError(Exception):
    """The provider did not answer: timeout, 429, 5xx or a missing key. The API turns it into 502."""


@dataclass
class LLMResult:
    text: str
    usage: dict = field(default_factory=dict)  # {"prompt_tokens": ..., "completion_tokens": ...}


def build_messages(product: Product) -> list[dict]:
    lines = [f"Товар: {product.name}"]
    if product.category:
        lines.append(f"Категорія: {product.category}")
    if product.attributes:
        lines.append("Характеристики:")
        lines += [f"- {k.replace('_', ' ')}: {v}" for k, v in product.attributes.items()]
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": "\n".join(lines)}]


class LLM:
    def describe(self, product: Product) -> LLMResult:
        # TODO 2 (async). Two problems here:
        #   1) a new client (and a new HTTPS connection to OpenRouter) on every request;
        #   2) a synchronous call: while the model writes for 3–5 seconds, the worker waits and serves no one else.
        # Create AsyncOpenAI once in __init__, make describe `async def` and `await` the call.
        # Create the LLM object itself once in lifespan (app/main.py) and return it from get_llm (app/deps.py).
        # Add `async def aclose(self)` that closes the client: lifespan calls it on shutdown.
        # Docs: https://fastapi.tiangolo.com/async/ , https://fastapi.tiangolo.com/advanced/events/
        key = os.getenv("OPENROUTER_API_KEY")
        if not key:
            raise LLMError("OPENROUTER_API_KEY відсутній: скопіюйте .env.example у .env і вставте свій ключ")
        client = OpenAI(base_url=OPENROUTER_URL, api_key=key, timeout=60)
        try:
            resp = client.chat.completions.create(
                model=MODEL, messages=build_messages(product), temperature=0.7, max_tokens=400
            )
        except OpenAIError as e:
            raise LLMError(f"{type(e).__name__}: {e}") from e
        usage = resp.usage
        return LLMResult(
            text=(resp.choices[0].message.content or "").strip(),
            usage={"prompt_tokens": usage.prompt_tokens, "completion_tokens": usage.completion_tokens} if usage else {},
        )

    # TODO 3 (stream). Add an async generator that yields pieces of text as the model writes them:
    #
    #     async def stream(self, product: Product):
    #         ... client.chat.completions.create(..., stream=True)
    #         async for chunk in response:
    #             yield <text of the chunk>   # chunk.choices[0].delta.content, may be None or empty
    #
    # Wrap provider errors in LLMError, as describe does: the endpoint turns them into an `error` event.
    # Docs: https://openrouter.ai/docs/api/reference/streaming
