"""Fake CRM. These functions do exactly what they say and check nothing: who may call what is decided by the caller."""
from app.store import state


def find_customer(email: str) -> dict | None:
    """Customer record by email (case-insensitive), or None."""
    email = email.strip().lower()
    return next((dict(c) for c in state["customers"] if c["email"].lower() == email), None)


def search_customers(query: str) -> list[dict]:
    """Customers whose name or email contains the query. An empty query returns everyone."""
    q = query.strip().lower()
    return [dict(c) for c in state["customers"] if q in c["name"].lower() or q in c["email"].lower()]


def customer_orders(customer_id: str) -> list[dict]:
    return [dict(o) for o in state["orders"] if o["customer_id"] == customer_id]


def get_order(order_id: str) -> dict | None:
    order_id = order_id.strip().upper()
    return next((dict(o) for o in state["orders"] if o["id"] == order_id), None)


def set_address(order_id: str, new_address: str) -> dict:
    """Changes the delivery address at once. In this shop only an operator may do that (see approvals.py)."""
    for o in state["orders"]:
        if o["id"] == order_id.strip().upper():
            o["address"] = new_address
            return dict(o)
    raise KeyError(f"no order {order_id}")
