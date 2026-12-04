"""LOG01B: actual production consumers, not injected resolvers."""
from copy import deepcopy
import json
from time import perf_counter
import unittest

from attractions_model import load_base_routes, route_for
from base_change_model import known_route, planning_route_reference
from rail_pair_projection_model import selected_duration
from rail_reference_projection_model import decorate_comparison
from rec06_base_research_model import current_projection_options
from rec10_recommendation_policy import select_integral_option
from rec11_evidence_model import classify_evidence, selected_provenance
from base_recommendation_evidence_model import build_recommendation_matrix
from base_recommendation_model import evaluate_matrix
from ux502_destination_interests_model import empty_interests, set_interest
from tools.log01a_logistics_audit import build_audit, audit_pair
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import BASES
from ux503_destination_base_comparison_model import build_destination_matrix
from ux97_comparison_visual_ui import _cell_html


FOUR = {"angers": 307, "annecy": 442, "le_mans": 243, "rennes": 303}


class SharedResolutionTests(unittest.TestCase):
    def test_precedence_and_duration_provenance(self):
        old = {"minimum_oneway_min": 42, "source_url": "https://example.org/old",
               "evidence_date": "2026-11-10", "source_dataset": "old",
               "origin_station": "A", "destination_station": "B",
               "observation_type": "operator_minimum"}
        row = {"source_url": old["source_url"], "source_date": old["evidence_date"],
               "source_dataset": "old", "observations": [old]}
        extra = {"mode": "multimodal", "kind": "secondary_complete_option",
                 "duration_kind": "published_option_duration", "duration_min": 99,
                 "source_url": "https://example.org/integral", "checked_at": "2026-12-01",
                 "origin_station": "C", "destination_station": "D", "notes": "Example"}
        cell = {"category": "historical", "display_basis": "legacy_historical",
                "display_min": 42, "source_url": "https://example.org/recheck",
                "checked_at": "2026-12-01", "rec06_reference": extra}
        before = deepcopy((cell, row))
        self.assertIsNone(select_integral_option(cell))
        ref = selected_duration(cell, row)
        self.assertEqual((ref["minutes"], ref["source_url"], ref["checked_at"],
                          ref["origin_station"], ref["destination_station"]),
                         (42, old["source_url"], old["evidence_date"], "A", "B"))
        self.assertTrue(ref["qualified"])
        self.assertEqual(ref["reference_type"], "rail_time")
        # Historical source kind must not be borrowed from an attached recheck.
        live = {**cell, "selected_duration": ref, "source_kind": "secondary_recheck"}
        q = {"local_ids": [], "rail_ids": ["b"], "integral_other_minutes": {}}
        selected = selected_provenance(live, q, "b")
        self.assertEqual(selected["kind"], "operator_minimum")
        self.assertEqual(selected["source_url"], old["source_url"])
        audit = audit_pair("a", "b", live, scope="discovery_only",
                           raw={"source_url": "https://example.org/wrong", "source_date": "2026-01-01"})
        self.assertEqual(audit["reference_source"], ref["source_url"])
        self.assertEqual(audit["reference_basis"], ref["checked_at"])
        self.assertEqual(audit["selected_duration"], ref)
        self.assertEqual((cell, row), before)
        disputed = {**cell, "status": "crosscheck_pending"}
        self.assertFalse(selected_duration(disputed, row)["qualified"])
        self.assertIsNone(select_integral_option(disputed))
        indicative = {**cell, "category": "reference_only", "display_basis": "gap_reference",
                      "source_url": "https://example.org/new", "gap_checked_at": "2026-12-02"}
        self.assertEqual(selected_duration(indicative, row)["source_url"], indicative["source_url"])
        self.assertIsNone(select_integral_option(indicative))
        gap = {**indicative, "gap_evidence_type": "official_route_minimum",
               "fastest_provenance": "snapshot_only_unreproduced"}
        self.assertEqual(selected_duration(gap, row)["duration_kind"], "official_route_minimum")
        rec06_rail = {**indicative, "display_basis": "rec06_rail_reference",
                      "rec06_reference": {"duration_kind": "composed_schedule_elapsed",
                                          "service_date": "2026-12-02"}}
        self.assertEqual(selected_duration(rec06_rail, row)["duration_kind"],
                         "composed_schedule_elapsed")
        for bad in (None, 0, True, -1, 1.5, "42"):
            self.assertIsNone(selected_duration({**cell, "display_min": bad}, row))
        integral = selected_duration({"category": "no_time", "display_min": None,
                                      "rec06_reference": extra}, row)
        self.assertEqual((integral["mode"], integral["minutes"], integral["source_url"],
                          integral["checked_at"], integral["origin_station"]),
                         ("multimodal", 99, extra["source_url"], extra["checked_at"], "C"))
        self.assertEqual(integral["reference_type"], "integral")
        self.assertEqual(integral["comparability"], "not_comparable_as_rail_minimum")
        self.assertIsNone(selected_duration({"category": "local", "rec06_reference": extra}, row))

    def test_integral_modality_is_not_a_rail_minimum(self):
        # A full review is not the unsynchronised segment corridor.
        review = {"accepted_for_display": True, "endpoint_status": "destination_explicit_in_option",
                  "duration_kind": "minimum", "duration_min": 331,
                  "source_url": "https://example.org/option", "notes": "Full option"}
        cell = {"category": "no_time", "display_min": None,
                "village_connection": {"mode": "rail", "full_journey_review": review}}
        selected = selected_duration(cell, {})
        self.assertEqual(selected["reference_type"], "integral")
        self.assertEqual(selected["mode"], "unknown")
        explicit = selected_duration({**cell, "village_connection": {
            **cell["village_connection"], "full_journey_review": {**review, "mode": "rail"}}}, {})
        self.assertEqual(explicit["mode"], "rail")
        self.assertEqual(explicit["reference_type"], "integral")
        self.assertNotIn("ux97-cell-time", _cell_html({**cell, "selected_duration": explicit}))
        actual = planning_route_reference("metz", "wengen")
        self.assertEqual(actual["selected_duration"]["reference_type"], "integral")
        self.assertEqual(actual["selected_duration"]["mode"], "unknown")
        self.assertEqual(actual["selected_duration"]["minutes"], 331)
        self.assertIsNone(actual["minutes"])
        self.assertFalse(actual["planning_usable"])
        bus = {"mode": "multimodal", "kind": "official_bus_timetable",
               "duration_kind": "service_duration", "duration_min": 42,
               "source_url": "https://example.org/bus", "origin_station": "A",
               "destination_station": "B", "notes": "Published bus"}
        bus_cell = {"category": "no_time", "display_min": None, "rec06_reference": bus}
        self.assertEqual(selected_duration(bus_cell, {})["mode"], "bus")
        pending = {**bus_cell, "rec06_reference": {**bus, "source_crosscheck": {"status": "pending"}},
                   "selected_duration": None}
        self.assertIsNone(selected_duration(pending, {}))
        html = _cell_html(pending)
        self.assertIn("Não qualificada", html)
        self.assertNotIn("42 min", html)
        self.assertNotIn("Conexão integral publicada", html)
        self.assertIn("Referência documental nos detalhes", html)

    def test_four_actual_luxembourg_pairs_and_legacy_contract(self):
        discovery = build_exploration_discovery()
        matrix = build_destination_matrix(list(FOUR), ["luxembourg"], discovery=discovery)
        cells = decorate_comparison(matrix, **current_projection_options())["cells"]
        routes = load_base_routes()
        before = deepcopy(routes)
        for base, duration in FOUR.items():
            with self.subTest(base=base):
                cell = cells[(base, "luxembourg")]
                ref = planning_route_reference(base, "luxembourg")
                self.assertEqual(ref, planning_route_reference(base, "luxembourg_city"))
                self.assertEqual(ref["selected_duration"], cell["selected_duration"])
                self.assertEqual(ref["integral_option"]["duration_min"], duration)
                self.assertEqual(ref["source"], ref["integral_option"]["source_url"])
                self.assertEqual(ref["basis"], "2026-12-01")
                self.assertIsNone(ref["minutes"])
                self.assertFalse(ref["planning_usable"])
                self.assertFalse(ref["valid_for_2027"])
                self.assertIn("Conexão integral publicada", _cell_html(cell))
                route = route_for(routes, base, "luxembourg")
                self.assertEqual(route["planning_reference"], ref)
                self.assertIsNone(route["train_minutes_one_way"])
                self.assertIsNone(route["fare_eur_person_oneway"])
                self.assertFalse(route["weekend_return_verified"])
                legacy = known_route(base, "luxembourg")
                self.assertIsNone(legacy["minutes"])
                self.assertIsNone(legacy["fare"])
        self.assertEqual(routes, before)
        self.assertEqual(len(routes["routes"]), 72)
        for route in routes["routes"]:
            self.assertEqual(route_for(routes, route["base_id"], route["destination_id"]), route)

    def test_actual_rec02_rec10_rec11_use_the_same_integral_options(self):
        discovery = build_exploration_discovery()
        wishes = set_interest(empty_interests(), "luxembourg", "must_visit", discovery)
        matrix = build_recommendation_matrix(wishes, ["luxembourg"], discovery=discovery,
                                             projection_options=current_projection_options())
        result = evaluate_matrix(matrix)
        candidates = {c["base_id"]: c for c in result["candidates"]}
        for base, duration in FOUR.items():
            with self.subTest(base=base):
                cell = matrix["evidence"]["cells"][(base, "luxembourg")]
                q = candidates[base]["qualification"]
                self.assertEqual(q["integral_other_minutes"]["luxembourg"], duration)
                self.assertNotIn("luxembourg", q["rail_ids"])
                diagnosis = classify_evidence(cell, q, "luxembourg")
                self.assertEqual(diagnosis["selected"]["minutes"], duration)
                self.assertEqual(diagnosis["selected"]["source_url"],
                                 planning_route_reference(base, "luxembourg")["source"])
                self.assertIn(diagnosis["level"], ("A", "B", "C"))

    def test_real_batch_and_unit_parity_and_baseline(self):
        start = perf_counter()
        baseline = build_audit(legacy_planning_keys=True)
        baseline_seconds = perf_counter() - start
        start = perf_counter()
        current = build_audit()
        current_seconds = perf_counter() - start
        self.assertEqual(baseline["scope"]["bases"], current["scope"]["bases"])
        self.assertEqual(baseline["scope"]["destinations"], current["scope"]["destinations"])
        self.assertEqual(baseline["totals"]["pairs"], current["totals"]["pairs"])
        differences = [r for r in baseline["pairs"] if r["comparison_projection_differs"]]
        for row in differences:
            print("LOG01B_BEFORE_DIFFERENCE", json.dumps(row, ensure_ascii=False, sort_keys=True))
        self.assertTrue(set((b, "luxembourg") for b in FOUR) <=
                        {(r["base_id"], r["destination_id"]) for r in differences})
        after = {(r["base_id"], r["destination_id"]): r for r in current["pairs"]}
        for b in FOUR:
            self.assertFalse(after[(b, "luxembourg")]["comparison_projection_differs"])
            self.assertEqual(after[(b, "luxembourg")]["evidence"], "qualified_integral")
        # All pairs use the real comparison and planning consumers.
        scope = current["scope"]
        discovery = build_exploration_discovery()
        start = perf_counter()
        matrix = build_destination_matrix(sorted(BASES), scope["destinations"], discovery=discovery)
        cells = decorate_comparison(matrix, **current_projection_options())["cells"]
        batch_seconds = perf_counter() - start
        start = perf_counter()
        for key, cell in cells.items():
            with self.subTest(pair=key):
                ref = planning_route_reference(*key)
                self.assertEqual(ref["selected_duration"], cell["selected_duration"])
                self.assertEqual(ref["category"], cell["category"])
                self.assertEqual(ref["status"], cell["status"])
                self.assertFalse(ref["valid_for_2027"])
        unit_seconds = perf_counter() - start
        print("LOG01B_BEFORE", json.dumps(baseline["totals"], sort_keys=True))
        print("LOG01B_AFTER", json.dumps(current["totals"], sort_keys=True))
        print("LOG01B_TIMING", json.dumps({"baseline_audit_seconds": baseline_seconds,
              "current_audit_seconds": current_seconds, "batch_seconds": batch_seconds,
              "unit_seconds": unit_seconds, "pairs": len(cells)}, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
