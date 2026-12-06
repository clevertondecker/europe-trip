"""Destination card photographs: identity, Commons license and UX fallbacks."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from ux501_destination_photo_service import (
    ARTICLE_TITLES, COMMONS_API, WIKIPEDIA_API, _image_metadata,
    lookup_destination_photos, curated_destination_photo, CURATED_COMMONS_FILES,
)
from ux501_destination_discovery_model import build_destination_discovery

ROOT = Path(__file__).resolve().parents[1]


def _image_info(name, *, license="CC BY-SA 4.0", author="<a>Jane Photographer</a>"):
    return {
        "title": "File:" + name,
        "imageinfo": [{
            "thumburl": "https://upload.wikimedia.org/wikipedia/commons/thumb/"
                        "a/ab/" + name + "/720px-" + name,
            "extmetadata": {
                "LicenseShortName": {"value": license},
                "Artist": {"value": author},
                "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"},
            },
        }],
    }


class DestinationPhotosTests(TestCase):
    def test_dynamic_noncurated_cities_have_distinct_attributed_photos(self):
        requested=[
            {"id":"trier","name":"Trier","photo":None},
            {"id":"offenburg","name":"Offenburg","photo":None},
            {"id":"freiburg","name":"Freiburg im Breisgau",
             "photo":{"url":"https://commons.wikimedia.org/wiki/Special:FilePath/existing.jpg"}},
        ]
        calls=[]
        def fake(api, params):
            calls.append((api,params))
            if api == WIKIPEDIA_API:
                return {"query":{"pages":[
                    {"title":title,"pageimage":title+".jpg"}
                    for title in ("Trier","Offenburg")]}}
            if api == COMMONS_API:
                return {"query":{"pages":[_image_info(title+".jpg")
                                           for title in ("Trier","Offenburg")]}}
            raise AssertionError(api)
        original=deepcopy(requested)
        photos=lookup_destination_photos(requested,fetch_json=fake)
        self.assertEqual(set(photos),{"trier","offenburg"})
        self.assertEqual(len({p["url"] for p in photos.values()}),2)
        self.assertTrue(all(p["license"]=="CC BY-SA 4.0" for p in photos.values()))
        self.assertTrue(all(p["author"]=="Jane Photographer" for p in photos.values()))
        self.assertEqual(requested,original)
        self.assertEqual(len(calls),2)
        self.assertIn("Trier",calls[0][1]["titles"])
        self.assertNotIn("Freiburg im Breisgau",calls[0][1]["titles"])

    def test_first_page_curated_photos_are_usable_without_external_apis(self):
        ids=["aachen","baden_baden","cologne","karlsruhe","kehl"]
        self.assertTrue(set(ids).issubset(set(CURATED_COMMONS_FILES)))
        rows=[{"id":key,"name":key,"photo":None} for key in ids]
        def offline(api,params):
            raise OSError("Wikimedia Actions are blocked on the server")
        photos=lookup_destination_photos(rows,fetch_json=offline)
        self.assertEqual(set(photos),set(ids))
        self.assertEqual(len({x["url"] for x in photos.values()}),5)
        for key in ids:
            photo=curated_destination_photo(key)
            self.assertEqual(photos[key],photo)
            self.assertTrue(photo["url"].startswith(
                "https://commons.wikimedia.org/wiki/Special:FilePath/"))
            self.assertTrue(photo["source_page"].startswith(
                "https://commons.wikimedia.org/wiki/File:"))
            self.assertTrue(photo["author"])
            self.assertTrue(photo["license"].startswith("CC BY-SA"))
        self.assertIsNone(curated_destination_photo("nonexistent"))

    def test_italian_catalog_has_reviewed_distinct_photo_for_every_destination(self):
        from itinerary_flow_model import italian_catalog
        from ux501_destination_discovery_model import build_italy_discovery
        from ux501_destination_discovery_ui import resolve_destination_photos
        curated_ids = {key for key in CURATED_COMMONS_FILES if key.startswith("italy_")}
        catalog_ids = {place["id"] for place in italian_catalog()}
        self.assertTrue({"italy_amalfi", "italy_ravello"} <= curated_ids)
        self.assertTrue(curated_ids <= catalog_ids)
        rows = [row for row in build_italy_discovery()["destinations"]
                if row["id"] in curated_ids]
        expected = curated_ids
        before = deepcopy(rows)
        with patch("ux501_destination_discovery_ui._cached_visible_photos",
                   side_effect=AssertionError("Unexpected Wikipedia lookup")):
            photos = resolve_destination_photos(rows)
        self.assertEqual(set(photos), expected)
        self.assertEqual(len({p["source_page"] for p in photos.values()}), len(expected))
        for key, photo in photos.items():
            from destination_photo_assets import local_destination_photo
            self.assertEqual(photo, local_destination_photo(key) or curated_destination_photo(key))
            self.assertTrue(photo["author"])
            self.assertTrue(photo["license_url"].startswith("https://creativecommons.org/licenses/"))
        self.assertEqual(rows, before)
        self.assertEqual(photos["italy_amalfi"]["author"], "Beatriz Posada Alonso")
        self.assertEqual(photos["italy_ravello"]["author"], "Luca Aless")

    def test_angers_and_annecy_photos_have_verified_credits(self):
        expected={
            "angers":("Marom~commonswiki","CC BY-SA 3.0","/by-sa/3.0/"),
            "annecy":("Guilhem Vellut","CC BY 2.0","/by/2.0/"),
        }
        for city,(author,license_name,license_path) in expected.items():
            with self.subTest(city=city):
                photo=curated_destination_photo(city)
                self.assertEqual(photo["author"],author)
                self.assertEqual(photo["license"],license_name)
                self.assertIn(license_path,photo["license_url"])
                self.assertTrue(photo["source_page"].startswith(
                    "https://commons.wikimedia.org/wiki/File:"))
                self.assertTrue(photo["url"].startswith(
                    "https://commons.wikimedia.org/wiki/Special:FilePath/"))

    def test_verified_images_survive_partial_dynamic_failure(self):
        rows=[{"id":"aachen","name":"Aachen","photo":None},
              {"id":"bruges_be","name":"Bruges","photo":None}]
        photos=lookup_destination_photos(
            rows,fetch_json=lambda *_:{"query":{"pages":[]}})
        self.assertIn("aachen",photos)
        self.assertNotIn("bruges_be",photos)

    def test_no_unlicensed_or_unattributed_images(self):
        for lic,author in (("All rights reserved","John"),
                           ("CC BY-SA 4.0",""),("CC BY-NC 4.0","John"),("Unknown","John")):
            with self.subTest(license=lic,author=author):
                self.assertIsNone(_image_metadata(_image_info(
                    "Aachen.jpg",license=lic,author=author)))

    def test_no_unverified_fallback_in_failure_or_missing_picture(self):
        destination=[{"id":"trier","name":"Trier","photo":None}]
        def broken(api,params):
            raise OSError("API not available")
        self.assertEqual(lookup_destination_photos(destination,broken),{})
        self.assertEqual(lookup_destination_photos(
            destination,lambda api,params:{"query":{"pages":[]}}),{})

    def test_article_title_not_naively_translated_and_catalog_unchanged(self):
        catalog=build_destination_discovery()
        before=deepcopy(catalog)
        self.assertEqual(ARTICLE_TITLES["baden_baden"],"Baden-Baden")
        self.assertEqual(ARTICLE_TITLES["brussels"],"Brussels")
        self.assertEqual(catalog,before)
        self.assertGreaterEqual(len(catalog["destinations"]),30)


class DestinationPhotoAppTests(TestCase):
    def test_cards_render_uniform_images_provenance_and_unavailable_state(self):
        photo = {
            "url":"https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Aachen.jpg/720px-Aachen.jpg",
            "author":"Jane Photographer", "license":"CC BY-SA 4.0",
            "source_page":"https://commons.wikimedia.org/wiki/File:Aachen.jpg",
        }
        # UI is exercised with stable external I/O mocks, so tests never
        # depend on availability of Wikimedia or live article thumbnails.
        with patch("ux501_destination_discovery_ui._cached_visible_photos",
                   return_value={"aachen":photo}):
            app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
            initial=deepcopy(app.session_state["advisor_plan"])
            app.button(key="ux_sidebar_nav_"+str(("Minha viagem", "Explorar", "Meu roteiro", "Orçamento").index("Explorar"))).click().run()
            app.segmented_control(key="ux_section").set_value("Passeios").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            # Aachen is no longer on page 1 after the stable eligibility partition.
            # Locate the actual destination rather than relying on catalog position.
            app.text_input(key="ux501_search").set_value("Aachen").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertIn("ux502_add_aachen",{b.key for b in app.button})
            markup=" ".join(x.value for x in app.markdown)
            # Local WebP is now served through st.image rather than an
            # externally hosted HTML <img>. The remote mock cannot override it.
            self.assertIn("Vitold Muratov",markup)
            self.assertNotIn("Jane Photographer",markup)
            self.assertNotIn("Foto a pesquisar",markup)
            self.assertIn("recortada para 16:9",markup)
            self.assertEqual(app.session_state["advisor_plan"],initial)
            self.assertFalse(app.session_state.get("advisor_autosave_pending",False))
