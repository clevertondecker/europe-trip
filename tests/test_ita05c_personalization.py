"""Consolidated ITA05C: proportional personalization and compact editor."""
from copy import deepcopy
from datetime import date,timedelta
import unittest

from attractions_model import load_attractions
from italy_honeymoon_model import load_honeymoon,load_italy_transfers,flexible_proposal_snapshot
from italy_personalization_model import suggest_program,wishlist_coverage,adoption_choices
from itinerary_flow_model import adopt_italy_starter,schedule_italy_day,italy_starter_preview,validate_flow_backup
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
        result["applied"]=True
        snap["days_detail"][0][2]="Meu jantar"
        self.assertEqual(wishlist_coverage(wishes,snap,[],result)[0]["suggested_days"],row["suggested_days"])
        snap["days_detail"][row["suggested_days"][0]-1][2]="Outro programa"
        self.assertEqual(wishlist_coverage(wishes,snap,[],result)[0]["suggested_days"],row["suggested_days"])
        number=row["suggested_days"][0]
        snap["days_detail"][number-1][0]="Dia livre"
        self.assertEqual(wishlist_coverage(wishes,snap,[],result)[0]["suggested_days"],row["suggested_days"])
        from italy_personalization_model import edit_suggested_day
        result=edit_suggested_day(result,number,snap["days_detail"][number-1],[],{})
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
        self.assertFalse(app.button(key="ita05c_apply_program").disabled)
        app.button(key="ita05c_edit_day_2").click().run()
        def editorial_fields():
            return [w for w in app.text_area if w.key and w.key.startswith("ita01_editor_")]
        self.assertEqual(len(editorial_fields()),1)
        editorial_fields()[0].set_value("Meu passeio particular").run()
        next(w for w in app.button if w.key and w.key.endswith("_2_save")).click().run()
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
        self.assertTrue(any("Meu passeio particular" in w.value for w in app.caption))
        app.button(key="italy_starter_open").click().run()
        app.button(key="italy_starter_cancel").click().run()
        self.assertEqual(app.session_state["advisor_plan"],original)
        self.assertTrue(any("Subtotal conhecido" in w.label for w in app.metric))


    def test_explicit_pending_adoption_and_cost_scope(self):
        from italy_honeymoon_model import ticket_sample
        from continuity_archive_model import make_archive,export_archive,import_archive
        snap=self.proposal(extras=("italy_maiori","italy_amalfi","italy_ravello",
                                   "italy_positano","italy_capri","italy_salerno","italy_pompeii"))
        plan=new_plan()
        wishes=[{"destination_id":"italy_capri","priority":"discarded"},
                {"destination_id":"italy_amalfi","priority":"must_visit"},
                {"destination_id":"italy_positano","priority":"must_visit"}]
        suggestion=suggest_program(self.data,self.transfers,snap,wishes,plan)
        snap["days_detail"]=deepcopy(suggestion["days_detail"])
        parts=adoption_choices(snap,[],wishes,suggestion,plan["departure_date"])
        self.assertIn("italy_capri",parts["discarded"])
        self.assertIn("italy_salerno",parts["pending"])
        config={k:snap[k] for k in ("rome_nights","coast_nights","naples_nights",
                                   "itinerary_place_ids","days_detail")}
        config["coast_base"]=snap["coast_base_proposed"]
        selected=parts["allocated"]+["italy_salerno"]
        preview=italy_starter_preview(plan,self.catalog,"experience",configuration=config,
                                     new_visit_destinations=selected)
        self.assertEqual({x[0] for x in preview["to_add"]},set(selected))
        adopted=adopt_italy_starter(plan,self.catalog,"experience",confirmed=True,configuration=config,
                                  new_visit_destinations=selected)
        self.assertEqual(adopted["flexible_visits"],preview["candidate_visits"])
        self.assertIn("italy_capri",adopted["italy_proposal"]["itinerary_place_ids"])
        self.assertNotIn("italy_capri",{v["destination_id"] for v in adopted["flexible_visits"]})
        self.assertTrue(all(not v.get("exact_date") for v in adopted["flexible_visits"]))
        tickets=ticket_sample(self.data,"experience",snapshot=adopted["italy_proposal"],
                              visits=adopted["flexible_visits"])
        self.assertFalse(any("capri" in v["id"] for v in tickets["items"]))
        validate_flow_backup(adopted,self.catalog)
        restored=import_archive(export_archive(make_archive(adopted,self.catalog),self.catalog),self.catalog)["plan"]
        self.assertEqual(restored,adopted)
        after=adoption_choices(restored["italy_proposal"],restored["flexible_visits"],[],adopted=restored["italy_proposal"])
        self.assertIn("italy_capri",after["pending"])
        self.assertNotIn("italy_capri",after["allocated"])

    def test_neutral_protected_day_and_rome_remaining_activities(self):
        from italy_timeline_ui import project_italy_timeline
        plan=adopt_italy_starter(new_plan(),self.catalog,"balanced",confirmed=True)
        start=date.fromisoformat(plan["departure_date"])
        plan=schedule_italy_day(plan,self.catalog,"italy_rome",(start+timedelta(days=1)).isoformat())
        plan=schedule_italy_day(plan,self.catalog,"italy_ravello",(start+timedelta(days=7)).isoformat())
        snap=deepcopy(plan["italy_proposal"])
        suggestion=suggest_program(self.data,self.transfers,snap,[],plan)
        self.assertEqual(suggestion["days_detail"][7][0],"Dia flexível")
        self.assertTrue(any("italy_rome" in a["destination_ids"] and "Alternativa editorial" in a["description"]
                            for a in suggestion["assignments"]))
        self.assertFalse(any("Visita oficial existente" in row[0] for row in suggestion["days_detail"]))
        cfg={k:snap[k] for k in ("rome_nights","coast_nights","naples_nights","itinerary_place_ids")}
        cfg.update(coast_base=snap["coast_base_proposed"],days_detail=suggestion["days_detail"])
        plan=adopt_italy_starter(plan,self.catalog,"balanced",confirmed=True,configuration=cfg,new_visit_destinations=[])
        for day in (10,None):
            plan=schedule_italy_day(plan,self.catalog,"italy_ravello",
                 (start+timedelta(days=day-1)).isoformat() if day else None)
            view=project_italy_timeline(plan["italy_proposal"],plan,self.catalog)
            rows=[d for g in view["groups"] for d in g["days"]]+[view["departure"]]
            actual=[d["number"] for d in rows for v in d["official_visits"] if v["id"]=="italy_ravello"]
            self.assertEqual(actual,[day] if day else [])
            self.assertEqual(rows[7]["title"],"Dia flexível")
            validate_flow_backup(plan,self.catalog)

    def test_local_coastal_reference_does_not_reuse_arrival_transfer(self):
        snap=self.proposal(extras=("italy_maiori",))
        result=suggest_program(self.data,self.transfers,snap,[],new_plan())
        pair=next(a for a in result["assignments"] if "italy_maiori" in a["destination_ids"])
        self.assertEqual(len(pair["legs"]),1)
        self.assertEqual(pair["legs"][0]["label"],"Maiori ↔ Minori")

    def test_invalid_configuration_leaves_research_available(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120).run()
        before=deepcopy(app.session_state["advisor_plan"])
        next(w for w in app.number_input if w.key and w.key.startswith("ita01_") and
             w.key.endswith("_rome")).set_value(1).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Ajuste a distribuição" in w.value for w in app.info))
        self.assertTrue(any("Hospedagem e deslocamentos" in w.value for w in app.markdown))
        self.assertFalse(any("Subtotal conhecido" in w.label for w in app.metric))
        self.assertEqual(app.session_state["advisor_plan"],before)

    def test_personalized_15_day_app_confirm_keeps_discarded_and_pending_out(self):
        from streamlit.testing.v1 import AppTest
        from trip01_supplemental_discovery import build_trip_discovery
        from ux502_destination_interests_model import empty_interests,set_interest
        from italy_honeymoon_model import ticket_sample
        wishlist=empty_interests()
        discovery=build_trip_discovery()
        for k,p in (("italy_capri","discarded"),("italy_amalfi","must_visit"),
                    ("italy_positano","must_visit"),("italy_salerno","interested")):
            wishlist=set_interest(wishlist,k,p,discovery)
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120)
        app.session_state["ux502_interests"]=wishlist
        app.run()
        before=deepcopy(app.session_state["advisor_plan"])
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        def field(suffix):
            return next(w for w in app.number_input if w.key and w.key.startswith("ita01_") and w.key.endswith(suffix))
        next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days")).set_value(15).run()
        field("_rome").set_value(5).run()
        clean()
        selection=next(w for w in app.multiselect if w.label=="Outros destinos da proposta (opcionais)")
        selection.set_value(list(dict.fromkeys(selection.value+["italy_capri","italy_salerno"]))).run()
        clean()
        if app.button(key="ita05c_apply_program").disabled:
            next(w for w in app.checkbox if w.key and "_personalize_" in w.key).check().run()
        app.button(key="ita05c_apply_program").click().run()
        clean()
        self.assertEqual(app.session_state["advisor_plan"],before)
        app.button(key="italy_starter_open").click().run()
        self.assertTrue(any("Apenas na proposta" in w.value and "Capri" in w.value and "Salerno" in w.value
                            for w in app.caption))
        app.button(key="italy_starter_confirm").click().run()
        clean()
        adopted=app.session_state["advisor_plan"]
        self.assertEqual(adopted["italy_days"],15)
        self.assertTrue({"italy_capri","italy_salerno"}<=set(adopted["italy_proposal"]["itinerary_place_ids"]))
        self.assertFalse({"italy_capri","italy_salerno"} & {v["destination_id"] for v in adopted["flexible_visits"]})
        self.assertEqual(app.session_state["ux502_interests"],wishlist)
        self.assertEqual(adopted["total_days"],before["total_days"])
        tickets=ticket_sample(self.data,"balanced",snapshot=adopted["italy_proposal"],visits=adopted["flexible_visits"])
        self.assertFalse(any("capri" in row["id"] for row in tickets["items"]))
        validate_flow_backup(adopted,self.catalog)


    def test_explicit_experience_survives_review_adoption_finance_and_backup(self):
        from italy_personalization_model import edit_suggested_day,new_visit_activity_choices
        from italy_honeymoon_model import manual_italy_cost,priced_visit_scope
        from itinerary_flow_model import get_choice,selected_rows_for_stage
        from continuity_archive_model import make_archive,export_archive,import_archive
        snap=self.proposal(5,9,0,extras=("italy_amalfi","italy_ravello","italy_positano","italy_capri"))
        plan=new_plan()
        wishes=[{"destination_id":"italy_ravello","priority":"must_visit"}]
        suggestion=suggest_program(self.data,self.transfers,snap,wishes,plan)
        suggestion["applied"]=True
        snap["days_detail"]=deepcopy(suggestion["days_detail"])
        day=next(a["day"] for a in suggestion["assignments"] if "italy_ravello" in a["destination_ids"])
        ids={a["id"]:a["name"] for a in get_choice(self.catalog,"italy_ravello")["attractions"]}
        self.assertIn("Villa Cimbrone",ids["italy_ravello__1"])
        # Deliberately choose two attractions rather than the legacy first one.
        row=["Ravello",snap["days_detail"][day-1][1],"Jardins e jantar","medium","a definir","logistics"]
        snap["days_detail"][day-1]=row
        suggestion=edit_suggested_day(suggestion,day,row,["italy_ravello"],
                                      {"italy_ravello":["italy_ravello__1","italy_ravello__3"]})
        snap["days_detail"][day-1][2]="Jantar com vista para o mar"
        choices=new_visit_activity_choices(snap,suggestion,[],plan["departure_date"],["italy_ravello"])
        self.assertEqual(choices,{"italy_ravello":["italy_ravello__1","italy_ravello__3"]})
        cfg={k:snap[k] for k in ("rome_nights","coast_nights","naples_nights","itinerary_place_ids","days_detail")}
        cfg["coast_base"]=snap["coast_base_proposed"]
        kwargs=dict(configuration=cfg,new_visit_destinations=["italy_ravello"],new_visit_attractions=choices)
        preview=italy_starter_preview(plan,self.catalog,"experience",**kwargs)
        adopted=adopt_italy_starter(plan,self.catalog,"experience",confirmed=True,**kwargs)
        self.assertEqual(adopted["flexible_visits"],preview["candidate_visits"])
        self.assertEqual(selected_rows_for_stage(adopted,self.catalog,"Itália")[0]["attractions"],choices["italy_ravello"])
        financial=manual_italy_cost(self.data,"experience",{},6.3,snapshot=adopted["italy_proposal"],visits=adopted["flexible_visits"])
        self.assertEqual(financial["priced_visit_scope"],priced_visit_scope(adopted["flexible_visits"]))
        self.assertEqual(import_archive(export_archive(make_archive(adopted,self.catalog),self.catalog),self.catalog)["plan"],adopted)
        with self.assertRaises(ValueError):
            italy_starter_preview(plan,self.catalog,"experience",configuration=cfg,new_visit_destinations=["italy_ravello"],
                                  new_visit_attractions={"italy_ravello":["italy_rome__1"]})
        # Explicit empty list never fills with a legacy attraction.
        empty=italy_starter_preview(plan,self.catalog,"experience",configuration=cfg,new_visit_destinations=["italy_ravello"],
                                   new_visit_attractions={"italy_ravello":[]})
        self.assertEqual(empty["to_add"][0][1],[])

    def test_app_duration_and_structured_free_day(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120).run()
        before=deepcopy(app.session_state["advisor_plan"])
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        clean()
        slider=next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days"))
        slider.set_value(15).run()
        next(w for w in app.number_input if w.key and w.key.startswith("ita01_") and w.key.endswith("_rome")).set_value(5).run()
        next(w for w in app.number_input if w.key and w.key.startswith("ita01_") and w.key.endswith("_naples")).set_value(1).run()
        clean()
        app.button(key="ita05c_apply_program").click().run()
        clean()
        app.button(key="ita05c_edit_day_2").click().run()
        next(w for w in app.radio if w.key and "_2_" in w.key and w.key.endswith("_structure_kind")).set_value("Dia livre").run()
        next(w for w in app.button if w.key and "_2_" in w.key and w.key.endswith("_2_save")).click().run()
        clean()
        self.assertTrue(any("Dia 02" in w.value and "Dia livre" in w.value for w in app.markdown))
        self.assertEqual(app.session_state["advisor_plan"],before)
        app.button(key="italy_starter_open").click().run()
        app.button(key="italy_starter_confirm").click().run()
        clean()
        adopted=app.session_state["advisor_plan"]
        self.assertEqual(adopted["italy_days"],15)
        self.assertEqual([adopted["italy_proposal"][k] for k in ("rome_nights","coast_nights","naples_nights")],[5,8,1])
        self.assertEqual(adopted["italy_proposal"]["days_detail"][1][0],"Dia livre")


    def test_compatible_duration_extension_keeps_structured_choices(self):
        from italy_personalization_model import carry_suggestion,new_visit_activity_choices
        snap=self.proposal(extras=("italy_ravello","italy_amalfi","italy_capri"))
        plan=new_plan()
        suggestion=suggest_program(self.data,self.transfers,snap,[],plan)
        suggestion["applied"]=True
        snap["days_detail"]=deepcopy(suggestion["days_detail"])
        day=next(a["day"] for a in suggestion["assignments"] if "italy_ravello" in a["destination_ids"])
        snap["days_detail"][day-1][2]="Meu jantar"
        expanded=flexible_proposal_snapshot(self.data,"experience",rome_nights=5,coast_nights=8,
                    naples_nights=0,coast_base="minori",previous_snapshot=snap)
        carried=carry_suggestion(suggestion,snap,expanded)
        self.assertTrue(any(a["day"]==day+1 and "italy_ravello" in a["destination_ids"]
                            for a in carried["assignments"]))
        self.assertEqual(new_visit_activity_choices(expanded,carried,[],plan["departure_date"],
                                                     ["italy_ravello"])["italy_ravello"],["italy_ravello__1"])
        self.assertEqual(expanded["days_detail"][day][2],"Meu jantar")


    def test_projection_filters_discarded_and_moved_visits_for_all_consumers(self):
        from italy_personalization_model import (matching_assignments,project_structured_program,
            edit_suggested_day,new_visit_activity_choices,adoption_choices,personal_note)
        from italy_timeline_ui import project_italy_timeline
        from datetime import timedelta
        snap=self.proposal(5,9,0,extras=("italy_amalfi","italy_ravello","italy_positano","italy_capri"))
        plan=new_plan()
        suggestion=suggest_program(self.data,self.transfers,snap,[],plan)
        suggestion["applied"]=True
        snap["days_detail"]=deepcopy(suggestion["days_detail"])
        number=next(a["day"] for a in suggestion["assignments"] if "italy_ravello" in a["destination_ids"])
        # Old inconsistent text cannot override the selected IDs.
        snap["days_detail"][number-1][0]="Positano"
        snap["days_detail"][number-1][2]="Meu jantar"
        discarded={"italy_amalfi"}
        wishes=[{"destination_id":"italy_amalfi","priority":"discarded"},
                {"destination_id":"italy_ravello","priority":"must_visit"}]
        rows,valid=project_structured_program(snap,suggestion,self.catalog,[],plan["departure_date"],discarded_ids=discarded)
        self.assertEqual(rows[number-1][0],"Ravello")
        self.assertIn("Villa Cimbrone",rows[number-1][2])
        self.assertEqual(personal_note(rows[number-1],suggestion["days_detail"][number-1]),"Meu jantar")
        item=next(a for a in valid if a["day"]==number)
        self.assertEqual(item["destination_ids"],["italy_ravello"])
        self.assertEqual(item["legs"],[])
        self.assertIsNone(item["visit_minutes_range"])
        self.assertEqual(valid,matching_assignments(snap,suggestion,[],plan["departure_date"],discarded_ids=discarded))
        coverage=wishlist_coverage(wishes,snap,[],suggestion,plan["departure_date"])
        self.assertEqual(coverage[0]["suggested_days"],[])
        self.assertEqual(coverage[1]["suggested_days"],[number])
        part=adoption_choices(snap,[],wishes,suggestion,plan["departure_date"])
        self.assertIn("italy_ravello",part["allocated"])
        self.assertIn("italy_amalfi",part["discarded"])
        self.assertEqual(new_visit_activity_choices(snap,suggestion,[],plan["departure_date"],
                         ["italy_ravello"],discarded_ids=discarded),{"italy_ravello":["italy_ravello__1"]})
        view=project_italy_timeline(snap,plan,self.catalog,suggestion=suggestion,discarded_ids=discarded)
        day=next(d for g in view["groups"] for d in g["days"] if d["number"]==number)
        self.assertEqual(day["suggestion"],item)
        self.assertEqual(day["title"],"Ravello")
        # Another day receives the official visit. The old suggestion and
        # its duration/evidence must disappear, but the note is retained.
        plan["flexible_visits"]=[{"destination_id":"italy_ravello","stage":"Itália",
              "attractions":["italy_ravello__1"],"period":"Durante a costa",
              "exact_date":(date.fromisoformat(plan["departure_date"])+timedelta(days=number)).isoformat()}]
        rows,valid=project_structured_program(snap,suggestion,self.catalog,plan["flexible_visits"],
                                            plan["departure_date"],discarded_ids=discarded)
        self.assertEqual(rows[number-1][0],"Dia flexível")
        self.assertNotIn("Villa Cimbrone",rows[number-1][2])
        self.assertIn("Meu jantar",rows[number-1][2])
        self.assertFalse(any(a["day"]==number for a in valid))
        coverage=wishlist_coverage(wishes,snap,plan["flexible_visits"],suggestion,plan["departure_date"])
        self.assertTrue(coverage[1]["official"])
        self.assertEqual(coverage[1]["suggested_days"],[])
        self.assertIn("italy_ravello",adoption_choices(snap,plan["flexible_visits"],wishes,
                      suggestion,plan["departure_date"])["existing"])

    def test_regeneration_consent_survives_canonical_timeline_projection(self):
        from streamlit.testing.v1 import AppTest
        from tools.visual_qa.global_qa.fixtures import build_fixture
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120)
        plan,wishes=build_fixture("filled")
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.session_state["ux502_interests"]=deepcopy(wishes)
        app.run()
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["advisor_plan"],plan)
        def duration():
            return next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days"))
        def consent():
            return next(w for w in app.checkbox if w.key and "_personalize_" in w.key)
        clean()
        duration().set_value(10).run()
        app.button(key="ita05c_apply_program").click().run()
        clean()
        for days in range(11,16):
            duration().set_value(days).run()
            clean()
        self.assertTrue(app.button(key="ita05c_apply_program").disabled)
        self.assertFalse(consent().value)
        key=consent().key
        consent().check().run()
        clean()
        self.assertEqual(consent().key,key)
        self.assertTrue(consent().value)
        self.assertFalse(app.button(key="ita05c_apply_program").disabled)
        app.run()
        clean()
        self.assertEqual(consent().key,key)
        self.assertTrue(consent().value)
        self.assertFalse(app.button(key="ita05c_apply_program").disabled)
        # Shrinking an editorial layout can require a distinct destructive
        # reset consent before the generation panel even exists. Exercise a
        # real edit inside the currently valid layout instead.
        app.button(key="ita05c_edit_day_2").click().run()
        clean()
        note=next(w for w in app.text_area if w.label=="Observações pessoais")
        note.set_value("Preservar este jantar no rascunho").run()
        next(w for w in app.button if w.key and w.key.endswith("_2_save")).click().run()
        clean()
        self.assertNotEqual(consent().key,key)
        self.assertFalse(consent().value)
        self.assertTrue(app.button(key="ita05c_apply_program").disabled)
        consent().check().run()
        clean()
        self.assertFalse(app.button(key="ita05c_apply_program").disabled)
        # The generation preference is part of the consent scope too.
        preference=next(w for w in app.checkbox if w.label=="Considerar imperdíveis e desejos da Minha lista")
        preference.uncheck().run()
        clean()
        self.assertFalse(consent().value)
        self.assertTrue(app.button(key="ita05c_apply_program").disabled)
        consent().check().run()
        self.assertFalse(app.button(key="ita05c_apply_program").disabled)
        app.button(key="ita05c_apply_program").click().run()
        clean()
        self.assertTrue(any(d["days"]==15 for d in app.session_state["ita01_drafts"].values()))

    def test_new_style_inherits_duration_but_existing_style_retains_its_draft(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120).run()
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        def duration():
            return next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days"))
        clean()
        duration().set_value(15).run()
        clean()
        app.button(key="ita05c_edit_day_2").click().run()
        next(w for w in app.selectbox if w.key and w.key.endswith("_2_kind")).set_value("transfer").run()
        next(w for w in app.selectbox if w.key and w.key.endswith("_2_mode")).set_value("rail").run()
        next(w for w in app.text_area if w.key and w.key.endswith("_2_note")).set_value("Jantar reservado para decidir").run()
        next(w for w in app.button if w.key and w.key.endswith("_2_save")).click().run()
        clean()
        original=deepcopy(app.session_state["ita01_drafts"]["balanced"]["day_overrides"])
        app.segmented_control(key="italy_honeymoon_variant").set_value("Lua de mel e experiência").run()
        clean()
        self.assertEqual(duration().value,15)
        self.assertEqual(app.session_state["ita01_drafts"]["experience"]["day_overrides"],original)
        self.assertIn("Jantar reservado para decidir",app.session_state["ita01_drafts"]["experience"]["days_detail"][1][2])
        duration().set_value(12).run()
        clean()
        app.segmented_control(key="italy_honeymoon_variant").set_value("Equilibrado").run()
        clean()
        self.assertEqual(duration().value,15)
        self.assertEqual(app.session_state["ita01_drafts"]["balanced"]["day_overrides"],original)
        app.segmented_control(key="italy_honeymoon_variant").set_value("Lua de mel e experiência").run()
        clean()
        self.assertEqual(duration().value,12)

    def test_structured_editor_keeps_personal_notes_and_official_suggestions(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120).run()
        app.button(key="ita05c_apply_program").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.button(key="ita05c_edit_day_2").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any(w.label=="Título do dia" for w in app.text_input))
        note=next(w for w in app.text_area if w.label=="Observações pessoais")
        note.set_value("Talvez Positano em outra viagem").run()
        next(w for w in app.button if w.key and w.key.endswith("_2_save")).click().run()
        app.button(key="ita05c_edit_day_3").click().run()
        app.button(key="ita05c_edit_day_2").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(next(w for w in app.text_area if w.label=="Observações pessoais").value,
                         "Talvez Positano em outra viagem")
        self.assertTrue(any("Dia 02" in w.value and "Roma" in w.value for w in app.markdown))
        self.assertFalse(any("Dia 02" in w.value and "Positano" in w.value for w in app.markdown))


    def test_incompatible_structured_layout_shows_no_stale_outings(self):
        from italy_personalization_model import project_structured_program
        snap=self.proposal(5,9,0,extras=("italy_amalfi","italy_ravello"))
        plan=new_plan()
        suggestion=suggest_program(self.data,self.transfers,snap,[],plan)
        suggestion["applied"]=True
        snap["days_detail"]=deepcopy(suggestion["days_detail"])
        changed=deepcopy(snap)
        changed["itinerary_place_ids"].remove("italy_ravello")
        rows,valid=project_structured_program(changed,suggestion,self.catalog,[],
                                            plan["departure_date"])
        self.assertEqual(valid,[])
        number=next(a["day"] for a in suggestion["assignments"] if "italy_ravello" in a["destination_ids"])
        self.assertEqual(rows[number-1][0],"Dia flexível")
        self.assertNotIn("Ravello",rows[number-1][2])
        self.assertEqual(changed["days_detail"],snap["days_detail"])


    def test_removing_personalized_day_requires_explicit_loss_review(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120).run()
        app.button(key="ita05c_edit_day_2").click().run()
        next(w for w in app.selectbox if w.key and w.key.endswith("_2_kind")).set_value("transfer").run()
        next(w for w in app.selectbox if w.key and w.key.endswith("_2_mode")).set_value("rail").run()
        next(w for w in app.text_area if w.key and w.key.endswith("_2_note")).set_value("Observação deste dia").run()
        next(w for w in app.button if w.key and w.key.endswith("_2_save")).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        before=deepcopy(app.session_state["ita01_drafts"]["balanced"])
        plan=deepcopy(app.session_state["advisor_plan"])
        next(w for w in app.number_input if w.key and w.key.endswith("_rome")).set_value(1).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        decision=next(w for w in app.checkbox if w.key and "_discard_overrides_" in w.key)
        self.assertFalse(decision.value)
        self.assertEqual(app.session_state["ita01_drafts"]["balanced"],before)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        decision.check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        resets=[w for w in app.checkbox if w.key and "_reset_" in w.key]
        if resets:
            resets[0].check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        draft=app.session_state["ita01_drafts"]["balanced"]
        self.assertEqual(draft["rome_nights"],1)
        self.assertNotIn("day_overrides",draft)
        self.assertFalse(any("Observação deste dia" in row[2] for row in draft["days_detail"]))
        self.assertEqual(app.session_state["advisor_plan"],plan)
