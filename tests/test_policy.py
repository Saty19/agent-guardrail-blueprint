import json

import pytest
import yaml

from conftest import POLICY
from agent_guard.domain.models import Decision, ToolCall
from agent_guard.policy.engine import Policy, PolicyEngine, PolicyError


def test_allowed_tool_passes(engine):
    d = engine.evaluate(ToolCall("search_docs", {"query": "refunds"}))
    assert d.decision is Decision.ALLOW
    assert d.rule_ids == ["allow"]


def test_denied_tool_is_blocked(engine):
    d = engine.evaluate(ToolCall("run_sql", {"sql": "DROP TABLE customers"}))
    assert d.decision is Decision.DENY
    assert d.rule_ids == ["denylist"]


def test_unknown_tool_fails_closed(engine):
    d = engine.evaluate(ToolCall("transfer_funds", {"amount": 10}))
    assert d.decision is Decision.DENY
    assert d.rule_ids == ["allowlist"]


def test_denylist_wins_over_allowlist(policy):
    policy.allow.add("shell")
    d = PolicyEngine(policy).evaluate(ToolCall("shell", {"cmd": "ls"}))
    assert d.rule_ids == ["denylist"]


@pytest.mark.parametrize(
    "args,fragment",
    [
        ({}, "missing required"),
        ({"customer_id": 1042}, "wrong type"),
        ({"customer_id": True}, "wrong type"),
        ({"customer_id": "abc"}, "pattern"),
        ({"customer_id": "C-1042", "admin": True}, "unknown argument"),
    ],
)
def test_parameter_validation(engine, args, fragment):
    d = engine.evaluate(ToolCall("read_customer", args))
    assert d.decision is Decision.DENY
    assert d.rule_ids == ["parameters"]
    assert any(fragment in r for r in d.reasons)


def test_max_length_enforced(engine):
    d = engine.evaluate(ToolCall("search_docs", {"query": "x" * 501}))
    assert any("max_length" in r for r in d.reasons)


def test_high_risk_requires_approval_then_allows(engine):
    call = ToolCall("delete_customer", {"customer_id": "C-1042"})
    assert engine.evaluate(call).decision is Decision.REQUIRE_APPROVAL
    approved = ToolCall("delete_customer", {"customer_id": "C-1042"}, approved=True)
    assert engine.evaluate(approved).decision is Decision.ALLOW


def test_approval_does_not_bypass_other_rules(engine):
    call = ToolCall("delete_customer", {"customer_id": "bad"}, approved=True)
    assert engine.evaluate(call).decision is Decision.DENY


def test_policy_loads_from_json(tmp_path, policy):
    data = yaml.safe_load(POLICY.read_text())
    p = tmp_path / "policy.json"
    p.write_text(json.dumps(data))
    assert Policy.load(p).name == policy.name


def test_invalid_policy_raises():
    with pytest.raises(PolicyError):
        Policy.from_dict({"name": "broken"})
