"""TODO 3: SSE stream."""
import json

from conftest import KEY, PRODUCT, not_todo


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for block in text.replace("\r\n", "\n").strip().split("\n\n"):
        name, data = "message", ""
        for line in block.split("\n"):
            if line.startswith("event:"):
                name = line[6:].strip()
            elif line.startswith("data:"):
                data += line[5:].strip()
        if data:
            events.append((name, json.loads(data)))
    return events


def test_stream_sends_tokens_then_done(client):
    r = client.post("/api/describe/stream", json={"product": PRODUCT}, headers=KEY)
    not_todo(r, 3)
    assert r.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(r.text)
    names = [e[0] for e in events]
    assert names.count("token") >= 2, "текст має йти кількома подіями token"
    assert names[-1] == "done"
    assert "".join(d["text"] for n, d in events if n == "token").startswith("Опис №1")


def test_provider_error_becomes_error_event(client, fake_llm):
    fake_llm.fail = True
    r = client.post("/api/describe/stream", json={"product": PRODUCT}, headers=KEY)
    not_todo(r, 3)
    events = parse_sse(r.text)
    assert events and events[-1][0] == "error", "помилка провайдера має прийти подією error"
