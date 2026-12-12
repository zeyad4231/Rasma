FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /uvx /bin/

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

# Dependencies first, so this layer is cached when only the code changes.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project

COPY src ./src
COPY web ./web
RUN uv sync --locked --no-dev

# Chunk 3: install Playwright Chromium here for the headless render check.

ENV PATH="/app/.venv/bin:$PATH"
# 7860 is the port Hugging Face Spaces expects (D11).
EXPOSE 7860
CMD ["uvicorn", "rasma.api:app", "--host", "0.0.0.0", "--port", "7860"]
