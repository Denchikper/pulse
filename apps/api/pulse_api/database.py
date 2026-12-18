from collections.abc import Iterator

from fastapi import HTTPException, Request
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from pulse_api.settings import Settings


class Base(DeclarativeBase):
    pass


def database_url(settings: Settings) -> URL:
    if settings.database_url is None:
        raise ValueError("Set PULSE_API_DATABASE_URL to connect to PostgreSQL")

    try:
        url = make_url(settings.database_url.get_secret_value())
    except (ArgumentError, ValueError):
        raise ValueError(
            "PULSE_API_DATABASE_URL is not a valid PostgreSQL URL"
        ) from None

    if url.drivername != "postgresql+psycopg":
        raise ValueError("PULSE_API_DATABASE_URL must use postgresql+psycopg")
    return url


def create_database_engine(settings: Settings) -> Engine:
    return create_engine(database_url(settings), pool_pre_ping=True)


def get_database_session(request: Request) -> Iterator[Session]:
    sessions: sessionmaker[Session] | None = getattr(
        request.app.state, "database_sessions", None
    )
    if sessions is None:
        raise HTTPException(status_code=503, detail="Database is not configured")

    with sessions() as session:
        yield session
