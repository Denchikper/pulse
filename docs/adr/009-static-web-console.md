# ADR 009. React + Vite и статическая консоль

**Статус** · Принято

## Контекст

Консоль Pulse работает с FastAPI, а экраны используют интерактивную навигацию и данные после входа. Для этих экранов серверный рендеринг не требуется, а отдельный процесс Next.js усложняет развёртывание.

## Решение

Заменить Next.js из ADR 002 на React и Vite. Caddy раздаёт статическую сборку и направляет запросы `/api/*` в FastAPI на том же origin. Маршруты RU/EN обслуживает React Router, переводы обслуживает react-i18next.

FastAPI выдаёт браузерную сессию в HttpOnly-cookie. Консоль передаёт специальный заголовок на запросах API, а существующие административные клиенты продолжают использовать Bearer. OpenAPI остаётся источником типов клиента.

## Последствия

Процесс Node нужен для сборки и локальной разработки. Маршруты консоли открываются из статической оболочки и загружают данные в браузере.

## English summary

React and Vite replace the Next.js frontend from ADR 002. Operator screens use client-side routing and consume FastAPI, so Caddy can serve a static build and proxy the same-origin API. FastAPI owns the HttpOnly browser session, while existing API clients retain Bearer authentication. OpenAPI remains the source of the web client's types.
