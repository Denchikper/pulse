# Pulse Web

## Русский

Из `apps/web` с Node.js 24 и pnpm 10.34.6 выполните
`pnpm install --frozen-lockfile` и `pnpm dev`. Откройте
`http://localhost:3000`. Разделы «Обзор» и «Контроллеры» доступны на русском
и английском. Переключатель языка сохраняет текущий раздел.

Проверки: `pnpm lint`, `pnpm typecheck`, `pnpm build`. Запустите
`pnpm start` в отдельном терминале и выполните `pnpm test`.
Для другого адреса задайте `PULSE_WEB_URL`.

## English

From `apps/web`, use Node.js 24 and pnpm 10.34.6. Run
`pnpm install --frozen-lockfile`, then `pnpm dev`, and open
`http://localhost:3000`. Overview and Controllers are available in Russian
and English. The language switcher keeps the current section.

Run `pnpm lint`, `pnpm typecheck`, and `pnpm build`. Start `pnpm start`
in another terminal, then run `pnpm test`. Set `PULSE_WEB_URL` to test
a different address.
