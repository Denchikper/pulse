# Pulse

[Русский](README.md)

Pulse is a standalone, self-hosted IoT fleet management platform for device enrollment, diagnostics, configuration, and safe firmware updates.

The React + Vite and TypeScript web UI uses a FastAPI REST API backed by PostgreSQL. The initial hardware target is WT32-ETH01 with a DS18B20 sensor and ESP-IDF firmware.

Controllers initiate HTTPS connections and send heartbeats. Prometheus scrapes device metrics directly. Pulse runs with its own stack.

## Getting started

The project is in design. Start with the [architecture overview in Russian](architecture.md), [architecture decisions in Russian](adr/README.md), and the [bilingual roadmap](../ROADMAP.md). See the [Docker Compose guide](../deploy/README.md#english) to start the web app, API, and database.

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

When `PULSE_API_DATABASE_URL` is set, each API process keeps one connection pool for the application lifespan. Synchronous handlers that use the database depend on `get_database_session`. The session closes after the request. Write operations explicitly begin a transaction with `with session.begin()` before the first database operation in that session. Those handlers return `503` when the database URL is unset.

From `apps/api`, run the API checks:

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright pulse_api migrations tests
uv run --locked pytest
```

## Administrator access

Apply the migrations, then create the first administrator from `apps/api`:

```sh
uv run --locked --env-file ../../.env python -m pulse_api.auth.bootstrap admin
```

With Compose, use `docker compose exec api python -m pulse_api.auth.bootstrap admin` from the repository root. The CLI asks for the password twice without echoing it and refuses creation if an administrator already exists.

`POST /admin/v1/auth/login` accepts JSON fields `username` and `password`. Use the returned `access_token` in the `Authorization: Bearer …` header for `GET /admin/v1/auth/me` and `POST /admin/v1/auth/logout`. Behind Caddy, prefix these paths with `/api`. Sessions expire after 12 hours. Logout revokes the supplied session immediately. Send credentials and tokens over HTTPS in deployments.

## Device registry

Use an administrative bearer session for the routes below. With Caddy, prefix the paths with `/api`.

- `POST /admin/v1/device-profiles` creates a profile from `code`, `label` and `model`. `GET` lists profiles.
- `POST /admin/v1/devices` creates a device from `identifier`, `profile_code` and `label`. Identifiers are case-sensitive and globally unique. Duplicate identifiers and profile codes return `409`.
- `GET /admin/v1/devices` lists devices. `GET /admin/v1/devices/{device_id}` returns a record by its server-assigned UUID. `PUT` at that path replaces the label and profile. An unknown device or profile returns `404`.
- `GET /admin/v1/devices/summary` returns the fleet totals `total`, `online`, and `offline`. The device list accepts `q` to search by label or identifier and `status` to filter Online/Offline. Lists accept `offset` and `limit` (1–100, default 50). The read-only report includes `last_seen`, firmware and protocol versions, applied and rejected revisions, and `status`. A device is `offline` until its first accepted heartbeat and from 90 seconds after its most recent fresh report.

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

Once PostgreSQL is ready, run from `apps/api` to reproduce the API CI migration checks and PostgreSQL tests:

```sh
export PULSE_API_TEST_DATABASE_URL=postgresql+psycopg://pulse:local-only@127.0.0.1:55432/pulse_test
export PULSE_API_DATABASE_URL="$PULSE_API_TEST_DATABASE_URL"
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked pytest --require-postgres
```

The tests use separate, randomly named schemas for migrations and transactions, then drop those schemas. The test role needs permission to create schemas. With `--require-postgres`, a missing database URL fails the test. Without the flag, the PostgreSQL tests skip when the URL is unset. Stop the temporary container with Ctrl+C when finished.
