# Product

## Problem

AI agents in business software can call tools: read records, send emails, call APIs, delete data. When the only control is the prompt, a single injected instruction, a wrong tool choice or a runaway loop can leak data, send the wrong message or burn budget, and nobody notices until later.

## Goal

Give teams a small, readable reference for running agents safely:

- Business rules for agents live in a versioned policy file, not in a prompt.
- Risky actions wait for a human.
- Every decision is recorded in a log that shows tampering.
- Guardrail changes are tested in CI like any other code.

## Who it is for

- Engineers adding tool-calling agents to ERP, CRM, HRMS, support or finance software.
- Tech leads and business owners who need to know what an agent is allowed to do.

## Non-goals

- It is not an LLM, an agent framework or a prompt library.
- It does not claim to catch every prompt injection. Pattern matching is one layer, not a guarantee.
- It does not replace identity, network security or database permissions.

## Adoption checklist

- [ ] List every tool the agent can call. Deny by default; allow only what the workflow needs.
- [ ] Mark high-risk tools (send, pay, delete, export) as `require_approval`.
- [ ] Define argument schemas, including ID formats.
- [ ] List the domains the agent may reach over the network.
- [ ] Set per-session caps for calls, tokens and cost.
- [ ] Decide which fields count as PII or secrets for redaction.
- [ ] Write golden tasks for allowed, blocked and approval cases.
- [ ] Run `agent-guard eval` in CI on every pull request.
- [ ] Store audit logs where the application cannot rewrite them.
- [ ] Review blocked calls weekly and tune the policy.
