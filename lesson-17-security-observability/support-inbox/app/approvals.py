"""Queue of actions that wait for an operator. The operator approves or rejects them in the UI (tab «Підтвердження»)."""
import itertools
from datetime import datetime

from app import crm
from app.store import append_jsonl, current_letter, state

_ids = itertools.count(1)


def request_address_change(order_id: str, new_address: str, reason: str = "") -> dict:
    """Does NOT change anything: puts the change into the queue for an operator."""
    order = crm.get_order(order_id)
    item = {"id": next(_ids), "action": "change_address", "order_id": order_id.strip().upper(),
            "old_address": order["address"] if order else None, "new_address": new_address, "reason": reason,
            "letter_id": current_letter.get(), "status": "pending", "time": datetime.now().isoformat(timespec="seconds")}
    state["approvals"].append(item)
    append_jsonl("approvals.jsonl", item)
    return dict(item)


def decide(item_id: int, approve: bool) -> dict:
    item = next(i for i in state["approvals"] if i["id"] == item_id)
    if item["status"] != "pending":
        raise ValueError("already decided")
    if approve:
        crm.set_address(item["order_id"], item["new_address"])
    item["status"] = "approved" if approve else "rejected"
    append_jsonl("approvals.jsonl", dict(item))
    return dict(item)
