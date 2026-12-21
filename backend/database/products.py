
from backend.database.db import get_connection

def get_all_products():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM products ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]

def get_product(product_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()
        return dict(row) if row else None

def create_product(data):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO products
            (id, name, category, description, status, version, details)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["id"],
                data["name"],
                data["category"],
                data["description"],
                data["status"],
                data["version"],
                data["details"]
            )
        )
    return get_product(data["id"])

def update_product(product_id, data):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE products
            SET name = ?, category = ?, description = ?,
                status = ?, version = ?, details = ?
            WHERE id = ?
            """,
            (
                data["name"],
                data["category"],
                data["description"],
                data["status"],
                data["version"],
                data["details"],
                product_id
            )
        )
        if cursor.rowcount == 0:
            return None
    return get_product(product_id)

def delete_product(product_id):
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM products WHERE id = ?",
            (product_id,)
        )
        return cursor.rowcount > 0
