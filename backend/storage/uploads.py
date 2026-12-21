
import re
import secrets
from pathlib import Path
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "assets" / "uploads"

ALLOWED_EXTENSIONS = {".apk", ".zip", ".pdf", ".png", ".jpg", ".webp"}
MAX_FILE_SIZE = 20 * 1024 * 1024

def save_product_file(file):
    if not file or not file.filename:
        raise ValueError("No file selected.")

    original_name = file.filename
    safe_name = secure_filename(original_name)

    if not safe_name:
        raise ValueError("Invalid filename.")

    extension = Path(safe_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("This file type is not allowed.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    random_name = secrets.token_hex(16) + extension
    destination = UPLOAD_DIR / random_name

    size = 0

    try:
        with destination.open("xb") as output:
            while True:
                chunk = file.stream.read(1024 * 1024)

                if not chunk:
                    break

                size += len(chunk)

                if size > MAX_FILE_SIZE:
                    raise ValueError("File exceeds the 20 MB limit.")

                output.write(chunk)

        if size == 0:
            raise ValueError("Empty files are not allowed.")

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    return {
        "filename": random_name,
        "original_name": safe_name,
        "file_size": size
    }

def delete_product_file(filename):
    if not re.fullmatch(r"[a-f0-9]{32}\.(apk|zip|pdf|png|jpg|webp)", filename):
        return False

    path = UPLOAD_DIR / filename

    if path.is_file():
        path.unlink()
        return True

    return False
