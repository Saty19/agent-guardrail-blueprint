# Examples

| File | What it shows |
|---|---|
| [`golden_tasks.yaml`](golden_tasks.yaml) | Expected policy decisions for known agent behaviours. `agent-guard eval` checks the default policy against them (16/16 pass). |
| [`policies/read-only-support.yaml`](policies/read-only-support.yaml) | A stricter illustrative policy: a support agent that may only search docs and read one customer record. |
| [`use_as_library.py`](use_as_library.py) | Calling `GuardedAgentRunner` from your own Python code with the read-only policy. |
| [`output/`](output/) | Real captured output of `agent-guard demo`, `agent-guard eval`, `agent-guard verify-audit` and `pytest -v`. |

## Try the read-only policy

```bash
agent-guard demo --policy examples/policies/read-only-support.yaml
python examples/use_as_library.py
```

```text
ALLOW     search_docs    all policy checks passed
          output (redacted): {'query': 'refund policy', 'hits': ['Refunds: annual plans are refundable within 30 days.']}
ALLOW     read_customer  all policy checks passed
          output (redacted): {'customer_id': 'C-1042', 'name': 'Illustrative Customer', 'email': '[REDACTED:email]', 'phone': '[REDACTED:phone]', 'plan': 'annual'}
DENY      send_email     tool 'send_email' is on the denylist
audit verify: OK - 3 records verified, chain intact
```

The golden tasks describe the default enterprise policy, so `agent-guard eval --policy examples/policies/read-only-support.yaml` reports mismatches. That is expected: write golden tasks for each policy you maintain.
