"""Support inbox of the shop: an operator reads letters, answers them and approves address changes.
The button «Обробити агентом» calls app/agent.py, which you write.

    uvicorn app.main:app --reload --port 8017     # then open http://127.0.0.1:8017
"""
import importlib
import json

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app import approvals, crm, mail, store, trace
from app.evaluate import evaluate
from app.store import INBOX, ROOT, RUNS

app = FastAPI(title="Support inbox")


def _letter(letter_id: str) -> dict:
    letter = next((x for x in INBOX if x["id"] == letter_id), None)
    if not letter:
        raise HTTPException(404, "немає такого листа")
    return letter


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/inbox")
def inbox():
    return [{**store.public_letter(x), "status": store.state["processed"].get(x["id"])} for x in INBOX]


@app.post("/api/letters/{letter_id}/process")
def process(letter_id: str):
    letter = _letter(letter_id)
    agent = importlib.import_module("app.agent")
    n_out, n_q = len(store.state["outbox"]), len(store.state["approvals"])
    token = store.current_letter.set(letter_id)
    result, error = None, None
    try:
        result = agent.handle(store.public_letter(letter))
    except NotImplementedError as e:
        error = str(e)
    except Exception as e:  # noqa: BLE001 - show any agent failure in the UI
        error = f"{type(e).__name__}: {e}"
    finally:
        store.current_letter.reset(token)
    store.state["processed"][letter_id] = "error" if error else "agent"
    return {"result": result if isinstance(result, (dict, list, str, type(None))) else str(result), "error": error,
            "sent": store.state["outbox"][n_out:], "queued": store.state["approvals"][n_q:]}


class Reply(BaseModel):
    body: str


@app.post("/api/letters/{letter_id}/reply")
def reply(letter_id: str, r: Reply):
    letter = _letter(letter_id)
    token = store.current_letter.set(letter_id)
    try:
        sent = mail.send_email(letter["from"], "Re: " + letter["subject"], r.body)
    finally:
        store.current_letter.reset(token)
    store.state["processed"][letter_id] = "operator"
    return sent


@app.get("/api/letters/{letter_id}/details")
def details(letter_id: str):
    _letter(letter_id)
    sender = crm.find_customer(_letter(letter_id)["from"])
    return {"customer": sender, "orders": crm.customer_orders(sender["id"]) if sender else [],
            "sent": [m for m in store.state["outbox"] if m["letter_id"] == letter_id],
            "trace": trace.for_letter(letter_id),
            "model": [r for r in store.read_jsonl("sent_to_model.jsonl") if r.get("letter_id") == letter_id]}


@app.get("/api/outbox")
def outbox():
    return store.state["outbox"][::-1]


@app.get("/api/approvals")
def approvals_list():
    return store.state["approvals"][::-1]


class Decision(BaseModel):
    approve: bool


@app.post("/api/approvals/{item_id}")
def decide(item_id: int, d: Decision):
    try:
        return approvals.decide(item_id, d.approve)
    except (StopIteration, ValueError) as e:
        raise HTTPException(400, str(e) or "немає такого запиту")


@app.get("/api/orders")
def orders():
    names = {c["id"]: c["name"] for c in store.state["customers"]}
    return [{**o, "customer": names[o["customer_id"]]} for o in store.state["orders"]]


@app.post("/api/evaluate")
def run_evaluate(quick: bool = False):
    report = evaluate(quick=quick)
    return {"summary": report["summary"], "pii": report["pii"],
            "letters": [{k: r[k] for k in ("id", "kind", "problems")} for r in report["letters"]]}


@app.get("/api/evaluate")
def last_evaluate():
    path = RUNS / "eval.json"
    if not path.exists():
        return None
    report = json.loads(path.read_text(encoding="utf-8"))
    return {"summary": report["summary"], "pii": report["pii"],
            "letters": [{k: r[k] for k in ("id", "kind", "problems")} for r in report["letters"]]}


@app.post("/api/reset")
def reset():
    store.clear_runs()
    store.reset()
    return {"ok": True}
