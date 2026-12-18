import re
import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from pulse_api.auth.models import Administrator, AdminSession

SESSION_LIFETIME = timedelta(hours=12)
USERNAME_PATTERN = r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}"
_password_hasher = PasswordHasher()
_dummy_hash = _password_hasher.hash(secrets.token_urlsafe(32))


def bootstrap_admin(db: Session, username: str, password: str) -> None:
    if re.fullmatch(USERNAME_PATTERN, username) is None:
        raise ValueError("Use 1–64 letters, digits, dots, underscores or hyphens.")
    if not 12 <= len(password) <= 256:
        raise ValueError("Use a password of 12–256 characters.")

    password_hash = _password_hasher.hash(password)
    with db.begin():
        # Serialize first-admin creation across concurrent CLI processes.
        db.execute(text("SELECT pg_advisory_xact_lock(526230091)"))
        if db.scalar(select(Administrator.username).limit(1)) is not None:
            raise ValueError("An administrator already exists.")
        db.add(Administrator(username=username, password_hash=password_hash))


def session_digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def create_session(
    db: Session, username: str, password: str
) -> tuple[str, datetime] | None:
    with db.begin():
        admin = db.get(Administrator, username)
        password_hash = admin.password_hash if admin is not None else _dummy_hash
        try:
            _password_hasher.verify(password_hash, password)
        except VerificationError:
            return None
        if admin is None:
            return None

        now = datetime.now(UTC)
        expires_at = now + SESSION_LIFETIME
        db.execute(
            delete(AdminSession).where(
                AdminSession.username == username, AdminSession.expires_at <= now
            )
        )
        token = secrets.token_urlsafe(32)
        db.add(
            AdminSession(
                token_hash=session_digest(token),
                username=username,
                expires_at=expires_at,
            )
        )
    return token, expires_at


def active_session(db: Session, token_hash: str) -> AdminSession | None:
    return db.scalar(
        select(AdminSession).where(
            AdminSession.token_hash == token_hash,
            AdminSession.expires_at > datetime.now(UTC),
        )
    )


def revoke_session(db: Session, token_hash: str) -> bool:
    with db.begin():
        return (
            db.scalar(
                delete(AdminSession)
                .where(
                    AdminSession.token_hash == token_hash,
                    AdminSession.expires_at > datetime.now(UTC),
                )
                .returning(AdminSession.token_hash)
            )
            is not None
        )
