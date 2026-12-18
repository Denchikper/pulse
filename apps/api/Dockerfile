FROM ghcr.io/astral-sh/uv:0.11 AS uv
FROM python:3.12-slim

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY alembic.ini ./
COPY migrations ./migrations
COPY pulse_api ./pulse_api

ENV PATH="/app/.venv/bin:${PATH}" PYTHONDONTWRITEBYTECODE=1
USER 10001
CMD ["uvicorn", "pulse_api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--root-path", "/api"]
