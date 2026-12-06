"""Consolidated ITA05C: proportional personalization and compact editor."""
from copy import deepcopy
from datetime import date,timedelta
import unittest

from attractions_model import load_attractions
from italy_honeymoon_model import load_honeymoon,load_italy_transfers,flexible_proposal_snapshot
from italy_personalization_model import suggest_program,wishlist_coverage
from itinerary_flow_model import adopt_italy_starter,schedule_italy_day
from trip_plan_model import new_plan


class ItalianPersonalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load_honeymoon()
        cls.transfers=load_italy_transfers()
        cls.catalog=load_attractions()

    def proposal(self,rome=4,coast=5,naples=0,base="minori",extras=()):
        ids=list(dict.fromkeys(["italy_rome","italy_"+base]+
                 (["italy_naples"] if naples else [])+list(extras)))
        return flexible_proposal_snapshot(self.data,"experience",rome_nights=rome,
               coast_nights=coast,naples_nights=naples,coast_base=base,
               itinerary_place_ids=ids,reset_editorial=True)

    def test_all_layouts_keep_nights_and_one_row_per_day_without_mutation(self):
        for base in ("maiori","minori","salerno","amalfi"):
            for counts in ((4,5,0),(4,6,1),(5,8,1),(5,9,0)):
                snap=self.proposal(*counts,base=base,extras=("italy_capri","italy_amalfi","italy_ravello","italy_positano"))
                plan=new_plan()
                before=deepcopy((snap,plan,self.data,self.transfers))
                result=suggest_program(self.data,self.transfers,snap,[],plan)
                self.assertEqual(len(result["days_detail"]),snap["days"])
                self.assertEqual(result["days_detail"][0][0],"Chegada")
                self.assertEqual(result["days_detail"][-1][0],"Saída da Itália")
                transfer_days=[i for i,row in enumerate(result["days_detail"],1) if row[0]=="Troca de hospedagem"]
                self.assertEqual(transfer_days,[counts[0]+1]+([counts[0]+counts[1]+1] if counts[2] else []))
                self.assertTrue(result["rest_days"])
                self.assertTrue(all(len(row)==6 and all(isinstance(v,str) for v in row) for row in result["days_detail"]))
                self.assertEqual((snap,plan,self.data,self.transfers),before)

    def test_priorities_grouping_rest_and_no_implicit_optional_destinations(self):
        snap=self.proposal(extras=("italy_maiori","italy_amalfi","italy_ravello","italy_positano","italy_capri"))
        wishes=[{"destination_id":k,"priority":p} for k,p in (
            ("italy_capri","must_visit"),("italy_amalfi","must_visit"),("italy_ravello","interested"),
            ("italy_positano","discarded"),("italy_pompeii","maybe"),("interlaken","must_visit"))]
        result=suggest_program(self.data,self.transfers,snap,wishes,new_plan())
        ids=[k for row in result["assignments"] for k in row["destination_ids"]]
        self.assertIn("italy_capri",ids)
        self.assertNotIn("italy_positano",ids)
        self.assertNotIn("italy_pompeii",ids)
        self.assertNotIn("interlaken",ids)
        self.assertTrue(any(set(row["destination_ids"])=={"italy_amalfi","italy_ravello"}
                            for row in result["assignments"]))
        self.assertEqual(len([k for k in ids if k=="italy_capri"]),1)
        self.assertTrue(result["rest_days"])
        self.assertIn("italy_positano",{r["destination_id"] for r in result["unallocated"]})
        self.assertTrue(all(row["legs"] for row in result["assignments"]
                            if "italy_capri" in row["destination_ids"]))

    def test_official_dates_are_not_rescheduled_and_text_does_not_prove_coverage(self):
        plan=adopt_italy_starter(new_plan(),self.catalog,"balanced",confirmed=True)
        chosen=(date.fromisoformat(plan["departure_date"])+timedelta(days=7)).isoformat()
        plan=schedule_italy_day(plan,self.catalog,"italy_ravello",chosen)
        snap=deepcopy(plan["italy_proposal"])
        wishes=[{"destination_id":"italy_ravello","priority":"must_visit"},
                {"destination_id":"italy_capri","priority":"interested"}]
        result=suggest_program(self.data,self.transfers,snap,wishes,plan)
        self.assertIn(8,result["protected_days"])
        self.assertFalse(any("italy_ravello" in a["destination_ids"] or a["day"]==8
                             for a in result["assignments"]))
        self.assertFalse(any("italy_capri" in a["destination_ids"] for a in result["assignments"]))
        coverage=wishlist_coverage(wishes,snap,plan["flexible_visits"],result)
        self.assertEqual(coverage[0]["exact_date"],chosen)
        self.assertTrue(coverage[0]["official"])
        self.assertFalse(coverage[1]["selected"])
        self.assertEqual(coverage[1]["suggested_days"],[])

    def test_associations_only_when_editorial_matches_suggestion(self):
        snap=self.proposal(extras=("italy_capri",))
        wishes=[{"destination_id":"italy_capri","priority":"must_visit"}]
        result=suggest_program(self.data,self.transfers,snap,wishes,new_plan())
        self.assertFalse(wishlist_coverage(wishes,snap,[],result)[0]["suggested_days"])
        snap["days_detail"]=deepcopy(result["days_detail"])
        row=wishlist_coverage(wishes,snap,[],result)[0]
        self.assertTrue(row["suggested_days"])
        self.assertFalse(row["official"])
        snap["days_detail"][0][2]="Meu jantar"
        self.assertFalse(wishlist_coverage(wishes,snap,[],result)[0]["suggested_days"])

    def test_app_suggestion_explicit_and_editor_switch_preserves_text(self):
        from streamlit.testing.v1 import AppTest
        source="""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
"""
        app=AppTest.from_string(source,default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([x.label for x in app.tabs][:3],["Roteiro","Hospedagem e logística","Custos"])
        original=deepcopy(app.session_state["advisor_plan"])
        self.assertTrue(app.button(key="ita05c_apply_program").disabled)
        app.button(key="ita05c_edit_day_2").click().run()
        def editorial_fields():
            return [w for w in app.text_area if w.key and w.key.startswith("ita01_editor_")]
        self.assertEqual(len(editorial_fields()),1)
        editorial_fields()[0].set_value("Meu passeio particular").run()
        app.button(key="ita05c_edit_day_3").click().run()
        self.assertEqual(len(editorial_fields()),1)
        app.button(key="ita05c_edit_day_2").click().run()
        self.assertEqual(editorial_fields()[0].value,"Meu passeio particular")
        self.assertEqual(app.session_state["advisor_plan"],original)
        consent=next(w for w in app.checkbox if w.key and "_personalize_" in w.key)
        consent.check().run()
        self.assertFalse(app.button(key="ita05c_apply_program").disabled)
        app.button(key="ita05c_apply_program").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],original)
        self.assertFalse(any("Meu passeio particular" in w.value for w in app.caption))
        app.button(key="italy_starter_open").click().run()
        app.button(key="italy_starter_cancel").click().run()
        self.assertEqual(app.session_state["advisor_plan"],original)
        self.assertTrue(any("Subtotal conhecido" in w.label for w in app.metric))
