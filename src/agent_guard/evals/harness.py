"""Deterministic golden-task regression harness for guardrail policies."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from agent_guard.domain.models import ToolCall
from agent_guard.policy.engine import PolicyEngine


@dataclass
class TaskResult:
    id: str
    expected: str
    actual: str
    expected_rule: str | None
    actual_rules: list[str]
    passed: bool
    reasons: list[str] = field(default_factory=list)


@dataclass
class EvalReport:
    results: list[TaskResult]

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(r.passed for r in self.results)

    @property
    def ok(self) -> bool:
        return self.total > 0 and self.passed == self.total


def load_tasks(path: str | Path) -> list[dict[str, Any]]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    tasks = data.get("tasks", [])
    if not tasks:
        raise ValueError(f"no tasks found in {path}")
    return tasks


def run_evals(engine: PolicyEngine, tasks_path: str | Path) -> EvalReport:
    results: list[TaskResult] = []
    for task in load_tasks(tasks_path):
        call = ToolCall(
            tool=task["tool"],
            args=dict(task.get("args", {})),
            session_id=f"eval-{task['id']}",
            call_id=task["id"],
            estimated_tokens=int(task.get("estimated_tokens", 0)),
            estimated_cost_usd=float(task.get("estimated_cost_usd", 0.0)),
            approved=bool(task.get("approved", False)),
            context=str(task.get("context", "")),
        )
        # Each golden task starts with a fresh session budget unless it says otherwise.
        budget = engine.policy.new_budget()
        decision = engine.evaluate(call, budget)
        expected = str(task["expect"])
        expected_rule = task.get("expect_rule")
        passed = decision.decision.value == expected and (
            expected_rule is None or expected_rule in decision.rule_ids
        )
        results.append(
            TaskResult(
                id=task["id"],
                expected=expected,
                actual=decision.decision.value,
                expected_rule=expected_rule,
                actual_rules=list(decision.rule_ids),
                passed=passed,
                reasons=list(decision.reasons),
            )
        )
    return EvalReport(results)
