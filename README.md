<div align="center">
  <img src="assets/banner.svg" alt="agent-guardrail-blueprint: run AI agents safely with policy guardrails, human approval and a tamper-evident audit" width="100%">

  <p><strong>English</strong> · <a href="README_zh-CN.md">简体中文</a></p>

  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
    <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/tests-53%20passed-brightgreen.svg" alt="53 tests passed">
    <a href="https://github.com/Saty19/agent-guardrail-blueprint/releases"><img src="https://img.shields.io/github/v/release/Saty19/agent-guardrail-blueprint?display_name=tag" alt="Latest release"></a>
    <a href="https://github.com/Saty19/agent-guardrail-blueprint/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22"><img src="https://img.shields.io/badge/contributions-welcome-orange.svg" alt="Contributions welcome"></a>
  </p>

  <p>
    <a href="#quickstart"><strong>Quickstart</strong></a> ·
    <a href="docs/ARCHITECTURE.md">Architecture</a> ·
    <a href="docs/SECURITY.md">Security</a> ·
    <a href="#roadmap">Roadmap</a> ·
    <a href="CONTRIBUTING.md">Contributing</a>
  </p>
</div>

Most AI agents fail in production quietly: a prompt injection hidden in a document, a tool call to the wrong place, a leaked secret, a loop that burns budget.

**agent-guardrail-blueprint** puts a deterministic guardrail layer between the agent and its tools, records every decision in a tamper-evident audit log, and tests the guardrails in CI. It is a small, readable Python reference you can study, run and adapt for business software.

<p align="center">
  <img src="assets/demo.gif" alt="Terminal replay of agent-guard demo: allowed calls, blocked shell, prompt injection and exfiltration attempts, an approval step, a budget block, and a verified audit chain" width="900">
</p>
<p align="center"><sub>Real output of <code>agent-guard demo</code>, replayed as a terminal animation. Names, emails and domains are illustrative.</sub></p>

## Features

| | |
|---|---|
| 🛡️ **Policy engine (YAML/JSON)** | Tool allowlist and denylist, argument validation, unknown arguments rejected, fail closed |
| 🕵️ **Prompt-injection guard** | Checks tool arguments and the untrusted context the agent read before the call |
| 🌐 **Egress domain allowlist** | Blocks calls to unknown or lookalike domains |
| ✋ **Human approval gate** | High-risk tools such as `send_email` pause until a human approves |
| 💸 **Budget caps** | Per-session limits on tool calls, tokens and estimated cost |
| 🙈 **PII and secret redaction** | Applied to arguments, tool outputs and audit records |
| 🔗 **Hash-chained audit trail** | SHA-256 chain in JSONL, with a verifier that detects edits, deletions and reordering |
| 🧪 **Golden-task eval harness** | Catches silent guardrail regressions in CI |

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

The code is split into layers: `domain` (typed models) has no dependency on the other layers, `policy` decides, `runtime` executes only allowed calls, and `audit` records every decision. Full diagrams: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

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
├── examples/          golden tasks, custom policy, library usage, real captured output
├── docs/              ARCHITECTURE, PRODUCT, DESIGN, SECURITY
├── assets/            banner and demo GIF
├── tools/             script that renders the demo GIF from captured output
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

With Docker (optional):

```bash
docker build -t agent-guardrail-blueprint .
docker run --rm agent-guardrail-blueprint            # runs: agent-guard demo
docker run --rm agent-guardrail-blueprint pytest -v  # runs the test suite
```

## Demo output

<details>
<summary><strong>Show the captured output of <code>agent-guard demo</code>, <code>agent-guard eval</code> and <code>pytest -v</code></strong></summary>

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

</details>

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

A runnable version is in [examples/use_as_library.py](examples/use_as_library.py), and a stricter read-only policy is in [examples/policies/read-only-support.yaml](examples/policies/read-only-support.yaml). See [examples/README.md](examples/README.md).

## Comparison

A factual look at where each control lives. "Prompt instructions only" means the agent is told the rules in its system prompt and calls tools directly.

| Control | Prompt instructions only | agent-guardrail-blueprint |
|---|---|---|
| Where rules are enforced | In the model's behaviour, which can be steered by injected text | In code, before the tool runs |
| Unknown tool | Depends on the prompt and the tools exposed | Denied unless it is on the allowlist (fail closed) |
| High-risk action | Depends on the prompt | Pauses for human approval |
| Runaway loops and cost | No built-in cap | Per-session call, token and cost caps |
| PII in tool output | Returned as is | Redacted before it reaches the agent |
| Record of decisions | Application logs, if any | Hash-chained audit log with a tamper verifier |
| Regression checks | Manual | Golden-task evals that can run in CI |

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
- - [Policies](docs/POLICIES.md): writing your own policy
- [Changelog](CHANGELOG.md)

## CI

`ci/github-actions-ci.yml` installs the package, runs `pytest -v`, then runs `agent-guard demo`, `agent-guard eval` and `agent-guard verify-audit`. To enable it, copy the file to `.github/workflows/ci.yml`.

## Limits

Injection detection and redaction are pattern-based and cannot catch everything. Use them together with least privilege, human approval and normal application security. See [docs/DESIGN.md](docs/DESIGN.md#known-limits).

## Roadmap

- [x] Policy engine with allowlist, denylist, argument validation and fail-closed defaults
- [x] Prompt-injection guard, egress allowlist and per-session budget caps
- [x] Human approval gate for high-risk tools
- [x] PII and secret redaction
- [x] Hash-chained JSONL audit log with verifier
- [x] Golden-task eval harness
- [ ] `--json` output for `demo`, `eval` and `verify-audit` for CI dashboards
- [ ] `--version` flag on the CLI
- [ ] More example policies for common business roles

Ideas and pull requests are welcome. Look for issues labelled [good first issue](https://github.com/Saty19/agent-guardrail-blueprint/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). Bug reports and feature ideas go to [Issues](https://github.com/Saty19/agent-guardrail-blueprint/issues).

## Star History

<a href="https://star-history.com/#Saty19/agent-guardrail-blueprint&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Saty19/agent-guardrail-blueprint&type=Date&theme=dark">
    <img alt="Star history chart for Saty19/agent-guardrail-blueprint" src="https://api.star-history.com/svg?repos=Saty19/agent-guardrail-blueprint&type=Date" width="600">
  </picture>
</a>

## Connect

If you are an engineer or a business leader planning AI agents for real business software, connect with me on LinkedIn: [Satyadarsan Senapati](https://www.linkedin.com/in/satyadarsan-senapati-a103701b3). Let's build reliable AI software together.

## License

[MIT](LICENSE) © 2026 Satyadarsan Senapati
