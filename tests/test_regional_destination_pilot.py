"""Regional pilot: preserve historical catalog and unknown evidence semantics."""
import unittest

from attractions_model import load_attractions
from catalog_plan_validation import allowed_attractions
from trip01_supplemental_discovery import build_exploration_discovery
from ux62_supplemental_outings import supplemental_attractions, supplemental_choices
from ux502_destination_interests_model import empty_interests, set_interest, validate_interests, export_interests, import_interests, remove_interest
from ux501_destination_discovery_model import build_destination_discovery

PILOT = {
    "eguisheim": {"eguisheim_medieval_circuit"},
    "gengenbach": {"gengenbach_altstadt"},
    "titisee": {"titisee_lake"},
    "kaysersberg": {"kaysersberg_historic_circuit"},
    "triberg": {"triberg_waterfalls"},
    "heidelberg": {"heidelberg_castle", "heidelberg_oldtown"},
    "thun": {"thun_castle", "thun_oldtown"},
    "rhine_falls": {"rhine_falls_north", "rhine_falls_laufen"},
    "grindelwald": {"grindelwald_first_cliff"},
}


class RegionalDestinationPilotTest(unittest.TestCase):
    def test_pilot_is_additive_and_not_claimed_feasible(self):
        core = {d["id"]: d for d in build_destination_discovery()["destinations"]}
        expanded = {d["id"]: d for d in build_exploration_discovery()["destinations"]}
        self.assertTrue(set(core).issubset(expanded))
        self.assertTrue({"obernai", "lucerne"}.issubset(expanded))
        all_attractions = [a["id"] for d in expanded.values() for a in d["attractions"]]
        self.assertEqual(len(all_attractions), len(set(all_attractions)))
        for dest, attractions in PILOT.items():
            self.assertNotIn(dest, core)
            row = expanded[dest]
            self.assertIsNone(row["feasible_from_base"])
            self.assertFalse(row["verified_weekend_return"])
            self.assertFalse(row["officially_selected"])
            self.assertEqual(attractions, {a["id"] for a in row["attractions"]})
            self.assertIsNone(row["photo"])

    def test_wishlist_and_package_identity(self):
        discovery = build_exploration_discovery()
        choices = {d["id"]: d for d in supplemental_choices()}
        catalog = load_attractions()
        document = empty_interests()
        for dest, attractions in PILOT.items():
            document = set_interest(document, dest, "interested", discovery=discovery)
            self.assertIn(dest, choices)
            self.assertEqual(attractions, allowed_attractions(catalog, dest))
        validate_interests(document, discovery=discovery)

    def test_backup_and_remove_preserve_existing_wishlist(self):
        discovery = build_exploration_discovery()
        original = set_interest(empty_interests(), "colmar", "must_visit", discovery)
        updated = original
        for dest in PILOT:
            updated = set_interest(updated, dest, "interested", discovery)
        restored = import_interests(export_interests(updated, discovery), discovery)
        self.assertEqual(updated, restored)
        for dest in PILOT:
            restored = remove_interest(restored, dest, discovery)
        self.assertEqual(original["items"], restored["items"])

    def test_comparison_does_not_fabricate_confirmed_routes_or_modify_existing_rows(self):
        from ux503_destination_base_comparison_model import build_destination_matrix
        bases = ["colmar", "strasbourg"]
        core = build_destination_discovery()
        expanded = build_exploration_discovery()
        old = build_destination_matrix(bases, ["freiburg"], discovery=core)
        new = build_destination_matrix(bases, ["freiburg", *PILOT], discovery=expanded)
        existing = [r for r in new["rows"] if r["destination_id"] == "freiburg"]
        self.assertEqual(old["rows"], existing)
        for row in new["rows"]:
            if row["destination_id"] in PILOT:
                self.assertFalse(row["return_weekend_verified"])
                self.assertFalse(row["local_access_verified"])
        self.assertFalse(new["official_plan_modified"])
        self.assertFalse(new["quality_ranking_available"])

    def test_supplemental_unknowns_are_not_zero(self):
        records = {a["id"]: a for a in supplemental_attractions()}
        for dest, attractions in PILOT.items():
            for attraction in attractions:
                row = records[attraction]
                self.assertEqual(dest, row["destination_id"])
                self.assertEqual("unknown", row["ticket"]["status"])
                self.assertIsNone(row["ticket"]["amount"])
                self.assertIsNone(row["visit_minutes"])


if __name__ == "__main__":
    unittest.main()
