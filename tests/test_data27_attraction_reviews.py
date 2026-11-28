import unittest
from copy import deepcopy
from attractions_model import (load_attractions, validate_documentary_review,
                               load_documentary_reviews, validate_documentary_reviews,
                               DOCUMENTARY_REVIEWS)
import json
from ux132c1_attraction_coverage_model import build_attraction_view
from data24_audit_model import attraction_inventory
from data23_france_candidates_model import load_data23
from dq32_macro_opportunities_model import load_macro_tourism
from dq30_walking_access_model import load_walking_access
from trip01_supplemental_discovery import build_exploration_discovery


class AttractionReviewTests(unittest.TestCase):
    def test_eleven_reconciled_reviews_preserve_historical_projection(self):
        catalog = load_attractions()
        self.assertTrue(all("documentary_review" not in r for r in catalog["attractions"]))
        reviews = load_documentary_reviews(catalog=catalog)
        self.assertEqual(len(reviews), 11)
        view = build_attraction_view()
        rows = {r["id"]: r for d in view["destinations"] for r in d["rows"]}
        self.assertTrue(set(reviews) <= set(rows))
        self.assertEqual(rows["mulhouse_fabric"]["documentary_review"]["ticket"]["state"], "expired")
        self.assertEqual(rows["metz_pompidou"]["documentary_review"]["ticket"]["amounts"], [7, 10, 14])
        conflict = rows["metz_cour"]["documentary_review"]["access"]
        self.assertEqual({v for a in conflict for v in a["published_duration_mentions"]}, {10, 20})
        self.assertTrue(all(a["duration_min"] is None for a in conflict))
        baseline = attraction_inventory(build_exploration_discovery(), catalog, load_data23(),
                                        load_macro_tourism(), load_walking_access())
        self.assertEqual(view["counts"], baseline["counts"])
        for r in baseline["rows"]:
            self.assertEqual(rows[r["id"]]["ticket"], r["ticket"])
            self.assertEqual(rows[r["id"]]["station_access"], r["station_access"])

    def test_invalid_promotions(self):
        record = load_documentary_reviews()["metz_cour"]
        for key, value in (("duration_min", 0), ("distance_m", 100)):
            bad = deepcopy(record)
            bad["access"][0][key] = value
            with self.assertRaises(ValueError):
                validate_documentary_review(bad)
        bad = deepcopy(record)
        bad["valid_for_2027"] = True
        with self.assertRaises(ValueError):
            validate_documentary_review(bad)

    def test_reject_duplicate_or_unreconciled_identity(self):
        payload = json.loads(DOCUMENTARY_REVIEWS.read_text(encoding="utf-8"))
        catalog = load_attractions()
        for field, value in (("attraction_id", "nonexistent"), ("destination_id", "wrong")):
            altered = deepcopy(payload)
            altered["reviews"][0][field] = value
            with self.assertRaises(ValueError):
                validate_documentary_reviews(altered, catalog=catalog)
        altered = deepcopy(payload)
        altered["reviews"].append(deepcopy(altered["reviews"][0]))
        with self.assertRaises(ValueError):
            validate_documentary_reviews(altered, catalog=catalog)

    def test_dates_must_be_canonical(self):
        record = load_documentary_reviews()["mulhouse_fabric"]
        for field in ("checked_at", "valid_until"):
            bad = deepcopy(record)
            target = bad if field == "checked_at" else bad["ticket"]
            target[field] = target[field].replace("-", "")
            with self.assertRaises(ValueError):
                validate_documentary_review(bad)

    def test_attraction_price_rendering_without_internal_code(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
from ux132c1_attraction_coverage_model import build_attraction_view
from ux132c1_attraction_coverage_ui import _render_source_detail
view = build_attraction_view()
row = next(r for d in view["destinations"] for r in d["rows"] if r["id"] == "nancy_ecole")
_render_source_detail(row)
""").run(timeout=30)
        self.assertFalse(app.exception)
        text = " ".join(str(x.value) for x in [*app.markdown, *app.caption])
        self.assertIn("Revisão documental contemporânea", text)
        self.assertIn("€ 7,50/adulto", text)
        self.assertNotIn("DATA27", text)
