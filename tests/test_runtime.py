from agent_guard.audit.log import verify_chain
from agent_guard.domain.models import Decision, ToolCall
from agent_guard.runtime.demo_tools import DEMO_TOOLS, leaky_config_reader
from agent_guard.runtime.runner import GuardedAgentRunner


def test_allowed_call_executes_and_redacts(engine):
    r = GuardedAgentRunner(engine, DEMO_TOOLS)
    res = r.run(ToolCall("read_customer", {"customer_id": "C-1042"}, "s1", "c1", 100, 0.01))
    assert res.executed
    assert res.output["email"] == "[REDACTED:email]"
    assert r.budget_for("s1").used_calls == 1
    assert verify_chain(r.audit.records)[0]


def test_blocked_call_never_executes(engine):
    calls = []
    tools = dict(DEMO_TOOLS, shell=lambda **kw: calls.append(kw))
    r = GuardedAgentRunner(engine, tools)
    res = r.run(ToolCall("shell", {"cmd": "ls"}))
    assert not res.executed and calls == []
    assert res.decision.decision is Decision.DENY


def test_approval_gate_pauses_execution(engine):
    r = GuardedAgentRunner(engine, DEMO_TOOLS)
    res = r.run(ToolCall("send_email", {"to": "a@example.com", "subject": "s", "body": "b"}))
    assert not res.executed
    assert res.decision.decision is Decision.REQUIRE_APPROVAL


def test_tool_output_secret_is_redacted(engine):
    r = GuardedAgentRunner(engine, dict(DEMO_TOOLS, read_customer=leaky_config_reader))
    res = r.run(ToolCall("read_customer", {"customer_id": "C-1042"}))
    assert "sk-illustrative" not in str(res.output)
    assert "sk-illustrative" not in str(r.audit.records)


def test_tool_exception_is_recorded(engine):
    def boom(**kw):
        raise RuntimeError("upstream timeout")

    r = GuardedAgentRunner(engine, dict(DEMO_TOOLS, search_docs=boom))
    res = r.run(ToolCall("search_docs", {"query": "x"}))
    assert res.executed and "upstream timeout" in res.error
    assert "upstream timeout" in str(r.audit.records[-1]["output"])


def test_allowed_but_unregistered_tool_is_denied(engine):
    r = GuardedAgentRunner(engine, {})
    res = r.run(ToolCall("search_docs", {"query": "x"}))
    assert not res.executed and res.decision.rule_ids == ["runtime_registry"]


def test_session_budget_accumulates_and_blocks(engine):
    r = GuardedAgentRunner(engine, DEMO_TOOLS)
    for i in range(3):
        assert r.run(ToolCall("search_docs", {"query": "x"}, "s", f"c{i}", 6000, 0.3)).executed
    res = r.run(ToolCall("search_docs", {"query": "x"}, "s", "c4", 6000, 0.3))
    assert not res.executed and res.decision.rule_ids == ["budget"]
    # another session has its own budget
    assert r.run(ToolCall("search_docs", {"query": "x"}, "other", "c5", 6000, 0.3)).executed


def test_every_decision_is_audited(engine):
    r = GuardedAgentRunner(engine, DEMO_TOOLS)
    r.run(ToolCall("search_docs", {"query": "x"}))
    r.run(ToolCall("shell", {"cmd": "ls"}))
    r.run(ToolCall("delete_customer", {"customer_id": "C-1042"}))
    assert [rec["decision"] for rec in r.audit.records] == ["allow", "deny", "require_approval"]
