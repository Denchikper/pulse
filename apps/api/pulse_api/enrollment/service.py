import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from pulse_api.audit.service import record_event
from pulse_api.devices.service import create_device, profile_model
from pulse_api.enrollment.models import Enrollment

_REPLAY_WINDOW = timedelta(hours=24)


class EnrollmentDenied(Exception):
    pass


class EnrollmentConflict(Exception):
    pass


class ReplayConflict(Exception):
    pass


class EnrollmentMissing(Exception):
    pass


def digest(value: bytes) -> str:
    return sha256(value).hexdigest()


def issue(
    db: Session, identifier: str, profile_code: str, ttl_seconds: int, actor: str
) -> tuple[UUID, str, datetime]:
    with db.begin():
        if profile_model(db, profile_code) is None:
            raise EnrollmentMissing
        token = secrets.token_hex(32)
        expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
        entry = Enrollment(
            identifier=identifier,
            profile_code=profile_code,
            expires_at=expires_at,
            token_hash=digest(token.encode()),
        )
        db.add(entry)
        db.flush()
        record_event(db, action="enrollment.issued", actor=actor, object_id=entry.id)
        return entry.id, token, expires_at


def register(
    db: Session,
    *,
    token: str,
    key: UUID,
    body: bytes,
    model: str,
    device_token: str,
    firmware_version: str,
) -> UUID:
    with db.begin():
        entry = db.scalar(
            select(Enrollment)
            .where(Enrollment.token_hash == digest(token.encode()))
            .with_for_update()
        )
        now = datetime.now(UTC)
        if entry is None or entry.revoked_at is not None:
            raise EnrollmentDenied
        body_hash = digest(body)
        if entry.consumed_at is not None:
            if (
                entry.device_id is None
                or entry.replay_key != key
                or now >= entry.consumed_at + _REPLAY_WINDOW
            ):
                raise EnrollmentDenied
            if entry.request_hash != body_hash:
                raise ReplayConflict
            return entry.device_id
        if entry.expires_at <= now:
            raise EnrollmentDenied
        if token == device_token or profile_model(db, entry.profile_code) != model:
            raise EnrollmentConflict
        device = create_device(
            db,
            identifier=entry.identifier,
            profile_code=entry.profile_code,
            label=entry.identifier,
        )
        if device is None:
            raise EnrollmentConflict
        entry.device_id = device.id
        entry.device_token_hash = digest(device_token.encode())
        entry.firmware_version = firmware_version
        entry.consumed_at = now
        entry.replay_key = key
        entry.request_hash = body_hash
        record_event(
            db, action="device.enrolled", actor=str(entry.id), object_id=device.id
        )
        return device.id


def active_device_id(db: Session, token: str, *, lock: bool = False) -> UUID | None:
    statement = select(Enrollment.device_id).where(
        Enrollment.device_token_hash == digest(token.encode()),
        Enrollment.revoked_at.is_(None),
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def revoke(db: Session, enrollment_id: UUID, actor: str) -> None:
    with db.begin():
        entry = db.get(Enrollment, enrollment_id, with_for_update=True)
        if entry is None:
            raise EnrollmentMissing
        if entry.revoked_at is None:
            entry.revoked_at = datetime.now(UTC)
            record_event(
                db,
                action="enrollment.revoked",
                actor=actor,
                object_id=entry.device_id or entry.id,
            )
