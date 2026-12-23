import json

from backend.database.db import get_connection


def decode_product(row):
    if not row:
        return None

    product = dict(row)

    try:
        product["actions"] = json.loads(product.get("actions") or "{}")
    except (TypeError, ValueError):
        product["actions"] = {}

    return product


def get_all_products():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM products ORDER BY created_at DESC"
        ).fetchall()
        return [decode_product(row) for row in rows]


def get_product(product_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()
        return decode_product(row)


def create_product(data):
    actions = data.get("actions", {})

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO products
            (id, name, category, description, status, version, details, actions)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["id"],
                data["name"],
                data["category"],
                data["description"],
                data["status"],
                data["version"],
                data["details"],
                json.dumps(actions)
            )
        )

    return get_product(data["id"])


def update_product(product_id, data):
    existing = get_product(product_id)

    if not existing:
        return None

    actions = data.get("actions", existing.get("actions", {}))

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE products
            SET name = ?, category = ?, description = ?,
                status = ?, version = ?, details = ?, actions = ?
            WHERE id = ?
            """,
            (
                data["name"],
                data["category"],
                data["description"],
                data["status"],
                data["version"],
                data["details"],
                json.dumps(actions),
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
