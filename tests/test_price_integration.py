import io
import os
import sqlite3
import unittest
from contextlib import closing

from PIL import Image

from campusshare import create_app
from campusshare.passport import get_category_questions
from campusshare.routes import HANDOVER_POINTS


class PriceIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.runtime_directory = os.path.join(os.getcwd(), "tmp")
        os.makedirs(self.runtime_directory, exist_ok=True)
        self.initial_runtime_files = set(os.listdir(self.runtime_directory))
        self.database_path = os.path.join(
            self.runtime_directory, "price-integration-test.sqlite3"
        )
        if os.path.exists(self.database_path):
            os.remove(self.database_path)
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.database_path,
            "UPLOAD_FOLDER": self.runtime_directory,
            "SECRET_KEY": "test-secret",
        })

    def tearDown(self):
        for filename in set(os.listdir(self.runtime_directory)) - self.initial_runtime_files:
            path = os.path.join(self.runtime_directory, filename)
            if os.path.isfile(path):
                os.remove(path)

    @staticmethod
    def _photo():
        image_stream = io.BytesIO()
        Image.new("RGB", (300, 200), "green").save(image_stream, "JPEG")
        image_stream.seek(0)
        return image_stream

    def _login(self, client, user_id):
        with client.session_transaction() as session:
            session["user_id"] = user_id

    def _listing_form(self, price):
        form = {
            "title": "Fiyat Kontrollü Ürün",
            "brand": "Test",
            "description": "Fiyat yönetimi entegrasyon testi.",
            "category": "Elektronik",
            "material_tip": "E-atık toplama noktasına teslim edilir.",
            "handover_point": HANDOVER_POINTS[0],
            "exchange_modes": ["Satış"],
            "price": str(price),
            "seller_confirmed": "on",
            "hygiene_confirmed": "on",
            "images": [(self._photo(), "product.jpg")],
        }
        for question in get_category_questions("Elektronik"):
            form[f"survey_{question['id']}"] = question["options"][0]["value"]
        return form

    def test_absurd_listing_price_is_not_saved(self):
        client = self.app.test_client()
        self._login(client, 1)
        response = client.post(
            "/ilan/yeni",
            data=self._listing_form(100001),
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertIn("en fazla 100000 TL".encode(), response.data)
        with closing(sqlite3.connect(self.database_path)) as database:
            count = database.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
        self.assertEqual(count, 6)

    def test_valid_listing_stores_governance_result(self):
        client = self.app.test_client()
        self._login(client, 1)
        response = client.post(
            "/ilan/yeni",
            data=self._listing_form(500),
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        detail_response = client.get(response.headers["Location"])
        self.assertEqual(detail_response.status_code, 200)
        self.assertIn("Pilot fiyat sınırından geçti".encode(), detail_response.data)
        with closing(sqlite3.connect(self.database_path)) as database:
            row = database.execute(
                """
                SELECT price_status, price_reason_code, price_governance_explanation
                FROM listings ORDER BY id DESC LIMIT 1
                """
            ).fetchone()
        self.assertEqual(row[0], "Pilot fiyat sınırından geçti")
        self.assertEqual(row[1], "ABSOLUTE_LIMIT_PASSED")
        self.assertIn("10-100000 TL", row[2])

    def test_absurd_offer_is_not_saved(self):
        client = self.app.test_client()
        self._login(client, 1)
        response = client.post(
            "/ilan/2/teklif", data={"amount": "5001"}, follow_redirects=True
        )
        self.assertIn("en fazla 5000 TL".encode(), response.data)
        with closing(sqlite3.connect(self.database_path)) as database:
            offer_count = database.execute(
                "SELECT COUNT(*) FROM messages WHERE message_type = 'offer'"
            ).fetchone()[0]
        self.assertEqual(offer_count, 0)


if __name__ == "__main__":
    unittest.main()
