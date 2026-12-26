"""Tamper-evident JSONL audit trail with SHA-256 hash chaining.

hash_n = SHA-256(prev_hash_n + canonical_json(record_n without its hash))
prev_hash_0 = 64 zeros. Editing, deleting or reordering any line breaks the chain.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from agent_guard.domain.models import AuditRecord

GENESIS_HASH = "0" * 64


def canonical(data: dict[str, Any]) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def compute_hash(record: dict[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256((record["prev_hash"] + canonical(body)).encode("utf-8")).hexdigest()


class AuditLog:
    def __init__(
        self,
        path: str | Path | None = None,
        redactor: Callable[[Any], Any] | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.path = Path(path) if path else None
        self._redact = redactor or (lambda v: v)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.records: list[dict[str, Any]] = []
        if self.path and self.path.exists():
            self.records = _read(self.path)

    @property
    def last_hash(self) -> str:
        return self.records[-1]["hash"] if self.records else GENESIS_HASH

    def append(
        self,
        *,
        session_id: str,
        call_id: str,
        tool: str,
        decision: str,
        executed: bool,
        reasons: list[str],
        rule_ids: list[str],
        args: Any,
        output: Any = None,
    ) -> dict[str, Any]:
        rec = AuditRecord(
            seq=len(self.records),
            timestamp=self._clock().isoformat(),
            session_id=session_id,
            call_id=call_id,
            tool=tool,
            decision=decision,
            executed=executed,
            reasons=list(reasons),
            rule_ids=list(rule_ids),
            args=self._redact(args),
            output=self._redact(output),
            prev_hash=self.last_hash,
        )
        data = asdict(rec)
        data["hash"] = compute_hash(data)
        self.records.append(data)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(canonical(data) + "\n")
        return data


def _read(path: Path) -> list[dict[str, Any]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def verify_chain(source: str | Path | list[dict[str, Any]]) -> tuple[bool, str]:
    """Return (ok, message). Detects edited, deleted, inserted or reordered records."""
    records = _read(Path(source)) if isinstance(source, (str, Path)) else list(source)
    prev = GENESIS_HASH
    for i, rec in enumerate(records):
        if rec.get("seq") != i:
            return False, f"record {i}: sequence number is {rec.get('seq')} (deleted, inserted or reordered record)"
        if rec.get("prev_hash") != prev:
            return False, f"record {i}: prev_hash does not match the previous record"
        if compute_hash(rec) != rec.get("hash"):
            return False, f"record {i}: content was modified (hash mismatch)"
        prev = rec["hash"]
    return True, f"{len(records)} records verified, chain intact"
