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
        # Local cells intentionally omit comparability. Preserve the same
        # unknown sentinel as the production planning reference.
        self.assertEqual(local["comparability"], "unknown")
        self.assertIsNone(local["primary_minutes"])
        self.assertFalse(local["return_verified_in_primary"])
        self.assertIsNone(local["reference_minutes"])
        self.assertFalse(local["local_identity_mismatch"])
        with patch("tools.log01a_logistics_audit.select_integral_option",
                   return_value=("rec06_nonrail", {"duration_min": 42, "source_url": "https://example.org/bus"})):
            other = audit_pair("a", "b", {"category": "no_time"}, scope="core", route=route)
        self.assertEqual(other["evidence"], "qualified_integral")
        self.assertEqual(other["reference_minutes"], 42)
        self.assertIsNone(other["primary_minutes"])
        self.assertTrue(other["qualified_without_primary_time"])
        self.assertFalse(other["consumer_gaps"]["discovery_documented_time_filter"])
        self.assertFalse(other["consumer_gaps"]["recommender_verified_time_filter"])
        self.assertFalse(other["consumer_gaps"]["smart_calendar_time_gate"])
        self.assertTrue(other["consumer_gaps"]["integral_reference_presentation_opportunity"])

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

    def test_same_duration_different_source_date_and_scope(self):
        raw = {"source_url": "https://example.org/historical", "source_date": "2026-10-01"}
        cell = {"category": "historical", "display_min": 85,
                "display_basis": "legacy_historical", "source_url": "https://example.org/overlay",
                "checked_at": "2026-11-01"}
        route = {"mode": "rail_candidate", "train_minutes_one_way": 85,
                 "source_url": "https://example.org/other", "retrieved_at": "2026-09-01",
                 "minutes_scope": "station_to_station"}
        row = audit_pair("a", "b", cell, scope="core", route=route, raw=raw)
        self.assertEqual(row["reference_source"], raw["source_url"])
        self.assertEqual(row["reference_basis"], raw["source_date"])
        self.assertEqual(row["reference_display_source"], cell["source_url"])
        self.assertFalse(row["qualified_time_differs_from_primary"])
        self.assertTrue(row["primary_source_differs"])
        self.assertTrue(row["primary_date_differs"])
        indicative = {**cell, "category": "reference_only", "display_basis": "gap_reference",
                      "comparability": "indicative_only_not_station_comparable"}
        row = audit_pair("a", "b", indicative, scope="core", route=route, raw=raw,
                         comparison_cell=cell)
        self.assertTrue(row["primary_scope_needs_review"])
        self.assertTrue(row["comparison_projection_differs"])
        self.assertEqual(row["reference_basis"], cell["checked_at"])
        no_date = {k: v for k, v in indicative.items() if k != "checked_at"}
        self.assertIsNone(audit_pair("a", "b", no_date, scope="core", route=route,
                                     raw=raw)["reference_basis"])

    def test_live_all_bases_and_pair_conservation(self):
        catalog, routes = load_attractions(), load_base_routes()
        before = deepcopy((catalog, routes))
        report = build_audit(catalog=catalog, routes=routes)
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
        # All Luxembourg aliases, every integral option and every actual
        # comparison-vs-planning difference, plus representative ordinary,
        # disputed and composed-service pairs. Use the production resolver
        # as an independent oracle, not an assertion on the injected payload.
        lookup = {(r["base_id"], r["destination_id"]): r for r in report["pairs"]}
        sample = {("lille", "strasbourg"), ("offenburg", "strasbourg"),
                  ("luxembourg_city", "interlaken"), ("luxembourg_city", "obernai"),
                  ("luxembourg_city", "belfort")}
        sample.update(key for key, row in lookup.items()
                      if "luxembourg_city" == key[0] or "luxembourg" == key[1]
                      or row["evidence"] == "qualified_integral"
                      or row["comparison_projection_differs"])
        for evidence in ("disputed", "unresolved", "qualified_rail"):
            sample.update([key for key, row in lookup.items()
                           if row["evidence"] == evidence][:5])
        for base, dest in sorted(sample):
            with self.subTest(base=base, dest=dest):
                row = lookup[(base, dest)]
                reference = planning_route_reference(base, dest)
                self.assertEqual(row["category"], reference["category"])
                self.assertEqual(row["status"], reference["status"])
                if reference["selected_duration"] is not None:
                    self.assertEqual(row["reference_source"], reference["source"])
                    self.assertEqual(row["reference_basis"], reference["basis"])
                else:
                    self.assertEqual(row["reference_display_source"], reference["source"])
                    self.assertEqual(row["reference_display_basis"], reference["basis"])
                self.assertEqual(row["comparability"], reference["comparability"])
                self.assertFalse(reference["valid_for_2027"])
                if row["scope"] == "core":
                    actual = route_for(routes, base, dest)
                    self.assertEqual(row["primary_minutes"], actual["train_minutes_one_way"])
                    self.assertEqual(row["nested_reference_attached"],
                                     actual.get("planning_reference") is not None)
                if row["evidence"] == "qualified_rail":
                    self.assertTrue(reference["planning_usable"])
                    self.assertEqual(row["reference_minutes"], reference["minutes"])
                elif row["evidence"] == "qualified_integral":
                    self.assertEqual(row["reference_minutes"], reference["integral_option"]["duration_min"])
        self.assertEqual(totals["core_qualified_without_primary_time"],
                         totals["core_qualified_rail_without_primary_time"]
                         + totals["core_qualified_integral_without_primary_time"])
        self.assertEqual((catalog, routes), before)
        print("LOG01A_TOTALS", json.dumps(totals, sort_keys=True))
        for base, data in report["by_base"].items():
            print("LOG01A_BASE", base, json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
