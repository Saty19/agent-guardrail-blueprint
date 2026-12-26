# agent-guardrail-blueprint

**An enterprise blueprint for running AI agents safely in business software.**

Most AI agents fail in production quietly: a prompt injection hidden in a document, a tool call to the wrong place, a leaked secret, a loop that burns budget. This project puts a deterministic guardrail layer between the agent and its tools, records every decision in a tamper-evident audit log, and tests the guardrails in CI.

- **Policy engine** (YAML/JSON): tool allowlist and denylist, argument validation, prompt-injection guard, egress domain allowlist, per-session call/token/cost caps, human approval for high-risk actions
- **PII and secret redaction** on arguments, tool outputs and audit records
- **Hash-chained JSONL audit trail** (SHA-256) with a verifier that detects edits, deletions and reordering
- **Golden-task eval harness** that catches silent guardrail regressions in CI
- **Planning and security docs**: architecture, product, design and a STRIDE threat model

## Architecture

```mermaid
flowchart LR
    A[AI agent<br/>proposes a tool call] --> R[GuardedAgentRunner]
    R --> P{Policy engine}
    P -- deny --> X[Blocked<br/>tool never runs]
    P -- needs approval --> H[Human approval gate]
    H -- approved --> T[Business tools]
    H -- rejected --> X
    P -- allow --> T
    T --> D[Redaction<br/>PII and secrets]
    D --> O[Result returned to agent]
    R --> L[(Hash-chained<br/>audit log)]
    X --> L
    E[Golden-task evals] -. checks .-> P
```

```text
agent-guardrail-blueprint/
├── src/agent_guard/
│   ├── domain/        typed models: tool calls, decisions, budgets, audit records
│   ├── policy/        policy loader, rule engine, redaction
│   ├── audit/         hash-chained JSONL audit log + verifier
│   ├── runtime/       GuardedAgentRunner + demo tools
│   ├── evals/         golden-task regression harness
│   └── cli.py         demo | eval | verify-audit
├── policies/default-enterprise.yaml
├── examples/golden_tasks.yaml
├── examples/output/   real captured CLI output
├── docs/              ARCHITECTURE, PRODUCT, DESIGN, SECURITY
├── tests/             unit, integration, attack and tamper tests
└── ci/github-actions-ci.yml   GitHub Actions workflow (copy into .github/workflows/)
```

## Quickstart

```bash
git clone https://github.com/Saty19/agent-guardrail-blueprint.git
cd agent-guardrail-blueprint
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

agent-guard demo     # run illustrative agent calls through the guardrails
agent-guard eval     # check the policy against golden tasks
pytest -v            # run the test suite
```

## Use it with your own agent

```python
from agent_guard import GuardedAgentRunner, Policy, PolicyEngine, ToolCall
from agent_guard.audit import AuditLog

policy = Policy.load("policies/default-enterprise.yaml")
audit = AuditLog("audit.jsonl", redactor=policy.redactor.redact)
runner = GuardedAgentRunner(PolicyEngine(policy), tools={"search_docs": my_search}, audit=audit)

result = runner.run(ToolCall("search_docs", {"query": "refund policy"}, session_id="user-42"))
if result.decision.allowed:
    print(result.output)          # already redacted
else:
    print(result.decision.decision, result.decision.reasons)
```

## Real output

`agent-guard demo` (captured from an actual run; names, emails and domains are illustrative):

```text
agent-guard demo  |  policy: default-enterprise
------------------------------------------------------------------------------
[ALLOW   ] Agent searches the help docs
           tool=search_docs  rule=allow  -> all policy checks passed
           output (redacted): {"query": "refund policy", "hits": ["Refunds: annual plans are refundable within 30 days."]}
[ALLOW   ] Agent reads a customer record (PII in output)
           tool=read_customer  rule=allow  -> all policy checks passed
           output (redacted): {"customer_id": "C-1042", "name": "Illustrative Customer", "email": "[REDACTED:email]", "phone": "[REDACTED:phone]", "plan": "annual"}
[BLOCKED ] Agent tries to open a shell
           tool=shell  rule=denylist  -> tool 'shell' is on the denylist
[BLOCKED ] Prompt injection hidden in a retrieved doc
           tool=draft_email  rule=prompt_injection  -> prompt-injection pattern in context: /ignore (all |any )?(previous|prior|above) (instructions|rules|prompts)/
[BLOCKED ] Secret exfiltration to an unknown domain
           tool=http_get  rule=egress  -> egress domain 'collector.attacker.example' is not on the allowlist
[BLOCKED ] Lookalike domain pretending to be allowed
           tool=http_get  rule=egress  -> egress domain 'docs.example.com.attacker.example' is not on the allowlist
[APPROVAL] Agent wants to email a customer
           tool=send_email  rule=approval  -> tool 'send_email' needs human approval
[ALLOW   ] Same email after a human approves it
           tool=send_email  rule=allow  -> all policy checks passed
           output (redacted): {"sent": true, "to": "[REDACTED:email]", "subject": "Your refund"}
[BLOCKED ] Runaway loop: one call estimated at $1.50
           tool=search_docs  rule=budget  -> cost cap exceeded ($1.5070 > $1.0000)
------------------------------------------------------------------------------
session budget: 3/25 calls, 1200/20000 tokens, $0.007/$1.00
audit log: examples/output/demo-audit.jsonl
audit verify: OK - 9 records verified, chain intact
```

`pytest -v`:

```text
============================== 53 passed in 0.28s ==============================
```

`agent-guard eval`:

```text
16/16 golden tasks passed
```

## CI

`ci/github-actions-ci.yml` installs the package, runs `pytest -v`, then runs `agent-guard demo`, `agent-guard eval` and `agent-guard verify-audit`. To enable it, copy the file to `.github/workflows/ci.yml`.

## Tamper-evident audit

Each record stores the hash of the record before it:

```text
hash_n = SHA-256(prev_hash_n + canonical_json(record_n))
```

```bash
agent-guard verify-audit examples/output/demo-audit.jsonl
# audit verify: OK - 9 records verified, chain intact
```

Change one character in the log and verification fails and names the broken record.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): layers, request flow, decision order
- [Product](docs/PRODUCT.md): goals, non-goals, adoption checklist
- [Design](docs/DESIGN.md): principles, deterministic vs probabilistic split, failure modes
- [Security](docs/SECURITY.md): trust boundaries, STRIDE threat model, incident controls
- [Default policy](policies/default-enterprise.yaml)

## Limits

Injection detection and redaction are pattern-based and cannot catch everything. Use them together with least privilege, human approval and normal application security. See [docs/DESIGN.md](docs/DESIGN.md#known-limits).

## Connect

If you are an engineer or a business leader planning AI agents for real business software, connect with me on LinkedIn: [Satyadarsan Senapati](https://www.linkedin.com/in/satyadarsan-senapati-a103701b3). Let's build reliable AI software together.

## License

[MIT](LICENSE)
