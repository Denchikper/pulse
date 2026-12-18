import re
from collections.abc import Callable, Coroutine
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy.orm import Session

from pulse_api.auth.models import AdminSession
from pulse_api.auth.service import (
    active_session,
    create_session,
    revoke_session,
    session_digest,
)
from pulse_api.database import get_database_session


class AuthRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handle = super().get_route_handler()

        async def without_credentials_in_errors(request: Request) -> Response:
            try:
                return await handle(request)
            except RequestValidationError:
                raise HTTPException(
                    status_code=422,
                    detail="Invalid request",
                    headers={"Cache-Control": "no-store"},
                ) from None

        return without_credentials_in_errors


router = APIRouter(prefix="/admin/v1/auth", tags=["admin-auth"], route_class=AuthRoute)
_bearer = HTTPBearer(auto_error=False)
Database = Annotated[Session, Depends(get_database_session)]
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


class LoginRequest(BaseModel):
    username: Annotated[str, Field(min_length=1, max_length=64)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=256)]


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime


class AdministratorResponse(BaseModel):
    username: str


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
    )


def require_token(credentials: Credentials) -> str:
    if (
        credentials is None
        or re.fullmatch(r"[A-Za-z0-9_-]{43}", credentials.credentials) is None
    ):
        raise unauthorized()
    return session_digest(credentials.credentials)


SessionToken = Annotated[str, Depends(require_token)]


def require_admin(token_hash: SessionToken, db: Database) -> AdminSession:
    session = active_session(db, token_hash)
    if session is None:
        raise unauthorized()
    return session


@router.post("/login")
def login(body: LoginRequest, response: Response, db: Database) -> LoginResponse:
    result = create_session(db, body.username, body.password.get_secret_value())
    if result is None:
        raise unauthorized()
    token, expires_at = result
    response.headers["Cache-Control"] = "no-store"
    return LoginResponse(access_token=token, expires_at=expires_at)


@router.get("/me")
def me(
    response: Response, admin: Annotated[AdminSession, Depends(require_admin)]
) -> AdministratorResponse:
    response.headers["Cache-Control"] = "no-store"
    return AdministratorResponse(username=admin.username)


@router.post("/logout", status_code=204)
def logout(token_hash: SessionToken, db: Database) -> Response:
    if not revoke_session(db, token_hash):
        raise unauthorized()
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
