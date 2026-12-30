# Pulse Web

## Разработка

Нужны Node.js 24 и pnpm из `package.json`. Из каталога `apps/web`:

```sh
corepack enable
pnpm install --frozen-lockfile
pnpm dev
```

Консоль доступна на `http://localhost:3000`. Vite проксирует `/api` в локальный FastAPI (`http://127.0.0.1:8000` по умолчанию, переопределяется через `PULSE_WEB_API_URL`). В Compose Caddy раздаёт `dist` и проксирует API на том же origin.

`pnpm generate:api` обновляет типы клиента из FastAPI OpenAPI. Для проверки выполните `pnpm lint`, `pnpm typecheck`, `pnpm build` и `pnpm test`.

Из корня репозитория запустите `sh apps/web/tests/caddy-smoke.sh`, чтобы проверить браузерную сессию через Caddy в отдельном стеке Docker Compose.

## Development

Use Node.js 24 and the pnpm version in `package.json`. From `apps/web`, run `corepack enable`, `pnpm install --frozen-lockfile`, and `pnpm dev`. The console runs at `http://localhost:3000`. Vite proxies `/api` to FastAPI at `http://127.0.0.1:8000` by default. Override the target with `PULSE_WEB_API_URL`. In Compose, Caddy serves `dist` and proxies the API on the same origin.

Run `pnpm generate:api` to regenerate the client types from FastAPI's OpenAPI. Verify with `pnpm lint`, `pnpm typecheck`, `pnpm build`, and `pnpm test`.

From the repository root, run `sh apps/web/tests/caddy-smoke.sh` to verify the browser session through Caddy in an isolated Docker Compose stack.
