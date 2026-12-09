"""Discovery retains sourced media; wishlist is a compact management view."""
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
import ux501_destination_discovery_ui as media
from trip01_supplemental_discovery import build_exploration_discovery
from destination_photo_assets import local_destination_photo
from ux502_destination_interests_model import empty_interests, set_interest

ROOT = Path(__file__).resolve().parents[1]


class WishlistMediaTests(unittest.TestCase):
    def test_shared_resolution_reuses_covered_photos_and_batches_only_missing(self):
        rows = [{"id": "aachen", "name": "Aachen"},
                {"id": "supplemental", "name": "Supplemental",
                 "research_status": "supplemental_attractions_documented"}]
        rows += [{"id": f"missing{i}", "name": f"Missing {i}"} for i in range(26)]
        known = {"local_path": "example.webp"}
        remote = {"url": "https://upload.wikimedia.org/example.jpg"}
        with patch.object(media, "preferred_destination_photo",
                          side_effect=lambda item, _: known if item["id"] == "aachen" else None), \
             patch.object(media, "_cached_visible_photos",
                          side_effect=lambda batch: {batch[0][0]: remote}) as lookup:
            photos = media.resolve_destination_photos(rows)
        self.assertEqual(photos, {"aachen": known, "missing0": remote, "missing25": remote})
        self.assertEqual([len(call.args[0]) for call in lookup.call_args_list], [25, 1])

    def test_discovery_photos_fallback_and_compact_wishlist_priority_removal(self):
        discovery = build_exploration_discovery()
        wishes = set_interest(empty_interests(), "aachen", "interested", discovery)
        wishes = set_interest(wishes, "strasbourg", "maybe", discovery)
        original_resolve = media.preferred_destination_photo
        # Real bundled Aachen image; deterministic unavailable Strasbourg.
        def preferred(item, online):
            return None if item["id"] == "strasbourg" else original_resolve(item, online)

        with patch.object(media, "preferred_destination_photo", side_effect=preferred), \
             patch.object(media, "_cached_visible_photos", return_value={}), \
             patch.object(media, "display_photo_url", side_effect=lambda url: url):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
            original = deepcopy(app.session_state["advisor_plan"])
            app.button(key="ux64_sidebar_nav_0").click().run()
            app.session_state["ux502_interests"] = wishes
            # Keep the existing media assertions on the actual discovery
            # surface. Wishlist management should not fetch/render them again.
            expected = local_destination_photo("aachen")
            self.assertIsNotNone(expected)
            app.segmented_control(key="ux64_public_task").set_value("Descobrir").run()
            with patch.object(media.st, "image", wraps=media.st.image) as image:
                app.text_input(key="ux501_search").set_value("Aachen").run()
                image.assert_any_call(expected["local_path"], caption=None, width="stretch")
            self.assertFalse(app.exception, [x.message for x in app.exception])
            markup = " ".join(x.value for x in app.markdown)
            self.assertIn("Vitold Muratov", markup)
            self.assertIn("recortada para 16:9", markup)
            app.text_input(key="ux501_search").set_value("Strasbourg").run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertIn("Foto a pesquisar", " ".join(x.value for x in app.markdown))
            with patch.object(media, "resolve_destination_photos",
                              wraps=media.resolve_destination_photos) as resolve:
                app.segmented_control(key="ux64_public_task").set_value("Minha lista").run()
                resolve.assert_not_called()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            markup = " ".join(x.value for x in app.markdown)
            self.assertIn("**Aachen**", markup)
            self.assertIn("**Strasbourg**", markup)
            self.assertNotIn("Vitold Muratov", markup)
            self.assertNotIn("Foto a pesquisar", markup)
            keys = [x.key for x in app.selectbox if x.key and x.key.startswith("ux502_priority_")]
            self.assertEqual(len(keys), 2)
            self.assertEqual(len(set(keys)), 2)
            key = next(k for k in keys if k.startswith("ux502_priority_aachen_"))
            app.selectbox(key=key).set_value("must_visit").run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            app.segmented_control(key="ux64_public_task").set_value("Descobrir").run()
            app.segmented_control(key="ux64_public_task").set_value("Minha lista").run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            key = next(x.key for x in app.selectbox
                       if x.key and x.key.startswith("ux502_priority_aachen_"))
            self.assertEqual(app.selectbox(key=key).value, "must_visit")
            app.button(key="ux502_remove_strasbourg").click().run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertEqual([x["destination_id"] for x in app.session_state["ux502_interests"]["items"]],
                             ["aachen"])
            self.assertEqual(app.session_state["advisor_plan"], original)


if __name__ == "__main__":
    unittest.main()
