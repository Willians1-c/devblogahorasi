from datetime import datetime
from typing import Dict, List

from apicms.database import get_db


class AnalyticsRepository:
    @staticmethod
    def record_view(blog_id: int) -> None:
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO page_views (blog_id, viewed_at)
                VALUES (%s, UTC_TIMESTAMP())
                """,
                (blog_id,),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_daily_views(start: datetime, end: datetime) -> Dict[str, int]:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT DATE(v.viewed_at) AS view_date, COUNT(*) AS views
                FROM page_views v
                JOIN blogs b ON b.id = v.blog_id
                WHERE v.viewed_at >= %s AND v.viewed_at < %s
                GROUP BY DATE(v.viewed_at)
                ORDER BY DATE(v.viewed_at)
                """,
                (start, end),
            )
            return {
                row["view_date"].isoformat(): int(row["views"])
                for row in cursor.fetchall()
            }
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_article_views(
        current_start: datetime,
        previous_start: datetime,
        end: datetime,
    ) -> List[dict]:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT b.id, b.title, c.name AS category,
                       COALESCE(SUM(
                           CASE WHEN v.viewed_at >= %s THEN 1 ELSE 0 END
                       ), 0) AS views,
                       COALESCE(SUM(
                           CASE
                               WHEN v.viewed_at >= %s AND v.viewed_at < %s
                               THEN 1 ELSE 0
                           END
                       ), 0) AS previous_views
                FROM blogs b
                JOIN categories c ON c.id = b.category_id
                LEFT JOIN page_views v
                    ON v.blog_id = b.id AND v.viewed_at >= %s AND v.viewed_at < %s
                GROUP BY b.id, b.title, c.name
                ORDER BY views DESC, b.id DESC
                """,
                (current_start, previous_start, current_start, previous_start, end),
            )
            return [
                {
                    **row,
                    "views": int(row["views"]),
                    "previous_views": int(row["previous_views"]),
                }
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()
            conn.close()
