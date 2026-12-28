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

## Реестр контроллеров

В Compose веб-приложение обращается к FastAPI внутри сети. При локальной
разработке запустите API отдельно. По умолчанию Web использует
`http://127.0.0.1:8000`. Другой адрес задайте через `PULSE_WEB_API_URL`.
Примените миграции и создайте администратора по [инструкции API](../../docs/README.md#доступ-администратора).

Войдите на странице «Контроллеры». Поиск по имени и идентификатору работает
по всему реестру. Список и карточка обновляются каждые 15 секунд, пока
вкладка видима. Время последнего сигнала показывается в UTC.

После изменения используемых маршрутов FastAPI запустите
`pnpm generate:api` из `apps/web`. Команда берёт схемы из OpenAPI
и обновляет типы клиента. Для неё нужен uv.

## Controller registry

With Compose, the web app connects to FastAPI on the internal network.
For local development, start the API separately. The web app defaults to
`http://127.0.0.1:8000`. Set `PULSE_WEB_API_URL` to use another address.
Apply migrations and create an administrator using the
[API guide](../../docs/README.en.md#administrator-access).

Sign in on the Controllers page. Search covers names and identifiers
across the registry. The list and details refresh every 15 seconds while
the tab is visible. Last-seen timestamps use UTC.

After changing a FastAPI operation used by the console, run
`pnpm generate:api` from `apps/web`. It regenerates client types from
OpenAPI and requires uv.

## Pulse Signal

Утверждённый макет Pulse Signal определяет оболочку, таблицу и раскрываемую
карточку. Тема переключается в верхней панели и сохраняется в браузере, язык меняется в «Настройках». Логотип и IBM Plex Sans/Mono
поставляются с приложением. Метрики и фильтры Online/Offline используют
реестр FastAPI. Разделы, для которых ещё нет рабочего сценария, отображаются
в навигации без доступа. Поля группы и OTA пока не заполнены.

The approved Pulse Signal reference defines the shell, table, and inline
details. Switch the theme in the top bar and the language in Settings. The browser remembers the theme. The app bundles the original mark
and IBM Plex Sans/Mono. Online/Offline metrics and filters use the FastAPI
registry. Sections without an implemented workflow are disabled in navigation.
Group and OTA values are currently unavailable.
