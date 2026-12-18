# Pulse

[Русский](README.md)

Pulse is a standalone, self-hosted IoT fleet management platform for device enrollment, diagnostics, configuration, and safe firmware updates.

The Next.js and TypeScript web UI uses a FastAPI REST API backed by PostgreSQL. The initial hardware target is WT32-ETH01 with a DS18B20 sensor and ESP-IDF firmware.

Controllers initiate HTTPS connections and send heartbeats. Prometheus scrapes device metrics directly. Pulse runs with its own stack.

## Getting started

The project is in design. Start with the [architecture overview in Russian](architecture.md), [architecture decisions in Russian](adr/README.md), and the [bilingual roadmap](../ROADMAP.md). Installation steps will accompany the first deployable release.

The project selected Apache License 2.0 for its own code. Third-party components retain their respective licenses.

[The Pulse Device Protocol v1 contract](../contracts/pdp/v1/README.en.md) describes the device management interface.

## Repository checks

Run `sh scripts/check-foundation.sh` from the repository root. This requires Git and a POSIX shell. GitHub Actions runs the check on pull requests into the default branch and pushes to `main`.

## Run the API locally

Install [uv](https://docs.astral.sh/uv/) and use Python 3.12 or newer. From the repository root, run:

```sh
cd apps/api
uv run --locked uvicorn pulse_api.main:create_app --factory
```

`GET http://127.0.0.1:8000/health` returns `200` and `{"status":"ok"}` as a process liveness check. Swagger UI is available at `http://127.0.0.1:8000/docs`. Set `PULSE_API_TITLE` to override the title in OpenAPI. To load local settings from a file, run `uv run --locked --env-file ../../.env uvicorn pulse_api.main:create_app --factory`. Use `.env.example` as a template.

From `apps/api`, run the API checks:

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
```

## PostgreSQL and migrations

For migrations, provision an empty PostgreSQL database and set `PULSE_API_DATABASE_URL` with the `postgresql+psycopg` driver. The baseline revision records the schema version in `alembic_version`. `GET /health` checks process liveness and works without a database connection.

From `apps/api`, run:

```sh
uv run --locked --env-file ../../.env alembic upgrade head
uv run --locked --env-file ../../.env alembic current
```

Use a dedicated database for integration testing. For example, start a temporary PostgreSQL 17 instance in a separate terminal:

```sh
docker run --rm -p 127.0.0.1:55432:5432 -e POSTGRES_USER=pulse -e POSTGRES_PASSWORD=local-only -e POSTGRES_DB=pulse_test postgres:17-alpine
```

Once PostgreSQL is ready, run from `apps/api`:

```sh
PULSE_API_TEST_DATABASE_URL=postgresql+psycopg://pulse:local-only@127.0.0.1:55432/pulse_test uv run --locked pytest
```

The test creates a randomly named schema, runs the migrations and drops only that schema. The test role needs permission to create schemas. Without `PULSE_API_TEST_DATABASE_URL`, pytest skips the integration test. Stop the temporary container with Ctrl+C when finished.
