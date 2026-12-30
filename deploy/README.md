# Pulse deployment

## Русский

Из корня репозитория выполните `cp -n .env.example .env`. Запишите в
`PULSE_DB_PASSWORD` случайный пароль из `openssl rand -hex 32`. Hex можно
использовать в URL подключения без кодирования. Если в `.env` уже задан
`PULSE_API_DATABASE_URL`, Compose всё равно собирает адрес своей БД из
`PULSE_DB_PASSWORD`.

```sh
docker compose up -d --build --wait
curl -fsS http://localhost:8080/api/health
```

Интерфейс доступен на http://localhost:8080. Перед запуском API Compose
дожидается готовности PostgreSQL и применяет миграции Alembic. Порты БД,
API доступен внутри сети Compose. Caddy раздаёт статическую сборку веба и проксирует API.

Для публичного TLS направьте DNS на сервер, откройте TCP 80 и 443 и задайте
`PULSE_SITE_ADDRESS=pulse.example.org`, `PULSE_BIND_IP=0.0.0.0`,
`PULSE_HTTP_PORT=80` и `PULSE_HTTPS_PORT=443`. Caddy получит сертификат
и будет перенаправлять HTTP на HTTPS. PDP по пути `/api/device/v1/`
работает через HTTPS. Для локальной проверки TLS задайте
`PULSE_SITE_ADDRESS=localhost` и доверьте тестовому клиенту локальный CA Caddy.

`docker compose down` останавливает стек и сохраняет тома БД и Caddy.
Команда `docker compose down -v` удаляет эти данные.

## English

From the repository root, run `cp -n .env.example .env`. Set
`PULSE_DB_PASSWORD` to the output of `openssl rand -hex 32`. Hex works in
the database URL without encoding. Compose constructs its own database
URL from this password even if `PULSE_API_DATABASE_URL` is set in `.env`.

```sh
docker compose up -d --build --wait
curl -fsS http://localhost:8080/api/health
```

Open http://localhost:8080. Compose waits for PostgreSQL and applies
Alembic migrations before starting the API. Database and API ports stay inside the Compose network. Caddy serves the static web build and proxies the API.

For public TLS, point DNS at the server, open TCP ports 80 and 443, and
set `PULSE_SITE_ADDRESS=pulse.example.org`, `PULSE_BIND_IP=0.0.0.0`,
`PULSE_HTTP_PORT=80`, and `PULSE_HTTPS_PORT=443`. Caddy obtains a
certificate and redirects HTTP to HTTPS. PDP under `/api/device/v1/`
requires HTTPS. For local TLS checks, set `PULSE_SITE_ADDRESS=localhost`
and configure the test client to trust Caddy’s local CA.

`docker compose down` stops the stack and keeps PostgreSQL and Caddy
volumes. `docker compose down -v` deletes those volumes.
