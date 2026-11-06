from fastapi import APIRouter
from apicms.models.auth_model import LoginRequest, LoginResponse
from apicms.service.authservice import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


@router.post("/login", response_model=LoginResponse)
def login(credentials: LoginRequest):
    return AuthService.login_user(credentials)