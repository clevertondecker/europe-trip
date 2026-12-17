"""Regression: shrinking Italy must not strand existing dated visits."""
from copy import deepcopy
import unittest

from attractions_model import load_attractions
from itinerary_flow_model import (
    ITALY_STAGE, add_undated_choices, schedule_italy_day,
    italy_starter_preview, adopt_italy_starter,
)
from trip_plan_model import new_plan


class ItalyAdoptionDateResolutionTests(unittest.TestCase):
    def setUp(self):
        self.catalog=load_attractions()
        plan={**new_plan(departure="2027-09-10"),"italy_days":15,
              "total_days":65,"vacation_days":20,"setup_days":2}
        plan=add_undated_choices(plan,self.catalog,
                                ["italy_rome","italy_amalfi","italy_capri"],ITALY_STAGE)
        for dest,day in (("italy_rome","2027-09-12"),("italy_amalfi","2027-09-22"),
                         ("italy_capri","2027-09-23")):
            plan=schedule_italy_day(plan,self.catalog,dest,day)
        self.plan=plan
        self.config={"rome_nights":4,"coast_nights":6,"naples_nights":0,"coast_base":"minori"}

    def preview(self,**kwargs):
        return italy_starter_preview(self.plan,self.catalog,"experience",
            configuration=self.config,new_visit_destinations=[],**kwargs)

    def adopt(self,**kwargs):
        return adopt_italy_starter(self.plan,self.catalog,"experience",
            configuration=self.config,new_visit_destinations=[],**kwargs)

    def test_blocked_then_explicit_resolution_and_adoption(self):
        before=deepcopy(self.plan)
        preview=self.preview()
        self.assertIn("Data fora da etapa italiana",preview["conflict"])
        conflicts={row["destination_id"]:row for row in preview["date_conflicts"]}
        self.assertEqual(set(conflicts),{"italy_amalfi","italy_capri"})
        self.assertNotIn("2027-09-21",conflicts["italy_amalfi"]["available_dates"])
        self.assertNotIn("2027-09-20",conflicts["italy_amalfi"]["available_dates"])
        self.assertNotIn("2027-09-14",conflicts["italy_amalfi"]["available_dates"])
        with self.assertRaises(ValueError):
            self.adopt(confirmed=True)
        partial=self.preview(visit_date_resolutions={"italy_capri":None})
        self.assertTrue(partial["conflict"])
        self.assertEqual(len(partial["unresolved_date_conflicts"]),1)
        choices={"italy_amalfi":"2027-09-16","italy_capri":None}
        fixed=self.preview(visit_date_resolutions=choices)
        self.assertIsNone(fixed["conflict"])
        self.assertEqual(fixed["unresolved_date_conflicts"],[])
        self.assertEqual(self.adopt(confirmed=False,visit_date_resolutions=choices),before)
        adopted=self.adopt(confirmed=True,visit_date_resolutions=choices)
        self.assertEqual((adopted["italy_days"],adopted["total_days"]),(11,65))
        self.assertEqual(adopted["flexible_visits"],fixed["candidate_visits"])
        visits={v["destination_id"]:v for v in adopted["flexible_visits"]}
        self.assertEqual(visits["italy_rome"]["exact_date"],"2027-09-12")
        self.assertEqual(visits["italy_amalfi"]["exact_date"],"2027-09-16")
        self.assertNotIn("exact_date",visits["italy_capri"])
        self.assertEqual(adopted["assignments"],before["assignments"])
        self.assertEqual(self.plan,before)

    def test_invalid_or_unrelated_resolution_is_rejected(self):
        for choices in ({"italy_rome":None},{"italy_amalfi":"2027-09-21"},
                        {"italy_amalfi":"2027-09-14"}):
            with self.subTest(choices=choices),self.assertRaises(ValueError):
                self.preview(visit_date_resolutions=choices)
