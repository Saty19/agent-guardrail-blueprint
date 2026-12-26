# Architecture

`agent-guardrail-blueprint` puts a deterministic control layer between an AI agent and the tools it can call. The model proposes; the guardrails decide.

## Overview

```mermaid
flowchart LR
    A[AI agent<br/>proposes a tool call] --> R[GuardedAgentRunner<br/>runtime]
    R --> P{Policy engine<br/>policy}
    P -- deny --> X[Blocked<br/>tool never runs]
    P -- needs approval --> H[Human approval gate]
    H -- approved --> T[Business tools<br/>CRM, email, HTTP, docs]
    H -- rejected --> X
    P -- allow --> T
    T --> D[Redaction<br/>PII and secrets]
    D --> O[Result returned to agent]
    R --> L[(Hash-chained<br/>JSONL audit log)]
    X --> L
    H --> L
    E[Golden-task evals<br/>evals] -. checks .-> P
    CI[CI pipeline] --> E
```

## Layers

| Layer | Package | Responsibility | Depends on |
|---|---|---|---|
| Domain | `src/agent_guard/domain/` | Typed models: `ToolCall`, `PolicyDecision`, `Decision`, `SessionBudget`, `AuditRecord`, `RunResult` | nothing |
| Policy | `src/agent_guard/policy/` | Loads YAML/JSON policy; allow/deny lists, parameter validation, prompt-injection guard, egress allowlist, budget caps, approval gate; `Redactor` | domain |
| Audit | `src/agent_guard/audit/` | Append-only JSONL log, SHA-256 hash chain, `verify_chain` | domain |
| Runtime | `src/agent_guard/runtime/` | `GuardedAgentRunner`: policy check, execute, redact, audit; per-session budgets; demo tools | domain, policy, audit |
| Evals | `src/agent_guard/evals/` | Golden-task regression harness that checks expected decisions and rules | domain, policy |
| CLI | `src/agent_guard/cli.py` | `demo`, `eval`, `verify-audit` | all |

Dependencies point inward: domain knows nothing about the other layers, and policy never executes tools.

## Request flow

1. The agent proposes a `ToolCall` (tool name, arguments, session, estimated tokens/cost, optional approval flag, optional untrusted context).
2. `GuardedAgentRunner.run` loads the session budget and asks `PolicyEngine.evaluate`.
3. The policy engine applies rules in a fixed order and returns `allow`, `deny` or `require_approval` with the rule that decided.
4. Only `allow` reaches a registered tool. A tool that is allowed by policy but not registered is still denied.
5. Tool output is redacted before it is returned to the agent.
6. Every decision, executed or not, is appended to the hash-chained audit log with redacted arguments and output.

## Policy decision order

```mermaid
flowchart TD
    S[Tool call] --> D1{On denylist?}
    D1 -- yes --> DENY[deny]
    D1 -- no --> D2{On allowlist?}
    D2 -- no --> DENY
    D2 -- yes --> D3{Arguments valid?}
    D3 -- no --> DENY
    D3 -- yes --> D4{Injection pattern?}
    D4 -- yes --> DENY
    D4 -- no --> D5{Egress allowed?}
    D5 -- no --> DENY
    D5 -- yes --> D6{Within budget?}
    D6 -- no --> DENY
    D6 -- yes --> D7{High-risk and not approved?}
    D7 -- yes --> APP[require_approval]
    D7 -- no --> ALLOW[allow]
```

## Extension points

- Swap the YAML policy per environment (dev, staging, production) without code changes.
- Register your own tools as plain Python callables in `GuardedAgentRunner`.
- Add golden tasks in `examples/golden_tasks.yaml` for every incident you fix, so it cannot silently come back.
- Point `AuditLog` at durable storage and ship the file to a write-once store.
