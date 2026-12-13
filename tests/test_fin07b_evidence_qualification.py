"""FIN07B: public evidence, reproducible coverage, and non-adoption."""
from copy import deepcopy
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import unittest

from data_model import load_data
from italy_financial_projection import researched_italy_estimate, select_lodging
from italy_housing_model import load_italy_housing, validate_italy_housing
from italy_honeymoon_model import load_honeymoon
from route_budget_model import grounded_itinerary_projection
from stay_financial_projection import researched_stay_estimate
from tests.test_fin07a_consumer_projection import fixture
from tests.test_fin07a_italy_projection import plan_for


class EvidenceQualificationTests(unittest.TestCase):
    def test_fin08_recheck_redirect_does_not_promote_stale_2027_rate(self):
        from italy_housing_model import load_italy_housing, stay_reference
        prop = next(p for p in load_italy_housing()["properties"] if p["id"] == "mamma_rosa")
        offer = prop["offers"][0]
        self.assertTrue(prop["private_bath"])
        self.assertEqual(offer["status"], "candidate_only")
        self.assertIsNone(offer["nightly_eur_min"])
        self.assertFalse(stay_reference(prop, offer, 4, checkin="2027-09-15")["eligible_reference"])

    def test_indicative_table_is_documented_but_not_automatically_selected(self):
        housing = load_italy_housing()
        prop = next(p for p in housing["properties"] if p["id"] == "quodlibet_rome")
        offer = next(o for o in prop["offers"] if o["id"].endswith("_high"))
        self.assertEqual(offer["nightly_eur_min"], 255)
        self.assertEqual(offer["period_start"], "2027-09-09")
        self.assertFalse(offer["availability_confirmed"])
        choice, reason = select_lodging(housing, "rome", date(2027, 9, 9), 4)
        self.assertEqual(choice[1]["id"], "eden_cusmano_double")
        self.assertIn(offer["id"], reason)
        choice, reason = select_lodging(housing, "rome", date(2027, 9, 15), 4)
        self.assertIsNone(choice)
        self.assertIn(offer["id"], reason)
        bad = deepcopy(housing)
        candidate = next(p for p in bad["properties"] if p["id"] == "quodlibet_rome")
        candidate["offers"][0]["period_end"] = None
        with self.assertRaises(ValueError):
            validate_italy_housing(bad)

    def test_comfort_profile_selects_documented_service_not_cheapest(self):
        from italy_financial_projection import select_honeymoon_lodging
        housing=load_italy_housing()
        for city,day,nights,variant,expected in (
            ("rome",9,4,"balanced","quodlibet_rome_double_high"),
            ("maiori",13,5,"balanced","pensione_reale_double"),
            ("maiori",13,5,"experience","pensione_reale_sea"),
            ("salerno",13,5,"balanced","salerno_centro_ensuite"),
            ("salerno",13,5,"experience","salerno_centro_terrace")):
            with self.subTest(city=city,variant=variant):
                choice,reason=select_honeymoon_lodging(housing,city,date(2027,9,day),nights,variant)
                self.assertEqual(choice[1]["id"],expected)
                self.assertIn("planejamento",reason)
                self.assertFalse(choice[1]["availability_confirmed"])
        choice,reason=select_honeymoon_lodging(housing,"minori",date(2027,9,13),5,"balanced")
        self.assertEqual(choice[1]["id"],"europa_double")
        self.assertIn("não documentada",reason)
        villa=next(p for p in housing["properties"] if p["id"]=="villa_maria_minori")
        self.assertIsNone(villa["private_bath"])
        self.assertEqual(villa["offers"][0]["nightly_eur_min"],130)
        self.assertEqual(villa["offers"][0]["status"],"published_2027_season")

    def test_balanced_honeymoon_meal_basket_and_duration(self):
        housing = load_italy_housing()
        profile = next(p for p in housing["food_profiles"] if p["id"] == "balanced")
        self.assertEqual(profile["breakfast_per_couple"], 2 * 10)
        self.assertEqual(profile["lunch_per_couple"], 2 * 16 + 3 + 2 * 2)
        special = 13 + 2 * 22 + 2 * 7 + 3 + 2 * 2 + 29
        simple = 2 * 12 + 3 + 2 * 2.5 + 2 * 3.5
        traditional = 2 * 20 + 3 + 2 * 2.5 + 7 + 2 * 6.5
        expected_dinner = Decimal("0.30") * Decimal(str(simple)) + Decimal("0.45") * Decimal(str(traditional)) + Decimal("0.25") * Decimal(special)
        self.assertEqual(Decimal(str(profile["dinner_per_couple"])), expected_dinner)
        self.assertEqual(profile["snacks_drinks_per_couple"], 2 * 3.5 + 2 * 3.5)
        for days in (10, 12, 15):
            with self.subTest(days=days):
                plan = plan_for(days, coast="minori", rome=4)
                result = researched_italy_estimate(plan, 6.3)["components"]
                # Four included breakfasts in the chosen Rome reference.
                self.assertEqual(Decimal(str(result["food"]["amount_brl"])),
                                 ((Decimal("142.05") * days - 80) * Decimal("6.3")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
                self.assertTrue(any("Da Massi" in row["conditions"]
                                    for row in result["food"]["provenance"]))
                self.assertEqual(result["lodging"]["coverage"], "partial")
        bad = deepcopy(housing)
        next(p for p in bad["food_profiles"] if p["id"] == "balanced")["basis_notes"] = {}
        with self.assertRaises(ValueError):
            validate_italy_housing(bad)

    def test_italy_contingency_is_separate_and_reconciled_once(self):
        from unified_budget import italy_contingency, normalize_italy_estimate
        from route_budget_model import current_itinerary_projection
        from financial_dashboard_model import dashboard_projection
        plan=fixture()
        data=load_data()
        estimate=researched_italy_estimate(plan,6.3)
        base,margin,pct=italy_contingency(estimate)
        self.assertEqual(pct,20)
        self.assertEqual(margin,(base*Decimal("0.20")).quantize(Decimal("0.01")))
        before=deepcopy(estimate)
        report=current_itinerary_projection(data,False,plan,italy_estimate=estimate)
        no_margin={**estimate,"contingency_pct":0}
        reference=current_itinerary_projection(data,False,plan,italy_estimate=no_margin)
        rows=[r for r in report["rows"] if r["key"]=="italy_contingency"]
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["amount_brl"],margin)
        self.assertEqual(rows[0]["evidence_kind"],"provision")
        self.assertEqual(report["partial_total_brl"]-reference["partial_total_brl"],margin)
        self.assertEqual(report["reserve_brl"],reference["reserve_brl"])
        self.assertEqual(report["italy_estimate_coverage"],reference["italy_estimate_coverage"])
        self.assertEqual(estimate,before)
        self.assertEqual(dashboard_projection(report)["by_key"]["italy"]["amount_brl"],base+margin)
        self.assertTrue(any(r["amount_brl"] is None for r in report["rows"] if r.get("category")=="italy"))
        for invalid in (True,-1,101,20.5):
            with self.assertRaises(ValueError):
                normalize_italy_estimate({**estimate,"contingency_pct":invalid})

    def test_regular_intercity_replaces_promotional_floor_once(self):
        from italy_honeymoon_model import flexible_proposal_snapshot
        from unified_budget import italy_contingency
        for variant,reference_id,expected in (
                ("balanced","rome_salerno_ic_second",Decimal("384.30")),
                ("experience","rome_salerno_ic_first",Decimal("522.90"))):
            with self.subTest(variant=variant):
                plan=plan_for(coast="minori")
                plan["italy_proposal"]=flexible_proposal_snapshot(
                    load_honeymoon(),variant,rome_nights=4,coast_nights=5,
                    naples_nights=0,coast_base="minori",reset_editorial=True)
                estimate=researched_italy_estimate(plan,6.3)
                rows=estimate["components"]["intercity"]["provenance"]
                self.assertNotIn("rome_salerno",{row["reference_id"] for row in rows})
                matched=[row for row in rows if row["reference_id"]==reference_id]
                self.assertEqual(len(matched),1)
                self.assertEqual(Decimal(str(matched[0]["amount_brl"])),expected)
                self.assertEqual(estimate["components"]["intercity"]["coverage"],"partial")

    def test_only_unconditional_selected_admission_is_quantified(self):
        plan = plan_for(coast="minori")
        plan["flexible_visits"] = [
            {"destination_id": "italy_amalfi", "stage": "Itália",
             "attractions": ["italy_amalfi__4"], "period": "Durante a Costa Amalfitana"},
            {"destination_id": "italy_minori", "stage": "Itália",
             "attractions": ["italy_minori__3"], "period": "Durante a Costa Amalfitana"},
            {"destination_id": "italy_rome", "stage": "Itália",
             "attractions": ["italy_rome__7"], "period": "Durante Roma"},
        ]
        before = deepcopy(plan)
        result = researched_italy_estimate(plan, 6.3)["components"]["attractions"]
        self.assertEqual(Decimal(str(result["amount_brl"])), Decimal("56.70"))
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual({r["reference_id"] for r in result["provenance"]}, {"italy_amalfi__4"})
        self.assertEqual(plan, before)
        self.assertFalse(any(x["valid_for_2027"] for x in load_honeymoon()["prices"]))

    def test_french_meals_use_local_prices_and_preserve_dated_away_day(self):
        from trip_plan_model import new_plan
        for city,price in (("selestat","19.90"),("saverne","19.50")):
            with self.subTest(city=city):
                plan=new_plan(base=city)
                original=deepcopy(plan)
                a=researched_stay_estimate(plan,6.3,7.1)
                self.assertEqual(a["components"]["dining"]["coverage"],"partial")
                refs=a["components"]["dining"]["provenance"]
                from stay_financial_projection import french_food_quantities
                _, rates = french_food_quantities(plan)
                local = [x for x in refs if x["reference_id"].startswith("fin09a:dinner:")]
                self.assertTrue(local)
                self.assertTrue(all(Decimal(str(x["unit_amount"])) == Decimal(price) for x in local))
                self.assertAlmostEqual(sum(x["quantity"] for x in local), float(2 * rates["dinner"]))
                self.assertTrue(all("Referência local" in x["conditions"] for x in local))
                self.assertTrue(all("não reserva ou serviço confirmado" in x["conditions"] for x in refs))
                self.assertEqual(sum(Decimal(str(x["amount_brl"])) for x in refs),
                                 Decimal(str(a["components"]["dining"]["amount_brl"])))
                changed={**plan,"assignments":{"2027-09-25":"paris"}}
                b=researched_stay_estimate(changed,6.3,7.1)
                # A dated outing does not currently contain an automatic meal;
                # preserve routine consumption until FIN09B prices the difference.
                self.assertEqual(a["components"]["dining"],b["components"]["dining"])
                self.assertIn("2027-09-25",b["scope"]["away_days"])
                self.assertEqual(a["components"]["groceries"],b["components"]["groceries"])
                self.assertEqual(plan,original)
                self.assertNotIn("dining",a["historical_fallback"])

    def test_public_coverage_report_reconciles_and_is_target_independent(self):
        plan = fixture()
        data = load_data()
        before = deepcopy((plan, data))
        italy = researched_italy_estimate(plan, 6.3)
        stay = researched_stay_estimate(plan, 6.3, 7.1)
        report = grounded_itinerary_projection(data, False, plan, target=70000)
        self.assertTrue(report["available"], report["pending"])
        self.assertEqual(report["partial_total_brl"],
                         sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None))
        self.assertEqual(report["partial_total_brl"],
                         grounded_itinerary_projection(data, False, plan, target=100000)["partial_total_brl"])
        self.assertIsNone(report["partial_difference_to_target_brl"])
        self.assertEqual((plan, data), before)
        def coverage(components):
            eligible = {k: v for k, v in components.items() if v["coverage"] != "not_applicable"}
            return {"applicable": len(eligible),
                    "quantified": sum(v["amount_brl"] is not None for v in eligible.values()),
                    "states": {k: v["coverage"] for k, v in components.items()}}
        print("FIN07B_PUBLIC_COVERAGE", {
            "base": plan["base_city"], "days": plan["total_days"],
            "subtotal_brl": str(report["partial_total_brl"]),
            "deposit_brl": str(report["deposit_brl"]),
            "italy": coverage(italy["components"]),
            "stay": coverage(stay["components"]),
            "outings": report["outing_estimate_coverage"],
            "unknown_rows": [r["key"] for r in report["rows"] if r["amount_brl"] is None],
        })
