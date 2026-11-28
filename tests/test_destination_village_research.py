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

    def test_secondary_full_journey_review_is_separate_from_rail_and_budget(self):
        data = load_village_research()
        reviews = [r["full_journey_review"] for r in data["connections"] if "full_journey_review" in r]
        self.assertEqual(len(reviews), 17)
        self.assertEqual(sum(r["accepted_for_display"] for r in reviews), 14)
        self.assertTrue(all(r["valid_for_2027"] is False and r["return_verified"] is False for r in reviews))
        self.assertEqual(data["seasonal_evidence"]["wengen"]["season_end"], "2027-10-24")
        self.assertTrue(all(r["full_route_fare_couple"] is None for r in data["connections"]))
