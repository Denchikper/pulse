import os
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
_BROWSER_COOKIE = "pulse_admin_session"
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


def _browser_request(request: Request) -> bool:
    return request.headers.get("X-Pulse-Console") == "1"


def _token_digest(token: str | None) -> str:
    if token is None or re.fullmatch(r"[A-Za-z0-9_-]{43}", token) is None:
        raise unauthorized()
    return session_digest(token)


def require_token(request: Request, credentials: Credentials) -> str:
    if credentials is not None:
        return _token_digest(credentials.credentials)
    if request.method == "GET" and _browser_request(request):
        return _token_digest(request.cookies.get(_BROWSER_COOKIE))
    raise unauthorized()


SessionToken = Annotated[str, Depends(require_token)]


def require_admin(token_hash: SessionToken, db: Database) -> str:
    with db.begin():
        session = active_session(db, token_hash)
        if session is None:
            raise unauthorized()
        return session.username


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
    response: Response, username: Annotated[str, Depends(require_admin)]
) -> AdministratorResponse:
    response.headers["Cache-Control"] = "no-store"
    return AdministratorResponse(username=username)


@router.post("/logout", status_code=204)
def logout(token_hash: SessionToken, db: Database) -> Response:
    if not revoke_session(db, token_hash):
        raise unauthorized()
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


class BrowserLoginRequest(LoginRequest):
    remember: bool = False


def require_browser_request(request: Request) -> None:
    if not _browser_request(request):
        raise HTTPException(status_code=403, detail="Invalid console request")


@router.post(
    "/browser/login", status_code=204, dependencies=[Depends(require_browser_request)]
)
def browser_login(
    body: BrowserLoginRequest, request: Request, db: Database
) -> Response:
    response = Response(status_code=204)
    session = login(body, response, db)
    site = os.environ.get("PULSE_SITE_ADDRESS", "http://localhost")
    secure = request.url.scheme == "https" or site not in (
        "http://localhost",
        "http://127.0.0.1",
    )
    response.set_cookie(
        _BROWSER_COOKIE,
        session.access_token,
        httponly=True,
        secure=secure,
        samesite="strict",
        expires=session.expires_at if body.remember else None,
    )
    return response


@router.post(
    "/browser/logout", status_code=204, dependencies=[Depends(require_browser_request)]
)
def browser_logout(request: Request, db: Database) -> Response:
    token = request.cookies.get(_BROWSER_COOKIE)
    if token and re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        revoke_session(db, session_digest(token))
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(_BROWSER_COOKIE, httponly=True, samesite="strict")
    return response
