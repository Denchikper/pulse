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
