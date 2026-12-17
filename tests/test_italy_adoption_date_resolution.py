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
        suggestions=[row["suggested_date"] for row in conflicts.values()]
        self.assertEqual(len(set(suggestions)),2)
        for row in conflicts.values():
            self.assertIn(row["suggested_date"],row["available_dates"])
            self.assertGreaterEqual(row["suggested_date"],"2027-09-15")
            self.assertNotEqual(row["suggested_date"],"2027-09-12")
        self.assertEqual(self.plan,before)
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

    def test_suggested_resolutions_for_12_days_keep_total_and_visits(self):
        self.config["coast_nights"]=7
        before=deepcopy(self.plan)
        preview=self.preview()
        suggested={r["destination_id"]:r["suggested_date"] for r in preview["date_conflicts"]}
        self.assertEqual(set(suggested),{"italy_amalfi","italy_capri"})
        self.assertNotIn(None,suggested.values())
        self.assertEqual(len(set(suggested.values())),2)
        resolved=self.preview(visit_date_resolutions=suggested)
        self.assertIsNone(resolved["conflict"])
        self.assertEqual(self.plan,before)
        self.assertEqual(self.adopt(confirmed=False,visit_date_resolutions=suggested),before)
        adopted=self.adopt(confirmed=True,visit_date_resolutions=suggested)
        self.assertEqual((adopted["italy_days"],adopted["total_days"]),(12,65))
        self.assertEqual(adopted["vacation_days"],before["vacation_days"])
        self.assertEqual(adopted["flexible_visits"],resolved["candidate_visits"])
        self.assertEqual(self.plan,before)

    def test_new_transfer_day_requires_explicit_resolution_even_within_italy(self):
        self.plan=schedule_italy_day(self.plan,self.catalog,"italy_rome","2027-09-14")
        before=deepcopy(self.plan)
        choices={"italy_amalfi":"2027-09-16","italy_capri":None}
        preview=self.preview(visit_date_resolutions=choices)
        self.assertEqual([row["destination_id"] for row in preview["unresolved_date_conflicts"]],
                         ["italy_rome"])
        self.assertIn("deslocamento",preview["conflict"])
        with self.assertRaises(ValueError):
            self.adopt(confirmed=True,visit_date_resolutions=choices)
        choices["italy_rome"]="2027-09-12"
        adopted=self.adopt(confirmed=True,visit_date_resolutions=choices)
        self.assertEqual((adopted["italy_days"],adopted["total_days"]),(11,65))
        self.assertEqual(self.plan,before)

    def test_invalid_or_unrelated_resolution_is_rejected(self):
        for choices in ({"italy_rome":None},{"italy_amalfi":"2027-09-21"},
                        {"italy_amalfi":"2027-09-14"}):
            with self.subTest(choices=choices),self.assertRaises(ValueError):
                self.preview(visit_date_resolutions=choices)

    def test_real_streamlit_editor_resolves_two_conflicts_and_adopts_11_days(self):
        from streamlit.testing.v1 import AppTest
        from italy_honeymoon_model import load_honeymoon, flexible_proposal_snapshot
        from rec08_economic_comparison_model import housing_window

        plan=deepcopy(self.plan)
        plan["italy_proposal"]=flexible_proposal_snapshot(
            load_honeymoon(),"experience",rome_nights=4,coast_nights=10,
            naples_nights=0,coast_base="minori",reset_editorial=True)
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120)
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.run()

        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])

        def duration():
            return next(w for w in app.slider if w.label=="Duração da lua de mel")

        clean()
        self.assertEqual(duration().value,15)
        duration().set_value(11).run()
        clean()
        resets=[w for w in app.checkbox if w.key and "_reset_" in w.key]
        if resets:
            resets[0].check().run()
        clean()
        if app.button(key="ita05c_apply_program").disabled:
            next(w for w in app.checkbox if w.key and "_personalize_" in w.key).check().run()
        app.button(key="ita05c_apply_program").click().run()
        clean()
        self.assertFalse(app.button(key="italy_starter_open").disabled)
        self.assertEqual(app.session_state["advisor_plan"],plan)

        def conflict(dest):
            return next(w for w in app.selectbox if w.key and "date_conflict_" in w.key
                        and w.key.endswith("_"+dest))

        self.assertTrue(any("Sugestões de calendário" in w.value for w in app.caption))
        defaults={dest:conflict(dest).value for dest in ("italy_amalfi","italy_capri")}
        self.assertNotIn("keep",defaults.values())
        self.assertNotIn("pending",defaults.values())
        self.assertEqual(len(set(defaults.values())),2)
        conflict("italy_capri").set_value("keep").run()
        clean()
        self.assertTrue(app.button(key="italy_starter_open").disabled)
        conflict("italy_amalfi").set_value("2027-09-16").run()
        clean()
        self.assertTrue(app.button(key="italy_starter_open").disabled)
        conflict("italy_capri").set_value("pending").run()
        clean()
        self.assertFalse(app.button(key="italy_starter_open").disabled)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        app.button(key="italy_starter_open").click().run()
        clean()
        self.assertFalse(app.button(key="italy_starter_confirm").disabled)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        app.button(key="italy_starter_cancel").click().run()
        clean()
        self.assertEqual(app.session_state["advisor_plan"],plan)
        app.button(key="italy_starter_open").click().run()
        app.button(key="italy_starter_confirm").click().run()
        clean()
        adopted=deepcopy(app.session_state["advisor_plan"])
        self.assertEqual((adopted["italy_days"],adopted["total_days"]),(11,65))
        self.assertEqual(housing_window(adopted)["nights"],53)
        visits={v["destination_id"]:v for v in adopted["flexible_visits"]}
        self.assertEqual(visits["italy_amalfi"]["exact_date"],"2027-09-16")
        self.assertNotIn("exact_date",visits["italy_capri"])
        self.assertEqual(visits["italy_rome"]["exact_date"],"2027-09-12")
        app.run()
        clean()
        self.assertEqual(app.session_state["advisor_plan"],adopted)
