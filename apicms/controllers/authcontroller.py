import os

from fastapi import APIRouter, Depends, Response

from apicms.dependencies import AUTH_COOKIE_NAME, require_admin
from apicms.models.auth_model import (
    AuthUserResponse,
    LoginRequest,
    LoginResponse,
)
from apicms.service.authservice import AuthService, TOKEN_TTL_SECONDS

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])
COOKIE_SECURE = (
    os.getenv("COOKIE_SECURE", "").lower() == "true"
    or os.getenv("ENVIRONMENT", "").lower() == "production"
)
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "").strip().lower()
if COOKIE_SAMESITE not in {"lax", "strict", "none"}:
    COOKIE_SAMESITE = "none" if COOKIE_SECURE else "lax"
if COOKIE_SAMESITE == "none":
    COOKIE_SECURE = True


@router.post("/login", response_model=LoginResponse)
def login(credentials: LoginRequest, response: Response):
    result = AuthService.login_user(credentials)
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=result["token"],
        max_age=TOKEN_TTL_SECONDS,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/api/v1",
    )
    return {
        "username": result["username"],
        "role": result["role"],
    }


@router.get("/me", response_model=AuthUserResponse)
def current_user(user: dict = Depends(require_admin)):
    return user


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/api/v1",
    )
    return {"message": "Sesión cerrada."}