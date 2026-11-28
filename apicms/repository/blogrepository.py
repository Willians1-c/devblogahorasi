from apicms.database import get_db


class BlogRepository:

    @staticmethod
    def _format_created_at(blog):
        created_at = blog.get("created_at")
        if hasattr(created_at, "strftime"):
            blog["created_at"] = created_at.strftime("%Y-%m-%d %H:%M:%S")
        return blog

    @staticmethod
    def get_all(category: str = None):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            query = """
                SELECT b.id, b.title, b.slug, c.name as category, b.image_url, b.description, 
                       b.created_at
                FROM blogs b
                JOIN categories c ON b.category_id = c.id
            """
            if category:
                query += " WHERE LOWER(c.name) = LOWER(%s) ORDER BY b.id DESC"
                cursor.execute(query, (category,))
            else:
                query += " ORDER BY b.id DESC"
                cursor.execute(query)
            return [
                BlogRepository._format_created_at(blog)
                for blog in cursor.fetchall()
            ]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_by_id(blog_id: int):
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            query = """
                SELECT b.id, b.title, b.slug, c.name as category, b.image_url, b.description, 
                       b.created_at
                FROM blogs b
                JOIN categories c ON b.category_id = c.id
                WHERE b.id = %s
            """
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
        user_id: int,
        created_at: str,
    ) -> int:
        conn = get_db()
        cursor = conn.cursor()
        try:
            query = """
                INSERT INTO blogs (title, slug, category_id, image_url, description, user_id, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                query,
                (
                    title,
                    slug,
                    category_id,
                    image_url,
                    description,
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
    ):
        conn = get_db()
        cursor = conn.cursor()
        try:
            query = """
                UPDATE blogs
                SET title = %s, slug = %s, category_id = %s, image_url = %s, description = %s
                WHERE id = %s
            """
            cursor.execute(
                query, (title, slug, category_id, image_url, description, blog_id)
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