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
        self.assertEqual(len(h["properties"]),28)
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


    def test_reference_examples_are_partial_and_reuse_fin03b(self):
        from italy_housing_model import researched_duration_examples
        h=load_italy_housing()
        p=load_honeymoon()
        before=deepcopy(h)
        rows=researched_duration_examples(p,h,6.3)
        self.assertEqual([(r["days"],r["europe_days"]) for r in rows],[(10,60),(12,60),(15,60),(15,55)])
        self.assertEqual(h,before)
        for row in rows:
            preview=row["preview"]
            self.assertTrue(row["reference_only"])
            self.assertIsNone(preview["replacement_brl"])
            self.assertIn("remaining_allowance",preview["missing_inputs"])
            self.assertEqual(row["breakfasts_included"],row["days"]-1)
            self.assertAlmostEqual(preview["components_eur"]["food_couple_per_day"],123*row["days"]-16*(row["days"]-1))
            self.assertAlmostEqual(preview["components_eur"]["rome_hotel_night"]+preview["components_eur"]["coast_hotel_night"],
                                   row["room_eur"]+row["fee_allowance_eur"])
            self.assertEqual(preview["airfare_covered_sample_eur"],0)
        self.assertEqual(rows[2]["preview"]["manual_plus_known_reference_eur"],rows[3]["preview"]["manual_plus_known_reference_eur"])
        self.assertAlmostEqual(rows[0]["preview"]["known_tickets_eur"],257.8)
        self.assertAlmostEqual(rows[0]["preview"]["manual_plus_known_reference_eur"],2995.8)
        self.assertAlmostEqual(rows[1]["preview"]["manual_plus_known_reference_eur"],3585.8)
        self.assertAlmostEqual(rows[2]["preview"]["manual_plus_known_reference_eur"],4420.8)

    def test_new_housing_context_not_promoted(self):
        from italy_housing_model import stay_reference, validate_italy_housing
        h=load_italy_housing()
        for ident in ("optimus_bb","villa_maria_minori"):
            prop=next(x for x in h["properties"] if x["id"]==ident)
            self.assertFalse(stay_reference(prop,prop["offers"][0],4,checkin="2027-09-09")["eligible_reference"])
        bad=deepcopy(h)
        bad["local_transport_evidence"].append(deepcopy(bad["local_transport_evidence"][0]))
        with self.assertRaises(ValueError):
            validate_italy_housing(bad)
