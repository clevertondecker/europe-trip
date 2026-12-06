"""ITA01: editable proposals without mutation of research or reservations."""
import unittest
from copy import deepcopy

from italy_honeymoon_model import (
    flexible_proposal_snapshot, load_honeymoon, proposal_snapshot,
)


class FlexibleItalyProposalTests(unittest.TestCase):
    def setUp(self):
        self.data=load_honeymoon()

    def make(self,rome,coast,naples,base="maiori",**kwargs):
        return flexible_proposal_snapshot(
            self.data,"balanced",rome_nights=rome,coast_nights=coast,
            naples_nights=naples,coast_base=base,**kwargs)

    def test_original_distribution_preserves_exact_snapshot(self):
        self.assertEqual(self.make(4,5,0),proposal_snapshot(self.data,"balanced"))

    def test_different_durations_and_naples_optional(self):
        for rome,coast,naples in ((4,4,1),(4,6,0),(4,6,1),(5,7,1),(5,8,1),(5,9,0)):
            with self.subTest(nights=(rome,coast,naples)):
                result=self.make(rome,coast,naples)
                self.assertEqual(result["days"],rome+coast+naples+1)
                self.assertEqual(len(result["days_detail"]),result["days"])
                self.assertEqual(result["days_detail"][rome][0],"Troca de base")
                self.assertEqual(result["days_detail"][-1][0],"Saída da Itália")
                self.assertEqual("italy_naples" in result["itinerary_place_ids"],bool(naples))
                self.assertFalse(result["reserved"])
                self.assertFalse(result["hotel_confirmed"])

    def test_change_base_uses_compatible_destinations_and_free_days(self):
        result=self.make(5,9,0,"minori")
        self.assertIn("italy_minori",result["itinerary_place_ids"])
        self.assertNotIn("italy_maiori",result["itinerary_place_ids"])
        self.assertEqual(result["days_detail"][5][1],"Minori")
        self.assertTrue(any(row[0]=="Dia livre" for row in result["days_detail"]))
        self.assertNotIn("italy_capri",result["itinerary_place_ids"])

    def test_editorial_program_and_optional_destinations_are_defensive_copies(self):
        before=deepcopy(self.data)
        draft=self.make(5,9,0)
        details=deepcopy(draft["days_detail"])
        details[7]=["Capri opcional","Maiori","Capri ou descanso","low","a definir","flex"]
        ids=["italy_rome","italy_maiori"]
        result=self.make(5,9,0,itinerary_place_ids=ids,days_detail=details)
        self.assertEqual(result["days_detail"][7],details[7])
        self.assertNotIn("italy_capri",result["itinerary_place_ids"])
        details[7][0]="alterado"
        ids.clear()
        self.assertEqual(result["days_detail"][7][0],"Capri opcional")
        self.assertNotIn("italy_capri",result["itinerary_place_ids"])
        self.assertEqual(self.data,before)

    def test_invalid_distribution_base_or_program_rejected(self):
        for args in ((0,9,0),(4,4,0),(5,10,0),(4,6,-1),(True,8,0),(5,9,0,"unknown")):
            with self.subTest(args=args),self.assertRaises(ValueError):
                self.make(*args)
        for kwargs in ({"days_detail":[]},{"itinerary_place_ids":["italy_rome"]},
                       {"itinerary_place_ids":["italy_rome","italy_maiori","italy_unknown"]}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                self.make(5,9,0,**kwargs)

    def test_extension_preserves_rome_and_coastal_editorial_experiences(self):
        original=proposal_snapshot(self.data,"balanced")
        result=self.make(5,9,0)
        self.assertEqual(result["days_detail"][:4],original["days_detail"][:4])
        self.assertEqual(result["days_detail"][5:10],original["days_detail"][4:9])
        self.assertEqual(result["itinerary_place_ids"],original["itinerary_place_ids"])

    def test_shortening_requires_review_of_nonflexible_experiences(self):
        with self.assertRaisesRegex(ValueError,"revise o programa"):
            self.make(3,6,0)

    def test_adoption_is_atomic_and_roundtrips(self):
        import json
        from trip_plan_model import new_plan,validate_plan
        from itinerary_flow_model import adopt_italy_starter,validate_flow_backup
        from attractions_model import load_attractions
        catalog=load_attractions()
        plan=new_plan()
        configuration=dict(rome_nights=5,coast_nights=9,naples_nights=0,coast_base="maiori")
        self.assertEqual(adopt_italy_starter(plan,catalog,"balanced",
                                            configuration=configuration),plan)
        adopted=adopt_italy_starter(plan,catalog,"balanced",confirmed=True,
                                    configuration=configuration)
        self.assertEqual(adopted["italy_days"],15)
        self.assertEqual(adopted["italy_proposal"]["nights"],14)
        self.assertEqual(adopted["revision"],plan["revision"]+1)
        self.assertEqual(plan["italy_days"],10)
        restored=json.loads(json.dumps(adopted))
        validate_plan(restored)
        validate_flow_backup(restored,catalog)
        self.assertEqual(restored,adopted)

    def test_extension_blocks_previously_valid_french_assignment(self):
        from trip_plan_model import new_plan
        from itinerary_flow_model import italy_starter_preview,adopt_italy_starter
        from attractions_model import load_attractions
        plan=new_plan()
        # Day 15 was the first day after the four installation days.
        plan["assignments"]={"2027-09-23":"paris"}
        catalog=load_attractions()
        config=dict(rome_nights=5,coast_nights=9,naples_nights=0,coast_base="maiori")
        preview=italy_starter_preview(plan,catalog,"balanced",configuration=config)
        self.assertIn("2027-09-23",preview["conflict"])
        with self.assertRaises(ValueError):
            adopt_italy_starter(plan,catalog,"balanced",configuration=config,confirmed=True)
        self.assertEqual(plan["assignments"],{"2027-09-23":"paris"})
        self.assertEqual(plan["italy_days"],10)

    def test_fin03b_uses_actual_nights_and_selected_activities(self):
        from italy_honeymoon_model import italy_budget_preview,ticket_sample
        snapshot=self.make(5,9,0,"maiori")
        visits=[{"destination_id":"italy_rome","attractions":["italy_rome__1"]}]
        sample=ticket_sample(self.data,"balanced",snapshot=snapshot,visits=visits)
        ids={row["id"] for row in sample["items"]}
        self.assertIn("colosseum_forum",ids)
        self.assertNotIn("vatican_online",ids)
        self.assertNotIn("capri_landing",ids)
        self.assertNotIn("naples_alibus",ids)
        values={"rome_hotel_night":100,"coast_hotel_night":150,
                "food_couple_per_day":50,"extra_local_transport":0,"additional_admissions":0}
        preview=italy_budget_preview(self.data,"balanced",values,6.3,italy_days=15,
                                     snapshot=snapshot,visits=visits,
                                     remaining_allowance_eur=100,
                                     airport_allocations={"fco_termini":"airfare"})
        self.assertTrue(preview["eligible"])
        self.assertEqual(preview["components_eur"]["rome_hotel_night"],500)
        self.assertEqual(preview["components_eur"]["coast_hotel_night"],1350)
        self.assertEqual(preview["components_eur"]["food_couple_per_day"],750)
        self.assertNotIn("naples_hotel_night",preview["components_eur"])
        missing=italy_budget_preview(self.data,"balanced",{},6.3,italy_days=15,
                                     snapshot=snapshot,visits=visits)
        self.assertFalse(missing["eligible"])
        self.assertIsNone(missing["components_eur"]["coast_hotel_night"])
        self.assertIsNone(missing["replacement_brl"])
        visits.append({"destination_id":"italy_capri","attractions":["italy_capri__1"]})
        selected=ticket_sample(self.data,"balanced",snapshot=snapshot,visits=visits)
        self.assertIn("capri_landing",{row["id"] for row in selected["items"]})

    def test_cost_reference_changes_with_coastal_base(self):
        from italy_honeymoon_model import ticket_sample
        snapshot=self.make(5,9,0,"minori")
        visits=[{"destination_id":"italy_amalfi","attractions":["italy_amalfi__1"]}]
        sample=ticket_sample(self.data,"balanced",snapshot=snapshot,visits=visits)
        ids={row["id"] for row in sample["items"]}
        self.assertIn("salerno_minori",ids)
        self.assertIn("minori_amalfi_rt",ids)
        self.assertNotIn("salerno_maiori",ids)
        self.assertNotIn("maiori_amalfi_rt",ids)
