import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.schema import CreateSchema, DropSchema


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--require-postgres", action="store_true")


@pytest.fixture
def postgres_url(request: pytest.FixtureRequest) -> Iterator[URL]:
    test_database_url = os.getenv("PULSE_API_TEST_DATABASE_URL")
    if not test_database_url:
        message = "Set PULSE_API_TEST_DATABASE_URL to run PostgreSQL integration tests"
        if request.config.getoption("--require-postgres"):
            pytest.fail(message)
        pytest.skip(message)

    schema = f"pulse_test_{uuid4().hex}"
    base_url = make_url(test_database_url)
    if base_url.drivername != "postgresql+psycopg":
        pytest.fail("PULSE_API_TEST_DATABASE_URL must use postgresql+psycopg")

    engine = create_engine(base_url)
    try:
        with engine.begin() as connection:
            connection.execute(CreateSchema(schema))

        try:
            yield base_url.update_query_dict({"options": f"-csearch_path={schema}"})
        finally:
            with engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
    finally:
        engine.dispose()
