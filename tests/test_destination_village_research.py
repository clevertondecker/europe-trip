import unittest
from attractions_model import load_attractions, load_base_routes
from destination_village_research_model import load_village_research
from ux501_destination_discovery_model import build_destination_discovery
from rail_evidence_unified_model import load_rail_evidence, route_evidence

class VillageResearchTest(unittest.TestCase):
    def test_catalog_and_matrix(self):
        catalog = load_attractions()
        self.assertTrue({"wengen", "riquewihr", "haut_koenigsbourg", "vianden"} <= {d["id"] for d in catalog["destinations"]})
        self.assertTrue({"wengen", "riquewihr", "haut_koenigsbourg", "vianden"} <= {d["id"] for d in build_destination_discovery()["destinations"]})
        self.assertEqual(len(load_village_research()["connections"]), 20)
        self.assertEqual(len([r for r in load_base_routes()["routes"] if r["destination_id"] in ("wengen", "riquewihr", "haut_koenigsbourg", "vianden")]), 16)

    def test_no_mixed_mode_duration_in_rail_projection(self):
        rail = load_rail_evidence()
        self.assertEqual(route_evidence(rail, "lille", "wengen")["minimum_oneway_min"], 462)
        for base in ("mulhouse", "strasbourg", "metz", "nancy", "lille"):
            for dest in ("riquewihr", "haut_koenigsbourg", "vianden"):
                self.assertIsNone(route_evidence(rail, base, dest)["minimum_oneway_min"])
        for base in ("metz", "nancy"):
            self.assertIsNone(route_evidence(rail, base, "wengen")["minimum_oneway_min"])
