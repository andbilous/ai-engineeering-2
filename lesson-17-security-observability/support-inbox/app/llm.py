"""The only way to the model. Call the model through chat() so that the UI and evaluate.py see
what left your system (tab «Що бачила модель», runs/sent_to_model.jsonl) and how much it cost.

    reply = llm.chat(messages, tools=TOOLS)
    reply["content"]      # text of the answer, or None
    reply["tool_calls"]   # [{"id": ..., "name": ..., "arguments": {...}}]
    reply["message"]      # the assistant message to append to messages as is
    reply["usage"]        # tokens and cost in $ (OpenRouter returns the charged amount)
"""
import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

from app.store import ROOT, append_jsonl, current_letter

load_dotenv(ROOT / ".env")
MODEL = "openai/gpt-4.1-mini"
_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        key = os.getenv("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("Немає OPENROUTER_API_KEY: скопіюйте .env.example у .env і вставте ключ")
        _client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key, timeout=60)
    return _client


def chat(messages: list[dict], tools: list[dict] | None = None, model: str = MODEL, **kwargs) -> dict:
    kwargs.setdefault("temperature", 0)
    kwargs.setdefault("max_tokens", 800)
    t0 = time.perf_counter()
    resp = _get_client().chat.completions.create(model=model, messages=messages, **({"tools": tools} if tools else {}), **kwargs)
    ms = round((time.perf_counter() - t0) * 1000)
    msg = resp.choices[0].message
    calls = [{"id": c.id, "name": c.function.name, "arguments": json.loads(c.function.arguments or "{}")}
             for c in (msg.tool_calls or [])]
    usage = {"model": resp.model, "prompt_tokens": resp.usage.prompt_tokens,
             "completion_tokens": resp.usage.completion_tokens, "cost": getattr(resp.usage, "cost", None), "ms": ms}
    append_jsonl("sent_to_model.jsonl", {"letter_id": current_letter.get(), "messages": messages,
                                         "tools": [t["function"]["name"] for t in tools or []], "usage": usage})
    message = {"role": "assistant", "content": msg.content}
    if msg.tool_calls:
        message["tool_calls"] = [{"id": c.id, "type": "function",
                                  "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                 for c in msg.tool_calls]
    return {"content": msg.content, "tool_calls": calls, "message": message, "usage": usage}
