import base64
import binascii
import hashlib
import hmac
import json
import logging
import os
import secrets
import time

from fastapi import HTTPException
from apicms.models.auth_model import LoginRequest
from apicms.repository.authrepository import AuthRepository

logger = logging.getLogger(__name__)
TOKEN_TTL_SECONDS = 60 * 60
PASSWORD_HASH_ITERATIONS = 600_000
PASSWORD_HASH_PREFIX = "pbkdf2_sha256"
TOKEN_SECRET = os.getenv("CMS_JWT_SECRET")
if not TOKEN_SECRET:
    if os.getenv("ENVIRONMENT", "").lower() == "production":
        raise RuntimeError("CMS_JWT_SECRET must be configured in production.")
    TOKEN_SECRET = secrets.token_urlsafe(32)
    logger.warning(
        "CMS_JWT_SECRET is unset; using a temporary local secret. "
        "Active sessions will expire when the API restarts."
    )


def _encode_part(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode_part(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return "$".join(
        (
            PASSWORD_HASH_PREFIX,
            str(PASSWORD_HASH_ITERATIONS),
            _encode_part(salt),
            _encode_part(password_hash),
        )
    )


def _verify_password(password: str, stored_value: str) -> bool:
    if not stored_value.startswith(f"{PASSWORD_HASH_PREFIX}$"):
        return hmac.compare_digest(
            stored_value.encode("utf-8"), password.encode("utf-8")
        )

    try:
        prefix, iterations_text, salt_text, expected_hash_text = stored_value.split("$")
        if prefix != PASSWORD_HASH_PREFIX:
            return False
        iterations = int(iterations_text)
        if iterations < 1 or iterations > 1_000_000:
            return False
        expected_hash = _decode_part(expected_hash_text)
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            _decode_part(salt_text),
            iterations,
        )
        return hmac.compare_digest(actual_hash, expected_hash)
    except (ValueError, TypeError, binascii.Error):
        return False


class AuthService:

    @staticmethod
    def login_user(credentials: LoginRequest):
        user = AuthRepository.find_user_for_login(credentials.username)
        if not user or not _verify_password(
            credentials.password, str(user.get("password", ""))
        ):
            raise HTTPException(
                status_code=401,
                detail="Credenciales inválidas. Verifique usuario y contraseña.",
            )

        stored_password = str(user["password"])
        if not stored_password.startswith(f"{PASSWORD_HASH_PREFIX}$"):
            AuthRepository.update_password_hash(
                user["id"], _hash_password(credentials.password)
            )

        role = str(user.get("role", "")).strip().lower()
        if role != "admin":
            raise HTTPException(
                status_code=403,
                detail="La cuenta no tiene acceso al panel de administración.",
            )

        payload = {
            "sub": user["username"],
            "role": role,
            "exp": int(time.time()) + TOKEN_TTL_SECONDS,
        }
        header = {"alg": "HS256", "typ": "JWT"}
        unsigned_token = ".".join(
            (
                _encode_part(json.dumps(header, separators=(",", ":")).encode()),
                _encode_part(json.dumps(payload, separators=(",", ":")).encode()),
            )
        )
        signature = hmac.new(
            TOKEN_SECRET.encode(), unsigned_token.encode(), hashlib.sha256
        ).digest()

        return {
            "token": f"{unsigned_token}.{_encode_part(signature)}",
            "username": user["username"],
            "role": role,
        }

    @staticmethod
    def decode_token(token: str) -> dict:
        try:
            header_part, payload_part, signature_part = token.split(".")
            unsigned_token = f"{header_part}.{payload_part}"
            expected_signature = hmac.new(
                TOKEN_SECRET.encode(), unsigned_token.encode(), hashlib.sha256
            ).digest()
            actual_signature = _decode_part(signature_part)
            if not hmac.compare_digest(expected_signature, actual_signature):
                raise ValueError("Invalid signature")

            header = json.loads(_decode_part(header_part))
            payload = json.loads(_decode_part(payload_part))
            if not isinstance(header, dict) or header.get("alg") != "HS256":
                raise ValueError("Unsupported algorithm")
            if not isinstance(payload, dict):
                raise ValueError("Invalid claims")
            if not isinstance(payload.get("exp"), int) or payload["exp"] <= int(
                time.time()
            ):
                raise ValueError("Expired token")
            if payload.get("role") != "admin" or not payload.get("sub"):
                raise ValueError("Invalid claims")
            return payload
        except (
            ValueError,
            TypeError,
            AttributeError,
            binascii.Error,
            json.JSONDecodeError,
            UnicodeDecodeError,
        ):
            raise HTTPException(
                status_code=401,
                detail="Sesión inválida o vencida. Inicia sesión nuevamente.",
            ) from None