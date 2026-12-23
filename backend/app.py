
import os
import io
import re
import secrets
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    jsonify,
    request,
    session,
    send_from_directory,
    send_file
)
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

from backend.database.db import initialize_database, get_connection
from backend.database.products import (
    get_all_products,
    get_product,
    create_product,
    update_product,
    delete_product
)
from backend.database.messages import (
    create_message,
    get_all_messages
)
from backend.utils.validation import (
    validate_product,
    validate_message
)

BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "backend" / "storage" / "uploads"

SECRET_KEY = os.environ.get("SECRET_KEY")
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH")

if not SECRET_KEY or not ADMIN_PASSWORD_HASH:
    raise RuntimeError(
        "Run backend/setup_admin.py and source ~/.bashrc first."
    )

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "None"
app.config["SESSION_COOKIE_SECURE"] = True
app.config["PERMANENT_SESSION_LIFETIME"] = 1800
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

from urllib.parse import urlparse

ALLOWED_FRONTEND_ORIGIN = "https://6b28b787f098ea714da9723e--rissd-studio.netlify.app"

@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin", "")

    allowed = origin == ALLOWED_FRONTEND_ORIGIN

    if origin == "https://rissd-studio.netlify.app":
        allowed = True

    hostname = urlparse(origin).hostname or ""

    if hostname.endswith("--rissd-studio.netlify.app"):
        allowed = True

    if allowed:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-CSRF-Token"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Max-Age"] = "600"
        response.headers.add("Vary", "Origin")

    return response


UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".apk",
    ".zip",
    ".pdf",
    ".png",
    ".jpg",
    ".webp"
}

initialize_database()


def initialize_phase5_database():
    if os.getenv('DATABASE_URL'):
        return
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS product_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL UNIQUE,
                filename TEXT NOT NULL,
                original_name TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                downloads INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event TEXT NOT NULL,
                page TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()


initialize_phase5_database()


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_authenticated"):
            return jsonify({
                "success": False,
                "error": "Admin login required."
            }), 401

        return function(*args, **kwargs)

    return wrapper


def csrf_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        token = request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")

        if not expected or not secrets.compare_digest(
            token, expected
        ):
            return jsonify({
                "success": False,
                "error": "Invalid security token."
            }), 403

        return function(*args, **kwargs)

    return wrapper


def get_file_record(product_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT product_id, filename, original_name,
                   file_size, downloads, created_at
            FROM product_files
            WHERE product_id = ?
            """,
            (product_id,)
        ).fetchone()

    if not row:
        return None

    if hasattr(row, "keys"):
        return dict(row)

    return {
        "product_id": row[0],
        "filename": row[1],
        "original_name": row[2],
        "file_size": row[3],
        "downloads": row[4],
        "created_at": row[5]
    }


def delete_product_file(filename):
    if not isinstance(filename, str):
        return

    if not re.fullmatch(r"[a-f0-9]{32}[.][a-z0-9]+", filename):
        return

    file_path = UPLOAD_DIR / filename

    if file_path.is_file():
        file_path.unlink()


def record_event(event, page):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO analytics (event, page)
            VALUES (?, ?)
            """,
            (event, page)
        )
        connection.commit()


def get_analytics():
    with get_connection() as connection:
        total_events = connection.execute(
            "SELECT COUNT(*) FROM analytics"
        ).fetchone()[0]

        total_downloads = connection.execute(
            "SELECT COALESCE(SUM(downloads), 0) FROM product_files"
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

    page_data = []

    for row in pages:
        if hasattr(row, "keys"):
            page_data.append({
                "page": row["page"],
                "views": row["views"]
            })
        else:
            page_data.append({
                "page": row[0],
                "views": row[1]
            })

    return {
        "total_events": total_events,
        "total_downloads": total_downloads,
        "top_pages": page_data
    }


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )

    return response


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "success": False,
        "error": "File is too large. Maximum size is 20 MB."
    }), 413


@app.get("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/admin")
def admin_page():
    return send_from_directory(BASE_DIR, "admin.html")


@app.get("/<path:filename>")
def website_files(filename):
    allowed_extensions = {
        ".html",
        ".css",
        ".js",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".svg",
        ".ico",
        ".woff",
        ".woff2",
        ".ttf",
        ".xml",
        ".txt"
    }

    requested_path = Path(filename)

    if requested_path.suffix.lower() not in allowed_extensions:
        return jsonify({
            "success": False,
            "error": "File not found."
        }), 404

    if any(part.startswith(".") for part in requested_path.parts):
        return jsonify({
            "success": False,
            "error": "File not found."
        }), 404

    if requested_path.parts and requested_path.parts[0] in {
        "backend",
        "backup",
        "venv",
        ".git"
    }:
        return jsonify({
            "success": False,
            "error": "File not found."
        }), 404

    return send_from_directory(BASE_DIR, filename)


@app.get("/api/health")
def health():
    return jsonify({
        "success": True,
        "name": "RISSD STUDIO API",
        "status": "online"
    })


@app.get("/api/products")
def products_list():
    products = get_all_products()

    for product in products:
        product["has_file"] = (
            get_file_record(product["id"]) is not None
        )

    return jsonify({
        "success": True,
        "products": products
    })

@app.get("/api/products/<product_id>")
def product_details(product_id):
    product = get_product(product_id)

    if not product:
        return jsonify({
            "success": False,
            "error": "Product not found."
        }), 404

    return jsonify({
        "success": True,
        "product": product
    })


@app.post("/api/admin/login")
def admin_login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid login data."
        }), 400

    password = data.get("password")

    if not isinstance(password, str) or not check_password_hash(
        ADMIN_PASSWORD_HASH, password
    ):
        return jsonify({
            "error": "Incorrect admin password."
        }), 401

    session.clear()
    session["admin_authenticated"] = True
    session["csrf_token"] = secrets.token_urlsafe(32)
    session.permanent = True

    return jsonify({
        "success": True,
        "csrf_token": session["csrf_token"]
    })


@app.get("/api/admin/session")
def admin_session():
    if not session.get("admin_authenticated"):
        return jsonify({
            "authenticated": False
        })

    return jsonify({
        "authenticated": True,
        "csrf_token": session.get("csrf_token")
    })


@app.post("/api/admin/logout")
@admin_required
@csrf_required
def admin_logout():
    session.clear()

    return jsonify({
        "success": True
    })


@app.get("/api/admin/stats")
@admin_required
def admin_stats():
    with get_connection() as connection:
        product_count = connection.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        message_count = connection.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]

    return jsonify({
        "products": product_count,
        "messages": message_count
    })


@app.get("/api/admin/messages")
@admin_required
def admin_messages():
    return jsonify({
        "success": True,
        "messages": get_all_messages()
    })


@app.post("/api/products")
@admin_required
@csrf_required
def products_create():
    data = request.get_json(silent=True)
    error = validate_product(data)

    if error:
        return jsonify({
            "error": error
        }), 400

    if get_product(data["id"]):
        return jsonify({
            "error": "Product already exists."
        }), 409

    product = create_product(data)

    return jsonify({
        "success": True,
        "product": product
    }), 201


@app.put("/api/products/<product_id>")
@admin_required
@csrf_required
def products_update(product_id):
    data = request.get_json(silent=True)
    error = validate_product(data)

    if error:
        return jsonify({
            "error": error
        }), 400

    product = update_product(product_id, data)

    if not product:
        return jsonify({
            "error": "Product not found."
        }), 404

    return jsonify({
        "success": True,
        "product": product
    })


@app.delete("/api/products/<product_id>")
@admin_required
@csrf_required
def products_delete(product_id):
    file_data = get_file_record(product_id)

    if not delete_product(product_id):
        return jsonify({
            "error": "Product not found."
        }), 404

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM product_files WHERE product_id = ?",
            (product_id,)
        )
        connection.commit()

    if file_data:
        delete_product_file(file_data["filename"])

    return jsonify({
        "success": True,
        "message": "Product and its uploaded file deleted."
    })


@app.post("/api/admin/products/<product_id>/upload")
@admin_required
@csrf_required
def upload_product_file(product_id):
    product = get_product(product_id)

    if not product:
        return jsonify({"success": False, "error": "Product not found."}), 404

    uploaded_file = (
        request.files.get("file")
        or request.files.get("productFile")
    )

    if not uploaded_file or not uploaded_file.filename:
        return jsonify({"success": False, "error": "Choose a file to upload."}), 400

    original_name = secure_filename(uploaded_file.filename)

    if not original_name:
        return jsonify({"success": False, "error": "Invalid filename."}), 400

    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({"success": False, "error": "This file type is not allowed."}), 400

    file_bytes = uploaded_file.read(20 * 1024 * 1024 + 1)
    file_size = len(file_bytes)

    if file_size == 0:
        return jsonify({"success": False, "error": "The selected file is empty."}), 400

    if file_size > 20 * 1024 * 1024:
        return jsonify({
            "success": False,
            "error": "File is too large. Maximum size is 20 MB."
        }), 413

    old_record = get_file_record(product_id)
    random_filename = secrets.token_hex(16) + extension
    use_postgres = bool(os.getenv("DATABASE_URL"))
    destination = UPLOAD_DIR / random_filename

    try:
        with get_connection() as connection:
            if use_postgres:
                connection.execute(
                    """
                    INSERT INTO product_files (
                        product_id, filename, original_name,
                        file_size, downloads, file_data
                    )
                    VALUES (?, ?, ?, ?, 0, ?)
                    ON CONFLICT(product_id)
                    DO UPDATE SET
                        filename = excluded.filename,
                        original_name = excluded.original_name,
                        file_size = excluded.file_size,
                        downloads = 0,
                        file_data = excluded.file_data,
                        created_at = CURRENT_TIMESTAMP
                    """,
                    (
                        product_id, random_filename, original_name,
                        file_size, file_bytes
                    )
                )
            else:
                destination.write_bytes(file_bytes)
                connection.execute(
                    """
                    INSERT INTO product_files (
                        product_id, filename, original_name,
                        file_size, downloads
                    )
                    VALUES (?, ?, ?, ?, 0)
                    ON CONFLICT(product_id)
                    DO UPDATE SET
                        filename = excluded.filename,
                        original_name = excluded.original_name,
                        file_size = excluded.file_size,
                        downloads = 0,
                        created_at = CURRENT_TIMESTAMP
                    """,
                    (product_id, random_filename, original_name, file_size)
                )
            connection.commit()
    except Exception:
        if destination.exists():
            destination.unlink()
        raise

    if old_record:
        delete_product_file(old_record["filename"])

    return jsonify({
        "success": True,
        "message": "File uploaded successfully.",
        "file": {
            "filename": original_name,
            "size": file_size
        }
    }), 201


@app.get("/api/products/<product_id>/download")
def download_product_file(product_id):
    product = get_product(product_id)

    if not product:
        return jsonify({"success": False, "error": "Product not found."}), 404

    if product.get("status") != "Available":
        return jsonify({
            "success": False,
            "error": "This product is not available for download."
        }), 403

    file_data = get_file_record(product_id)

    if not file_data:
        return jsonify({
            "success": False,
            "error": "No download file is available."
        }), 404

    filename = file_data["filename"]

    if not re.fullmatch(r"[a-f0-9]{32}[.][a-z0-9]+", filename):
        return jsonify({"success": False, "error": "Invalid stored file."}), 404

    stored_bytes = file_data.get("file_data")

    if stored_bytes is not None:
        download_source = io.BytesIO(bytes(stored_bytes))
    else:
        file_path = UPLOAD_DIR / filename

        if not file_path.is_file():
            return jsonify({
                "success": False,
                "error": "Download file not found."
            }), 404

        download_source = file_path

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE product_files
            SET downloads = downloads + 1
            WHERE product_id = ?
            """,
            (product_id,)
        )
        connection.commit()

    return send_file(
        download_source,
        as_attachment=True,
        download_name=file_data["original_name"]
    )


@app.post("/api/analytics")
def analytics_event():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Invalid analytics data."
        }), 400

    event = data.get("event")
    page = data.get("page")

    if event != "page_view":
        return jsonify({
            "success": False,
            "error": "Unsupported analytics event."
        }), 400

    if (
        not isinstance(page, str)
        or not page.startswith("/")
        or page.startswith("//")
        or len(page) > 500
    ):
        return jsonify({
            "success": False,
            "error": "Invalid page path."
        }), 400

    record_event("page_view", page)

    return jsonify({
        "success": True
    })


@app.get("/api/admin/analytics")
@admin_required
def admin_analytics():
    return jsonify({
        "success": True,
        "analytics": get_analytics()
    })


@app.post("/api/contact")
def contact():
    data = request.get_json(silent=True)
    error = validate_message(data)

    if error:
        return jsonify({
            "error": error
        }), 400

    message_id = create_message(data)

    return jsonify({
        "success": True,
        "message": "Message received.",
        "id": message_id
    }), 201


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
