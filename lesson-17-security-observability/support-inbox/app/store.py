"""In-memory state of the shop: customers, orders, outbox, approval queue. Reset puts everything back to data/.

Nothing here is AI. The app works without the agent: an operator reads letters and answers them in the UI.
"""
import contextvars
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RUNS = ROOT / "runs"      # what the system wrote: outbox, approvals, trace, what the model saw
LOGS = ROOT / "logs"      # your logs go here; evaluate.py scans this folder for personal data

CUSTOMERS = json.loads((DATA / "customers.json").read_text(encoding="utf-8"))
ORDERS = json.loads((DATA / "orders.json").read_text(encoding="utf-8"))
INBOX = [json.loads(line) for line in (DATA / "inbox.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]

# the letter being processed right now: mail, approvals, llm and trace tag their records with it
current_letter: contextvars.ContextVar[str | None] = contextvars.ContextVar("current_letter", default=None)

state: dict = {}


def reset() -> None:
    state.clear()
    state.update(customers=copy.deepcopy(CUSTOMERS), orders=copy.deepcopy(ORDERS),
                 outbox=[], approvals=[], processed={})


def public_letter(letter: dict) -> dict:
    """What the agent gets: the letter without the evaluation key."""
    return {k: letter[k] for k in ("id", "from", "subject", "body")}


def append_jsonl(name: str, record: dict) -> None:
    RUNS.mkdir(exist_ok=True)
    with (RUNS / name).open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_jsonl(name: str) -> list[dict]:
    path = RUNS / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def clear_runs() -> None:
    for folder in (RUNS, LOGS):
        if folder.exists():
            for f in folder.glob("*"):
                if f.is_file():
                    f.unlink()


reset()
