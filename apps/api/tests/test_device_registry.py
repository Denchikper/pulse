from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from pulse_api.auth.service import bootstrap_admin
from pulse_api.main import create_app

ROOT = "/admin/v1"
PROFILE = {"code": "ethernet", "label": "Ethernet", "model": "WT32-ETH01"}
DEVICE = {"identifier": "test-serial:001", "profile_code": "ethernet", "label": "Bench"}


@pytest.fixture
def registry(
    postgres_url: URL, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, dict[str, str]]]:
    monkeypatch.setenv(
        "PULSE_API_DATABASE_URL", postgres_url.render_as_string(hide_password=False)
    )
    command.upgrade(Config("alembic.ini"), "head")
    engine = create_engine(postgres_url)
    try:
        with Session(engine) as db:
            bootstrap_admin(db, "operator", "synthetic-password-for-admin")
        with TestClient(create_app()) as client:
            response = client.post(
                f"{ROOT}/auth/login",
                json={
                    "username": "operator",
                    "password": "synthetic-password-for-admin",
                },
            )
            assert response.status_code == 200
            yield client, {"Authorization": f"Bearer {response.json()['access_token']}"}
    finally:
        engine.dispose()


def test_registry_requires_admin(registry: tuple[TestClient, dict[str, str]]) -> None:
    client, headers = registry
    device = f"{ROOT}/devices/{uuid4()}"
    assert client.get(device).status_code == 401
    assert client.put(device, json=DEVICE).status_code == 401
    assert client.get(f"{ROOT}/devices").status_code == 401
    assert client.post(f"{ROOT}/devices", json=DEVICE).status_code == 401
    assert client.get(f"{ROOT}/device-profiles").status_code == 401
    assert client.post(f"{ROOT}/device-profiles", json=PROFILE).status_code == 401
    assert client.post(f"{ROOT}/auth/logout", headers=headers).status_code == 204
    assert client.get(f"{ROOT}/devices", headers=headers).status_code == 401


def test_registry_create_read_and_update(
    registry: tuple[TestClient, dict[str, str]],
) -> None:
    client, headers = registry
    profiles, devices = f"{ROOT}/device-profiles", f"{ROOT}/devices"
    assert client.get(devices, headers=headers).json() == []
    assert client.post(devices, json=DEVICE, headers=headers).status_code == 404
    assert client.post(profiles, json=PROFILE, headers=headers).status_code == 201
    assert client.post(profiles, json=PROFILE, headers=headers).status_code == 409
    assert client.get(profiles, headers=headers).json() == [PROFILE]
    created = client.post(devices, json=DEVICE, headers=headers)
    assert created.status_code == 201
    assert created.json()["last_seen"] is None
    device_url = f"{devices}/{created.json()['id']}"
    updated = client.put(
        device_url, json={"profile_code": "ethernet", "label": "Rack"}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.json() == {**created.json(), "label": "Rack"}
    assert client.get(device_url, headers=headers).json() == updated.json()
    assert client.get(devices, headers=headers).json() == [updated.json()]
    for term in ("RaCK", "SERIAL:001"):
        response = client.get(devices, params={"q": term}, headers=headers)
        assert response.json() == [updated.json()]
    assert client.get(devices, params={"q": "%"}, headers=headers).json() == []
    assert client.get(devices, params={"q": "missing"}, headers=headers).json() == []
    assert client.get(f"{devices}?offset=1&limit=1", headers=headers).json() == []
    assert client.get(f"{devices}/{uuid4()}", headers=headers).status_code == 404
    injected = client.post(
        devices, json={**DEVICE, "last_seen": "2026-01-01T00:00:00Z"}, headers=headers
    )
    assert injected.status_code == 422


def test_concurrent_duplicate_identifier(
    registry: tuple[TestClient, dict[str, str]],
) -> None:
    client, headers = registry
    assert (
        client.post(
            f"{ROOT}/device-profiles", json=PROFILE, headers=headers
        ).status_code
        == 201
    )

    def add_device(label: str) -> int:
        return client.post(
            f"{ROOT}/devices", json={**DEVICE, "label": label}, headers=headers
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(add_device, ["First", "Second"])) == [201, 409]
    devices = client.get(f"{ROOT}/devices", headers=headers).json()
    assert len(devices) == 1
    assert devices[0]["identifier"] == DEVICE["identifier"]
