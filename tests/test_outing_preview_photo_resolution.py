"""The planning preview uses the same licensed photo authority as discovery."""
import unittest
from unittest.mock import MagicMock, patch

from ux55_visual_outing_ui import render_destination_preview
from ux501_destination_discovery_ui import resolve_destination_photos


class OutingPreviewPhotoTests(unittest.TestCase):
    def setUp(self):
        self.dest={"id":"italy_rome","name":"Roma","stage":"Itália","attractions":[]}
        self.catalog={"destinations":[],"attractions":[]}

    def test_rome_has_curated_photo_without_live_lookup(self):
        with patch("ux501_destination_discovery_ui.lookup_destination_photos",
                   side_effect=AssertionError("Unexpected live lookup")):
            photo=resolve_destination_photos([self.dest])["italy_rome"]
        self.assertIn("Colosseum",photo["source_page"])
        self.assertTrue(photo["author"])
        self.assertTrue(photo["license"])

    def test_preview_reuses_resolver_and_renderer(self):
        photo={"local_path":"/fixture/rome.webp"}
        with patch("ux55_visual_outing_ui.st") as ui, \
             patch("ux501_destination_discovery_ui.resolve_destination_photos",
                   return_value={"italy_rome":photo}) as resolver, \
             patch("ux501_destination_discovery_ui._render_destination_media") as render:
            ui.columns.return_value=[MagicMock(),MagicMock()]
            render_destination_preview(self.dest,self.catalog)
            resolver.assert_called_once_with([{**self.dest,"photo":None}])
            render.assert_called_once_with(self.dest,photo)

    def test_missing_photo_does_not_allocate_large_media_column(self):
        with patch("ux55_visual_outing_ui.st") as ui, \
             patch("ux501_destination_discovery_ui.resolve_destination_photos",return_value={}), \
             patch("ux501_destination_discovery_ui._render_destination_media") as render:
            render_destination_preview(self.dest,self.catalog)
            ui.columns.assert_not_called()
            render.assert_not_called()
            ui.caption.assert_any_call("Imagem indisponível para este destino.")

    def test_all_planning_destinations_have_registered_photo_authority(self):
        from attractions_model import load_attractions
        from itinerary_flow_model import destinations
        from ux55_visual_outing_ui import destination_preview
        from destination_photo_assets import preferred_destination_photo
        from ux501_destination_photo_service import curated_destination_photo
        catalog=load_attractions()
        choices=destinations(catalog)
        missing=[]
        for dest in choices:
            view=destination_preview(dest,catalog)
            photo=preferred_destination_photo(
                {**dest,"photo":view["photo"]},curated_destination_photo(dest["id"]))
            if not photo:
                missing.append(dest["id"])
        self.assertEqual(missing,[])

    def test_replacement_photos_preserve_attribution_and_override_stale_wengen(self):
        from destination_photo_assets import preferred_destination_photo
        from ux501_destination_photo_service import curated_destination_photo
        wengen=preferred_destination_photo({"id":"wengen","photo":{"url":"https://commons.wikimedia.org/wiki/Special:FilePath/Wengen.jpg"}})
        self.assertIn("Wengen_village_zoom.jpg",wengen["source_page"])
        self.assertEqual(wengen["author"],"Superpoor")
        self.assertEqual(wengen["license"],"CC BY-SA 4.0")
        naples=curated_destination_photo("italy_naples")
        self.assertIn("Vyacheslav Argenberg",naples["author"])
        self.assertEqual(naples["license"],"CC BY 4.0")
        self.assertIn("creativecommons.org/licenses/by/4.0/",naples["license_url"])
