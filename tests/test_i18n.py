import os
import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from campusshare import create_app
from campusshare.i18n import translate_system
from campusshare.passport import SHARED_QUESTIONS, SURVEY_CATEGORIES
from campusshare.price_governance import evaluate_price
from campusshare.routes import (
    CONDITION_GRADES, EXCHANGE_TYPES, FILTER_CATEGORIES, HANDOVER_POINTS,
)
from campusshare.translations_en import EN


PACKAGE = Path(__file__).resolve().parent.parent / "campusshare"
STRING = r"""(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")"""


class TranslationCoverageTests(unittest.TestCase):
    """Yeni eklenen bir metnin İngilizcesi unutulursa bu testler uyarır."""

    def test_every_python_and_template_string_has_english(self):
        missing = set()
        for path in [*PACKAGE.glob("*.py"), *PACKAGE.glob("templates/*.html")]:
            if path.name in ("i18n.py", "translations_en.py"):
                continue
            for match in re.finditer(r"\b_\(\s*" + STRING, path.read_text("utf-8")):
                text = match[1] or match[2]
                if text not in EN:
                    missing.add(f"{path.name}: {text}")
        self.assertEqual(missing, set())

    def test_every_javascript_string_has_english(self):
        dictionary = (PACKAGE / "static/i18n.js").read_text("utf-8")
        missing = set()
        for path in (PACKAGE / "static").glob("*.js"):
            if path.name == "i18n.js":
                continue
            for match in re.finditer(r'\bt\("([^"]+)"', path.read_text("utf-8")):
                if f'"{match[1]}": "' not in dictionary:
                    missing.add(f"{path.name}: {match[1]}")
        self.assertEqual(missing, set())

    def test_fixed_values_and_survey_have_english(self):
        for value in FILTER_CATEGORIES + EXCHANGE_TYPES + CONDITION_GRADES + HANDOVER_POINTS:
            self.assertIn(value, EN)
        questions = list(SHARED_QUESTIONS.values())
        for category in SURVEY_CATEGORIES.values():
            questions += [category["q4"], category["q5"]]
        for question in questions:
            for item in [question, *question["options"]]:
                self.assertTrue(item.get("en"), item)

    def test_placeholders_match(self):
        for source, target in EN.items():
            for text in target if isinstance(target, tuple) else (target,):
                self.assertEqual(
                    set(re.findall(r"\{\w+\}", source)), set(re.findall(r"\{\w+\}", text))
                )


class LanguageSwitchTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.directory.name, "i18n-test.sqlite3")
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.database_path,
            "DATA_BACKEND": "sqlite",
            "UPLOAD_FOLDER": self.directory.name,
            "SECRET_KEY": "test-secret",
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.directory.cleanup()

    def _login(self, user_id):
        with self.client.session_transaction() as session:
            session["user_id"] = user_id

    def _page(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_turkish_is_the_default(self):
        page = self._page("/")
        self.assertIn('<html lang="tr">', page)
        self.assertIn("Kampüste ihtiyacın olanı bul.", page)

    def test_switch_returns_to_the_same_page_and_is_remembered(self):
        response = self.client.get("/dil/en?next=/ilanlar%3Fq%3Dset")
        self.assertEqual(response.headers["Location"], "/ilanlar?q=set")
        self.assertIn('<html lang="en">', self._page("/"))
        self._login(1)
        self.client.post("/cikis")
        self.assertIn("You have been logged out.", self._page("/"))
        self.client.get("/dil/tr")
        self.assertIn('<html lang="tr">', self._page("/"))

    def test_unknown_language_and_external_redirect_are_ignored(self):
        for target in ("https://example.com", "//example.com", "///example.com", "/\\example.com"):
            response = self.client.get("/dil/de", query_string={"next": target})
            self.assertEqual(response.headers["Location"], "/")
        self.assertIn('<html lang="tr">', self._page("/"))

    def test_filters_keep_using_turkish_values(self):
        self.client.get("/dil/en")
        page = self._page("/ilanlar?category=Elektronik&exchange_type=Takas")
        self.assertIn('value="Takas" selected>Swap</option>', page)
        self.assertIn("2 listings<", page)

    def test_request_is_stored_in_turkish_and_shown_in_english(self):
        self.client.get("/dil/en")
        self._login(2)
        self.client.post("/ilan/1/talep", data={
            "request_type": "Ödünç", "duration": "1 hafta",
            "handover_point": "Çelik Bina", "handover_date": "2030-01-01",
            "handover_time": "12:30-13:00", "note": "Ders için",
        })
        with closing(sqlite3.connect(self.database_path)) as database:
            body = database.execute("SELECT body FROM messages").fetchone()[0]
        self.assertTrue(body.startswith("Ödünç talebi · 2030-01-01"))
        self._login(1)
        page = self._page("/mesajlar")
        self.assertIn("Request: Borrow · 2030-01-01 12:30-13:00 · Steel Building", page)
        self.assertIn("New request for Bilimsel Hesap Makinesi", page)
        self.client.get("/dil/tr")
        self.assertIn("Bilimsel Hesap Makinesi için yeni talep", self._page("/mesajlar"))

    def test_user_messages_are_never_translated(self):
        self.client.get("/dil/en")
        self._login(2)
        self.client.post("/ilan/1/mesaj")
        self.client.post("/mesaj/1", data={"body": "250 TL fiyat teklifi"})
        self.assertNotIn("Price offer", self._page("/mesajlar"))

    def test_price_explanations_are_translated(self):
        prices = ["550", "600", "620", "650", "700"]
        results = [
            evaluate_price("Yok", 1),
            evaluate_price("Elektronik", "x"),
            evaluate_price("Elektronik", 0),
            evaluate_price("Elektronik", 100001),
            evaluate_price("Elektronik", 1),
            evaluate_price("Elektronik", 700),
            evaluate_price("Elektronik", 700, allow_without_comparables=True),
            evaluate_price("Elektronik", 700, prices),
            evaluate_price("Elektronik", 900, prices),
            evaluate_price("Elektronik", 100, prices),
        ]
        with self.app.test_request_context(headers={"Cookie": "campusshare_lang=en"}):
            for result in results:
                text = result["price_explanation"]
                self.assertNotEqual(translate_system(text), text)
                self.assertIn(result["price_status"], EN)


if __name__ == "__main__":
    unittest.main()
