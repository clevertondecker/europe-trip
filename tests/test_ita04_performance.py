"""Small reproducible local timings; no network, no flaky wall-clock assertions."""
import json
from statistics import median
from time import perf_counter
import unittest

from itinerary_flow_model import ITALY_STAGE
from trip01_supplemental_discovery import build_exploration_discovery, build_trip_discovery
from ux501_destination_discovery_model import filter_destinations
from ux502_destination_interests_model import empty_interests, set_interest, comparison_document


def measure(fn, runs=5):
    samples = []
    value = None
    for _ in range(runs):
        start = perf_counter()
        value = fn()
        samples.append(round(perf_counter() - start, 6))
    return value, {"samples_seconds": samples, "median_seconds": median(samples)}


class ItalianPerformanceTests(unittest.TestCase):
    def test_discovery_and_comparison_projection_benchmark(self):
        europe, baseline = measure(build_exploration_discovery)
        combined, full = measure(build_trip_discovery)
        projected, additional = measure(lambda: build_trip_discovery(european=europe))
        self.assertEqual(combined, projected)
        italy = [row for row in combined["destinations"] if row["stage"] == ITALY_STAGE]
        self.assertEqual(len(italy), 10)
        results, search = measure(lambda: filter_destinations(combined, country="Itália", query="Vaticano"))
        self.assertEqual([row["id"] for row in results], ["italy_rome"])
        wishes = empty_interests()
        for key in ("strasbourg", "italy_rome", "italy_maiori"):
            wishes = set_interest(wishes, key, "must_visit", combined)
        doc, scope = measure(lambda: comparison_document(wishes, europe))
        self.assertEqual([row["destination_id"] for row in doc["items"]], ["strasbourg"])
        print("ITA04_TIMING " + json.dumps({"europe": baseline, "global": full,
              "extra_projection": additional, "italian_search": search,
              "comparison_projection": scope}, sort_keys=True))
