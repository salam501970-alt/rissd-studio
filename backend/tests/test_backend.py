
import unittest
from backend.database.db import initialize_database
from backend.utils.validation import validate_product, validate_message

class BackendTests(unittest.TestCase):

    def setUp(self):
        initialize_database()

    def test_valid_product(self):
        product = {
            "id": "test-product",
            "name": "Test Product",
            "category": "Apps",
            "description": "Test description",
            "status": "Coming Soon",
            "version": "0.1.0",
            "details": "Test details"
        }
        self.assertIsNone(validate_product(product))

    def test_invalid_category(self):
        product = {
            "id": "test-product",
            "name": "Test Product",
            "category": "Invalid",
            "description": "Test description",
            "status": "Coming Soon",
            "version": "0.1.0",
            "details": "Test details"
        }
        self.assertIsNotNone(validate_product(product))

    def test_invalid_email(self):
        message = {
            "name": "Test User",
            "email": "invalid-email",
            "subject": "Test",
            "message": "Hello"
        }
        self.assertIsNotNone(validate_message(message))

if __name__ == "__main__":
    unittest.main()
