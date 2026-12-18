from concurrent.futures import ThreadPoolExecutor
from threading import Event
from typing import Annotated
from unittest.mock import patch

import pytest
from fastapi import Depends, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from pulse_api.database import get_database_session
from pulse_api.main import create_app

DatabaseSession = Annotated[Session, Depends(get_database_session)]


def test_database_engine_lives_in_application_lifespan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PULSE_API_DATABASE_URL", "postgresql+psycopg://localhost/pulse")
    engine = create_engine("sqlite://")
    with (
        patch("pulse_api.main.create_database_engine", return_value=engine) as factory,
        patch.object(engine, "dispose", wraps=engine.dispose) as dispose,
        TestClient(create_app()) as client,
    ):
        for _ in range(2):
            assert client.get("/health").status_code == 200
        factory.assert_called_once()
        dispose.assert_not_called()

    dispose.assert_called_once()


def test_health_works_without_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PULSE_API_DATABASE_URL", raising=False)
    app = create_app()

    @app.get("/test/database")
    def database_route(session: DatabaseSession) -> int:
        return session.execute(text("SELECT 1")).scalar_one()

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/test/database").status_code == 503


def test_requests_commit_rollback_and_isolate_transactions(
    postgres_url: URL, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(
        "PULSE_API_DATABASE_URL", postgres_url.render_as_string(hide_password=False)
    )
    engine = create_engine(postgres_url)
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE sample (value integer PRIMARY KEY)"))
    finally:
        engine.dispose()

    app = create_app()
    inserted = Event()
    observed = Event()

    @app.post("/test/write")
    def write(
        session: DatabaseSession, fail: bool = False, pause: bool = False
    ) -> None:
        with session.begin():
            session.execute(text("INSERT INTO sample (value) VALUES (1)"))
            if fail:
                raise HTTPException(status_code=409, detail="Test rollback")
            if pause:
                inserted.set()
                if not observed.wait(timeout=5):
                    raise RuntimeError("The concurrent request did not finish")
            session.execute(text("INSERT INTO sample (value) VALUES (2)"))

    @app.get("/test/values")
    def read(session: DatabaseSession) -> list[int]:
        return list(session.scalars(text("SELECT value FROM sample ORDER BY value")))

    with TestClient(app) as client:
        assert client.post("/test/write?fail=true").status_code == 409
        assert client.get("/test/values").json() == []

        with ThreadPoolExecutor(max_workers=1) as executor:
            pending = executor.submit(client.post, "/test/write?pause=true")
            try:
                assert inserted.wait(timeout=5)
                assert client.get("/test/values").json() == []
            finally:
                observed.set()
            assert pending.result(timeout=5).status_code == 200

        assert client.get("/test/values").json() == [1, 2]
        assert app.state.database_sessions.kw["bind"].pool.checkedout() == 0
