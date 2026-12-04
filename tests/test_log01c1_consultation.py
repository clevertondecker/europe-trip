"""LOG01C1: consultation consumers, not changes to the primary route contract."""
import json
import unittest
from collections import Counter
from copy import deepcopy
from time import perf_counter

from attractions_model import (load_attractions, load_base_routes, route_for, package_cost,
    consultation_places_for_base, consultation_matches, route_consultation)
from base_change_model import planning_route_reference, planning_route_references
from outing_guide_model import build_outing_guide
from travel_advisor import assess_plan
from trip_plan_model import BASES, new_plan
from tools.log01a_logistics_audit import build_audit


class ConsultationTests(unittest.TestCase):
    def test_all_core_consumers_and_legacy_conservation(self):
        catalog, routes = load_attractions(), load_base_routes()
        before = deepcopy((catalog, routes))
        audit = build_audit(catalog=catalog, routes=routes)
        baseline = {(r["base_id"], r["destination_id"]): r for r in audit["pairs"]
                    if r["scope"] == "core"}
        counts = Counter()
        start = perf_counter()
        attractions = {d["id"]: next(a["id"] for a in catalog["attractions"]
                        if a["destination_id"] == d["id"]) for d in catalog["destinations"]}
        for base in sorted(BASES):
            items = consultation_places_for_base(catalog, routes, base)
            plan = new_plan()
            plan["base_city"] = base
            plan["packages"] = {d: [a] for d, a in attractions.items()}
            saved = deepcopy(plan)
            risks = assess_plan(plan, catalog, routes)
            risks_by_dest = {}
            for risk in risks:
                risks_by_dest.setdefault(risk["affected"], set()).add(risk["code"])
            for item in items:
                dest, route, view = item["destination"]["id"], item["route"], item["consultation"]
                old = baseline[(base, dest)]
                with self.subTest(base=base, dest=dest):
                    self.assertEqual(route["train_minutes_one_way"], old["primary_minutes"])
                    self.assertFalse(view["valid_for_2027"])
                    self.assertTrue(consultation_matches(view))
                    guide = build_outing_guide(plan, catalog, routes, dest, [attractions[dest]])
                    self.assertEqual(guide["consultation"], view)
                    self.assertEqual(guide["train_minutes_one_way"], route["train_minutes_one_way"])
                    self.assertEqual(guide["fare_eur_person_oneway"], route["fare_eur_person_oneway"])
                    self.assertFalse(guide["quote_complete_for_2027"])
                    if route["train_minutes_one_way"] is None:
                        self.assertIsNone(guide["roundtrip_train_minutes_station_only"])
                    qualified = view["qualified_duration"]
                    if old["qualified_without_primary_time"]:
                        self.assertIsNotNone(qualified)
                        self.assertEqual(qualified["minutes"], old["reference_minutes"])
                        counts[qualified["reference_type"]] += 1
                        self.assertTrue(consultation_matches(view, access=qualified["reference_type"]))
                        self.assertFalse(consultation_matches(view, access=qualified["reference_type"],
                                                             max_minutes=qualified["minutes"]-1))
                        self.assertNotIn("ROUTE_UNKNOWN", risks_by_dest.get(dest, set()))
                        self.assertIn("ROUTE_REFERENCE", risks_by_dest.get(dest, set()))
                        self.assertIn("RETURN_UNVERIFIED", risks_by_dest.get(dest, set()))
                        counts["guide"] += 1
                        counts["advisor"] += 1
                        if not old["nested_reference_attached"]:
                            counts["recovered_legacy"] += 1
                    if old["evidence"] == "disputed":
                        self.assertIsNone(qualified)
                        self.assertFalse(consultation_matches(view, access="rail_time"))
                        self.assertFalse(consultation_matches(view, access="integral"))
                    if view["category"] == "integral":
                        self.assertFalse(consultation_matches(view, access="rail_time"))
                    if view["category"] == "local":
                        self.assertIsNone(qualified)
                        self.assertIsNone(view["primary_minutes"])
            self.assertEqual(plan, saved)
        self.assertEqual((catalog,routes), before)
        self.assertEqual(len(routes["routes"]), 72)
        self.assertEqual(counts["rail_time"], 262)
        self.assertEqual(counts["integral"], 83)
        self.assertEqual(counts["recovered_legacy"], 42)
        self.assertEqual(counts["guide"], 345)
        self.assertEqual(counts["advisor"], 345)
        self.assertEqual(audit["totals"]["comparison_projection_difference_pairs"], 0)
        print("LOG01C1_CONSUMPTION", json.dumps({**counts,"pairs":len(baseline),
              "elapsed_seconds":perf_counter()-start},sort_keys=True))

    def test_aliases_and_direction_and_integral_filters(self):
        for base, duration in {"angers":307,"annecy":442,"le_mans":243,"rennes":303}.items():
            batch = planning_route_references(base,["luxembourg","luxembourg_city"])
            self.assertEqual(batch["luxembourg"],batch["luxembourg_city"])
            self.assertEqual(batch["luxembourg"],planning_route_reference(base,"luxembourg"))
            self.assertIsNot(batch["luxembourg"],batch["luxembourg_city"])
            view=route_consultation({"base_id":base,"destination_id":"luxembourg"},
                                    reference=batch["luxembourg"])
            self.assertEqual(view["qualified_duration"]["minutes"],duration)
            self.assertTrue(consultation_matches(view,access="integral"))
            self.assertFalse(consultation_matches(view,access="rail_time"))
        self.assertEqual(planning_route_references("luxembourg_city",["luxembourg"])["luxembourg"]["category"],"local")

    def test_invalid_duration_and_disputed_legacy_are_not_qualified(self):
        route={"base_id":"a","destination_id":"b","train_minutes_one_way":60}
        for bad in (True,0,-1,1.5,"60",None):
            view=route_consultation(route,reference={"selected_duration":{
                "minutes":bad,"reference_type":"rail_time","qualified":True}})
            self.assertIsNone(view["qualified_duration"])
            self.assertEqual(view["primary_minutes"],60)
            self.assertFalse(consultation_matches(view,access="rail_time"))
        view=route_consultation(route,reference={"selected_duration":{
            "minutes":80,"reference_type":"rail_time","qualified":False}})
        self.assertEqual(view["category"],"disputed")
        self.assertFalse(consultation_matches(view,access="rail_time"))
        self.assertTrue(consultation_matches(view,access="pending"))


if __name__=="__main__":
    unittest.main()
