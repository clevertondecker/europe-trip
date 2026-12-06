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
        self.assertEqual(result["itinerary_place_ids"],["italy_rome","italy_minori"])
        self.assertEqual(result["days_detail"][5][1],"Minori")
        self.assertTrue(any(row[0]=="Dia livre" for row in result["days_detail"]))
        self.assertNotIn("italy_capri",result["itinerary_place_ids"])

    def test_editorial_program_and_optional_destinations_are_defensive_copies(self):
        before=deepcopy(self.data)
        draft=self.make(5,9,0)
        details=deepcopy(draft["days_detail"])
        details[7]=["Capri opcional","Maiori","Capri ou descanso","low","a definir","flex"]
        ids=["italy_rome","italy_maiori","italy_capri"]
        result=self.make(5,9,0,itinerary_place_ids=ids,days_detail=details)
        self.assertEqual(result["days_detail"][7],details[7])
        self.assertIn("italy_capri",result["itinerary_place_ids"])
        details[7][0]="alterado"
        ids.clear()
        self.assertEqual(result["days_detail"][7][0],"Capri opcional")
        self.assertIn("italy_capri",result["itinerary_place_ids"])
        self.assertEqual(self.data,before)

    def test_invalid_distribution_base_or_program_rejected(self):
        for args in ((0,9,0),(4,4,0),(5,10,0),(4,6,-1),(True,8,0),(5,9,0,"unknown")):
            with self.subTest(args=args),self.assertRaises(ValueError):
                self.make(*args)
        for kwargs in ({"days_detail":[]},{"itinerary_place_ids":["italy_rome"]},
                       {"itinerary_place_ids":["italy_rome","italy_maiori","italy_unknown"]}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                self.make(5,9,0,**kwargs)
