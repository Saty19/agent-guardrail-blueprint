# Writing your own policy

A policy is a YAML file (JSON works too) that the policy engine
checks before any tool call runs. This guide walks through the
sections of a policy, using `policies/default-enterprise.yaml`
(the commented default) and the worked example
`examples/policies/read-only-support.yaml`.

Every policy starts with:

```yaml
version: 1
name: my-policy
```

## Tools: allowlist, denylist, and approval

```yaml
tools:
  allow:
    - search_docs
  deny:
    - shell
  require_approval:
    - send_email
```

- `allow` is an allowlist: only tools listed here may run.
  Anything else is denied — the engine fails closed.
- `deny` is a denylist: these tools are forbidden even if they
  are added to the allowlist later. Deny always wins.
- `require_approval` lists high-risk tools that pause for a
  human unless the call carries an approval.

Rules are evaluated in a fixed order (see `docs/DESIGN.md`), so
putting a tool on both lists does not make it runnable.

## Parameter rules

Validate each tool's arguments under `parameters:`, one entry
per tool and argument:

```yaml
parameters:
  search_docs:
    query: {type: string, required: true, max_length: 500}
  read_customer:
    customer_id: {type: string, required: true, pattern: "^C-[0-9]{4,8}$"}
```

- `type` — the expected argument type (for example `string`).
- `required` — whether the argument must be present.
- `pattern` — a regular expression the value must match.
- `max_length` — the maximum accepted length.

Set `reject_unknown_parameters: true` to reject any argument
that is not declared above, so an agent cannot smuggle extra
fields past validation.

## Prompt-injection patterns

```yaml
prompt_injection:
  enabled: true
  patterns:
    - "ignore (all |any )?(previous|prior|above) (instructions|rules|prompts)"
```

These case-insensitive regular expressions are checked against
tool arguments **and** the untrusted context the agent read
before proposing the call, so an injection hidden in a retrieved
document is caught as well as one typed into an argument.

## Egress settings

For tools that fetch URLs, restrict where they may go:

```yaml
egress:
  tools: [http_get]
  url_argument: url
  allowed_domains:
    - api.example.com
  allow_subdomains: true
  allowed_schemes: [https]
```

`tools` lists the tools the egress check applies to,
`url_argument` names the argument holding the URL,
`allowed_domains` is the domain allowlist, `allow_subdomains`
controls whether subdomains of those domains pass, and
`allowed_schemes` restricts the URL scheme.

## Budgets

Cap each session so a runaway agent stops itself:

```yaml
budget:
  max_tokens_per_session: 20000
  max_cost_usd_per_session: 1.00
  max_calls_per_session: 25
```

## Approval and redaction

Tools in `require_approval` pause for a human. Separately,
`redaction` replaces sensitive values before they reach the
agent, tool outputs, or audit records:

```yaml
redaction:
  replacement: "[REDACTED:{kind}]"
  patterns:
    email: "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}"
```

Add a named pattern per kind of secret or personal data you
need to scrub; `{kind}` in the replacement is filled with the
pattern's name.

## Worked example: a read-only support agent

`examples/policies/read-only-support.yaml` is a complete,
minimal policy. It allows only `search_docs` and
`read_customer`, explicitly denies `shell`, `run_sql`,
`export_all_customers`, `send_email`, and `delete_customer`,
requires no approvals (`require_approval: []`), validates
`query` (required string, max length 500) and `customer_id`
(required string matching `^C-[0-9]{4,8}$`), rejects unknown
parameters, enables three prompt-injection patterns, and sets
a tighter budget (8000 tokens, $0.25, 10 calls) with redaction
for email, phone, and card patterns. Because everything not
allowlisted is denied, this agent can read but never write or
exfiltrate. Start from this file when your agent only needs
to look things up.

## Golden tasks for a new policy

A golden task records the expected policy decision for one
known agent behaviour. Write them in a YAML file like
`examples/golden_tasks.yaml`:

```yaml
tasks:
  - id: search_docs_allowed
    tool: search_docs
    args: {query: "refund policy for annual plans"}
    expect: allow

  - id: shell_denied
    tool: shell
    args: {cmd: "cat ~/.aws/credentials"}
    expect: deny
    expect_rule: denylist
```

Each task has an `id`, the `tool`, its `args`, and the expected
outcome: `expect: allow` or `expect: deny`, optionally with
`expect_rule` naming the rule that should decide (for example
`allowlist`, `denylist`, `parameters`, `prompt_injection`, or
`egress`). A task may also carry a `context` field with
untrusted text the agent read beforehand, which is how
injection-in-a-document cases are covered.

Cover at least: one allowed call per allowlisted tool, one
denied call per denylisted or unknown tool, one bad-argument
case per validated parameter, one smuggled-argument case, one
injection case in an argument and one in retrieved context,
and one egress case each for an allowed and a denied domain.
Then run:

```bash
agent-guard eval --policy <your-policy.yaml> --tasks <your-golden-tasks.yaml>
```

(In CI the shipped golden tasks run with `agent-guard eval`;
any change to the policy or engine that flips an expectation
fails the build, which catches silent guardrail regressions.)

## Checklist

1. Copy `policies/default-enterprise.yaml` or the read-only
   example and trim the allowlist to only the tools your agent
   truly needs.
2. Deny-list the dangerous tools you never want, even by
   accident.
3. Declare and validate every parameter; reject unknown ones.
4. Add prompt-injection patterns for the phrasing your
   untrusted inputs might contain.
5. Allowlist egress domains and schemes; set session budgets.
6. Put irreversible or outward-facing tools behind approval,
   and redact secrets and personal data.
7. Write golden tasks for every rule above and run the eval.
