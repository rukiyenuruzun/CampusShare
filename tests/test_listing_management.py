import io
import re
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from campusshare import create_app
from campusshare.passport import get_category_questions


class ListingManagementTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config = {
            "TESTING": True, "DATA_BACKEND": "sqlite", "SECRET_KEY": "test-secret",
            "DATABASE": self.directory.name + "/test.sqlite3",
            "UPLOAD_FOLDER": self.directory.name,
        }
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        self._login(1)

    def tearDown(self):
        self.directory.cleanup()

    def _login(self, user_id):
        with self.client.session_transaction() as session:
            session["user_id"] = user_id

    def _create(self, title="Fener", categories=("Elektronik",), **changes):
        photo = io.BytesIO()
        Image.new("RGB", (40, 40)).save(photo, "JPEG")
        photo.seek(0)
        form = {
            "title": title, "brand": "Test", "description": "Uzun açıklama metni",
            "category": categories[0], "categories": list(categories),
            "material_tip": "Metal", "handover_point": "Lab Binası",
            "exchange_modes": ["Takas"], "seller_confirmed": "on",
            "hygiene_confirmed": "on", "images": [(photo, "a.jpg")],
        }
        for question in get_category_questions(categories[0]):
            form[f"survey_{question['id']}"] = question["options"][0]["value"]
        form.update(changes)
        return self.client.post(
            "/ilan/yeni", data={k: v for k, v in form.items() if v is not None},
            content_type="multipart/form-data",
        )

    def _edit(self, url, **changes):
        form = {
            "title": "Yeni başlık", "brand": "Test", "description": "Yeni açıklama",
            "material_tip": "Metal", "handover_point": "Lab Binası", "exchange_modes": ["Takas"],
        }
        form.update(changes)
        return self.client.post(url + "/duzenle", data=form)

    def _chips(self, url):
        page = self.client.get(url).get_data(as_text=True)
        return re.findall(r"<span>([^<]+)</span>", re.search(r'class="chips">(.*?)</div>', page)[1])

    def test_all_selected_categories_are_kept(self):
        url = self._create(categories=("Elektronik", "Hobi ve Eğlence")).headers["Location"]
        self.assertEqual(self._chips(url)[-2:], ["Elektronik", "Hobi ve Eğlence"])
        self.assertIn("Fener", self.client.get("/ilanlar?category=Hobi+ve+Eğlence").text)

    def test_title_does_not_change_the_category_even_after_restart(self):
        url = self._create("Kitap ayracı ve kitaplık", ("Ev ve Yurt Eşyaları",)).headers["Location"]
        self.assertEqual(self._chips(url)[-1], "Ev ve Yurt Eşyaları")
        self.client = create_app(self.config).test_client()
        self.assertEqual(self._chips(url)[-1], "Ev ve Yurt Eşyaları")

    def test_old_category_names_still_find_listings(self):
        self.assertIn("Termodinamik", self.client.get("/ilanlar?category=Kitap").text)
        page = self.client.get("/ilanlar?category=Kitaplar").text
        self.assertIn("Termodinamik", page)
        self.assertNotIn('value="Kitap"', page)

    def test_form_keeps_answers_after_an_error(self):
        page = self._create(hygiene_confirmed=None, categories=("Giyim", "Mutfak")).text
        self.assertIn("Uzun açıklama metni</textarea>", page)
        self.assertIn('value="Fener"', page)
        self.assertIn('value="Giyim" checked', page)
        self.assertIn('value="Mutfak" checked', page)
        self.assertIn('value="Takas" checked', page)
        self.assertIn('"C1": "0"', page)

    def test_profile_hides_unpublished_listings_from_others(self):
        self._create("Reddedilen", safety_prohibited="on")
        page = self.client.get("/profil/1").text
        self.assertNotIn("Reddedilen", page.split("Yayında olmayan ilanların")[0])
        self.assertIn("Reddedilen", page)
        self._login(2)
        self.assertNotIn("Reddedilen", self.client.get("/profil/1").text)

    def test_owner_can_edit(self):
        url = self._create().headers["Location"]
        self.assertEqual(self.client.get(url + "/duzenle").status_code, 200)
        self._edit(url, exchange_modes=["Ödünç", "Satış"], price="250")
        page = self.client.get(url).text
        self.assertIn("Yeni başlık", page)
        self.assertIn("250.00 TL", page)
        self.assertEqual(set(self._chips(url)[:2]), {"Ödünç", "Satış"})
        self.assertIn("en fazla 100000 TL", self._edit(url, exchange_modes=["Satış"], price="100001").text)
        self._edit(url)
        self.assertNotIn("250.00 TL", self.client.get(url).text)

    def test_editing_does_not_publish_a_rejected_listing(self):
        url = self._create("Reddedilen", safety_prohibited="on").headers["Location"]
        self._edit(url, exchange_modes=["Satış"], price="50")
        self.assertNotIn("Yeni başlık", self.client.get("/ilanlar").text)
        self.assertEqual(self.client.post(url + "/durum", data={"action": "reopen"}).status_code, 400)

    def test_close_reopen_and_delete(self):
        url = self._create().headers["Location"]
        self._login(2)
        self.client.post(url + "/mesaj")
        self.client.post("/mesaj/1", data={"body": "Merhaba"})
        self._login(1)
        self.client.post(url + "/durum", data={"action": "complete"})
        self.assertNotIn("<h2>Fener</h2>", self.client.get("/ilanlar").text)
        self.client.post(url + "/durum", data={"action": "reopen"})
        self.assertIn("<h2>Fener</h2>", self.client.get("/ilanlar").text)
        self.client.post(url + "/sil")
        self.client.get("/")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertNotIn("<h3>Fener</h3>", self.client.get("/profil/1").text)
        self._login(2)
        page = self.client.get("/mesajlar").text
        self.assertIn("Merhaba", page)
        self.assertIn("İlan silindi", page)

    def test_other_users_cannot_manage_a_listing(self):
        url = self._create().headers["Location"]
        self._login(2)
        self.assertEqual(self.client.get(url + "/duzenle").status_code, 403)
        self.assertEqual(self._edit(url).status_code, 403)
        self.assertEqual(self.client.post(url + "/sil").status_code, 403)
        self.assertEqual(self.client.post(url + "/durum", data={"action": "complete"}).status_code, 403)
        self.assertNotIn("İlanı sil", self.client.get(url).text)

    def test_firestore_updates_the_same_fields(self):
        from campusshare import repository
        with self.app.app_context(), patch.object(repository, "uses_firestore", return_value=True), \
                patch.object(repository, "_firestore_client") as client:
            repository.update_listing("abc", {"status": "Silindi"})
        client().collection().document().update.assert_called_once_with({"status": "Silindi"})


if __name__ == "__main__":
    unittest.main()
