# Design

## Principles

1. **Fail closed.** A tool that is not explicitly allowed is denied. A policy file that cannot be parsed raises an error instead of allowing everything.
2. **Deny wins.** The denylist is checked before the allowlist.
3. **Deterministic decisions.** The same call, policy and budget always produce the same decision. No model is asked whether an action is safe.
4. **Explain every decision.** Each decision carries the rule ID and a human-readable reason, and both go to the audit log.
5. **Redact before storing or returning.** Arguments in decisions, tool outputs and audit records pass through the redactor.
6. **Make regressions visible.** Golden tasks pin expected decisions so a weakened policy fails CI.

## Deterministic vs probabilistic split

| Probabilistic (the model) | Deterministic (this project) |
|---|---|
| Understands the request | Checks the tool against allow/deny lists |
| Chooses a tool and arguments | Validates argument types, formats and length |
| Summarises results | Scans for known injection patterns |
| Drafts messages | Enforces egress domains, budgets and approvals |
| | Records and verifies the audit trail |

The model can be wrong or manipulated. The guardrail layer does not need to trust it.

## Failure modes and responses

| Failure mode | Response |
|---|---|
| Agent picks a dangerous tool (`shell`, raw SQL) | Denylist blocks it |
| Agent invents a tool | Allowlist blocks unknown tools |
| Agent passes malformed or extra arguments | Parameter validation blocks it, including unknown arguments |
| Injected instructions in user input or retrieved documents | Injection patterns block the call |
| Agent sends data to an outside server | Egress allowlist blocks unknown, lookalike and non-HTTPS URLs |
| Loop or expensive call | Session caps on calls, tokens and cost |
| Agent sends or deletes without review | Approval gate pauses high-risk tools |
| Tool output leaks PII or keys | Redaction before return and before audit |
| Tool crashes | Error is captured and audited, not hidden |
| Someone edits the audit log | Hash-chain verification reports the first broken record |
| A policy edit quietly weakens a rule | Golden-task eval fails in CI |

## Known limits

- Injection detection is pattern-based and can miss rephrased attacks. Combine it with least privilege and approvals.
- Redaction is regex-based; unusual formats may slip through.
- Budgets use estimates supplied by the caller. Feed real usage numbers from your model provider for accurate caps.
- The approval flag is trusted input from the host application. The application must set it only after a real human approval.
