import json
import unittest

from tools.base04a_gtfs_pilot import SCOPE, PILOT_BASES, PILOT_DESTINATIONS, plan, inventory


class Base04AGtfsPilotTest(unittest.TestCase):
    def setUp(self):
        self.scope = json.loads(SCOPE.read_text(encoding="utf-8"))

    def test_pilot_and_full_directional_scope(self):
        pilot = plan(self.scope, "pilot")
        self.assertEqual(pilot["outbound"], {(a,b) for a in PILOT_BASES
                                             for b in PILOT_DESTINATIONS})
        self.assertEqual(len(pilot["inbound"]), 10)
        full = plan(self.scope, "all")
        self.assertEqual(sum(map(len, full.values())), self.scope["relation_count"])
        self.assertEqual(full["inbound"], {(b,a) for a,b in full["outbound"]})
        with self.assertRaises(ValueError):
            plan(self.scope, "unknown")

    def test_chatenois_labels_are_bus_candidates_only(self):
        stops = {
            "a": {"stop_name": "Châtenois Gare", "location_type": "0"},
            "b": {"stop_name": "Châtenois Val-de-Villé Gare", "location_type": "0"},
            "c": {"stop_name": "Châtenois Gare", "location_type": "1"},
            "d": {"stop_name": "Châtenois", "location_type": "0"},
        }
        self.assertNotIn("a", inventory("sncf", stops))
        self.assertEqual(inventory("fluo_integrated", stops),
                         {"a": "chatenois", "b": "chatenois"})

    def test_exact_label_does_not_match_substring(self):
        stops = {"a": {"stop_name": "Barr", "location_type": "0"},
                 "b": {"stop_name": "Barr Gare Rue", "location_type": "0"}}
        self.assertEqual(inventory("sncf", stops), {"a": "barr"})


if __name__ == "__main__":
    unittest.main()
