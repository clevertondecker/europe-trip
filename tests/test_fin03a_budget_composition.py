"""FIN03A ledger parity against the existing budget authorities."""
import unittest
from copy import deepcopy
from decimal import Decimal
from data_model import load_data,get_scenario
from unified_budget import resolve_french_budget,scenario_total,LIVE_MATCH
from official_budget_model import official_budget_projection,official_simulation_result
from budget_composition_model import compose_budget
from trip_plan_model import new_plan


class BudgetCompositionTests(unittest.TestCase):
    def assert_ledger(self,report,result):
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"]),Decimal(str(result["total"])))
        self.assertEqual(report["expense_brl"]+report["reserve_brl"],report["total_brl"])
        self.assertTrue(report["composition_reconciled"])
        self.assertFalse(report["confirmed_2027"])
        self.assertFalse(report["assumptions_complete"])
        self.assertEqual(sum(r["key"]=="reserve" for r in report["rows"]),1)

    def test_official_snapshots_and_overage(self):
        data=load_data()
        for sid in ("60k","70k"):
            plan=new_plan()
            plan["budget_scenario"]=sid
            costs={"known_by_currency":{"EUR":2000,"CHF":100},"missing":["Retorno"]}
            snap=official_budget_projection(data,False,plan,costs)
            result=official_simulation_result(snap)
            before=deepcopy((snap,result,plan))
            report=compose_budget(snap["scenario"],snap["french"],result,outing_missing=snap["missing"],
                                  catalog_extra=snap["known_excursions_overage_brl"])
            self.assert_ledger(report,result)
            self.assertEqual(report["source_gap_brl"],Decimal("1") if sid=="60k" else Decimal("0"))
            self.assertEqual(report["split_gap_brl"],0)
            self.assertIsNone(report["deposit_brl"])
            self.assertEqual((snap,result,plan),before)

    def test_live_and_snapshot_reconcile_custom_fees_reserve_fx(self):
        snapshot=get_scenario(load_data(),"70k")
        live=deepcopy(snapshot)
        b=resolve_french_budget(snapshot,False)
        live["components"]=[r for r in live["components"] if not r["name"].startswith("França (")]
        live["components"] += [{"name":LIVE_MATCH[k],"amount":v} for k,v in b["amounts"].items()]
        live["components"]=[r for r in live["components"] if r["name"]!="Seguro e taxas"]+[
            {"name":"Seguro viagem do casal","amount":1200},{"name":"Taxas e despesas diversas","amount":1000}]
        live["effective_eur_brl"]=6.4
        for scenario,source in ((snapshot,False),(live,True)):
            budget=resolve_french_budget(scenario,source)
            result=scenario_total(scenario,budget,french_days=64,outing_couple_eur=60,outings_weekly=2,
                fx_brl_per_eur=7.1,rent_override_total_brl=12500,lodging_nights=63,
                groceries_override_eur_day=0,reserve_override_brl=6000,flight_delta_brl=-400,
                housing_fee_brl=700,included_housing_fee_brl=200,excursions_delta_brl=100,
                reprice_euro_components=True,compare_historical_cap=False)
            before=deepcopy((scenario,budget,result))
            report=compose_budget(scenario,budget,result,custom=True,country="Bélgica",italy_days=12,
                housing={"utilities_brl":200,"complete_expense":False},terms={"refundable_deposit_brl":450},
                hypothetical_base=True,outing_missing=["Retorno"],origins={"groceries":("Hipótese manual","Zero explícito"),"reserve":True})
            self.assert_ledger(report,result)
            rows={r["key"]:r for r in report["rows"]}
            self.assertEqual(rows["rent"]["amount_brl"],12500)
            self.assertEqual(rows["groceries"]["amount_brl"],0)
            self.assertEqual(rows["housing_fees"]["amount_brl"],500)
            self.assertEqual(rows["utilities"]["amount_brl"],200)
            self.assertEqual(rows["covered_fees"]["amount_brl"],-200)
            self.assertEqual(report["resources_with_known_deposit_brl"],report["total_brl"]+450)
            self.assertIsNone(result["margin"])
            self.assertTrue(any("Itália diverge" in p for p in report["pending"]))
            self.assertTrue(any("fora da França" in p for p in report["pending"]))
            self.assertEqual((scenario,budget,result),before)

    def test_explicit_zero_deposit_and_unreconciled_fees(self):
        s=get_scenario(load_data(),"60k")
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=55,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.3,use_budget_dining=True)
        report=compose_budget(s,b,r,custom=True,terms={"refundable_deposit_brl":0,"one_time_fee_expense_brl":100,"applied_fee_brl":0})
        self.assert_ledger(report,r)
        self.assertEqual(report["deposit_brl"],0)
        self.assertEqual(report["resources_with_known_deposit_brl"],report["total_brl"])
        self.assertTrue(any("não aplicadas" in p for p in report["pending"]))
        self.assertFalse(any(row["key"]=="housing_fees" for row in report["rows"]))

    def test_incomplete_source_is_explicit_not_a_made_up_expense(self):
        s=get_scenario(load_data(),"70k")
        s=deepcopy(s)
        s["components"]=[r for r in s["components"] if r["name"]!="Itália (~10 dias)"]
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=60,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.3,use_budget_dining=True)
        report=compose_budget(s,b,r)
        self.assert_ledger(report,r)
        self.assertEqual(report["source_gap_brl"],14636)
        self.assertFalse(any(row["label"]=="Itália (~10 dias)" for row in report["rows"]))
