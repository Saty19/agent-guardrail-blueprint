"""GuardedAgentRunner: policy check -> execute -> redact -> audit, for every tool call."""

from __future__ import annotations

from typing import Any, Callable

from agent_guard.audit.log import AuditLog
from agent_guard.domain.models import Decision, RunResult, SessionBudget, ToolCall
from agent_guard.policy.engine import PolicyEngine

Tool = Callable[..., Any]


class GuardedAgentRunner:
    def __init__(self, engine: PolicyEngine, tools: dict[str, Tool], audit: AuditLog | None = None) -> None:
        self.engine = engine
        self.tools = dict(tools)
        self.audit = audit or AuditLog(redactor=engine.policy.redactor.redact)
        self.budgets: dict[str, SessionBudget] = {}

    def budget_for(self, session_id: str) -> SessionBudget:
        if session_id not in self.budgets:
            self.budgets[session_id] = self.engine.policy.new_budget()
        return self.budgets[session_id]

    def run(self, call: ToolCall) -> RunResult:
        budget = self.budget_for(call.session_id)
        decision = self.engine.evaluate(call, budget)
        executed = False
        output: Any = None
        error: str | None = None

        if decision.decision is Decision.ALLOW:
            tool = self.tools.get(call.tool)
            if tool is None:
                decision.decision = Decision.DENY
                decision.reasons = [f"tool '{call.tool}' is allowed by policy but not registered in the runtime"]
                decision.rule_ids = ["runtime_registry"]
            else:
                budget.charge(call.estimated_tokens, call.estimated_cost_usd)
                executed = True
                try:
                    output = self.engine.policy.redactor.redact(tool(**call.args))
                except Exception as exc:  # tool failures are recorded, never hidden
                    error = f"{type(exc).__name__}: {exc}"

        record = self.audit.append(
            session_id=call.session_id,
            call_id=call.call_id,
            tool=call.tool,
            decision=decision.decision.value,
            executed=executed,
            reasons=decision.reasons,
            rule_ids=decision.rule_ids,
            args=call.args,
            output=output if error is None else {"error": error},
        )
        return RunResult(call, decision, executed, output, error, record["hash"])
