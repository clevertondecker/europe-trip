"""DATA47E previews share the established REC08 arithmetic."""
import unittest
from copy import deepcopy
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import (
    project_economics, scenario_housing_options, compare_stay_scenarios,
    STAY_SCENARIOS)
from trip_plan_model import new_plan


class StayScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research=load_research(include_candidates=True)

    def test_real_colmar_strasbourg_preview(self):
        plan=new_plan()
        projection=project_economics(["colmar","strasbourg"],["colmar","strasbourg"],
                                     research=self.research,plan=plan)
        original=deepcopy((plan,projection))
        options=scenario_housing_options(projection)
        self.assertTrue(options["colmar"])
        self.assertTrue(options["strasbourg"])
        empty=compare_stay_scenarios(projection,dinner_eur=60)
        for scenario in empty["scenarios"].values():
            for city in scenario["comparison"]["cities"].values():
                self.assertIsNone(city["categories"]["housing"])
                self.assertIsNone(city["hypothetical_full_basket_eur"])
            self.assertFalse(scenario["comparison"]["lowest_hypothetical_bases"])
        picks={base:next(iter(values))["finance_id"] for base,values in options.items()}
        result=compare_stay_scenarios(projection,housing_ids=picks,dinner_eur=60)
        self.assertEqual(list(result["scenarios"]),list(STAY_SCENARIOS))
        self.assertEqual([x["dinners"] for x in result["scenarios"].values()],[8,16,24])
        for scenario in result["scenarios"].values():
            comp=scenario["comparison"]
            self.assertFalse(comp["all_baskets_complete"])
            self.assertIn("housing",{x["category"] for x in comp["shared_categories"]})
            self.assertEqual(comp["cities"]["colmar"]["categories"]["dining"]["amount_eur"],
                             scenario["dinners"]*60)
            self.assertIsNone(comp["cities"]["colmar"]["categories"]["outings"])
        self.assertEqual((plan,projection),original)
        with self.assertRaises(ValueError):
            compare_stay_scenarios(projection,housing_ids={"colmar":"invalid"},dinner_eur=60)

    def test_all_bases_preserve_unknowns(self):
        from trip_plan_model import BASES
        for base in sorted(BASES):
            projection=project_economics([base],["colmar"],research=self.research)
            result=compare_stay_scenarios(projection,dinner_eur=None,
                                          use_groceries=False,use_urban=False)
            for scenario in result["scenarios"].values():
                city=scenario["comparison"]["cities"][base]
                self.assertIsNone(city["known_subtotal_eur"])
                self.assertIsNone(city["hypothetical_full_basket_eur"])
                self.assertFalse(scenario["comparison"]["applied_to_official_budget"])
