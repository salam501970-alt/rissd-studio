
import json
from pathlib import Path
from backend.database.db import initialize_database
from backend.database.products import get_product, create_product

BASE_DIR = Path(__file__).resolve().parents[1]
PRODUCT_FILE = BASE_DIR / "products" / "products.json"

def import_products():
    initialize_database()

    with PRODUCT_FILE.open("r", encoding="utf-8") as file:
        products = json.load(file)

    imported = 0
    skipped = 0

    for product in products:
        if get_product(product["id"]):
            skipped += 1
            continue

        create_product(product)
        imported += 1

    print("Imported:", imported)
    print("Skipped:", skipped)

if __name__ == "__main__":
    import_products()
