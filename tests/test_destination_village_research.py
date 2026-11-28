import unittest
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import destination_village_research_model as village_model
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

    def test_cache_index_returns_defensive_copies_and_custom_paths_are_fresh(self):
        village_model._cached_village_research.cache_clear()
        self.addCleanup(village_model._cached_village_research.cache_clear)
        with patch.object(village_model, "_read_village_research",
                          wraps=village_model._read_village_research) as read:
            first = village_model.connection_for("lille", "wengen")
            first["segments"][0]["to"] = "changed"
            for base in village_model.BASE_IDS:
                for dest in village_model.DESTINATION_IDS:
                    self.assertIsNotNone(village_model.connection_for(base, dest))
            self.assertEqual(village_model.connection_for("lille", "wengen")["segments"][0]["to"], "Wengen")
            catalog = load_village_research()
            catalog["connections"].clear()
            self.assertEqual(len(load_village_research()["connections"]), 20)
            self.assertEqual(read.call_count, 1)
        with TemporaryDirectory() as root:
            path = Path(root) / "fixture.json"
            payload = load_village_research()
            path.write_text(json.dumps(payload), encoding="utf-8")
            self.assertEqual(len(load_village_research(path)["connections"]), 20)
            payload["connections"][0]["segments"][0]["source_url"] = "https://"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_village_research(path)

    def test_full_rail_projection_is_data_driven_and_deduplicates(self):
        data = load_village_research()
        original = next(r for r in data["connections"] if r["base_id"] == "lille" and r["destination_id"] == "wengen")
        future = deepcopy(original)
        future.update(base_id="nancy", destination_id="vianden",
                      origin_station="Example departure", destination_station="Example arrival")
        future["segments"][0]["source_url"] = "https://example.org/full-rail-route"
        data["connections"].append(future)
        with patch.object(village_model, "load_village_research", return_value=data):
            rail = load_rail_evidence()
        observations = route_evidence(rail, "nancy", "vianden")["observations"]
        selected = [r for r in observations if r["source_dataset"] == "village_secondary_2026"]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["destination_station"], "Example arrival")
        self.assertEqual(selected[0]["origin_station"], "Example departure")
        for base in ("mulhouse", "strasbourg"):
            rows = route_evidence(rail, base, "wengen")["observations"]
            self.assertFalse(any(r["source_dataset"] == "village_secondary_2026" for r in rows))

    def test_reject_malformed_urls_in_review_cost_and_seasonal_evidence(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "fixture.json"
            for location in ("review", "cost", "season"):
                payload = load_village_research()
                if location == "review":
                    next(r["full_journey_review"] for r in payload["connections"] if "full_journey_review" in r)["source_url"] = "https://"
                elif location == "cost":
                    next(iter(payload["local_costs"].values()))[0]["source_url"] = "https://"
                else:
                    next(iter(payload["seasonal_evidence"].values()))["source_url"] = "https://"
                path.write_text(json.dumps(payload), encoding="utf-8")
                with self.subTest(location=location), self.assertRaises(ValueError):
                    load_village_research(path)
