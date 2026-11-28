import unittest
from unittest.mock import patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from apicms.controllers.authcontroller import router as auth_router
from apicms.models.auth_model import LoginRequest
from apicms.repository.authrepository import AuthRepository
from apicms.service.authservice import AuthService


class AuthServiceTests(unittest.TestCase):
    def test_login_sets_http_only_cookie_and_me_validates_role(self):
        app = FastAPI()
        app.include_router(auth_router)
        client = TestClient(app)

        with patch.object(
            AuthRepository,
            "find_user_for_login",
            return_value={
                "id": 9,
                "username": "site-admin",
                "password": "secret",
                "role": "admin",
            },
        ), patch.object(
            AuthRepository,
            "update_password_hash",
        ) as update_password_hash:
            login_response = client.post(
                "/api/v1/auth/login",
                json={"username": "site-admin", "password": "secret"},
            )

        update_password_hash.assert_called_once()
        self.assertTrue(
            update_password_hash.call_args.args[1].startswith("pbkdf2_sha256$")
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(login_response.json()["role"], "admin")
        self.assertNotIn("token", login_response.json())
        self.assertIn("httponly", login_response.headers["set-cookie"].lower())

        with patch.object(
            AuthRepository,
            "find_user_by_username",
            return_value={"id": 9, "username": "site-admin", "role": "admin"},
        ):
            current_user_response = client.get("/api/v1/auth/me")

        self.assertEqual(current_user_response.status_code, 200)
        self.assertEqual(current_user_response.json()["username"], "site-admin")

    @patch.object(
        AuthRepository,
        "find_user_for_login",
        return_value={
            "id": 9,
            "username": "site-admin",
            "password": "secret",
            "role": "admin",
        },
    )
    @patch.object(AuthRepository, "update_password_hash")
    def test_admin_login_returns_signed_session(self, _update_password, _find_user):
        result = AuthService.login_user(
            LoginRequest(username="site-admin", password="secret")
        )

        payload = AuthService.decode_token(result["token"])
        self.assertEqual(result["role"], "admin")
        self.assertEqual(payload["sub"], "site-admin")

    @patch.object(
        AuthRepository,
        "find_user_for_login",
        return_value={
            "id": 10,
            "username": "reader",
            "password": "secret",
            "role": "user",
        },
    )
    @patch.object(AuthRepository, "update_password_hash")
    def test_non_admin_cannot_login_to_cms(self, _update_password, _find_user):
        with self.assertRaises(HTTPException) as error:
            AuthService.login_user(
                LoginRequest(username="reader", password="secret")
            )

        self.assertEqual(error.exception.status_code, 403)

    @patch.object(
        AuthRepository,
        "find_user_for_login",
        return_value={
            "id": 9,
            "username": "site-admin",
            "password": "secret",
            "role": "admin",
        },
    )
    @patch.object(AuthRepository, "update_password_hash")
    def test_tampered_session_is_rejected(self, _update_password, _find_user):
        token = AuthService.login_user(
            LoginRequest(username="site-admin", password="secret")
        )["token"]
        header, payload, signature = token.split(".")
        replacement = "a" if signature[0] != "a" else "b"

        with self.assertRaises(HTTPException) as error:
            AuthService.decode_token(f"{header}.{payload}.{replacement}{signature[1:]}")

        self.assertEqual(error.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
