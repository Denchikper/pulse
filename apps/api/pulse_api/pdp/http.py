from typing import Annotated

from fastapi import Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

NO_STORE = {"Cache-Control": "no-store"}
BODY_LIMIT = 16 * 1024
Credential = Annotated[
    HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
]


def is_json(request: Request) -> bool:
    media_type = (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    )
    return media_type == "application/json"


async def read_body(request: Request) -> bytes | None:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > BODY_LIMIT:
            return None
        body.extend(chunk)
    return bytes(body)


def error(status: int, code: str) -> JSONResponse:
    headers = dict(NO_STORE)
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse({"code": code}, status_code=status, headers=headers)
