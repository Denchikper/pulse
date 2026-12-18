import re
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field, StringConstraints, ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from pulse_api.auth.router import require_admin
from pulse_api.database import get_database_session
from pulse_api.enrollment.service import (
    EnrollmentConflict,
    EnrollmentDenied,
    EnrollmentMissing,
    ReplayConflict,
    issue,
    register,
    revoke,
)

admin_router = APIRouter(prefix="/admin/v1/enrollments", tags=["enrollment-admin"])
device_router = APIRouter(prefix="/device/v1", tags=["device-enrollment"])
Database = Annotated[Session, Depends(get_database_session)]
Administrator = Annotated[str, Depends(require_admin)]
Credential = Annotated[
    HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
]
_NO_STORE = {"Cache-Control": "no-store"}
_BODY_LIMIT = 16 * 1024


class IssueInput(BaseModel):
    identifier: Annotated[
        str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
    ]
    profile_code: Annotated[
        str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    ]
    ttl_seconds: Annotated[int, Field(ge=1, le=86400)] = 900


class IssuedEnrollment(BaseModel):
    enrollment_id: UUID
    token: str
    expires_at: datetime


class EnrollmentRequest(BaseModel):
    model: Annotated[str, Field(min_length=1, max_length=64)]
    firmwareVersion: Annotated[str, Field(min_length=1, max_length=64)]
    deviceToken: Annotated[
        str,
        Field(
            pattern=r"^[0-9a-f]{64}$", repr=False, json_schema_extra={"writeOnly": True}
        ),
    ]


class EnrollmentResponse(BaseModel):
    deviceId: UUID


@admin_router.post("", status_code=201)
def issue_enrollment(
    data: IssueInput, response: Response, actor: Administrator, db: Database
) -> IssuedEnrollment:
    try:
        enrollment_id, token, expires_at = issue(
            db, data.identifier, data.profile_code, data.ttl_seconds, actor
        )
    except EnrollmentMissing:
        raise HTTPException(404, "Device profile not found") from None
    response.headers.update(_NO_STORE)
    return IssuedEnrollment(
        enrollment_id=enrollment_id, token=token, expires_at=expires_at
    )


@admin_router.post("/{enrollment_id}/revoke", status_code=204)
def revoke_enrollment(
    enrollment_id: UUID, actor: Administrator, db: Database
) -> Response:
    try:
        revoke(db, enrollment_id, actor)
    except EnrollmentMissing:
        raise HTTPException(404, "Enrollment not found") from None
    return Response(status_code=204, headers=_NO_STORE)


async def read_body(request: Request) -> bytes | None:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > _BODY_LIMIT:
            return None
        body.extend(chunk)
    return bytes(body)


def error(status: int, code: str) -> JSONResponse:
    headers = dict(_NO_STORE)
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse({"code": code}, status_code=status, headers=headers)


@device_router.post("/enrollment", status_code=201, response_model=EnrollmentResponse)
def enroll(
    request: Request,
    response: Response,
    credential: Credential,
    body: Annotated[bytes | None, Depends(read_body)],
    db: Database,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> EnrollmentResponse | JSONResponse:
    if (
        credential is None
        or re.fullmatch(r"[0-9a-f]{64}", credential.credentials) is None
    ):
        return error(401, "unauthorized")
    media_type = (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    )
    if media_type != "application/json":
        return error(415, "unsupported_media_type")
    if body is None:
        return error(413, "content_too_large")
    try:
        key = UUID(idempotency_key or "")
        data = EnrollmentRequest.model_validate_json(body)
    except (ValueError, ValidationError):
        return error(400, "invalid_request")

    try:
        device_id = register(
            db,
            token=credential.credentials,
            key=key,
            body=body,
            model=data.model,
            device_token=data.deviceToken,
            firmware_version=data.firmwareVersion,
        )
    except EnrollmentDenied:
        return error(401, "unauthorized")
    except ReplayConflict:
        return error(409, "idempotency_conflict")
    except EnrollmentConflict:
        return error(409, "state_conflict")
    except IntegrityError as exc:
        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "uq_enrollments_device_token_hash"
        ):
            return error(409, "state_conflict")
        raise

    response.headers.update(_NO_STORE)
    return EnrollmentResponse(deviceId=device_id)
