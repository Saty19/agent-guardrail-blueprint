from pathlib import Path

import pytest

from agent_guard.policy.engine import Policy, PolicyEngine

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "policies" / "default-enterprise.yaml"
TASKS = ROOT / "examples" / "golden_tasks.yaml"


@pytest.fixture
def policy() -> Policy:
    return Policy.load(POLICY)


@pytest.fixture
def engine(policy: Policy) -> PolicyEngine:
    return PolicyEngine(policy)
