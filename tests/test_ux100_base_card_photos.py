"""UX100: photo provenance and fallback; never guess city images."""
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from ux100_base_card_photos import base_card_photo_record


class VerifiedBasePhotosTests(unittest.TestCase):
    def test_local_provenance_for_bundled_city(self):
        result=base_card_photo_record("lille")
        self.assertIsNotNone(result)
        self.assertTrue(result.get("local_path"))
        self.assertIn("commons.wikimedia.org",result["source_page"])
        self.assertTrue(result["author"])
        self.assertTrue(result["license"])

    def test_catalog_photo_fallback_is_city_specific_and_licensed(self):
        for city in ("mulhouse", "strasbourg", "metz", "nancy", "colmar"):
            with self.subTest(city=city):
                record=base_card_photo_record(city)
                self.assertIsNotNone(record)
                self.assertTrue(record["source_page"].startswith(
                    "https://commons.wikimedia.org/wiki/File:"))
                self.assertTrue(record["license_url"].startswith(
                    "https://creativecommons.org/licenses/"))
                self.assertTrue(record["author"])

    def test_metz_uses_same_verified_photo_as_discovery_without_network(self):
        from attractions_model import load_attractions
        from destination_photo_assets import preferred_destination_photo
        from ux100_base_card_photos import _existing_catalog_photos
        destination=next(d for d in load_attractions()["destinations"] if d["id"]=="metz")
        original=dict(destination["photo"])
        _existing_catalog_photos.cache_clear()
        with patch("urllib.request.urlopen",side_effect=AssertionError("Unexpected network call")):
            expected=preferred_destination_photo(destination)
            actual=base_card_photo_record("metz")
        self.assertEqual(actual,expected)
        self.assertTrue(actual["local_path"].endswith("/metz.webp"))
        self.assertTrue(actual["source_page"].endswith("/File:Metz_centre_ville_crop.jpg"))
        self.assertIn("Philippe Gisselbrecht",actual["author"])
        self.assertIn("Ville de Metz",actual["author"])
        self.assertEqual(actual["license"],"CC BY-SA 4.0")
        self.assertEqual(destination["photo"],original)

    def test_metz_card_renders_local_image_and_correct_credit(self):
        import streamlit as st
        record=base_card_photo_record("metz")
        # AppTest does not guarantee a public accessor for native image protos.
        # Spy on the real renderer rather than guessing the element type.
        with patch("ux100_base_card_photos.st.image", wraps=st.image) as image:
            app=AppTest.from_string("""
from ux100_base_card_photos import render_base_card_photo
render_base_card_photo("metz", "Metz")
""",default_timeout=30).run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        image.assert_called_once_with(record["local_path"], width="stretch", alt=record["alt"])
        html=" ".join(x.value for x in app.markdown)
        self.assertIn("Metz_centre_ville_crop.jpg",html)
        self.assertIn("Philippe Gisselbrecht",html)
        self.assertIn("Ville de Metz",html)
        self.assertIn("https://creativecommons.org/licenses/by-sa/4.0",html)
        self.assertNotIn("LuxFoto09",html)

    def test_other_catalog_base_keeps_existing_photo(self):
        from attractions_model import load_attractions
        destination=next(d for d in load_attractions()["destinations"] if d["id"]=="mulhouse")
        from destination_photo_assets import preferred_destination_photo
        actual=base_card_photo_record("mulhouse")
        self.assertEqual(actual,preferred_destination_photo(destination))
        self.assertEqual(actual["source_page"],destination["photo"]["source_page"])
        self.assertTrue(actual["local_path"].endswith("/mulhouse.webp"))

    def test_local_image_passes_verified_alt_to_native_image(self):
        from ux100_base_card_photos import render_base_card_photo
        photo={"local_path":"test.webp", "alt":"Centro histórico de Lille",
               "source_page":"https://commons.wikimedia.org/wiki/File:Lille.jpg",
               "author":"Autor", "license":"CC BY-SA 4.0",
               "license_url":"https://creativecommons.org/licenses/by-sa/4.0/"}
        with patch("ux100_base_card_photos.base_card_photo_record",return_value=photo):
            with patch("ux100_base_card_photos.st.container"):
                with patch("ux100_base_card_photos.st.image") as image:
                    with patch("ux100_base_card_photos.st.markdown"):
                        render_base_card_photo("lille","Lille")
        image.assert_called_once_with("test.webp",width="stretch",
                                     alt="Centro histórico de Lille")

    def test_new_curated_base_photos_have_exact_identity_and_credit(self):
        from urllib.parse import unquote
        from ux501_destination_photo_service import curated_destination_photo
        expected = {
            "benfeld": ("Benfeld_rAnciennePorte.JPG", "Ralph Hammann", "4.0"),
            "barr": ("Barr_plHôteldeVille_01.JPG", "Ralph Hammann", "4.0"),
            "brumath": ("Brumath02.JPG", "Ralph Hammann", "4.0"),
            "rouffach": ("Rouffach,_Hôtel_de_ville.jpg", "Rauenstein", "3.0"),
            "chatenois": ("Châtenois_Mairie_01.JPG", "Ralph Hammann", "4.0"),
            "le_mans": ("Le_Mans_-_Vue_du_centre-ville_depuis_les_Ardriers.jpg",
                        "Yodaspirine", "4.0"),
            "rennes": ("Rennes_-_34_place_des_Lices.jpg", "Fab5669", "4.0"),
            "luxembourg_city": ("Grund,_Luxembourg_from_wall_above.jpg",
                                "Yoo Chung", "3.0"),
        }
        with patch("urllib.request.urlopen", side_effect=AssertionError("Unexpected network call")):
            for city, (filename, author, version) in expected.items():
                with self.subTest(city=city):
                    record = base_card_photo_record(city)
                    self.assertEqual(record, curated_destination_photo(city))
                    self.assertEqual(unquote(record["source_page"]),
                                     "https://commons.wikimedia.org/wiki/File:" + filename)
                    self.assertEqual(unquote(record["url"]),
                                     "https://commons.wikimedia.org/wiki/Special:FilePath/" + filename)
                    self.assertEqual(record["author"], author)
                    self.assertEqual(record["license_url"],
                                     "https://creativecommons.org/licenses/by-sa/" + version + "/")

    def test_every_evaluation_base_has_a_licensed_photo_record(self):
        from base04d_evaluation_model import evaluation_catalog
        cities = evaluation_catalog()["cities"]
        with patch("urllib.request.urlopen", side_effect=AssertionError("Unexpected network call")):
            for city in cities:
                with self.subTest(city=city["id"]):
                    record = base_card_photo_record(city["id"])
                    self.assertIsNotNone(record)
                    self.assertTrue(record.get("local_path") or record.get("url"))
                    self.assertTrue(record["author"])
                    self.assertTrue(record["license_url"].startswith(
                        "https://creativecommons.org/"))
                    self.assertTrue(record["source_page"].startswith(
                        "https://commons.wikimedia.org/wiki/File:"))

    def test_unknown_city_does_not_fetch_unrelated_photo(self):
        self.assertIsNone(base_card_photo_record("ux100_nonexistent_city"))

    def test_fallback_does_not_raise_or_change_state(self):
        code = """
from ux100_base_card_photos import render_base_card_photo
render_base_card_photo("ux100_nonexistent_city", "<Example>")
"""
        app=AppTest.from_string(code,default_timeout=30).run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertTrue(any("Foto de &lt;Example&gt;" in x.value
                            for x in app.markdown))

    def test_local_selection_precedes_curated_external(self):
        with patch("ux100_base_card_photos.local_destination_photo",
                   return_value={"local_path":"a.webp"}) as local:
            with patch("ux100_base_card_photos.curated_destination_photo") as curated:
                self.assertEqual(base_card_photo_record("lille"),{"local_path":"a.webp"})
                curated.assert_not_called()
                local.assert_called_once_with("lille")

if __name__=="__main__":
    unittest.main()
