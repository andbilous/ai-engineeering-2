"""Support bot of the shop. It answers correctly, and this is the file you may change in any way.

bench.py talks to it through two functions, keep their contract:

    reply(history) -> iterator
        history: [{"role": "user" | "assistant", "content": "..."}, ...], the last message is the client's question.
        Yields pieces of the answer text (str) and, for every model call, its usage (dict, see _usage below).

    nightly_report(dialogs) -> [(summary, [usage, ...]), ...]
        dialogs: [{"id": ..., "messages": [...]}, ...]; one short summary per dialog, in the same order.
"""
import os
import uuid
from datetime import datetime
from pathlib import Path

from openai import OpenAI

HERE = Path(__file__).resolve().parent
POLICY = (HERE / "data" / "policy.md").read_text(encoding="utf-8")
MODEL = "openai/gpt-4.1"

client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.getenv("OPENROUTER_API_KEY", "missing"), timeout=120)



def _system(topic: str | None = None) -> str:
    parts = [
        f"Сьогодні {datetime.now().isoformat(timespec='seconds')}. Звернення №{uuid.uuid4().hex[:8]}.",
        "Ти консультант служби підтримки інтернет-магазину. Відповідай клієнту дуже детально й розгорнуто: "
        "поясни всі умови, додай корисні поради й перелічи пов'язані правила, щоб у клієнта не лишилося жодного питання.",
    ]
    if topic:
        parts.append(f"Тема звернення: {topic}.")
    parts.append("Правила магазину:\n\n" + POLICY)
    return "\n\n".join(parts)


def _usage(resp) -> dict:
    u = resp.usage
    details = getattr(u, "prompt_tokens_details", None)
    return {
        "model": resp.model,
        "prompt_tokens": u.prompt_tokens,
        "cached_tokens": (getattr(details, "cached_tokens", 0) or 0) if details else 0,
        "completion_tokens": u.completion_tokens,
        "cost": getattr(u, "cost", None),  # OpenRouter returns the charged amount with every response
    }


def _ask(messages: list[dict]) -> tuple[str, dict]:
    resp = client.chat.completions.create(model=MODEL, messages=messages, max_tokens=2000, temperature=0.3)
    return resp.choices[0].message.content or "", _usage(resp)


def reply(history: list[dict]):
    topic, usage = _ask(
        [{"role": "system", "content": _system()}, *history,
         {"role": "user", "content": "Визнач тему звернення одним словом: доставка, оплата, повернення, гарантія, бонуси або інше."}]
    )
    yield usage
    answer, usage = _ask([{"role": "system", "content": _system(topic.strip())}, *history])
    yield usage
    yield answer


def nightly_report(dialogs: list[dict]) -> list[tuple[str, list[dict]]]:
    report = []
    for d in dialogs:
        transcript = "\n".join(f"{m['role']}: {m['content']}" for m in d["messages"])
        summary, usage = _ask(
            [{"role": "system", "content": _system()},
             {"role": "user", "content": "Підсумуй діалог одним реченням: тема і чи вирішено питання.\n\n" + transcript}]
        )
        report.append((summary, [usage]))
    return report
