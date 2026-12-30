from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, update
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import Session

from pulse_api.auth.models import Administrator, AdminSession
from pulse_api.auth.service import bootstrap_admin, session_digest
from pulse_api.main import create_app

PASSWORD = "synthetic-password-for-admin"
PREFIX = "/admin/v1/auth"


@pytest.fixture
def auth_engine(postgres_url: URL, monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    monkeypatch.setenv(
        "PULSE_API_DATABASE_URL", postgres_url.render_as_string(hide_password=False)
    )
    command.upgrade(Config("alembic.ini"), "head")
    engine = create_engine(postgres_url)
    try:
        with Session(engine) as db:
            bootstrap_admin(db, "operator", PASSWORD)
        yield engine
    finally:
        engine.dispose()


def test_bootstrap_hashes_password_and_only_creates_first_admin(auth_engine: Engine):
    with Session(auth_engine) as db:
        with pytest.raises(ValueError, match="already exists"):
            bootstrap_admin(db, "another", PASSWORD)
        admin = db.get(Administrator, "operator")
        assert admin is not None
        assert admin.password_hash.startswith("$argon2id$")
        assert PASSWORD not in admin.password_hash


def test_login_protection_and_revocation(auth_engine: Engine):
    with TestClient(create_app()) as client:
        assert client.get(f"{PREFIX}/me").status_code == 401
        assert client.post(f"{PREFIX}/logout").status_code == 401
        for username, password in [("operator", "wrong"), ("unknown", PASSWORD)]:
            assert (
                client.post(
                    f"{PREFIX}/login", json={"username": username, "password": password}
                ).status_code
                == 401
            )
        invalid = client.post(
            f"{PREFIX}/login", json={"username": "operator", "password": [PASSWORD]}
        )
        assert invalid.status_code == 422
        assert PASSWORD not in invalid.text

        login = client.post(
            f"{PREFIX}/login", json={"username": "operator", "password": PASSWORD}
        )
        assert login.status_code == 200
        assert login.headers["cache-control"] == "no-store"
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert client.get(f"{PREFIX}/me", headers=headers).json() == {
            "username": "operator"
        }

        with Session(auth_engine) as db:
            assert db.get(AdminSession, session_digest(token)) is not None
            assert db.get(AdminSession, token) is None

        assert client.post(f"{PREFIX}/logout", headers=headers).status_code == 204
        assert client.get(f"{PREFIX}/me", headers=headers).status_code == 401
        assert client.post(f"{PREFIX}/logout", headers=headers).status_code == 401


def test_expired_session_is_rejected(auth_engine: Engine):
    with TestClient(create_app()) as client:
        login = client.post(
            f"{PREFIX}/login", json={"username": "operator", "password": PASSWORD}
        )
        token = login.json()["access_token"]
        with auth_engine.begin() as conn:
            conn.execute(
                update(AdminSession).values(
                    expires_at=datetime.now(UTC) - timedelta(seconds=1)
                )
            )
        assert (
            client.get(
                f"{PREFIX}/me", headers={"Authorization": f"Bearer {token}"}
            ).status_code
            == 401
        )


def test_browser_session_is_cookie_only_and_revoked(auth_engine: Engine):
    credentials = {"username": "operator", "password": PASSWORD, "remember": True}
    console = {"X-Pulse-Console": "1"}
    with TestClient(create_app(), base_url="https://testserver") as client:
        assert (
            client.post(f"{PREFIX}/browser/login", json=credentials).status_code == 403
        )
        assert client.get(f"{PREFIX}/me", headers=console).status_code == 401

        login = client.post(
            f"{PREFIX}/browser/login", json=credentials, headers=console
        )
        assert login.status_code == 204
        assert not login.content
        cookie = login.headers["set-cookie"]
        for attribute in ("HttpOnly", "Secure", "SameSite=strict", "expires="):
            assert attribute in cookie
        token = client.cookies["pulse_admin_session"]

        assert client.get(f"{PREFIX}/me").status_code == 401
        assert client.get(f"{PREFIX}/me", headers=console).json() == {
            "username": "operator"
        }
        assert client.post(f"{PREFIX}/logout", headers=console).status_code == 401
        assert client.post(f"{PREFIX}/browser/logout").status_code == 403
        assert (
            client.post(f"{PREFIX}/browser/logout", headers=console).status_code == 204
        )
        assert "pulse_admin_session" not in client.cookies
        bearer = {"Authorization": f"Bearer {token}"}
        assert client.get(f"{PREFIX}/me", headers=bearer).status_code == 401
