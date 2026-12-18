# Pulse

[English](README.en.md)

Pulse — самостоятельная self-hosted платформа управления парком IoT-контроллеров. Она охватывает регистрацию, диагностику, конфигурации и безопасное обновление прошивок.

Веб-интерфейс на Next.js и TypeScript работает с REST API на FastAPI. PostgreSQL хранит данные управления парком. Первая аппаратная цель — WT32-ETH01 с DS18B20 и прошивкой на ESP-IDF.

Контроллеры инициируют HTTPS-соединения и отправляют heartbeat. Prometheus собирает метрики прямо с устройств. Для развёртывания Pulse достаточно его собственного стека.

## С чего начать

Проект на этапе проектирования. Здесь собраны [архитектура](architecture.md), [архитектурные решения](adr/README.md) и [дорожная карта](../ROADMAP.md). Команды установки появятся вместе с первым развёртываемым выпуском.

Для собственного кода выбрана Apache License 2.0. Сторонние компоненты сохраняют свои лицензии.

[Контракт Pulse Device Protocol v1](../contracts/pdp/v1/README.md) описывает управляющий интерфейс контроллеров.

## Проверка рабочей копии

Из корня репозитория выполните `sh scripts/check-foundation.sh`. Проверка требует Git и POSIX shell. GitHub Actions выполняет её при pull request в основную ветку и при push в `main`.

## Локальный запуск API

Понадобятся [uv](https://docs.astral.sh/uv/) и Python 3.12 или новее. Из корня репозитория выполните:

```sh
cd apps/api
uv run --locked uvicorn pulse_api.main:create_app --factory
```

`GET http://127.0.0.1:8000/health` возвращает `200` и `{"status":"ok"}`. Это проверка доступности процесса API. Swagger UI доступен по адресу `http://127.0.0.1:8000/docs`. Переменная окружения `PULSE_API_TITLE` переопределяет заголовок API в OpenAPI. Для загрузки локального файла настроек используйте `uv run --locked --env-file ../../.env uvicorn pulse_api.main:create_app --factory`. Шаблон находится в `.env.example`.

Проверки из `apps/api`:

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
```

## PostgreSQL и миграции

Для миграций подготовьте пустую PostgreSQL и задайте `PULSE_API_DATABASE_URL` с драйвером `postgresql+psycopg`. Начальная ревизия регистрирует версию схемы в `alembic_version`. `GET /health` проверяет доступность процесса API и работает без подключения к БД.

Из `apps/api` выполните:

```sh
uv run --locked --env-file ../../.env alembic upgrade head
uv run --locked --env-file ../../.env alembic current
```

Для интеграционного теста используйте отдельную тестовую базу. Например, запустите временный PostgreSQL 17 в отдельном терминале:

```sh
docker run --rm -p 127.0.0.1:55432:5432 -e POSTGRES_USER=pulse -e POSTGRES_PASSWORD=local-only -e POSTGRES_DB=pulse_test postgres:17-alpine
```

После запуска PostgreSQL выполните из `apps/api`:

```sh
PULSE_API_TEST_DATABASE_URL=postgresql+psycopg://pulse:local-only@127.0.0.1:55432/pulse_test uv run --locked pytest
```

Тест создаёт случайно именованную схему, выполняет миграции и удаляет только эту схему. Тестовому пользователю нужно право создавать схемы. Без `PULSE_API_TEST_DATABASE_URL` интеграционный тест пропускается. Временный контейнер можно остановить через Ctrl+C после проверки.
