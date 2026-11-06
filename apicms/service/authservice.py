from fastapi import HTTPException
from apicms.models.auth_model import LoginRequest
from apicms.repository.authrepository import AuthRepository


class AuthService:

    @staticmethod
    def login_user(credentials: LoginRequest):
        user = AuthRepository.find_user_by_credentials(
            credentials.username, credentials.password
        )
        if not user:
            raise HTTPException(
                status_code=401,
                detail="Credenciales inválidas. Verifique usuario y contraseña.",
            )

        return {
            "token": f"fake-jwt-token-for-{user['username']}",
            "token_type": "Bearer",
            "username": user["username"],
        }