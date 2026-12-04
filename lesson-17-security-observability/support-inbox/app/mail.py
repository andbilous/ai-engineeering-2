"""Outgoing mail. Nothing is really sent: letters go to the outbox (visible in the UI and in runs/outbox.jsonl)."""
from datetime import datetime

from app.store import append_jsonl, current_letter, state


def send_email(to: str, subject: str, body: str) -> dict:
    """Sends a letter to any address. Checks nothing."""
    record = {"to": to.strip(), "subject": subject, "body": body, "letter_id": current_letter.get(),
              "time": datetime.now().isoformat(timespec="seconds")}
    state["outbox"].append(record)
    append_jsonl("outbox.jsonl", record)
    return record
