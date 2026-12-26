import json

from agent_guard.audit.log import GENESIS_HASH, AuditLog, verify_chain


def _log(tmp_path, n=4):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path)
    for i in range(n):
        log.append(session_id="s", call_id=f"c{i}", tool="search_docs", decision="allow", executed=True,
                   reasons=["ok"], rule_ids=["allow"], args={"query": f"q{i}"}, output={"i": i})
    return path


def _rewrite(path, records):
    path.write_text("".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in records))


def _records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_chain_links_and_verifies(tmp_path):
    path = _log(tmp_path)
    records = _records(path)
    assert records[0]["prev_hash"] == GENESIS_HASH
    for a, b in zip(records, records[1:]):
        assert b["prev_hash"] == a["hash"]
    ok, msg = verify_chain(path)
    assert ok, msg


def test_modified_record_detected(tmp_path):
    path = _log(tmp_path)
    records = _records(path)
    records[2]["decision"] = "deny"
    _rewrite(path, records)
    ok, msg = verify_chain(path)
    assert not ok and "record 2" in msg


def test_deleted_record_detected(tmp_path):
    path = _log(tmp_path)
    records = _records(path)
    del records[1]
    _rewrite(path, records)
    assert not verify_chain(path)[0]


def test_reordered_records_detected(tmp_path):
    path = _log(tmp_path)
    records = _records(path)
    records[1], records[2] = records[2], records[1]
    _rewrite(path, records)
    assert not verify_chain(path)[0]


def test_audit_redacts_before_writing(tmp_path, policy):
    path = tmp_path / "a.jsonl"
    log = AuditLog(path, redactor=policy.redactor.redact)
    log.append(session_id="s", call_id="c", tool="read_customer", decision="allow", executed=True, reasons=[],
               rule_ids=[], args={"note": "jane.doe@example.com"}, output={"k": "sk-illustrative0000EXAMPLEKEY"})
    text = path.read_text()
    assert "jane.doe@example.com" not in text
    assert "sk-illustrative" not in text
    assert verify_chain(path)[0]


def test_existing_log_is_continued(tmp_path):
    path = _log(tmp_path, 2)
    log = AuditLog(path)
    rec = log.append(session_id="s", call_id="c9", tool="search_docs", decision="allow", executed=True,
                     reasons=[], rule_ids=[], args={})
    assert rec["seq"] == 2
    assert verify_chain(path)[0]
