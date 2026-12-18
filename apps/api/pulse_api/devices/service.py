from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from pulse_api.devices.models import Device, DeviceProfile


class ProfileNotFound(Exception):
    pass


def create_device(
    db: Session, *, identifier: str, profile_code: str, label: str
) -> Device | None:
    """Insert a registry record within the caller's transaction."""
    if db.get(DeviceProfile, profile_code) is None:
        raise ProfileNotFound
    statement = (
        insert(Device)
        .values(identifier=identifier, profile_code=profile_code, label=label)
        .on_conflict_do_nothing(index_elements=[Device.identifier])
        .returning(Device)
    )
    return db.scalar(statement)
