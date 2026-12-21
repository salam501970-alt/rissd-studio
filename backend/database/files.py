
from backend.database.db import get_connection

def save_file_record(product_id, file_data):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO product_files
            (product_id, filename, original_name, file_size)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(product_id) DO UPDATE SET
                filename = excluded.filename,
                original_name = excluded.original_name,
                file_size = excluded.file_size,
                downloads = 0,
                created_at = CURRENT_TIMESTAMP
            """,
            (
                product_id,
                file_data["filename"],
                file_data["original_name"],
                file_data["file_size"]
            )
        )

def get_file_record(product_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM product_files WHERE product_id = ?",
            (product_id,)
        ).fetchone()

        return dict(row) if row else None

def increment_downloads(product_id):
    with get_connection() as connection:
        connection.execute(
            "UPDATE product_files SET downloads = downloads + 1 WHERE product_id = ?",
            (product_id,)
        )

def delete_file_record(product_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM product_files WHERE product_id = ?",
            (product_id,)
        )

def get_all_file_records():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM product_files ORDER BY created_at DESC"
        ).fetchall()

        return [dict(row) for row in rows]
