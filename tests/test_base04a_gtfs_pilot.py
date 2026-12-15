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

    def test_chatenois_exact_bus_ids_only(self):
        stops = {
            "SNCF:OCECarTER87640441": {"stop_name": "Châtenois Gare", "location_type": "0"},
            "SNCF:OCECarTER87640458": {"stop_name": "Châtenois Val-de-Villé Gare", "location_type": "0"},
            "SNCF:OCETrainTER87640441": {"stop_name": "Châtenois Gare", "location_type": "0"},
            "fake": {"stop_name": "Châtenois Gare", "location_type": "0"},
        }
        self.assertEqual(inventory("sncf", stops), {})
        self.assertEqual(inventory("fluo_integrated", stops),
                         {"SNCF:OCECarTER87640441": "chatenois",
                          "SNCF:OCECarTER87640458": "chatenois"})

    def test_station_id_excludes_homonyms(self):
        stops = {
            "SNCF:OCETrainTER87214247": {"stop_name": "Barr", "location_type": "0"},
            "CUS:BARRR_01": {"stop_name": "Barr", "location_type": "0"},
            "SNCF:OCETrainTER87214122": {"stop_name": "Barr", "location_type": "0"},
        }
        self.assertEqual(inventory("fluo_integrated", stops),
                         {"SNCF:OCETrainTER87214247": "barr"})


if __name__ == "__main__":
    unittest.main()
