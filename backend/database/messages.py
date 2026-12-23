import os
from backend.database.db import get_connection


def create_message(data):
    with get_connection() as connection:
        if os.getenv("DATABASE_URL"):
            cursor = connection.execute(
                """
                INSERT INTO messages (name, email, subject, message)
                VALUES (?, ?, ?, ?)
                RETURNING id
                """,
                (
                    data["name"],
                    data["email"],
                    data["subject"],
                    data["message"]
                )
            )
            return cursor.fetchone()[0]

        cursor = connection.execute(
            """
            INSERT INTO messages (name, email, subject, message)
            VALUES (?, ?, ?, ?)
            """,
            (
                data["name"],
                data["email"],
                data["subject"],
                data["message"]
            )
        )
        return cursor.lastrowid


def get_all_messages():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, name, email, subject, message, created_at
            FROM messages
            ORDER BY id DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]
