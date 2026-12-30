# Pulse

[English](README.en.md)

Pulse — самостоятельная self-hosted платформа управления парком IoT-контроллеров. Она охватывает регистрацию, диагностику, конфигурации и безопасное обновление прошивок.

Веб-интерфейс на React + Vite и TypeScript работает с REST API на FastAPI. PostgreSQL хранит данные управления парком. Первая аппаратная цель — WT32-ETH01 с DS18B20 и прошивкой на ESP-IDF.

Контроллеры инициируют HTTPS-соединения и отправляют heartbeat. Prometheus собирает метрики прямо с устройств. Для развёртывания Pulse достаточно его собственного стека.

## С чего начать

Проект на этапе проектирования. Здесь собраны [архитектура](architecture.md), [архитектурные решения](adr/README.md) и [дорожная карта](../ROADMAP.md). Для запуска веб-интерфейса, API и базы данных следуйте [инструкции Docker Compose](../deploy/README.md#русский).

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

При настроенной `PULSE_API_DATABASE_URL` процесс API держит один пул соединений на время работы приложения. Синхронные обработчики с доступом к БД используют `Depends(get_database_session)`. Сессия закрывается после запроса, а изменяющая операция явно задаёт транзакцию через `with session.begin()` до первого обращения к БД в этой сессии. Без настройки БД такие обработчики возвращают `503`.

Проверки из `apps/api`:

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright pulse_api migrations tests
uv run --locked pytest
```

## Доступ администратора

Примените миграции, затем создайте первого администратора из `apps/api`:

```sh
uv run --locked --env-file ../../.env python -m pulse_api.auth.bootstrap admin
```

В Compose выполните из корня `docker compose exec api python -m pulse_api.auth.bootstrap admin`. Команда дважды запрашивает пароль без отображения и отклоняет создание, если администратор уже есть.

`POST /admin/v1/auth/login` принимает поля JSON `username` и `password`. Передавайте полученный `access_token` в заголовке `Authorization: Bearer …` для `GET /admin/v1/auth/me` и `POST /admin/v1/auth/logout`. При доступе через Caddy добавьте к путям префикс `/api`. Сессия истекает через 12 часов. Выход сразу отзывает переданную сессию. При развёртывании отправляйте учётные данные и токены по HTTPS.

## Реестр устройств

Для этих маршрутов нужна административная bearer-сессия. При доступе через Caddy добавьте к путям префикс `/api`.

- `POST /admin/v1/device-profiles` создаёт профиль из полей `code`, `label` и `model`. `GET` возвращает список профилей.
- `POST /admin/v1/devices` создаёт устройство из полей `identifier`, `profile_code` и `label`. Идентификаторы чувствительны к регистру и уникальны во всём реестре. Повтор идентификатора или кода профиля возвращает `409`.
- `GET /admin/v1/devices` возвращает список. `GET /admin/v1/devices/{device_id}` возвращает карточку по UUID, присвоенному сервером. `PUT` по этому пути меняет название и профиль. Неизвестное устройство или профиль возвращают `404`.
- `GET /admin/v1/devices/summary` возвращает общие счётчики `total`, `online` и `offline`. Список устройств принимает `q` для поиска по имени или идентификатору и `status` для фильтра Online/Offline. Списки принимают `offset` и `limit` (от 1 до 100, по умолчанию 50). Поля состояния доступны только для чтения: `last_seen`, версии прошивки и протокола, применённая и отклонённая ревизии и `status`. Реестр показывает `offline` до первого принятого heartbeat и через 90 секунд после последнего свежего отчёта.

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

После запуска PostgreSQL выполните из `apps/api`. Этот набор повторяет проверки миграций и тесты PostgreSQL из API CI:

```sh
export PULSE_API_TEST_DATABASE_URL=postgresql+psycopg://pulse:local-only@127.0.0.1:55432/pulse_test
export PULSE_API_DATABASE_URL="$PULSE_API_TEST_DATABASE_URL"
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked pytest --require-postgres
```

Тесты создают отдельные случайно именованные схемы для проверки миграций и транзакций и удаляют их после запуска. Тестовому пользователю нужно право создавать схемы. С флагом `--require-postgres` отсутствие строки подключения приводит к ошибке. Без флага тесты PostgreSQL пропускаются, если адрес не задан. Временный контейнер можно остановить через Ctrl+C после проверки.
