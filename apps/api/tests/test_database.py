import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateSchema, DropSchema

from pulse_api.database import create_database_engine
from pulse_api.settings import Settings


def test_database_engine_uses_postgresql_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "PULSE_API_DATABASE_URL",
        "postgresql+psycopg://user:p%40ss%25word@localhost/pulse",
    )

    engine = create_database_engine(Settings())
    try:
        assert engine.url.drivername == "postgresql+psycopg"
        assert engine.url.database == "pulse"
        assert engine.url.password == "p@ss%word"
    finally:
        engine.dispose()


def test_database_engine_requires_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("PULSE_API_DATABASE_URL", raising=False)

    with pytest.raises(ValueError, match="PULSE_API_DATABASE_URL"):
        create_database_engine(Settings())


def test_postgresql_migrations(monkeypatch: pytest.MonkeyPatch) -> None:
    test_database_url = os.getenv("PULSE_API_TEST_DATABASE_URL")
    if not test_database_url:
        pytest.skip(
            "Set PULSE_API_TEST_DATABASE_URL to run the PostgreSQL integration test"
        )

    schema = f"pulse_test_{uuid4().hex}"
    base_url = make_url(test_database_url)
    if base_url.drivername != "postgresql+psycopg":
        pytest.fail("PULSE_API_TEST_DATABASE_URL must use postgresql+psycopg")

    admin_engine = create_engine(base_url)
    try:
        with admin_engine.begin() as connection:
            connection.execute(CreateSchema(schema))

        try:
            test_url = base_url.update_query_dict(
                {"options": f"-csearch_path={schema}"}
            )
            monkeypatch.setenv(
                "PULSE_API_DATABASE_URL", test_url.render_as_string(hide_password=False)
            )
            config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
            expected_head = ScriptDirectory.from_config(config).get_current_head()
            assert expected_head is not None

            command.upgrade(config, "head")
            command.upgrade(config, "head")

            engine = create_database_engine(Settings())
            try:
                with engine.connect() as connection:
                    assert connection.scalar(text("SELECT 1")) == 1
                    assert connection.scalar(text("SELECT current_schema()")) == schema
                    assert (
                        MigrationContext.configure(connection).get_current_revision()
                        == expected_head
                    )

                command.downgrade(config, "base")
                with engine.connect() as connection:
                    assert (
                        MigrationContext.configure(connection).get_current_revision()
                        is None
                    )
            finally:
                engine.dispose()
        finally:
            with admin_engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
    finally:
        admin_engine.dispose()
