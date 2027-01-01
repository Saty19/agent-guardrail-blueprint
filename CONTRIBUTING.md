# Contributing

Thanks for your interest in agent-guardrail-blueprint. Bug reports, policy examples, tests and documentation improvements are all welcome.

## Set up

```bash
git clone https://github.com/Saty19/agent-guardrail-blueprint.git
cd agent-guardrail-blueprint
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
```

## Find something to work on

- Issues labelled [good first issue](https://github.com/Saty19/agent-guardrail-blueprint/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) are small and self-contained.
- Open an issue before starting a larger change, so the design can be discussed first.

## Make a change

1. Fork the repo and create a branch: `git checkout -b my-change`.
2. Keep the layers separate: `domain` must not import `policy`, `runtime` or `audit`. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
3. Keep the default fail closed: anything a policy does not explicitly allow is denied.
4. Add or update tests for every behaviour change. If you change the default policy, update `examples/golden_tasks.yaml` on purpose and explain why.
5. Run `pytest -v`, `agent-guard demo` and `agent-guard eval` before opening a pull request.
6. Update the docs and `CHANGELOG.md` when behaviour changes.
7. Open a pull request and fill in the template.

## Security issues

Please do not post exploit details in a public issue. See [docs/SECURITY.md](docs/SECURITY.md#reporting).

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
