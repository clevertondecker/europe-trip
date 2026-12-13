"""FIN09D: partial planning envelope, never a second expense ledger."""
from copy import deepcopy
from decimal import Decimal
import unittest

from attractions_model import load_attractions
from data_model import load_data
from financial_dashboard_model import planning_reserve_summary, currency_sensitivity
from route_budget_model import grounded_itinerary_projection
from tests.test_fin08_reserve_replay import fixture
from ux48_weekend_groups_model import empty_groups, create_group

D=Decimal


class Fin09DReserveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load_data()
        cls.catalog=load_attractions()

    def project(self,plan,**kw):
        return grounded_itinerary_projection(self.data,False,plan,eur_fx=6.3,chf_fx=7.1,**kw)

    def assert_bridge(self,report,envelope):
        e=envelope
        self.assertEqual(e["ledger_total_brl"],report["partial_total_brl"])
        self.assertEqual(e["expenses_before_margins_brl"]+e["general_reserve_brl"]+
                         e["italy_margin_in_ledger_brl"],e["ledger_total_brl"])
        self.assertEqual(e["expenses_before_margins_brl"]+e["pending_outings_provision_brl"],e["likely_brl"])
        self.assertEqual(e["likely_brl"]+e["housing_upside_brl"]+e["italy_upside_brl"]+
                         e["outing_hotel_upside_brl"]+e["tax_allocation_risk_brl"],e["conservative_brl"])
        self.assertEqual(e["conservative_brl"]+e["general_reserve_brl"]+e["italy_margin_remaining_brl"],
                         e["recommended_brl"])
        self.assertEqual(e["italy_margin_remaining_brl"],max(D(0),e["italy_margin_in_ledger_brl"]-e["italy_upside_brl"]))
        self.assertFalse(e["complete"])

    def test_replay_and_hotel_range_only_delta(self):
        p={**fixture(),"vacation_days":30}
        for total,expected in ((45,"88974.90"),(50,"94870.97"),(65,"103457.34")):
            with self.subTest(total=total):
                plan={**p,"total_days":total}
                groups=create_group(empty_groups(plan),plan,self.catalog,name="Interlaken",
                    destinations=["interlaken"],start_date="2027-10-09",nights=1)
                for n in (0,1):
                    report=self.project(plan,groups=groups if n else None)
                    before=deepcopy((plan,report))
                    e=planning_reserve_summary(report,plan)
                    self.assertEqual(report["partial_total_brl"],D(expected)+D("1491.00")*n)
                    self.assertEqual(report["deposit_brl"],D("630.00"))
                    self.assert_bridge(report,e)
                    self.assertEqual(e["outing_hotel_upside_brl"],D("213.00")*n)
                    self.assertEqual(e["outing_hotel_downside_brl"],D("213.00")*n)
                    self.assertGreaterEqual(e["recommended_brl"],report["partial_total_brl"])
                    self.assertEqual((plan,report),before)
                    print("FIN09D_REPLAY",{"days":total,"hotel_nights":n,
                        **{k:str(e[k]) for k in ("ledger_total_brl","likely_brl","conservative_brl",
                            "recommended_brl","deposit_brl","pending_outings_provision_brl",
                            "outing_hotel_upside_brl","general_reserve_brl","italy_margin_remaining_brl")}})
        groups=create_group(empty_groups(p),p,self.catalog,name="Interlaken",
            destinations=["interlaken"],start_date="2027-10-09",nights=2)
        report=self.project(p,groups=groups)
        e=planning_reserve_summary(report,p)
        self.assertEqual(e["outing_hotel_upside_brl"],D("426.00"))
        self.assertGreaterEqual(e["currency_sensitivity"]["native_exposure"]["CHF"],D(420))
        base=self.project(p)
        self.assertEqual(e["currency_sensitivity"]["native_exposure"]["CHF"]-
                         planning_reserve_summary(base,p)["currency_sensitivity"]["native_exposure"]["CHF"],D(420))

    def test_explicit_range_is_alternative_not_additional_provision(self):
        p={**fixture(),"vacation_days":30}
        report=self.project(p)
        e=planning_reserve_summary(report,p)
        self.assertIsNone(e["explicit_outing_alternative"])
        changed={**report,"conditional_range_brl":(report["partial_total_brl"]+D(100),
                                                  report["partial_total_brl"]+D(200))}
        alt=planning_reserve_summary(changed,p)
        self.assertEqual(alt["recommended_brl"],e["recommended_brl"])
        self.assertEqual(alt["explicit_outing_alternative"]["recommended_brl"],
                         tuple(e["recommended_brl"]-e["pending_outings_provision_brl"]+D(n) for n in (100,200)))
        with self.assertRaises(ValueError):
            planning_reserve_summary({**changed,"conditional_range_brl":(D(0),D(1))},p)

    def test_currency_scope_and_manual_adopted_not_repriced(self):
        def row(key,value,origin,provenance=()):
            return {"key":key,"label":key,"amount_brl":D(value) if value is not None else None,
                    "decision_origin":origin,"provenance":provenance}
        def entry(cur,unit,qty,fx,value,**kw):
            return {"currency":cur,"unit_amount":unit,"quantity":qty,"fx":fx,"amount_brl":value,**kw}
        report={"italy_reference_days":10,"fx_eur":6.3,"fx_chf":7.1,"rows":[
            row("rent","630","automatic",[entry("EUR",100,1,6.3,630)]),
            row("dining","142","automatic",[entry("CHF",10,2,7.1,142)]),
            row("groceries","63","manual",[entry("EUR",10,1,6.3,63)]),
            row("transport","63","adopted",[entry("EUR",10,1,6.3,63)]),
            row("reference_0","500","automatic",[entry("BRL",500,1,1,500)]),
            row("excursions","126","automatic",[
                {"currency":"EUR","known_eur":10,"fx":6.3,"amount_brl":63,"decision_origin":"automatic"},
                {"currency":"EUR","known_eur":10,"fx":6.3,"amount_brl":63,"decision_origin":"adopted"}]),
            row("italy_lodging","100","automatic",[entry("EUR",10,1,6.3,63)]),
            row("reserve","1000","automatic"),row("italy_contingency","500","automatic"),
            row("covered_fees","-10","automatic"),row("italy_food",None,"automatic")]}
        before=deepcopy(report)
        stress=currency_sensitivity(report)
        self.assertEqual(stress["native_exposure"],{"EUR":D(110),"CHF":D(20)})
        self.assertEqual(stress["cases"][0]["delta_brl"],D("41.75"))
        self.assertEqual(stress["cases"][1]["delta_brl"],D("83.50"))
        self.assertTrue({"groceries","transport","reference_0","italy_lodging"}.issubset(stress["excluded_keys"]))
        self.assertFalse(stress["complete"])
        self.assertEqual(stress["exposed_brl"],D(835))
        self.assertEqual(stress["fixed_brl"],D(500))
        self.assertEqual(stress["unassessed_brl"],D(289))
        self.assertEqual(stress["unknown_keys"],("italy_food",))
        self.assertEqual(report,before)

    def test_duration_envelope_uses_same_plan_scope(self):
        from italy_housing_model import current_duration_rows
        p={**fixture(),"vacation_days":30}
        rows=current_duration_rows(self.data,False,p,6.3,7.1)
        for total in (45,50,65):
            with self.subTest(total=total):
                plan={**p,"total_days":total}
                report=next(r["report"] for r in rows if r["total_days"]==total)
                reference=self.project(plan)
                a=planning_reserve_summary(report,plan)
                b=planning_reserve_summary(reference,plan)
                self.assertEqual(a,b)
                self.assert_bridge(report,a)

    def test_zero_reserve_deposit_and_unknown_are_distinct(self):
        p={**fixture(),"vacation_days":30}
        report=self.project(p)
        report=deepcopy(report)
        reserve=next(r for r in report["rows"] if r["key"]=="reserve")
        report["partial_total_brl"]-=reserve["amount_brl"]
        reserve["amount_brl"]=report["reserve_brl"]=D(0)
        # Suppress automatic housing range for the explicit deposit cases.
        next(r for r in report["rows"] if r["key"]=="rent")["decision_origin"]="manual"
        for deposit in (None,D(0),D(630)):
            with self.subTest(deposit=deposit):
                report["deposit_brl"]=deposit
                e=planning_reserve_summary(report,p)
                self.assert_bridge(report,e)
                self.assertEqual(e["deposit_brl"],deposit)
                self.assertEqual(e["cash_with_known_deposit_brl"],
                    None if deposit is None else e["recommended_brl"]+deposit)

    def test_hotel_bad_provenance_does_not_create_a_range(self):
        p={**fixture(),"vacation_days":30}
        groups=create_group(empty_groups(p),p,self.catalog,name="Interlaken",
            destinations=["interlaken"],start_date="2027-10-09",nights=1)
        report=deepcopy(self.project(p,groups=groups))
        row=next(r for r in report["rows"] if r["key"]=="excursions")
        row["provenance"]=[dict(x) for x in row["provenance"]]
        hotel=next(x for x in row["provenance"] if x["kind"]=="extra_hotel")
        hotel["reference"]={**hotel["reference"],"quantity":2}
        e=planning_reserve_summary(report,p)
        self.assertEqual(e["outing_hotel_upside_brl"],D(0))
        self.assertTrue(any("faixa de pernoite incompatível" in x for x in e["issues"]))
        self.assert_bridge(report,e)

    def test_italy_margin_absorbs_only_compatible_upside(self):
        from unittest.mock import patch
        p={**fixture(),"vacation_days":30}
        report=self.project(p)
        margin=report["italy_contingency_brl"]
        self.assertGreater(margin,D(0))
        for upside in (D(0),margin/2,margin,margin+D(100)):
            with self.subTest(upside=upside),patch(
                    "italy_financial_projection.italy_lodging_planning_summary",
                    return_value={"likely_brl":D(10000),"economy_brl":D(10000),
                                  "conservative_brl":D(10000)+upside,"missing_ranges":[]}):
                e=planning_reserve_summary(report,p)
                self.assert_bridge(report,e)
                self.assertEqual(e["italy_upside_brl"]+e["italy_margin_remaining_brl"],max(upside,margin))

    def test_simulation_envelope_parity_with_same_inputs(self):
        from data_model import get_scenario
        from rec08_economic_comparison_model import housing_window
        from unified_budget import resolve_french_budget,scenario_total
        from budget_composition_model import compose_budget,simulation_origins
        from route_budget_model import route_budget_projection,simulation_evidence_inputs
        plan={**fixture(),"vacation_days":30}
        window=housing_window(plan)
        scenario=get_scenario(self.data,plan["budget_scenario"])
        budget=resolve_french_budget(scenario,False)
        inputs=dict(french_days=50,lodging_nights=window["nights"],outings_weekly=0,
            outing_couple_eur=0,fx_brl_per_eur=6.3,use_budget_dining=True,compare_historical_cap=False)
        automatic=simulation_evidence_inputs(plan,inputs,eur_fx=6.3,chf_fx=7.1)
        result=scenario_total(scenario,budget,**inputs,**automatic)
        origins=simulation_origins(budget,result,fx=6.3,chf_fx=7.1,window=window)
        composition=compose_budget(scenario,budget,result,custom=True,origins=origins,
            country="França",italy_days=15,window=window)
        simulation=route_budget_projection(plan,result,composition=composition,use_researched_outings=True,
            eur_fx=6.3,chf_fx=7.1)
        current=self.project(plan)
        a=planning_reserve_summary(current,plan)
        b=planning_reserve_summary(simulation,plan)
        for key in ("ledger_total_brl","likely_brl","conservative_brl","recommended_brl",
                    "deposit_brl","cash_with_known_deposit_brl","currency_sensitivity"):
            self.assertEqual(a[key],b[key],key)

    def test_unreconciled_ledger_rejected(self):
        p={**fixture(),"vacation_days":30}
        report=self.project(p)
        with self.assertRaisesRegex(ValueError,"Envelope não reconciliado"):
            planning_reserve_summary({**report,"partial_total_brl":report["partial_total_brl"]+D(1)},p)
        with self.assertRaisesRegex(ValueError,"Escopo do envelope"):
            planning_reserve_summary(report,{**p,"total_days":50})
        with self.assertRaisesRegex(ValueError,"Escopo do envelope"):
            planning_reserve_summary(report,{**p,"departure_date":"2027-09-09"})
        with self.assertRaisesRegex(ValueError,"Passeios não reconciliados"):
            planning_reserve_summary({**report,"known_outings_brl":D(999999)},p)
