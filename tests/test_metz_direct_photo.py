"""Metz photo is a real Wikimedia asset with matching author and license."""
import unittest
from unittest.mock import patch
from attractions_model import load_attractions
from destination_photo_assets import preferred_destination_photo, display_photo_url

class MetzPhotoRegressionTests(unittest.TestCase):
    def test_metz_uses_verified_asset_with_matching_credit(self):
        destination = next(d for d in load_attractions()["destinations"] if d["id"] == "metz")
        original = dict(destination["photo"])
        photo = preferred_destination_photo(destination)
        self.assertTrue(photo["local_path"].endswith("/metz.webp"))
        self.assertEqual(photo["author"], "Philippe Gisselbrecht / Ville de Metz")
        self.assertEqual(photo["license"], "CC BY-SA 4.0")
        self.assertEqual(photo["license_url"], "https://creativecommons.org/licenses/by-sa/4.0")
        self.assertEqual(photo["source_page"], "https://commons.wikimedia.org/wiki/File:Metz_centre_ville_crop.jpg")
        self.assertEqual(destination["photo"], original)
        with patch("urllib.request.urlopen", side_effect=AssertionError("Unexpected API request")):
            from PIL import Image
            with Image.open(photo["local_path"]) as image:
                self.assertEqual((image.format, image.size), ("WEBP", (800, 450)))
                image.load()

    def test_other_destination_photos_unchanged(self):
        d = next(d for d in load_attractions()["destinations"] if d["id"] == "strasbourg")
        original = dict(d["photo"])
        photo = preferred_destination_photo(d)
        self.assertTrue(photo["local_path"].endswith("/strasbourg.webp"))
        self.assertEqual(photo["source_page"], original["source_page"])
        self.assertEqual(photo["author"], original["author"])
        self.assertEqual(d["photo"], original)

if __name__ == "__main__":
    unittest.main()
