"""Calling the model through OpenRouter."""
import os
from dataclasses import dataclass, field

from openai import OpenAI, OpenAIError

from app.schemas import Product

MODEL = os.getenv("MODEL", "openai/gpt-4o-mini")
OPENROUTER_URL = "https://openrouter.ai/api/v1"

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
