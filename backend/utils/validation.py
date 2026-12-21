
import re

CATEGORIES = {"Apps", "Games", "Websites", "Tools"}
STATUSES = {"Coming Soon", "In Development", "Available"}

def validate_product(data):
    required = [
        "id", "name", "category", "description",
        "status", "version", "details"
    ]

    if not isinstance(data, dict):
        return "Product data must be an object."

    for field in required:
        if not isinstance(data.get(field), str):
            return f"{field} must be a string."

        if not data[field].strip():
            return f"{field} cannot be empty."

    if not re.fullmatch(r"[a-z0-9-]{2,60}", data["id"]):
        return "Invalid product ID."

    if data["category"] not in CATEGORIES:
        return "Invalid product category."

    if data["status"] not in STATUSES:
        return "Invalid product status."

    limits = {
        "name": 100,
        "description": 500,
        "version": 30,
        "details": 2000
    }

    for field, maximum in limits.items():
        if len(data[field]) > maximum:
            return f"{field} is too long."

    return None

def validate_message(data):
    if not isinstance(data, dict):
        return "Message data must be an object."

    fields = ["name", "email", "subject", "message"]

    for field in fields:
        if not isinstance(data.get(field), str):
            return f"{field} must be a string."

        if not data[field].strip():
            return f"{field} cannot be empty."

    if len(data["name"]) > 100:
        return "Name is too long."

    if len(data["email"]) > 254:
        return "Email is too long."

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]):
        return "Invalid email address."

    if len(data["subject"]) > 150:
        return "Subject is too long."

    if len(data["message"]) > 3000:
        return "Message is too long."

    return None

