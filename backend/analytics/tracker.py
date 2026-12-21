
from backend.database.db import get_connection

def record_event(event, page):
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO analytics (event, page) VALUES (?, ?)",
            (event, page)
        )

def get_analytics():
    with get_connection() as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM analytics"
        ).fetchone()[0]

        pages = connection.execute(
            """
            SELECT page, COUNT(*) AS views
            FROM analytics
            WHERE event = 'page_view'
            GROUP BY page
            ORDER BY views DESC
            LIMIT 10
            """
        ).fetchall()

        downloads = connection.execute(
            """
            SELECT COALESCE(SUM(downloads), 0)
            FROM product_files
            """
        ).fetchone()[0]

        return {
            "events": total,
            "downloads": downloads,
            "pages": [dict(row) for row in pages]
        }
