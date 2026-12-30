from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, StringConstraints, computed_field
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from pulse_api.auth.router import require_admin
from pulse_api.database import get_database_session
from pulse_api.devices.heartbeat import OFFLINE_AFTER, Status, availability
from pulse_api.devices.models import Device, DeviceProfile
from pulse_api.devices.service import ProfileNotFound, create_device

router = APIRouter(
    prefix="/admin/v1",
    tags=["device-registry"],
    dependencies=[Depends(require_admin)],
    responses={401: {"description": "Administrator session required"}},
)
Database = Annotated[Session, Depends(get_database_session)]
Offset = Annotated[int, Query(ge=0)]
Limit = Annotated[int, Query(ge=1, le=100)]
ProfileCode = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")]
Label = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)
]
Identifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
]
ModelName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
]


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: ProfileCode
    label: Label
    model: ModelName


class ProfileRead(ProfileInput):
    model_config = ConfigDict(from_attributes=True)


class DeviceDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile_code: ProfileCode
    label: Label


class DeviceInput(DeviceDetails):
    identifier: Identifier


class DeviceRead(DeviceInput):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model: str | None = None
    last_seen: datetime | None
    firmware_version: str | None
    protocol_version: int | None
    applied_revision: int | None
    rejected_revision: int | None
    rejection_reason: str | None

    @computed_field
    @property
    def status(self) -> Status:
        return availability(self.last_seen, datetime.now(UTC))


class DeviceSummary(BaseModel):
    total: int
    online: int
    offline: int


def describe_device(db: Session, device: Device) -> DeviceRead:
    profile = db.get(DeviceProfile, device.profile_code)
    return DeviceRead.model_validate(device).model_copy(
        update={"model": profile.model if profile else None}
    )


def online_at(now: datetime):
    return Device.last_seen > now - OFFLINE_AFTER


@router.post("/device-profiles", status_code=201)
def add_profile(data: ProfileInput, db: Database) -> ProfileRead:
    statement = (
        insert(DeviceProfile)
        .values(code=data.code, label=data.label, model=data.model)
        .on_conflict_do_nothing(index_elements=[DeviceProfile.code])
        .returning(DeviceProfile)
    )
    with db.begin():
        profile = db.scalar(statement)
        if profile is None:
            raise HTTPException(409, "Device profile code already exists")
        return ProfileRead.model_validate(profile)


@router.get("/device-profiles")
def list_profiles(
    db: Database, offset: Offset = 0, limit: Limit = 50
) -> list[ProfileRead]:
    profiles = db.scalars(
        select(DeviceProfile).order_by(DeviceProfile.code).offset(offset).limit(limit)
    )
    return [ProfileRead.model_validate(profile) for profile in profiles]


@router.post("/devices", status_code=201)
def add_device(data: DeviceInput, db: Database) -> DeviceRead:
    try:
        with db.begin():
            device = create_device(
                db,
                identifier=data.identifier,
                profile_code=data.profile_code,
                label=data.label,
            )
            if device is None:
                raise HTTPException(409, "Device identifier already exists")
            return describe_device(db, device)
    except ProfileNotFound:
        raise HTTPException(404, "Device profile not found") from None


def prevent_registry_caching(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


@router.get("/devices", dependencies=[Depends(prevent_registry_caching)])
def list_devices(
    db: Database,
    offset: Offset = 0,
    limit: Limit = 50,
    q: Annotated[str, Query(max_length=128)] = "",
    status: Literal["online", "offline"] | None = None,
) -> list[DeviceRead]:
    query = select(Device, DeviceProfile.model).join(DeviceProfile)
    if term := q.strip():
        query = query.where(
            or_(
                Device.identifier.icontains(term, autoescape=True),
                Device.label.icontains(term, autoescape=True),
            )
        )
    online = online_at(datetime.now(UTC))
    if status == "online":
        query = query.where(online)
    elif status == "offline":
        query = query.where(or_(Device.last_seen.is_(None), ~online))
    rows = db.execute(query.order_by(Device.identifier).offset(offset).limit(limit))
    return [
        DeviceRead.model_validate(device).model_copy(update={"model": model})
        for device, model in rows
    ]


@router.get("/devices/summary", dependencies=[Depends(prevent_registry_caching)])
def summarize_devices(db: Database) -> DeviceSummary:
    total, online = db.execute(
        select(
            func.count(), func.count().filter(online_at(datetime.now(UTC)))
        ).select_from(Device)
    ).one()
    return DeviceSummary(total=total, online=online, offline=total - online)


@router.get("/devices/{device_id}", dependencies=[Depends(prevent_registry_caching)])
def get_device(device_id: UUID, db: Database) -> DeviceRead:
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "Device not found")
    return describe_device(db, device)


@router.put("/devices/{device_id}")
def update_device(device_id: UUID, data: DeviceDetails, db: Database) -> DeviceRead:
    with db.begin():
        device = db.get(Device, device_id, with_for_update=True)
        if device is None:
            raise HTTPException(404, "Device not found")
        if db.get(DeviceProfile, data.profile_code) is None:
            raise HTTPException(404, "Device profile not found")
        device.label = data.label
        device.profile_code = data.profile_code
        return describe_device(db, device)
