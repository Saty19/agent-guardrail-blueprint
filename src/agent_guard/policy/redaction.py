"""PII and secret redaction for arguments, tool outputs and audit records."""

from __future__ import annotations

import re
from typing import Any


class Redactor:
    def __init__(self, patterns: dict[str, str], replacement: str = "[REDACTED:{kind}]") -> None:
        self._patterns = [(kind, re.compile(rx)) for kind, rx in patterns.items()]
        self._replacement = replacement

    def redact_text(self, text: str) -> str:
        for kind, rx in self._patterns:
            text = rx.sub(self._replacement.format(kind=kind), text)
        return text

    def redact(self, value: Any) -> Any:
        """Redact strings anywhere inside dicts, lists and tuples; leave other types unchanged."""
        if isinstance(value, str):
            return self.redact_text(value)
        if isinstance(value, dict):
            return {k: self.redact(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [self.redact(v) for v in value]
        return value

    def contains_sensitive(self, value: Any) -> bool:
        return self.redact(value) != _normalise(value)


def _normalise(value: Any) -> Any:
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, dict):
        return {k: _normalise(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalise(v) for v in value]
    return value
