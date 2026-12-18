import re
from hashlib import sha256
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from pulse_api.database import get_database_session
from pulse_api.devices.heartbeat import (
    HeartbeatConflict,
    HeartbeatReport,
    record_heartbeat,
)
from pulse_api.enrollment.service import active_device_id
from pulse_api.pdp.http import NO_STORE, Credential, error, is_json, read_body

router = APIRouter(prefix="/device/v1", tags=["device-heartbeat"])
Revision = Annotated[int, Field(strict=True, ge=1, le=2147483647)]


class ConfigRejection(BaseModel):
    revision: Revision
    reason: Literal["unsupported", "invalid"]


class JobResult(BaseModel):
    jobId: UUID
    outcome: Literal["succeeded", "failed", "unsupported"]


class HeartbeatRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    sequence: Annotated[int, Field(strict=True, ge=1, le=9007199254740991)]
    firmwareVersion: Annotated[str, Field(min_length=1, max_length=64)]
    appliedRevision: Revision | None
    configRejection: ConfigRejection | None = None
    jobResult: JobResult | None = None


class HeartbeatResponse(BaseModel):
    nextHeartbeatSeconds: int


@router.post("/heartbeat", response_model=HeartbeatResponse)
def heartbeat(
    request: Request,
    response: Response,
    credential: Credential,
    body: Annotated[bytes | None, Depends(read_body)],
    db: Annotated[Session, Depends(get_database_session)],
    idempotency_key: Annotated[str | None, Header()] = None,
) -> HeartbeatResponse | JSONResponse:
    if (
        credential is None
        or re.fullmatch(r"[0-9a-f]{64}", credential.credentials) is None
    ):
        return error(401, "unauthorized")
    if not is_json(request):
        return error(415, "unsupported_media_type")
    if body is None:
        return error(413, "content_too_large")
    try:
        key = UUID(idempotency_key or "")
        data = HeartbeatRequest.model_validate_json(body)
    except ValueError:
        return error(400, "invalid_request")
    if any(
        field in data.model_fields_set and getattr(data, field) is None
        for field in ("jobResult", "configRejection")
    ):
        return error(400, "invalid_request")

    rejection = data.configRejection
    report = HeartbeatReport(
        sequence=data.sequence,
        key=key,
        body_hash=sha256(body).hexdigest(),
        firmware_version=data.firmwareVersion,
        applied_revision=data.appliedRevision,
        rejected_revision=rejection.revision if rejection else None,
        rejection_reason=rejection.reason if rejection else None,
        has_job_result=data.jobResult is not None,
    )
    try:
        with db.begin():
            device_id = active_device_id(db, credential.credentials, lock=True)
            if device_id is None:
                return error(401, "unauthorized")
            interval = record_heartbeat(db, device_id, report)
    except HeartbeatConflict as exc:
        return error(409, str(exc))

    response.headers.update(NO_STORE)
    return HeartbeatResponse(nextHeartbeatSeconds=interval)
