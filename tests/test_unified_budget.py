import unittest
from unified_budget import resolve_french_budget, scenario_total
class UnifiedBudgetTests(unittest.TestCase):
    def setUp(self):
        self.base={"id":"70k","days":70,"cap_brl":70000,"reported_total_brl":69683,
                   "emergency_reserve_brl":5000,
                   "components":[{"name":"França · aluguel mobiliado","amount":10000},
                                 {"name":"França · supermercado","amount":8000},
                                 {"name":"França · bares e restaurantes","amount":4500},
                                 {"name":"França · transporte urbano","amount":1000},
                                 {"name":"França · passeios e viagens","amount":3000}]}
    def test_live_components_override_historical(self):
        x=resolve_french_budget(self.base,True)
        self.assertEqual(x["source"],"drive")
        self.assertEqual(x["amounts"]["dining"],4500)
    def test_snapshot_distinct(self):
        self.assertEqual(resolve_french_budget(self.base,False)["amounts"]["dining"],4954)
    def test_original_dining_replacement_not_double_counted(self):
        b=resolve_french_budget(self.base,True)
        # €750/60d/1 outing, chosen to exactly match a 4500 dining budget
        outing_price=4500/(60/7*6)
        a=scenario_total(self.base,b,french_days=60,outings_weekly=1,
                         outing_couple_eur=outing_price,fx_brl_per_eur=6)
        self.assertAlmostEqual(a["total"],69683)
        self.assertEqual(a["reserve_already_in_total"],5000)
    def test_extra_changes_only_once(self):
        b=resolve_french_budget(self.base,True)
        a=scenario_total(self.base,b,french_days=60,outings_weekly=0,
                         outing_couple_eur=60,fx_brl_per_eur=6)
        c=scenario_total(self.base,b,french_days=60,outings_weekly=0,
                         outing_couple_eur=60,fx_brl_per_eur=6,
                         flight_delta_brl=200,excursions_delta_brl=300,
                         local_transport_delta_brl=40,rent_delta_brl=60)
        self.assertAlmostEqual(c["total"]-a["total"],600)
    def test_rent_override_is_replacement_not_addition(self):
        b=resolve_french_budget(self.base,True)
        r=scenario_total(self.base,b,french_days=60,outings_weekly=0,
                         outing_couple_eur=60,fx_brl_per_eur=6,
                         rent_override_eur_month=1000)
        self.assertEqual(r["new_components"]["rent"],12000)
    def test_guard_invalid(self):
        b=resolve_french_budget(self.base,True)
        with self.assertRaises(ValueError):
            scenario_total(self.base,b,french_days=60,outings_weekly=10,
                           outing_couple_eur=60,fx_brl_per_eur=6)
    def test_uses_drive_updated_days(self):
        b=resolve_french_budget(self.base,True)
        self.assertEqual(b["french_days"],60)
    def test_no_french_data_stops_instead_of_stale(self):
        with self.assertRaises(ValueError):
            resolve_french_budget({**self.base,"components":[]},True)

    def test_cost_first_independent_of_comparison_target(self):
        b=resolve_french_budget(self.base,False)
        args=dict(french_days=60,outings_weekly=2,outing_couple_eur=60,
                  fx_brl_per_eur=b["reference_fx_eur"],use_budget_dining=True,
                  rent_override_eur_month=2000,rent_override_charge_months=3,
                  groceries_override_eur_day=30,reserve_override_brl=6000,
                  reprice_euro_components=True)
        a=scenario_total(self.base,b,comparison_cap_brl=70000,**args)
        c=scenario_total(self.base,b,comparison_cap_brl=120000,**args)
        self.assertEqual(a["total"],c["total"])
        self.assertGreater(a["total"],70000)
        self.assertAlmostEqual(c["margin"]-a["margin"],50000)
        self.assertEqual(a["reserve_already_in_total"],6000)
        self.assertAlmostEqual(a["expense_excluding_reserve_brl"],a["total"]-6000)
        self.assertAlmostEqual(a["new_components"]["rent"],round(6000*b["reference_fx_eur"],2))
        self.assertAlmostEqual(a["new_components"]["groceries"],round(1800*b["reference_fx_eur"],2))

    def test_fx_reprices_only_documented_eur_rubrics_and_preserves_base(self):
        b=resolve_french_budget(self.base,False)
        rate=b["reference_fx_eur"]
        args=dict(french_days=b["french_days"],outings_weekly=0,
                  outing_couple_eur=60,use_budget_dining=True,
                  reprice_euro_components=True)
        a=scenario_total(self.base,b,fx_brl_per_eur=rate,**args)
        c=scenario_total(self.base,b,fx_brl_per_eur=rate*1.1,**args)
        self.assertEqual(a["total"],self.base["reported_total_brl"])
        for key in ("rent","groceries","dining","transport"):
            self.assertAlmostEqual(c["new_components"][key],round(b["amounts"][key]*1.1,2))
        self.assertEqual(a["new_components"]["excursions"],c["new_components"]["excursions"])
        self.assertAlmostEqual(c["total"]-a["total"],round(sum(b["amounts"][k] for k in ("rent","groceries","dining","transport"))*.1,2),places=2)

    def test_live_rate_provenance_and_unknown_rate(self):
        live={**self.base,"effective_eur_brl":6.5}
        b=resolve_french_budget(live,True)
        self.assertEqual(b["reference_fx_eur"],6.5)
        args=dict(french_days=60,outings_weekly=0,outing_couple_eur=60,
                  fx_brl_per_eur=7.15,use_budget_dining=True,reprice_euro_components=True)
        r=scenario_total(live,b,**args)
        self.assertEqual(r["new_components"]["rent"],11000)
        self.assertTrue(r["fx_repriced"])
        unknown=resolve_french_budget(self.base,True)
        self.assertIsNone(unknown["reference_fx_eur"])
        r=scenario_total(self.base,unknown,**args)
        self.assertFalse(r["fx_repriced"])
        self.assertEqual(r["new_components"]["rent"],10000)

    def test_invalid_optional_inputs_are_rejected(self):
        b=resolve_french_budget(self.base,False)
        args=dict(french_days=60,outings_weekly=2,outing_couple_eur=60,fx_brl_per_eur=6.3)
        for invalid in ({"comparison_cap_brl":0},{"reserve_override_brl":-1},
                        {"groceries_override_eur_day":float("nan")},
                        {"rent_override_charge_months":2},
                        {"rent_override_eur_month":900,"rent_override_charge_months":0}):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                scenario_total(self.base,b,**args,**invalid)

    def test_no_target_is_not_a_historical_cap(self):
        b=resolve_french_budget(self.base,False)
        args=dict(french_days=60,outings_weekly=2,outing_couple_eur=60,
                  fx_brl_per_eur=6.3,use_budget_dining=True,
                  rent_override_eur_month=4000,compare_historical_cap=False)
        a=scenario_total(self.base,b,**args)
        c=scenario_total(self.base,b,comparison_cap_brl=90000,**args)
        self.assertGreater(a["total"],70000)
        self.assertEqual(a["total"],c["total"])
        self.assertEqual(a["status"],"sem_meta")
        for key in ("comparison_cap_brl","margin","budget_fraction"):
            self.assertIsNone(a[key])
        self.assertEqual(c["margin"],round(90000-c["total"],2))

    def test_reconciled_fees_and_reserve_explain_full_delta(self):
        b=resolve_french_budget(self.base,False)
        args=dict(french_days=60,outings_weekly=2,outing_couple_eur=60,
                  fx_brl_per_eur=6.3,use_budget_dining=True,compare_historical_cap=False)
        a=scenario_total(self.base,b,**args)
        c=scenario_total(self.base,b,**args,housing_fee_brl=945,
                         included_housing_fee_brl=700,reserve_override_brl=6000,
                         flight_delta_brl=300)
        self.assertEqual(c["housing_fee_delta_brl"],245)
        self.assertEqual(c["reserve_delta_brl"],1000)
        self.assertEqual(c["total"]-a["total"],1545)
        self.assertEqual(c["expense_excluding_reserve_brl"]-a["expense_excluding_reserve_brl"],545)
        for budget,covered in ((b,1001),(resolve_french_budget(self.base,True),1)):
            with self.assertRaises(ValueError):
                scenario_total(self.base,budget,**args,housing_fee_brl=945,included_housing_fee_brl=covered)

    def test_reference_days_and_housing_nights_are_separate(self):
        live={**self.base,"reference_base_days":57,"effective_eur_brl":6.5}
        b=resolve_french_budget(live,True)
        self.assertEqual(b["french_days"],57)
        args=dict(french_days=60,outings_weekly=2,outing_couple_eur=60,
                  fx_brl_per_eur=6,use_budget_dining=True,rent_override_eur_month=900)
        r=scenario_total(live,b,**args,lodging_nights=59)
        self.assertEqual(r["new_components"]["rent"],10620)
        self.assertEqual(r["lodging_nights"],59)
        whole=scenario_total(live,b,**args,lodging_nights=59,rent_override_charge_months=2)
        self.assertEqual(whole["new_components"]["rent"],10800)
        with self.assertRaises(ValueError):
            scenario_total(live,b,**args,lodging_nights=61)

if __name__=="__main__":unittest.main()
