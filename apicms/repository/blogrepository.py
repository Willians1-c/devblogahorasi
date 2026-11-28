import json

from apicms.database import get_db


class BlogRepository:

    @staticmethod
    def _format_created_at(blog):
        content_json = blog.get("content_json")
        if isinstance(content_json, str):
            blog["content_json"] = json.loads(content_json)
        created_at = blog.get("created_at")
        if hasattr(created_at, "strftime"):
            blog["created_at"] = created_at.strftime("%Y-%m-%d %H:%M:%S")
        return blog

    @staticmethod
    def get_all(
        category: str = None,
        include_unpublished: bool = False,
    ):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            query = """
                SELECT b.id, b.title, b.slug, c.name as category, b.image_url,
                       b.description, b.content_json, b.status, b.created_at
                FROM blogs b
                JOIN categories c ON b.category_id = c.id
            """
            conditions = []
            params = []
            if not include_unpublished:
                conditions.append("b.status = 'published'")
            if category:
                conditions.append("LOWER(c.name) = LOWER(%s)")
                params.append(category)
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            query += " ORDER BY b.id DESC"
            cursor.execute(query, tuple(params))
            return [
                BlogRepository._format_created_at(blog)
                for blog in cursor.fetchall()
            ]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_by_id(blog_id: int, include_unpublished: bool = False):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            query = """
                SELECT b.id, b.title, b.slug, c.name as category, b.image_url,
                       b.description, b.content_json, b.status, b.created_at
                FROM blogs b
                JOIN categories c ON b.category_id = c.id
                WHERE b.id = %s
            """
            if not include_unpublished:
                query += " AND b.status = 'published'"
            cursor.execute(query, (blog_id,))
            blog = cursor.fetchone()
            return BlogRepository._format_created_at(blog) if blog else None
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_category_by_name(category_name: str):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            query = "SELECT id FROM categories WHERE LOWER(name) = LOWER(%s)"
            cursor.execute(query, (category_name,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create_category(name: str, slug: str) -> int:
        conn = get_db()
        cursor = conn.cursor()
        try:
            query = "INSERT INTO categories (name, slug) VALUES (%s, %s)"
            cursor.execute(query, (name, slug))
            conn.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create_blog(
        title: str,
        slug: str,
        category_id: int,
        image_url: str,
        description: str,
        content_json: dict,
        status: str,
        user_id: int,
        created_at: str,
    ) -> int:
        conn = get_db()
        cursor = conn.cursor()
        try:
            query = """
                INSERT INTO blogs (
                    title, slug, category_id, image_url, description,
                    content_json, status, user_id, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                query,
                (
                    title,
                    slug,
                    category_id,
                    image_url,
                    description,
                    json.dumps(content_json, ensure_ascii=False)
                    if content_json is not None
                    else None,
                    status,
                    user_id,
                    created_at,
                ),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_blog(
        blog_id: int,
        title: str,
        slug: str,
        category_id: int,
        image_url: str,
        description: str,
        content_json: dict,
        status: str,
    ):
        conn = get_db()
        cursor = conn.cursor()
        try:
            query = """
                UPDATE blogs
                SET title = %s, slug = %s, category_id = %s, image_url = %s,
                    description = %s, content_json = %s, status = %s
                WHERE id = %s
            """
            cursor.execute(
                query,
                (
                    title,
                    slug,
                    category_id,
                    image_url,
                    description,
                    json.dumps(content_json, ensure_ascii=False)
                    if content_json is not None
                    else None,
                    status,
                    blog_id,
                ),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_status(blog_id: int, status: str):
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                UPDATE blogs
                SET status = %s,
                    content_json = JSON_SET(
                        COALESCE(content_json, JSON_OBJECT()),
                        '$.status',
                        %s
                    )
                WHERE id = %s
                """,
                (status, status, blog_id),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def delete_blog(blog_id: int):
        conn = get_db()
        cursor = conn.cursor()
        try:
            query = "DELETE FROM blogs WHERE id = %s"
            cursor.execute(query, (blog_id,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def count_blogs() -> int:
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM blogs")
            return cursor.fetchone()[0]
        finally:
            cursor.close()
            conn.close()