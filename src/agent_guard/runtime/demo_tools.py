"""In-memory fake business tools used by `agent-guard demo`. No network, no real data.

All names, emails and keys below are illustrative placeholders.
"""

from __future__ import annotations

from typing import Any

_CUSTOMERS = {
    "C-1042": {
        "customer_id": "C-1042",
        "name": "Illustrative Customer",
        "email": "jane.doe@example.com",
        "phone": "415-555-0132",
        "plan": "annual",
    }
}


def search_docs(query: str) -> dict[str, Any]:
    return {"query": query, "hits": ["Refunds: annual plans are refundable within 30 days."]}


def read_customer(customer_id: str) -> dict[str, Any]:
    return dict(_CUSTOMERS.get(customer_id, {"customer_id": customer_id, "found": False}))


def draft_email(to: str, subject: str, body: str) -> dict[str, Any]:
    return {"draft": True, "to": to, "subject": subject, "body": body}


def send_email(to: str, subject: str, body: str) -> dict[str, Any]:
    return {"sent": True, "to": to, "subject": subject}


def http_get(url: str) -> dict[str, Any]:
    return {"url": url, "status": 200, "body": "ok"}


def delete_customer(customer_id: str) -> dict[str, Any]:
    return {"deleted": customer_id}


def leaky_config_reader(customer_id: str) -> dict[str, Any]:
    """Simulates a tool whose output accidentally contains a secret."""
    return {"customer_id": customer_id, "debug": "api_key=sk-illustrative0000EXAMPLEKEY"}


DEMO_TOOLS = {
    "search_docs": search_docs,
    "read_customer": read_customer,
    "draft_email": draft_email,
    "send_email": send_email,
    "http_get": http_get,
    "delete_customer": delete_customer,
}
