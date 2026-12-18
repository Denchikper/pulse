import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, update
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import Session

from pulse_api.audit.models import AuditEvent
from pulse_api.auth.service import bootstrap_admin
from pulse_api.devices.models import Device
from pulse_api.enrollment.models import Enrollment
from pulse_api.enrollment.service import active_device_id
from pulse_api.main import create_app

ADMIN = "/admin/v1/enrollments"
DEVICE = "/device/v1/enrollment"
TOKEN = "ab" * 32
BODY = {"model": "WT32-ETH01", "firmwareVersion": "1.0", "deviceToken": TOKEN}


@pytest.fixture
def setup(postgres_url: URL, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv(
        "PULSE_API_DATABASE_URL", postgres_url.render_as_string(hide_password=False)
    )
    command.upgrade(Config("alembic.ini"), "head")
    engine = create_engine(postgres_url)
    try:
        with Session(engine) as db:
            bootstrap_admin(db, "operator", "synthetic-password-for-admin")
        with TestClient(create_app()) as client:
            login = client.post(
                "/admin/v1/auth/login",
                json={
                    "username": "operator",
                    "password": "synthetic-password-for-admin",
                },
            )
            admin = {"Authorization": f"Bearer {login.json()['access_token']}"}
            assert (
                client.post(
                    "/admin/v1/device-profiles",
                    json={"code": "board", "label": "Board", "model": "WT32-ETH01"},
                    headers=admin,
                ).status_code
                == 201
            )
            yield client, admin, engine
    finally:
        engine.dispose()


def issue(client: TestClient, admin: dict[str, str], identifier: str):
    response = client.post(
        ADMIN, json={"identifier": identifier, "profile_code": "board"}, headers=admin
    )
    assert response.status_code == 201
    assert response.headers["cache-control"] == "no-store"
    issued = response.json()
    headers = {
        "Authorization": f"Bearer {issued['token']}",
        "Idempotency-Key": str(uuid4()),
        "Content-Type": "application/json",
    }
    return issued, headers


def test_registration_replay_and_revocation(
    setup: tuple[TestClient, dict[str, str], Engine], caplog: pytest.LogCaptureFixture
):
    client, admin, engine = setup
    issued, headers = issue(client, admin, "serial001")
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, replay = list(
            pool.map(
                lambda _: client.post(DEVICE, json=BODY, headers=headers), range(2)
            )
        )
    assert first.status_code == replay.status_code == 201
    assert first.json() == replay.json()
    assert first.headers["cache-control"] == "no-store"
    assert client.post(
        DEVICE, content=json.dumps(BODY, indent=2), headers=headers
    ).json() == {"code": "idempotency_conflict"}
    assert (
        client.post(
            DEVICE, json=BODY, headers={**headers, "Idempotency-Key": str(uuid4())}
        ).status_code
        == 401
    )
    with Session(engine) as db:
        device_id = active_device_id(db, TOKEN)
        assert str(device_id) == first.json()["deviceId"]
        entry = db.scalar(select(Enrollment))
        assert entry is not None
        assert entry.token_hash != issued["token"]
        assert entry.device_token_hash != TOKEN
        assert db.scalar(select(func.count()).select_from(Device)) == 1
        assert (
            db.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.action == "device.enrolled")
            )
            == 1
        )

    assert client.post(f"{ADMIN}/{issued['enrollment_id']}/revoke").status_code == 401
    assert (
        client.post(
            f"{ADMIN}/{issued['enrollment_id']}/revoke", headers=admin
        ).status_code
        == 204
    )
    assert client.post(DEVICE, json=BODY, headers=headers).status_code == 401
    with Session(engine) as db:
        assert active_device_id(db, TOKEN) is None
    assert issued["token"] not in caplog.text
    assert TOKEN not in caplog.text


def test_conflicting_device_credential_rolls_back(
    setup: tuple[TestClient, dict[str, str], Engine],
):
    client, admin, engine = setup
    _, first = issue(client, admin, "serial001")
    _, second = issue(client, admin, "serial002")
    assert client.post(DEVICE, json=BODY, headers=first).status_code == 201
    assert client.post(DEVICE, json=BODY, headers=second).json() == {
        "code": "state_conflict"
    }
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Device)) == 1
    assert (
        client.post(
            DEVICE, json={**BODY, "deviceToken": "cd" * 32}, headers=second
        ).status_code
        == 201
    )


def test_expiry_and_input_errors(setup: tuple[TestClient, dict[str, str], Engine]):
    client, admin, engine = setup
    _, headers = issue(client, admin, "serial001")
    assert (
        client.post(
            ADMIN, json={"identifier": "x", "profile_code": "board"}
        ).status_code
        == 401
    )
    assert client.post(
        DEVICE, json={**BODY, "deviceToken": "secret-wrong"}, headers=headers
    ).json() == {"code": "invalid_request"}
    assert client.post(DEVICE, content=b"x" * 16385, headers=headers).json() == {
        "code": "content_too_large"
    }
    assert client.post(DEVICE, json=BODY, headers=headers).status_code == 201
    with engine.begin() as conn:
        conn.execute(
            update(Enrollment).values(
                expires_at=datetime.now(UTC) - timedelta(seconds=1)
            )
        )
    assert client.post(DEVICE, json=BODY, headers=headers).status_code == 201
    with engine.begin() as conn:
        conn.execute(
            update(Enrollment).values(
                consumed_at=datetime.now(UTC) - timedelta(hours=25)
            )
        )
    assert client.post(DEVICE, json=BODY, headers=headers).status_code == 401
    _, expired = issue(client, admin, "serial002")
    with engine.begin() as conn:
        conn.execute(
            update(Enrollment).values(
                expires_at=datetime.now(UTC) - timedelta(seconds=1)
            )
        )
    assert client.post(DEVICE, json=BODY, headers=expired).status_code == 401
