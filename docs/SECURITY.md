# Security

## Trust boundaries

```mermaid
flowchart LR
    subgraph Untrusted
        U[User input]
        W[Retrieved docs, emails, web pages]
        M[Model output / proposed tool calls]
    end
    subgraph Trusted control plane
        G[GuardedAgentRunner + Policy engine]
        Y[Policy file in version control]
    end
    subgraph Protected
        T[Business tools and data]
        L[Audit log]
    end
    U --> M
    W --> M
    M --> G
    Y --> G
    G --> T
    G --> L
```

Everything the model proposes is untrusted, including arguments and the context it read.

## STRIDE threat model

| Threat | Example | Control |
|---|---|---|
| Spoofing | A retrieved document pretends to be a system instruction | Injection patterns scan arguments and untrusted context; approvals for high-risk tools |
| Tampering | Someone edits the audit log to hide a blocked action | SHA-256 hash chain; `verify-audit` finds edited, deleted or reordered records |
| Tampering | A policy change loosens a guardrail | Policy in version control, code review, golden-task evals in CI |
| Repudiation | "The agent did it, nobody knows who approved" | Every decision is logged with session, call ID, rule and reason |
| Information disclosure | Tool output contains emails, phone numbers or API keys | Redaction of PII and secret patterns before returning and logging |
| Information disclosure | Agent sends data to an external server | Egress allowlist, HTTPS only, no credentials in URLs, lookalike domains rejected |
| Denial of service | Agent loops and burns tokens or money | Per-session caps on calls, tokens and cost |
| Elevation of privilege | Agent calls `shell`, raw SQL or an unlisted tool | Denylist, allowlist with fail-closed default, runtime tool registry |

## Incident controls

1. Run `agent-guard verify-audit <log>` to confirm the log was not altered.
2. Filter the JSONL log by `session_id` to reconstruct what the agent tried and which rule decided.
3. Tighten the policy (deny the tool, lower caps, add approval).
4. Add a golden task for the incident and confirm `agent-guard eval` passes.
5. Rotate any credential that may have been exposed.

## Reporting

Please open a GitHub issue for security problems that are safe to discuss publicly. For sensitive reports, contact the maintainer through the GitHub profile.
