from fastapi.testclient import TestClient
from pytest import MonkeyPatch

from pulse_api.main import create_app


def test_health_reports_liveness() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_application_uses_title_from_environment(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("PULSE_API_TITLE", "Pulse Test API")

    with TestClient(create_app()) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Pulse Test API"
