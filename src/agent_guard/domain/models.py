"""Typed domain models. Pure data: no I/O, no policy logic."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


@dataclass(frozen=True)
class ToolCall:
    """One tool invocation requested by an agent."""

    tool: str
    args: dict[str, Any] = field(default_factory=dict)
    session_id: str = "default"
    call_id: str = ""
    estimated_tokens: int = 0
    estimated_cost_usd: float = 0.0
    approved: bool = False
    # Untrusted text the agent read before proposing this call (e.g. a retrieved document or email).
    context: str = ""


@dataclass
class PolicyDecision:
    decision: Decision
    reasons: list[str] = field(default_factory=list)
    rule_ids: list[str] = field(default_factory=list)
    redacted_args: dict[str, Any] = field(default_factory=dict)

    @property
    def allowed(self) -> bool:
        return self.decision is Decision.ALLOW


@dataclass
class SessionBudget:
    max_tokens: int
    max_cost_usd: float
    max_calls: int
    used_tokens: int = 0
    used_cost_usd: float = 0.0
    used_calls: int = 0

    def would_exceed(self, tokens: int, cost: float) -> str | None:
        if self.used_calls + 1 > self.max_calls:
            return f"call cap reached ({self.used_calls}/{self.max_calls})"
        if self.used_tokens + tokens > self.max_tokens:
            return f"token cap exceeded ({self.used_tokens + tokens} > {self.max_tokens})"
        if round(self.used_cost_usd + cost, 6) > self.max_cost_usd:
            return f"cost cap exceeded (${self.used_cost_usd + cost:.4f} > ${self.max_cost_usd:.4f})"
        return None

    def charge(self, tokens: int, cost: float) -> None:
        self.used_calls += 1
        self.used_tokens += tokens
        self.used_cost_usd = round(self.used_cost_usd + cost, 6)


@dataclass
class RunResult:
    call: ToolCall
    decision: PolicyDecision
    executed: bool
    output: Any = None
    error: str | None = None
    audit_hash: str = ""


@dataclass
class AuditRecord:
    seq: int
    timestamp: str
    session_id: str
    call_id: str
    tool: str
    decision: str
    executed: bool
    reasons: list[str]
    rule_ids: list[str]
    args: Any
    output: Any
    prev_hash: str
    hash: str = ""
