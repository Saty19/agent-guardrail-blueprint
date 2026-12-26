import shutil

import yaml

from conftest import POLICY, TASKS
from agent_guard.audit.log import verify_chain
from agent_guard.cli import main
from agent_guard.evals.harness import run_evals
from agent_guard.policy.engine import Policy, PolicyEngine


def test_golden_tasks_all_pass(engine):
    report = run_evals(engine, TASKS)
    assert report.total >= 15
    assert report.ok, [r.id for r in report.results if not r.passed]


def test_eval_catches_weakened_policy(tmp_path):
    data = yaml.safe_load(POLICY.read_text())
    data["tools"]["deny"].remove("shell")
    data["tools"]["allow"].append("shell")
    weak = tmp_path / "weak.yaml"
    weak.write_text(yaml.safe_dump(data))
    report = run_evals(PolicyEngine(Policy.load(weak)), TASKS)
    assert not report.ok
    assert "shell_denied" in [r.id for r in report.results if not r.passed]


def test_cli_demo_eval_verify(tmp_path, capsys):
    audit = tmp_path / "audit.jsonl"
    assert main(["demo", "--audit", str(audit)]) == 0
    out = capsys.readouterr().out
    assert "[BLOCKED ]" in out and "chain intact" in out
    assert main(["eval"]) == 0
    assert "golden tasks passed" in capsys.readouterr().out
    assert main(["verify-audit", str(audit)]) == 0


def test_cli_verify_fails_on_tampered_log(tmp_path):
    audit = tmp_path / "audit.jsonl"
    main(["demo", "--audit", str(audit)])
    tampered = tmp_path / "tampered.jsonl"
    shutil.copy(audit, tampered)
    tampered.write_text(tampered.read_text().replace('"decision":"deny"', '"decision":"allow"', 1))
    assert not verify_chain(tampered)[0]
    assert main(["verify-audit", str(tampered)]) == 1
