"""REC11 diagnostic contract, explicit inventory, and isolation."""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from rec06_base_research_model import load_rec06
from rec11_evidence_model import classify_evidence, evidence_purposes
from tools.audit_rec11_evidence import frozen_overlay, read, inventory, summarize
from test_data37_reconciliation import projection_context
from test_data39_documentary_recovery import pair_sets


class Rec11EvidenceTest(unittest.TestCase):
    def test_inventory_and_legacy_baseline(self):
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        calculate, *_ = projection_context(ids)
        for name, overlay in (("data39a_overlay_on_current_engine", frozen_overlay()),
                              ("live", load_rec06())):
            cities = calculate(overlay, include_selected_duration=(name == "live"))
            self.assertTrue(all(("selected_duration" in cell) == (name == "live")
                                for candidate in cities.values()
                                for cell in candidate["evidence"].values()))
            before = deepcopy(cities)
            sets = pair_sets(cities, ids)
            rows = list(inventory(cities))
            report = summarize(rows)
            self.assertEqual(len(rows), len(cities) * len(ids))
            self.assertEqual(len({(r["base_id"], r["destination_id"]) for r in rows}), len(rows))
            for row in rows:
                pair = row["base_id"], row["destination_id"]
                self.assertEqual(row["selected"] is not None, pair in sets["assessed"])
                if row["level"] == "D":
                    self.assertTrue(row["diagnostic_flags"])
                if row["level"] == "A":
                    self.assertEqual(row["crosscheck_relation"], "independent")
                if row["level"] in ("A", "B"):
                    self.assertIsNotNone(row["dated_service"])
            self.assertEqual(cities, before)
            if name != "live":
                self.assertEqual(len(sets["assessed"]), 238)
                self.assertEqual(len(sets["documented"]), 249)
                self.assertEqual(report["levels"], {"A": 0, "B": 5, "C": 229, "D": 136, "local": 4})
                self.assertEqual(report["unusable_outcomes"], {"unknown": 113, "disputed": 11,
                                                               "inconclusive": 10, "partial": 2})
                self.assertEqual(report["purposes"], {"indicative_planning": 238, "rail_service_sample": 5})
            print("REC11BC_INVENTORY", json.dumps({"projection": name, **report,
                  "legacy_assessed": len(sets["assessed"]),
                  "legacy_documented": len(sets["documented"])}, sort_keys=True))

    def test_exact_service_requires_same_sample_and_station(self):
        row = next(r for r in frozen_overlay()["by_pair"].values()
                   if r["kind"] == "official_dated_rail_service")
        d = row["destination_id"]
        q = {"local_ids": [], "rail_ids": [d], "integral_other_minutes": {}}

        def classify(r):
            return classify_evidence({"display_basis": "rec06_rail_reference",
                "display_min": r["duration_min"], "source_url": r["source_url"],
                "rec06_reference": r}, q, d)

        shared = classify(row)
        self.assertEqual(shared["level"], "B")
        self.assertEqual(shared["crosscheck_relation"], "shared_operator_feed")
        independent = deepcopy(row)
        review = independent["source_crosscheck"]
        review["concordance"] = "same_duration_independent_source"
        self.assertEqual(classify(independent)["level"], "D")
        review["observations"][1]["feed_relation"] = "independent"
        self.assertEqual(classify(independent)["level"], "A")
        for field, value in (
            ("service_id", "another-service"),
            ("service_date", "2026-12-06"),
            ("departure_local", "10:00"),
            ("arrival_local", "14:24"),
            ("origin_station", "Another station"),
            ("destination_station", "Another station"),
            ("endpoint_status", "city_pair"),
            ("duration_min", 1), ("transfers", 1),
            ("provider", review["observations"][0]["provider"]),
            ("source_url", review["observations"][0]["source_url"]),
        ):
            with self.subTest(field=field):
                changed = deepcopy(independent)
                changed["source_crosscheck"]["observations"][1][field] = value
                result = classify(changed)
                self.assertEqual(result["level"], "D")
                self.assertIn("exact_corroboration_mismatch", result["diagnostic_flags"])
        shifted = deepcopy(independent)
        shifted["service_sample"].update(departure_local="09:48", arrival_local="14:12")
        self.assertIn("exact_observation_mismatch", classify(shifted)["diagnostic_flags"])
        other_id = deepcopy(independent)
        other_id["service_sample"]["service_id"] = "another-service"
        self.assertEqual(classify(other_id)["level"], "D")

    def test_official_bus_without_second_source_and_city_level_crosscheck(self):
        row = {"kind": "official_bus_timetable", "mode": "multimodal",
               "duration_kind": "service_duration", "duration_min": 30,
               "source_url": "https://example.org/timetable", "origin_station": "Origin Station",
               "destination_station": "Destination Station", "notes": "Dated direct sample",
               "service_date": "2026-12-05",
               "service_sample": {"date": "2026-12-05", "service_id": "BUS-42",
                                  "departure_local": "09:25", "arrival_local": "09:55",
                                  "duration_min": 30, "transfers": 0}}
        q = {"local_ids": [], "rail_ids": [], "integral_other_minutes": {"d": 30}}
        def classify(r):
            return classify_evidence({"category": "no_time", "rec06_reference": r}, q, "d")
        result = classify(row)
        self.assertEqual(result["level"], "B")
        self.assertEqual(result["crosscheck_relation"], "not_recorded")
        self.assertEqual(evidence_purposes(result), {"indicative_planning": True, "rail_service_sample": False})
        undated = {**row, "service_date": None}
        self.assertEqual(classify(undated)["level"], "C")
        exact = {**row["service_sample"], "service_date": row["service_date"],
                 "origin_station": row["origin_station"], "destination_station": row["destination_station"],
                 "endpoint_status": "named_endpoints", "duration_kind": "dated_service",
                 "capture_origin": "current_page", "mode": "multimodal",
                 "source_url": row["source_url"], "provider": "Operator", "feed_relation": "operator"}
        second = {**exact, "source_url": "https://example.net/independent", "provider": "Other",
                  "feed_relation": "independent", "endpoint_status": "city_pair",
                  "origin_station": "Origin", "destination_station": "Destination"}
        crosscheck = {"status": "corroborated", "agreement_kind": "exact_dated_service",
                      "concordance": "same_duration_independent_source",
                      "observations": [exact, second]}
        result = classify({**row, "source_crosscheck": crosscheck})
        self.assertEqual(result["level"], "D")
        self.assertIn("exact_corroboration_mismatch", result["diagnostic_flags"])
        second.update(endpoint_status="named_endpoints", origin_station=row["origin_station"],
                      destination_station=row["destination_station"])
        self.assertEqual(classify({**row, "source_crosscheck": crosscheck})["level"], "A")

    def test_diagnostic_failure_cannot_interrupt_recommendation(self):
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        calculate, *_ = projection_context(ids)
        overlay = frozen_overlay()
        with patch("rec11_evidence_model.selected_provenance", side_effect=ValueError("audit failure")):
            cities = calculate(overlay)
            self.assertEqual(len(pair_sets(cities, ids)["assessed"]), 238)
            self.assertTrue(all("evidence_quality" not in c for c in cities.values()))
            with self.assertRaisesRegex(ValueError, "audit failure"):
                list(inventory(cities))
        self.assertEqual(len(list(inventory(cities))), 374)
