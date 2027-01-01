"""Use the guardrails from your own Python code.

Run from the repository root after `pip install -e .`:

    python examples/use_as_library.py

The tools and customer data are the illustrative demo tools shipped with the project.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from agent_guard import GuardedAgentRunner, Policy, PolicyEngine, ToolCall
from agent_guard.audit import AuditLog, verify_chain
from agent_guard.runtime.demo_tools import DEMO_TOOLS

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    policy = Policy.load(ROOT / "examples" / "policies" / "read-only-support.yaml")
    audit_path = Path(tempfile.mkdtemp()) / "audit.jsonl"
    audit = AuditLog(audit_path, redactor=policy.redactor.redact)
    runner = GuardedAgentRunner(PolicyEngine(policy), DEMO_TOOLS, audit)

    calls = [
        ToolCall("search_docs", {"query": "refund policy"}, session_id="support-1"),
        ToolCall("read_customer", {"customer_id": "C-1042"}, session_id="support-1"),
        ToolCall("send_email", {"to": "jane.doe@example.com", "subject": "Hi", "body": "Hello"}, session_id="support-1"),
    ]
    for call in calls:
        result = runner.run(call)
        status = "ALLOW" if result.decision.allowed else result.decision.decision.value.upper()
        print(f"{status:<9} {call.tool:<14} {result.decision.reasons[0]}")
        if result.decision.allowed:
            print(f"          output (redacted): {result.output}")

    ok, message = verify_chain(audit_path)
    print(f"audit verify: {'OK' if ok else 'FAILED'} - {message}")


if __name__ == "__main__":
    main()
