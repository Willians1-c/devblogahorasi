from typing import Optional

from fastapi import Cookie, Header, HTTPException

from apicms.repository.authrepository import AuthRepository
from apicms.service.authservice import AuthService

AUTH_COOKIE_NAME = "devblog_session"


def require_admin(
    authorization: Optional[str] = Header(None),
    session: Optional[str] = Cookie(None, alias=AUTH_COOKIE_NAME),
):
    token = session
    if authorization:
        scheme, separator, credentials = authorization.partition(" ")
        if scheme.lower() == "bearer" and separator and credentials:
            token = credentials

    if not token:
        raise HTTPException(status_code=401, detail="Inicia sesión para continuar.")

    payload = AuthService.decode_token(token)
    user = AuthRepository.find_user_by_username(payload["sub"])
    if not user or str(user.get("role", "")).strip().lower() != "admin":
        raise HTTPException(
            status_code=403,
            detail="La cuenta no tiene acceso al panel de administración.",
        )
    return {
        "id": user["id"],
        "username": user["username"],
        "role": "admin",
    }
