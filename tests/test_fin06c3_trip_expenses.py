"""FIN06C3: public context stays separate from adopted expenses."""
import unittest
from copy import deepcopy
from data_model import load_data, general_expense_references
from dq21_travel_model import airfare_research_context
from italy_housing_model import load_italy_housing, prepare_fin03b_inputs
from italy_honeymoon_model import load_honeymoon, flexible_proposal_snapshot, italy_budget_preview, ticket_sample, AIRPORT_TICKET_IDS


class TripExpensesTests(unittest.TestCase):
    def test_context_does_not_certify_fares_or_change_provisions(self):
        air=airfare_research_context()
        self.assertIsNone(air["complete_couple_total_brl"])
        self.assertFalse(air["eligible_for_simulation"])
        self.assertTrue(all(r["unit"]=="person_roundtrip" for r in air["observations"]))
        data=load_data()
        old=deepcopy(data["budget_scenarios"])
        rows=general_expense_references(data)
        self.assertEqual(data["budget_scenarios"],old)
        self.assertTrue(any(r["amount"] is None for r in rows))
        bad=deepcopy(data)
        bad["general_expense_references"][0]["amount"]=True
        with self.assertRaises(ValueError):
            general_expense_references(bad)

    def test_menu_units_and_existing_profile_preserved(self):
        h=load_italy_housing()
        self.assertEqual(len(h["properties"]),26)
        menu=next(x for x in h["food_evidence"] if x["name"]=="Enjoy Bistrot")
        self.assertIn(("person_cover",2.5),[(i["unit"],i["eur"]) for i in menu["items"]])
        self.assertIn(("shared_bottle",3),[(i["unit"],i["eur"]) for i in menu["items"]])
        self.assertEqual(sum(h["food_profiles"][1][k] for k in ("breakfast_per_couple","lunch_per_couple","dinner_per_couple","snacks_drinks_per_couple")),123)

    def test_exploratory_duration_uses_existing_fin03b_and_unknowns(self):
        h=load_italy_housing()
        p=load_honeymoon()
        food=h["food_profiles"][1]
        for italy,europe,rome in ((10,60,4),(12,60,4),(15,60,5),(15,55,5)):
            with self.subTest(italy=italy,europe=europe):
                snapshot=flexible_proposal_snapshot(p,"balanced",rome_nights=rome,
                    coast_nights=italy-1-rome,naples_nights=0,coast_base="maiori",reset_editorial=True)
                values=prepare_fin03b_inputs(snapshot,{},food,breakfasts_covered=0)
                sample=ticket_sample(p,"balanced",snapshot=snapshot,visits=[])
                allocations={r["id"]:"italy" for r in sample["items"] if r["id"] in AIRPORT_TICKET_IDS}
                preview=italy_budget_preview(p,"balanced",values,6.3,italy_days=italy,snapshot=snapshot,
                                             visits=[],airport_allocations=allocations)
                self.assertEqual(preview["components_eur"]["food_couple_per_day"],123*italy)
                self.assertIsNone(preview["replacement_brl"])
                self.assertFalse(preview["eligible"])
                self.assertIn(italy+europe,(70,72,75))
