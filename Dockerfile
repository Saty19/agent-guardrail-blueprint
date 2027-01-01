# Runs the demo by default. Build from the repository root:
#   docker build -t agent-guardrail-blueprint .
#   docker run --rm agent-guardrail-blueprint
#   docker run --rm agent-guardrail-blueprint pytest -v
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY . .
# Editable install keeps policies/ and examples/ next to the source tree.
RUN pip install --no-cache-dir -e ".[dev]"

# Run as an unprivileged user.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

CMD ["agent-guard", "demo"]
