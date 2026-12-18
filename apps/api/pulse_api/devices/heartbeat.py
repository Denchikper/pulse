from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from pulse_api.devices.models import Device

HEARTBEAT_SECONDS = 30
OFFLINE_AFTER = timedelta(seconds=3 * HEARTBEAT_SECONDS)
REPLAY_WINDOW = timedelta(hours=24)
Status = Literal["online", "offline"]


def availability(last_seen: datetime | None, now: datetime) -> Status:
    if last_seen is not None and now - last_seen < OFFLINE_AFTER:
        return "online"
    return "offline"


@dataclass(frozen=True)
class HeartbeatReport:
    sequence: int
    key: UUID
    body_hash: str
    firmware_version: str
    applied_revision: int | None
    rejected_revision: int | None
    rejection_reason: str | None
    has_job_result: bool


class HeartbeatConflict(Exception):
    pass


def record_heartbeat(db: Session, device_id: UUID, report: HeartbeatReport) -> int:
    """Persist a v1 report or replay its acknowledgement in the caller's transaction."""
    device = db.get(Device, device_id, with_for_update=True)
    if device is None:
        raise HeartbeatConflict("state_conflict")
    now = datetime.now(UTC)
    if device.heartbeat_sequence is not None:
        if report.sequence < device.heartbeat_sequence:
            raise HeartbeatConflict("stale_heartbeat")
        if report.sequence == device.heartbeat_sequence:
            if device.last_seen is None or now >= device.last_seen + REPLAY_WINDOW:
                raise HeartbeatConflict("stale_heartbeat")
            if (
                report.key != device.heartbeat_key
                or report.body_hash != device.heartbeat_hash
            ):
                raise HeartbeatConflict("idempotency_conflict")
            assert device.heartbeat_interval is not None
            return device.heartbeat_interval
        if report.key == device.heartbeat_key:
            raise HeartbeatConflict("idempotency_conflict")

    # This release has no job producer. Unknown results must not mutate the registry.
    if report.has_job_result:
        raise HeartbeatConflict("unknown_job_result")

    device.protocol_version = 1
    device.firmware_version = report.firmware_version
    device.applied_revision = report.applied_revision
    device.rejected_revision = report.rejected_revision
    device.rejection_reason = report.rejection_reason
    device.last_seen = (
        max(now, device.last_seen) if device.last_seen is not None else now
    )
    device.heartbeat_sequence = report.sequence
    device.heartbeat_key = report.key
    device.heartbeat_hash = report.body_hash
    device.heartbeat_interval = HEARTBEAT_SECONDS
    return HEARTBEAT_SECONDS
