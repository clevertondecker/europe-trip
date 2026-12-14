"""Regional pilot: preserve historical catalog and unknown evidence semantics."""
import json
from pathlib import Path
import unittest

from attractions_model import load_attractions
from catalog_plan_validation import allowed_attractions
from trip01_supplemental_discovery import build_exploration_discovery, DATA
from ux62_supplemental_outings import supplemental_attractions, supplemental_choices
from ux502_destination_interests_model import empty_interests, set_interest, validate_interests
from ux501_destination_discovery_model import build_destination_discovery

PILOT = {"eguisheim": "eguisheim_medieval_circuit",
         "gengenbach": "gengenbach_altstadt", "titisee": "titisee_lake"}


class RegionalDestinationPilotTest(unittest.TestCase):
    def test_pilot_is_additive_and_not_claimed_feasible(self):
        core = {d["id"]: d for d in build_destination_discovery()["destinations"]}
        expanded = {d["id"]: d for d in build_exploration_discovery()["destinations"]}
        self.assertTrue(set(core).issubset(expanded))
        self.assertTrue({"obernai", "lucerne"}.issubset(expanded))
        all_attractions = [a["id"] for d in expanded.values() for a in d["attractions"]]
        self.assertEqual(len(all_attractions), len(set(all_attractions)))
        for dest, attraction in PILOT.items():
            self.assertNotIn(dest, core)
            row = expanded[dest]
            self.assertIsNone(row["feasible_from_base"])
            self.assertFalse(row["verified_weekend_return"])
            self.assertFalse(row["officially_selected"])
            self.assertIn(attraction, {a["id"] for a in row["attractions"]})
            self.assertIsNone(row["photo"])

    def test_wishlist_and_package_identity(self):
        discovery = build_exploration_discovery()
        choices = {d["id"]: d for d in supplemental_choices()}
        catalog = load_attractions()
        document = empty_interests()
        for dest, attraction in PILOT.items():
            document = set_interest(document, dest, "interested", discovery=discovery)
            self.assertIn(dest, choices)
            self.assertEqual({attraction}, allowed_attractions(catalog, dest))
        validate_interests(document, discovery=discovery)

    def test_supplemental_unknowns_are_not_zero(self):
        records = {a["id"]: a for a in supplemental_attractions()}
        for dest, attraction in PILOT.items():
            row = records[attraction]
            self.assertEqual(dest, row["destination_id"])
            self.assertEqual("unknown", row["ticket"]["status"])
            self.assertIsNone(row["ticket"]["amount"])
            self.assertIsNone(row["visit_minutes"])


if __name__ == "__main__":
    unittest.main()
