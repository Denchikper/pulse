from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, update
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import Session

from pulse_api.auth.service import bootstrap_admin
from pulse_api.devices.heartbeat import OFFLINE_AFTER, availability
from pulse_api.devices.models import Device
from pulse_api.main import create_app

PDP = "/device/v1"
ADMIN = "/admin/v1"
TOKEN = "ab" * 32
BODY = {"sequence": 1, "firmwareVersion": "1.2.3", "appliedRevision": 3}


@pytest.fixture
def heartbeat_stack(
    postgres_url: URL, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, dict[str, str], Engine]]:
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
                f"{ADMIN}/auth/login",
                json={
                    "username": "operator",
                    "password": "synthetic-password-for-admin",
                },
            )
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            assert (
                client.post(
                    f"{ADMIN}/device-profiles",
                    json={"code": "board", "label": "Board", "model": "WT32-ETH01"},
                    headers=headers,
                ).status_code
                == 201
            )
            yield client, headers, engine
    finally:
        engine.dispose()


def enroll(client: TestClient, admin: dict[str, str], label: str, token: str):
    issue = client.post(
        f"{ADMIN}/enrollments",
        json={"identifier": label, "profile_code": "board"},
        headers=admin,
    )
    assert issue.status_code == 201
    grant = issue.json()
    registration = client.post(
        f"{PDP}/enrollment",
        json={"model": "WT32-ETH01", "firmwareVersion": "1", "deviceToken": token},
        headers={
            "Authorization": f"Bearer {grant['token']}",
            "Idempotency-Key": str(uuid4()),
        },
    )
    assert registration.status_code == 201
    return grant, registration.json()["deviceId"]


def headers_for(token: str = TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Idempotency-Key": str(uuid4())}


def test_replay_preserves_report_and_overtaken_requests_cannot_roll_back(
    heartbeat_stack: tuple[TestClient, dict[str, str], Engine],
):
    client, admin, _ = heartbeat_stack
    _, device_id = enroll(client, admin, "serial01", TOKEN)
    device_url = f"{ADMIN}/devices/{device_id}"
    url = f"{PDP}/heartbeat"
    headers = headers_for()
    assert client.get(device_url, headers=admin).json()["status"] == "offline"
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, replay = list(
            pool.map(lambda _: client.post(url, json=BODY, headers=headers), range(2))
        )
    assert first.status_code == replay.status_code == 200
    assert first.json() == replay.json() == {"nextHeartbeatSeconds": 30}
    assert first.headers["cache-control"] == "no-store"
    state = client.get(device_url, headers=admin).json()
    assert state["firmware_version"] == "1.2.3"
    assert state["protocol_version"] == 1
    assert state["applied_revision"] == 3
    assert state["status"] == "online"
    assert client.post(url, json=BODY, headers=headers).status_code == 200
    assert client.get(device_url, headers=admin).json() == state
    changed = client.post(url, json={**BODY, "appliedRevision": 2}, headers=headers)
    assert changed.status_code == 409
    assert changed.json() == {"code": "idempotency_conflict"}

    newer = {
        **BODY,
        "sequence": 2,
        "configRejection": {"revision": 4, "reason": "unsupported"},
    }
    assert client.post(url, json=newer, headers=headers_for()).status_code == 200
    latest = client.get(device_url, headers=admin).json()
    assert latest["rejected_revision"] == 4
    assert latest["rejection_reason"] == "unsupported"
    stale = client.post(url, json=BODY, headers=headers)
    assert stale.status_code == 409
    assert stale.json() == {"code": "stale_heartbeat"}
    assert client.get(device_url, headers=admin).json() == latest


def test_timeout_and_expired_replay(
    heartbeat_stack: tuple[TestClient, dict[str, str], Engine],
):
    client, admin, engine = heartbeat_stack
    _, device_id = enroll(client, admin, "serial01", TOKEN)
    url = f"{PDP}/heartbeat"
    headers = headers_for()
    assert client.post(url, json=BODY, headers=headers).status_code == 200

    now = datetime.now(UTC)
    assert availability(now - OFFLINE_AFTER, now) == "offline"
    assert (
        availability(now - OFFLINE_AFTER + timedelta(microseconds=1), now) == "online"
    )
    with engine.begin() as conn:
        conn.execute(
            update(Device)
            .where(Device.id == UUID(device_id))
            .values(last_seen=now - timedelta(hours=25))
        )
    device_url = f"{ADMIN}/devices/{device_id}"
    state = client.get(device_url, headers=admin).json()
    assert state["status"] == "offline"
    replay = client.post(url, json=BODY, headers=headers)
    assert replay.status_code == 409
    assert replay.json() == {"code": "stale_heartbeat"}
    assert client.get(device_url, headers=admin).json() == state
    assert (
        client.post(
            url, json={**BODY, "sequence": 2}, headers=headers_for()
        ).status_code
        == 200
    )
    assert client.get(device_url, headers=admin).json()["status"] == "online"


def test_device_identity_revocation_and_unknown_result(
    heartbeat_stack: tuple[TestClient, dict[str, str], Engine],
):
    client, admin, _ = heartbeat_stack
    grant, first_id = enroll(client, admin, "serial01", TOKEN)
    other_token = "cd" * 32
    _, second_id = enroll(client, admin, "serial02", other_token)
    url = f"{PDP}/heartbeat"
    for token in ["ff" * 32, grant["token"]]:
        assert (
            client.post(url, json=BODY, headers=headers_for(token)).status_code == 401
        )
    other_report = {**BODY, "deviceId": first_id}
    assert (
        client.post(
            url, json=other_report, headers=headers_for(other_token)
        ).status_code
        == 200
    )
    assert (
        client.get(f"{ADMIN}/devices/{first_id}", headers=admin).json()["last_seen"]
        is None
    )
    assert (
        client.get(f"{ADMIN}/devices/{second_id}", headers=admin).json()["last_seen"]
        is not None
    )

    invalid = {**BODY, "jobResult": {"jobId": str(uuid4()), "outcome": "succeeded"}}
    conflict = client.post(url, json=invalid, headers=headers_for())
    assert conflict.status_code == 409
    assert conflict.json() == {"code": "unknown_job_result"}
    assert (
        client.get(f"{ADMIN}/devices/{first_id}", headers=admin).json()["last_seen"]
        is None
    )
    headers = headers_for()
    assert client.post(url, json=BODY, headers=headers).status_code == 200
    assert (
        client.post(
            f"{ADMIN}/enrollments/{grant['enrollment_id']}/revoke", headers=admin
        ).status_code
        == 204
    )
    assert client.post(url, json=BODY, headers=headers).status_code == 401
    assert (
        client.post("/device/v2/heartbeat", json=BODY, headers=headers).status_code
        == 404
    )
