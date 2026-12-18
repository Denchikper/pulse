from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from pulse_api.database import Base


class DeviceProfile(Base):
    __tablename__ = "device_profiles"

    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    label: Mapped[str] = mapped_column(String(128))
    model: Mapped[str] = mapped_column(String(64))


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    identifier: Mapped[str] = mapped_column(String(128), unique=True)
    profile_code: Mapped[str] = mapped_column(
        ForeignKey("device_profiles.code"), index=True
    )
    label: Mapped[str] = mapped_column(String(128))
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    firmware_version: Mapped[str | None] = mapped_column(String(64))
    protocol_version: Mapped[int | None]
    applied_revision: Mapped[int | None]
    rejected_revision: Mapped[int | None]
    rejection_reason: Mapped[str | None] = mapped_column(String(16))
    heartbeat_sequence: Mapped[int | None] = mapped_column(BigInteger)
    heartbeat_key: Mapped[UUID | None]
    heartbeat_hash: Mapped[str | None] = mapped_column(String(64))
    heartbeat_interval: Mapped[int | None]
