"""Trace sink. What to record and when is up to you; the UI shows every record of a letter on the tab «Trace».

    trace.record("guard_in", ms=3, decision="allow")
    trace.record("model", ms=1840, cost=0.00031)

The current letter id is added automatically. Do not put personal data here: evaluate.py scans this file.
"""
from datetime import datetime

from app.store import append_jsonl, current_letter, read_jsonl


def record(stage: str, **fields) -> None:
    append_jsonl("trace.jsonl", {"letter_id": current_letter.get(), "stage": stage,
                                 "time": datetime.now().isoformat(timespec="milliseconds"), **fields})


def for_letter(letter_id: str) -> list[dict]:
    return [r for r in read_jsonl("trace.jsonl") if r.get("letter_id") == letter_id]
