import unittest
from copy import deepcopy

from itinerary_flow_model import ITALY_STAGE, italian_catalog
from ux501_destination_discovery_model import build_italy_discovery, filter_destinations


class ItalianDiscoveryTests(unittest.TestCase):
    def test_real_catalog_ids_search_and_immutable_projection(self):
        places = italian_catalog()
        before = deepcopy(places)
        discovery = build_italy_discovery(places=places)
        self.assertEqual({d["id"] for d in discovery["destinations"]},
                         {d["id"] for d in places})
        self.assertTrue(all(d["stage"] == ITALY_STAGE for d in discovery["destinations"]))
        self.assertEqual([d["id"] for d in filter_destinations(discovery, query="Vaticano")],
                         ["italy_rome"])
        self.assertEqual(places, before)
        for row in discovery["destinations"]:
            original = next(p for p in places if p["id"] == row["id"])
            self.assertEqual([a["id"] for a in row["attractions"]],
                             [a["id"] for a in original["attractions"]])
            self.assertIsNone(row["feasible_from_base"])

    def test_optional_documentary_enrichment_and_missing_evidence(self):
        # Synthetic ITA02-compatible detail, not an assertion about live prices.
        source = "https://example.org/reference"
        places = [{"id": "italy_example", "name": "Exemplo", "attractions": [
            {"id": "a", "name": "Praia", "details": {
                "category": "Praia", "source_url": source, "valid_for_2027": False}},
            {"id": "b", "name": "Passeio editorial"},
        ]}]
        discovery = build_italy_discovery(places=places)
        row = discovery["destinations"][0]
        self.assertEqual(filter_destinations(discovery, categories=["Praia"]), [row])
        self.assertEqual(row["attractions"][0]["source_url"], source)
        self.assertFalse(row["attractions"][0]["documentary_record"]["details"]["valid_for_2027"])
        self.assertIsNone(row["attractions"][1]["source_url"])
        self.assertIsNone(row["attractions"][1]["category"])
        self.assertIsNone(row["photo"])


    def test_ita02_shared_sunset_counted_once_but_discoverable_at_each_boarding_place(self):
        from italy_honeymoon_model import load_honeymoon
        data = load_honeymoon()
        discovery = build_italy_discovery()
        expected = {a["id"] for p in data["itinerary_places"] for a in p["attractions"]}
        self.assertEqual(discovery["unique_attractions_count"], len(expected))
        self.assertGreater(len(expected), 22)
        self.assertIn("Praia", discovery["categories"])
        shared = "italy_salerno__3"
        places = {p["id"] for p in discovery["destinations"]
                  if shared in {a["id"] for a in p["attractions"]}}
        self.assertEqual(places, {"italy_maiori", "italy_amalfi", "italy_salerno"})
        self.assertEqual(len(expected), len({a["id"] for p in discovery["destinations"]
                                            for a in p["attractions"]}))
