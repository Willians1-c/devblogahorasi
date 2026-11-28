from apicms.database import get_db


class AuthRepository:

    @staticmethod
    def find_user_for_login(username: str):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            query = """
                SELECT id, username, password, role
                FROM users
                WHERE username = %s
            """
            cursor.execute(query, (username,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_password_hash(user_id: int, password_hash: str) -> None:
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE users SET password = %s WHERE id = %s",
                (password_hash, user_id),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def find_user_by_username(username: str):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, username, role FROM users WHERE username = %s",
                (username,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()