"""LOG01A: diagnostics only, preserve evidence scope and current guards."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from attractions_model import load_attractions, load_base_routes, route_for
from base_change_model import planning_route_reference
from tools.log01a_logistics_audit import audit_pair, build_audit, summarize
from trip_plan_model import BASES


class LogisticsAuditTests(unittest.TestCase):
    def test_qualified_reference_is_not_primary_or_operational(self):
        cell = {"category": "historical", "display_min": 85,
                "source_url": "https://example.org/rail", "status": "historical"}
        route = {"mode": "unknown", "train_minutes_one_way": None,
                 "planning_reference": {"minutes": 85}}
        before = deepcopy((cell, route))
        row = audit_pair("lille", "strasbourg", cell, scope="core", route=route,
                         kind="excursion")
        self.assertEqual(row["evidence"], "qualified_rail")
        self.assertEqual(row["reference_minutes"], 85)
        self.assertIsNone(row["primary_minutes"])
        self.assertTrue(row["qualified_without_primary_time"])
        self.assertTrue(row["consumer_gaps"]["smart_calendar_time_gate"])
        self.assertFalse(row["return_verified_in_primary"])
        self.assertEqual((cell, route), before)
        overnight = audit_pair("lille", "strasbourg", cell, scope="core", route=route,
                               kind="overnight")
        self.assertTrue(overnight["consumer_gaps"]["guide_primary_duration"])
        self.assertFalse(overnight["consumer_gaps"]["smart_calendar_time_gate"])
        self.assertFalse(overnight["consumer_gaps"]["optimizer_time_gate"])

    def test_disputed_and_integral_and_local_are_distinct(self):
        route = {"mode": "unknown", "train_minutes_one_way": None}
        cell = {"category": "reference_only", "display_min": 85, "status": "crosscheck_pending"}
        row = audit_pair("a", "b", cell, scope="core", route=route)
        self.assertEqual(row["evidence"], "disputed")
        self.assertFalse(row["qualified_without_primary_time"])
        local = audit_pair("luxembourg_city", "luxembourg", {"category": "local"},
                           scope="core", route={"mode": "local", "train_minutes_one_way": None})
        self.assertEqual(local["evidence"], "local")
        self.assertIsNone(local["reference_minutes"])
        self.assertFalse(local["local_identity_mismatch"])
        with patch("tools.log01a_logistics_audit.select_integral_option",
                   return_value=("rec06_nonrail", {"duration_min": 42, "source_url": "https://example.org/bus"})):
            other = audit_pair("a", "b", {"category": "no_time"}, scope="core", route=route)
        self.assertEqual(other["evidence"], "qualified_integral")
        self.assertEqual(other["reference_minutes"], 42)
        self.assertIsNone(other["primary_minutes"])
        self.assertTrue(other["qualified_without_primary_time"])

    def test_scope_and_legacy_difference_do_not_become_missing_research(self):
        cell = {"category": "historical", "display_min": 85}
        core = audit_pair("a", "b", cell, scope="core",
                          route={"mode": "rail_candidate", "train_minutes_one_way": 90})
        extra = audit_pair("a", "c", cell, scope="supplemental")
        outside = audit_pair("a", "d", cell, scope="discovery_only")
        result = summarize([core, extra, outside])
        self.assertEqual(result["pairs"], 3)
        self.assertEqual(result["core_qualified_time_differs_from_primary"], 1)
        self.assertEqual(result["core_qualified_without_primary_time"], 0)
        self.assertEqual(result["supplemental_qualified_pairs"], 1)
        self.assertEqual(result["discovery_only_qualified_pairs"], 1)
        self.assertFalse(any(extra["consumer_gaps"].values()))
        with self.assertRaises(ValueError):
            audit_pair("a", "c", cell, scope="core")

    def test_live_all_bases_and_pair_conservation(self):
        catalog, routes = load_attractions(), load_base_routes()
        before = deepcopy((catalog, routes))
        report = build_audit()
        scope, totals = report["scope"], report["totals"]
        self.assertEqual(set(scope["bases"]), BASES)
        self.assertEqual(len(BASES), 34)
        self.assertEqual(totals["core_pairs"], len(BASES) * len(catalog["destinations"]))
        self.assertEqual(totals["pairs"], len(BASES) * len(scope["destinations"]))
        self.assertEqual(sum(totals["evidence"].values()), totals["pairs"])
        self.assertEqual(totals["core_pairs"] + totals["supplemental_pairs"]
                         + totals["discovery_only_pairs"], totals["pairs"])
        self.assertEqual(len({(r["base_id"], r["destination_id"]) for r in report["pairs"]}), totals["pairs"])
        self.assertGreater(totals["core_qualified_without_primary_time"], 0)
        self.assertEqual(totals["core_local_identity_mismatch"], 0)
        self.assertEqual(totals["core_primary_return_verified_pairs"], 0)
        for city, data in report["by_base"].items():
            self.assertEqual(data["core_pairs"], len(catalog["destinations"]), city)
            self.assertEqual(sum(data["evidence"].values()), data["pairs"], city)
        # Compare the batched projection against the actual nested display
        # resolver for representative new origins, including the alias.
        lookup = {(r["base_id"], r["destination_id"]): r for r in report["pairs"]}
        for base, dest in (("lille", "strasbourg"), ("offenburg", "strasbourg"),
                           ("luxembourg_city", "luxembourg")):
            row = lookup[(base, dest)]
            actual = route_for(routes, base, dest)
            self.assertEqual(row["primary_minutes"], actual["train_minutes_one_way"])
            reference = planning_route_reference(base, dest)
            self.assertEqual(row["category"], reference["category"])
            if row["evidence"] == "qualified_rail":
                self.assertTrue(reference["planning_usable"])
                self.assertEqual(row["reference_minutes"], reference["minutes"])
            if row["evidence"] == "qualified_integral":
                self.assertEqual(row["reference_minutes"], reference["integral_option"]["duration_min"])
        self.assertEqual((catalog, routes), before)
        print("LOG01A_TOTALS", json.dumps(totals, sort_keys=True))
        for base, data in report["by_base"].items():
            print("LOG01A_BASE", base, json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
