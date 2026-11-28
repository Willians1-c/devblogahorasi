import os

import mysql.connector

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "devblog_db"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "charset": "utf8mb4",
}


def get_db():
    """Crea y retorna una conexión activa a MySQL."""
    return mysql.connector.connect(**DB_CONFIG)


def init_db():
    """Prueba MySQL y crea las columnas de CMS y la tabla de visitas."""
    conn = get_db()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("SHOW COLUMNS FROM blogs LIKE 'content_json'")
            if not cursor.fetchone():
                cursor.execute(
                    "ALTER TABLE blogs ADD COLUMN content_json JSON NULL"
                )

            cursor.execute("SHOW COLUMNS FROM blogs LIKE 'status'")
            if not cursor.fetchone():
                cursor.execute(
                    "ALTER TABLE blogs ADD COLUMN status "
                    "VARCHAR(16) NOT NULL DEFAULT 'published'"
                )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS page_views (
                    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    blog_id INT NOT NULL,
                    viewed_at DATETIME NOT NULL,
                    INDEX idx_page_views_viewed_at (viewed_at),
                    INDEX idx_page_views_blog_viewed (blog_id, viewed_at)
                ) ENGINE=InnoDB
                """
            )
            conn.commit()
        finally:
            cursor.close()
    finally:
        conn.close()