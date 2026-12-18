from uuid import UUID

from sqlalchemy.orm import Session

from pulse_api.audit.models import AuditEvent


def record_event(db: Session, *, action: str, actor: str, object_id: UUID) -> None:
    db.add(AuditEvent(action=action, actor=actor, object_id=object_id))
