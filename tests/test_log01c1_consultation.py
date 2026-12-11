"""LOG01C1: consultation consumers, not changes to the primary route contract."""
import json
import unittest
from collections import Counter
from copy import deepcopy
from time import perf_counter

from attractions_model import (load_attractions, load_base_routes, route_for, package_cost,
    places_for_base, consultation_places_for_base, consultation_matches, route_consultation,
    consultation_headline, consultation_metric, consultation_duration_label)
from advisor_presentation import present_risks
from advisor_finance import advisor_projection
from data_model import load_data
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
        timings = Counter()
        trip = load_data()
        start = perf_counter()
        attractions = {d["id"]: next(a["id"] for a in catalog["attractions"]
                        if a["destination_id"] == d["id"]) for d in catalog["destinations"]}
        for base in sorted(BASES):
            tick = perf_counter()
            legacy_items = places_for_base(catalog, routes, base)
            timings["legacy_places_seconds"] += perf_counter()-tick
            tick = perf_counter()
            items = consultation_places_for_base(catalog, routes, base)
            timings["consultation_places_seconds"] += perf_counter()-tick
            self.assertEqual([i["route"] for i in legacy_items],[i["route"] for i in items])
            plan = new_plan()
            plan["base_city"] = base
            plan["packages"] = {d: [a] for d, a in attractions.items()}
            saved = deepcopy(plan)
            tick = perf_counter()
            risks = assess_plan(plan, catalog, routes)
            timings["advisor_seconds"] += perf_counter()-tick
            cards = {card["id"]:card for card in present_risks(risks)}
            refs = {i["destination"]["id"]:i["consultation"]["reference"] for i in items}
            ids = list(attractions.values())
            old_cost = package_cost(catalog, routes, base, ids)
            new_cost = package_cost(catalog, routes, base, ids, reference_resolver=lambda b,d:refs[d])
            self.assertEqual(old_cost,new_cost)
            self.assertEqual(advisor_projection(trip,False,plan,old_cost,6.3,7.1),
                             advisor_projection(trip,False,plan,new_cost,6.3,7.1))
            counts["financial_projections_equal"] += 1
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
                    tick = perf_counter()
                    guide = build_outing_guide(plan, catalog, routes, dest, [attractions[dest]])
                    timings["guide_seconds"] += perf_counter()-tick
                    self.assertEqual(guide["consultation"], view)
                    costs = package_cost(catalog,routes,base,[attractions[dest]])
                    self.assertEqual(guide["known_cost"],costs["known_by_currency"])
                    self.assertEqual(guide["cost_missing"],costs["missing"])
                    self.assertEqual(guide["breakdown"],costs["breakdown"])
                    self.assertEqual(guide["conditional"],costs["conditional"])
                    counts["guide_finance_equal"] += 1
                    self.assertEqual(guide["train_minutes_one_way"], route["train_minutes_one_way"])
                    self.assertEqual(guide["fare_eur_person_oneway"], route["fare_eur_person_oneway"])
                    self.assertFalse(guide["quote_complete_for_2027"])
                    if route["train_minutes_one_way"] is None:
                        self.assertIsNone(guide["roundtrip_train_minutes_station_only"])
                    qualified = view["qualified_duration"]
                    self.assertEqual(view["selected_duration"],old["selected_duration"])
                    if qualified:
                        self.assertEqual(consultation_metric(view)[1], f"{qualified['minutes']} min")
                        self.assertIn(f"{qualified['minutes']} min", consultation_headline(view))
                        self.assertTrue(consultation_matches(view,access=qualified["reference_type"],
                                                             max_minutes=qualified["minutes"]))
                        self.assertEqual(cards["ROUTE_REFERENCE:"+dest]["source"],qualified["source_url"])
                        self.assertIn(consultation_duration_label(view),cards["ROUTE_REFERENCE:"+dest]["summary"])
                        if qualified["minutes"]>150:
                            self.assertIn(consultation_duration_label(view),cards["LONG_TRAVEL:"+dest]["summary"])
                        elif qualified["minutes"]>60:
                            self.assertIn(consultation_duration_label(view),cards["MODERATE_TRAVEL:"+dest]["summary"])
                    elif view["category"]=="disputed":
                        self.assertEqual(consultation_metric(view)[1],"Em revisão")
                        self.assertNotIn(" min",consultation_headline(view))
                        self.assertEqual(cards["ROUTE_DISPUTED:"+dest]["confidence"],"parcial")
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
        # DATA50B2: Esch–Colmar/Basel/Freiburg switch integral to rail; Interlaken adds one.
        # Obernai and Belfort are outside the 18 core destinations.
        # Namur–Basel replaces integral; Namur–Interlaken adds core overnight.
        # Arlon–Interlaken adds one core overnight; Obernai/Belfort supplemental.
        # Liège–Interlaken adds one core overnight; Belfort/Obernai supplemental.
        # Trier–Colmar replaces one core integral option; other two supplemental.
        # DATA53: eight new core overnight references; five have no nested
        # reference in the historical primary route matrix (Metz/Mulhouse/Strasbourg).
        # DATA54: twenty-four new core qualified rail references; compare live consumers
        # against the independent logistics audit as well as the historical floor.
        self.assertGreaterEqual(counts["rail_time"], 316)  # DATA54 historical floor
        self.assertEqual(counts["rail_time"], audit["totals"]["core_qualified_rail_without_primary_time"])
        # DATA55: two bus-last Vianden samples qualify as integral, never rail.
        self.assertEqual(counts["integral"], audit["totals"]["core_qualified_integral_without_primary_time"])
        self.assertGreaterEqual(counts["integral"], 80)  # DATA55 historical floor
        # DATA50B1A also qualifies Nancy–Interlaken (no legacy nested reference).
        self.assertEqual(counts["recovered_legacy"],
                         audit["totals"]["core_qualified_without_primary_time"] -
                         audit["totals"]["core_qualified_without_primary_time_with_nested_reference"])
        self.assertGreaterEqual(counts["recovered_legacy"], 49)
        self.assertEqual(counts["guide"], audit["totals"]["core_qualified_without_primary_time"])
        self.assertEqual(counts["advisor"], counts["guide"])
        self.assertEqual(audit["totals"]["comparison_projection_difference_pairs"], 0)
        self.assertEqual(counts["financial_projections_equal"],34)
        self.assertEqual(counts["guide_finance_equal"],612)
        print("LOG01C1_CONSUMPTION", json.dumps({**counts,"pairs":len(baseline),
              "elapsed_seconds":perf_counter()-start, "consumer_timings_seconds":dict(timings)},sort_keys=True))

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
        self.assertEqual(consultation_metric(view)[1],"Em revisão")
        self.assertNotIn("80 min",consultation_headline(view))
        self.assertIn("80 min",consultation_duration_label(view))

    def test_scope_and_advisor_presentation(self):
        rail={"minutes":85,"reference_type":"rail_time","qualified":True,
              "scope":"city_level_ambiguous","comparability":"indicative_only_not_station_comparable"}
        route={"base_id":"a","destination_id":"b","train_minutes_one_way":120}
        view=route_consultation(route,reference={"selected_duration":rail})
        self.assertIn("não comparável como mínimo entre estações",consultation_headline(view))
        self.assertIn("85 min",consultation_headline(view))
        self.assertNotIn("120 min",consultation_headline(view))
        self.assertEqual(consultation_metric(view),("Trem de ida","85 min"))
        self.assertTrue(consultation_matches(view,access="rail_time",max_minutes=90))
        integral={**rail,"reference_type":"integral","mode":"bus","minutes":307}
        view=route_consultation(route,reference={"selected_duration":integral})
        msg=consultation_duration_label(view)
        self.assertIn("ônibus",msg)
        self.assertIn("não comparável como mínimo ferroviário",msg)
        risk={"code":"LONG_TRAVEL","affected":"b","severity":"WARNING",
              "message":msg,"source":"https://example.org","resolution":"Revisar pernoite"}
        card=present_risks([risk])[0]
        self.assertEqual(card["summary"],msg)
        self.assertNotIn("tempo conhecido no trem",card["summary"])
        self.assertEqual(card["confidence"],"parcial")


if __name__=="__main__":
    unittest.main()
