# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-26

### Added

- Policy engine (YAML/JSON): tool allowlist and denylist, argument validation, unknown-argument rejection, fail-closed defaults.
- Prompt-injection guard, egress domain allowlist and per-session call, token and cost caps.
- Human approval gate for high-risk tools.
- PII and secret redaction for arguments, tool outputs and audit records.
- SHA-256 hash-chained JSONL audit log with a tamper verifier.
- Golden-task eval harness (16 tasks for the default policy).
- CLI: `agent-guard demo`, `agent-guard eval`, `agent-guard verify-audit`.
- Architecture, product, design and security (STRIDE) docs.
- 53 tests.

### Repository presentation (2027-01-01)

- README with banner, badges, demo GIF, feature grid, comparison and roadmap; Simplified Chinese README.
- CONTRIBUTING, Code of Conduct, issue forms, pull request template, examples folder and Dockerfile.

[0.1.0]: https://github.com/Saty19/agent-guardrail-blueprint/releases/tag/v0.1.0
