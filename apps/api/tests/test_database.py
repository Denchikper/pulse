from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.engine import URL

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


def test_postgresql_migrations(
    postgres_url: URL, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(
        "PULSE_API_DATABASE_URL", postgres_url.render_as_string(hide_password=False)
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
            assert connection.scalar(text("SELECT current_schema()")).startswith(
                "pulse_test_"
            )
            assert (
                MigrationContext.configure(connection).get_current_revision()
                == expected_head
            )

        command.downgrade(config, "base")
        with engine.connect() as connection:
            assert MigrationContext.configure(connection).get_current_revision() is None
    finally:
        engine.dispose()
