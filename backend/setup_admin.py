
from getpass import getpass
from pathlib import Path
import secrets
from werkzeug.security import generate_password_hash

password = getpass("Create admin password: ")
confirmation = getpass("Confirm admin password: ")

if len(password) < 12:
    raise SystemExit("Use at least 12 characters.")

if password != confirmation:
    raise SystemExit("Passwords do not match.")

password_hash = generate_password_hash(password)
secret_key = secrets.token_urlsafe(48)

bashrc = Path.home() / ".bashrc"
lines = []

if bashrc.exists():
    lines = [
        line for line in bashrc.read_text().splitlines()
        if not line.startswith("export ADMIN_PASSWORD_HASH=")
        and not line.startswith("export SECRET_KEY=")
    ]

lines.extend([
    f"export ADMIN_PASSWORD_HASH='{password_hash}'",
    f"export SECRET_KEY='{secret_key}'"
])

bashrc.write_text("\n".join(lines) + "\n")

print("Admin credentials configured in your Termux shell.")
print("Do not share your password or generated secrets.")
