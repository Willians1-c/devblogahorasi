from apicms.database import get_db


class AuthRepository:

    @staticmethod
    def find_user_by_credentials(username: str, password: str):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            query = "SELECT * FROM users WHERE username = %s AND password = %s"
            cursor.execute(query, (username, password))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()