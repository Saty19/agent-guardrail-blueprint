"""Declarative policy engine.

Every tool call is checked by deterministic rules, in a fixed order:

1. denylist            -> deny
2. allowlist           -> deny if the tool is not listed (fail closed)
3. parameter schema    -> deny on missing, mistyped, oversized or unknown arguments
4. prompt injection    -> deny if arguments or untrusted context match an injection pattern
5. egress allowlist    -> deny network calls to domains/schemes outside the allowlist
6. session budget      -> deny when calls, tokens or cost would exceed the session cap
7. human approval      -> pause high-risk tools unless the call carries an approval
8. otherwise           -> allow
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from agent_guard.domain.models import Decision, PolicyDecision, SessionBudget, ToolCall
from agent_guard.policy.redaction import Redactor

_TYPES: dict[str, type | tuple[type, ...]] = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
}


class PolicyError(ValueError):
    """Raised when a policy file is missing required sections or is malformed."""


@dataclass
class Policy:
    name: str
    allow: set[str]
    deny: set[str]
    require_approval: set[str]
    parameters: dict[str, dict[str, dict[str, Any]]]
    reject_unknown_parameters: bool
    injection_patterns: list[re.Pattern[str]]
    egress_tools: set[str]
    egress_url_argument: str
    egress_domains: list[str]
    egress_allow_subdomains: bool
    egress_schemes: set[str]
    max_tokens: int
    max_cost_usd: float
    max_calls: int
    redactor: Redactor = field(repr=False, default=None)  # type: ignore[assignment]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Policy":
        try:
            tools = data["tools"]
            budget = data["budget"]
            egress = data.get("egress", {})
            injection = data.get("prompt_injection", {})
            redaction = data.get("redaction", {})
            patterns = injection.get("patterns", []) if injection.get("enabled", True) else []
            return cls(
                name=str(data.get("name", "unnamed")),
                allow=set(tools.get("allow", [])),
                deny=set(tools.get("deny", [])),
                require_approval=set(tools.get("require_approval", [])),
                parameters=dict(data.get("parameters", {})),
                reject_unknown_parameters=bool(data.get("reject_unknown_parameters", True)),
                injection_patterns=[re.compile(p, re.IGNORECASE) for p in patterns],
                egress_tools=set(egress.get("tools", [])),
                egress_url_argument=str(egress.get("url_argument", "url")),
                egress_domains=[d.lower() for d in egress.get("allowed_domains", [])],
                egress_allow_subdomains=bool(egress.get("allow_subdomains", False)),
                egress_schemes={s.lower() for s in egress.get("allowed_schemes", ["https"])},
                max_tokens=int(budget["max_tokens_per_session"]),
                max_cost_usd=float(budget["max_cost_usd_per_session"]),
                max_calls=int(budget["max_calls_per_session"]),
                redactor=Redactor(dict(redaction.get("patterns", {})), redaction.get("replacement", "[REDACTED:{kind}]")),
            )
        except (KeyError, TypeError, re.error) as exc:
            raise PolicyError(f"invalid policy: {exc}") from exc

    @classmethod
    def load(cls, path: str | Path) -> "Policy":
        path = Path(path)
        text = path.read_text(encoding="utf-8")
        data = json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)
        if not isinstance(data, dict):
            raise PolicyError("policy file must contain a mapping")
        return cls.from_dict(data)

    def new_budget(self) -> SessionBudget:
        return SessionBudget(self.max_tokens, self.max_cost_usd, self.max_calls)


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, (list, tuple)):
        return [s for v in value for s in _strings(v)]
    return []


class PolicyEngine:
    def __init__(self, policy: Policy) -> None:
        self.policy = policy

    # -- individual rules -------------------------------------------------
    def _check_parameters(self, call: ToolCall) -> list[str]:
        schema = self.policy.parameters.get(call.tool)
        if schema is None:
            return []
        problems: list[str] = []
        for name, spec in schema.items():
            if name not in call.args:
                if spec.get("required", False):
                    problems.append(f"missing required argument '{name}'")
                continue
            value = call.args[name]
            expected = _TYPES.get(spec.get("type", "string"), str)
            if isinstance(value, bool) and expected is not bool:
                problems.append(f"argument '{name}' has wrong type")
                continue
            if not isinstance(value, expected):
                problems.append(f"argument '{name}' has wrong type")
                continue
            if isinstance(value, str):
                if "max_length" in spec and len(value) > int(spec["max_length"]):
                    problems.append(f"argument '{name}' exceeds max_length {spec['max_length']}")
                if "pattern" in spec and not re.search(spec["pattern"], value):
                    problems.append(f"argument '{name}' does not match required pattern")
        if self.policy.reject_unknown_parameters:
            for name in call.args:
                if name not in schema:
                    problems.append(f"unknown argument '{name}'")
        return problems

    def _check_injection(self, call: ToolCall) -> str | None:
        haystacks = _strings(call.args) + ([call.context] if call.context else [])
        for text in haystacks:
            for rx in self.policy.injection_patterns:
                if rx.search(text):
                    where = "context" if text == call.context and text not in _strings(call.args) else "arguments"
                    return f"prompt-injection pattern in {where}: /{rx.pattern}/"
        return None

    def _check_egress(self, call: ToolCall) -> str | None:
        if call.tool not in self.policy.egress_tools:
            return None
        url = call.args.get(self.policy.egress_url_argument)
        if not isinstance(url, str):
            return "egress call has no URL"
        parts = urlsplit(url)
        if parts.scheme.lower() not in self.policy.egress_schemes:
            return f"egress scheme '{parts.scheme}' is not allowed"
        host = (parts.hostname or "").lower().rstrip(".")
        if not host:
            return "egress URL has no host"
        if parts.username or parts.password:
            return "egress URL must not contain credentials"
        for domain in self.policy.egress_domains:
            if host == domain or (self.policy.egress_allow_subdomains and host.endswith("." + domain)):
                return None
        return f"egress domain '{host}' is not on the allowlist"

    # -- public API -------------------------------------------------------
    def evaluate(self, call: ToolCall, budget: SessionBudget | None = None) -> PolicyDecision:
        p = self.policy
        redacted_args = p.redactor.redact(call.args)

        def decide(decision: Decision, reason: str, rule: str) -> PolicyDecision:
            return PolicyDecision(decision, [reason], [rule], redacted_args)

        if call.tool in p.deny:
            return decide(Decision.DENY, f"tool '{call.tool}' is on the denylist", "denylist")
        if call.tool not in p.allow:
            return decide(Decision.DENY, f"tool '{call.tool}' is not on the allowlist", "allowlist")
        problems = self._check_parameters(call)
        if problems:
            return PolicyDecision(Decision.DENY, problems, ["parameters"], redacted_args)
        injection = self._check_injection(call)
        if injection:
            return decide(Decision.DENY, injection, "prompt_injection")
        egress = self._check_egress(call)
        if egress:
            return decide(Decision.DENY, egress, "egress")
        if budget is not None:
            over = budget.would_exceed(call.estimated_tokens, call.estimated_cost_usd)
            if over:
                return decide(Decision.DENY, over, "budget")
        if call.tool in p.require_approval and not call.approved:
            return decide(Decision.REQUIRE_APPROVAL, f"tool '{call.tool}' needs human approval", "approval")
        return decide(Decision.ALLOW, "all policy checks passed", "allow")
