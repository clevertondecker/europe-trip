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

    def test_adopted_custom_program_is_preserved_when_extended(self):
        initial=self.make(4,7,0)
        initial["days_detail"][2][2]="Experiência personalizada em Roma"
        initial["days_detail"][6][2]="Jantar reservado apenas como hipótese"
        expanded=self.make(5,9,0,previous_snapshot=initial)
        self.assertEqual(expanded["days_detail"][2][2],initial["days_detail"][2][2])
        self.assertEqual(expanded["days_detail"][7][2],initial["days_detail"][6][2])
        self.assertIn("Dia livre",[row[0] for row in expanded["days_detail"]])
        with self.assertRaisesRegex(ValueError,"revise o programa"):
            self.make(3,8,0,previous_snapshot=initial)

    def test_calendar_and_archive_roundtrip_keep_editorial_and_transfer_days(self):
        import json
        from trip_plan_model import new_plan
        from itinerary_flow_model import adopt_italy_starter
        from attractions_model import load_attractions
        from smart_calendar_model import availability_matrix,assess_day
        from continuity_archive_model import make_archive,validate_archive
        from planning_workflow_model import preview_settings,compare_alternative
        catalog=load_attractions()
        plan=adopt_italy_starter(new_plan(),catalog,"balanced",confirmed=True,
                configuration=dict(rome_nights=5,coast_nights=8,naples_nights=1,coast_base="maiori"))
        matrix=availability_matrix(plan)
        self.assertEqual([row["day"] for row in matrix if row["italy_transfer"]],[1,6,14,15])
        self.assertTrue(all(not row["open_full_day"] for row in matrix if row["italy_transfer"]))
        self.assertEqual(matrix[15]["activity"],"Instalação")
        self.assertEqual(matrix[1]["italy_editorial"],plan["italy_proposal"]["days_detail"][1])
        self.assertFalse(assess_day(plan,{"id":"italy_rome","stage":"Itália"},matrix[0]["date"])["allowed"])
        self.assertTrue(any(row["open_full_day"] and row["italy_editorial"][0]=="Dia livre"
                            for row in matrix if row["italy_editorial"]))
        archive=make_archive(plan,catalog)
        restored=validate_archive(json.loads(json.dumps(archive)),catalog)
        self.assertEqual(restored["plan"],plan)
        with self.assertRaisesRegex(ValueError,"etapa Itália"):
            preview_settings(plan,{"italy_days":12})
        alt=compare_alternative(plan,{"italy_days":12})
        self.assertFalse(alt["can_apply_official"])
        self.assertIsNone(alt["alternative"]["italy_proposal"])
        self.assertEqual(alt["official"],plan)

    def test_insufficient_vacation_blocks_adoption_before_confirmation(self):
        from trip_plan_model import new_plan
        from itinerary_flow_model import italy_starter_preview
        from attractions_model import load_attractions
        plan=new_plan()
        plan.update(vacation_days=20,setup_days=5)
        preview=italy_starter_preview(plan,load_attractions(),"balanced",
                configuration=dict(rome_nights=5,coast_nights=9,naples_nights=0,coast_base="maiori"))
        self.assertIn("Férias",preview["conflict"])
        self.assertEqual(plan["italy_days"],10)

    def test_same_duration_redistribution_blocks_new_transfer_conflict(self):
        from trip_plan_model import new_plan
        from itinerary_flow_model import adopt_italy_starter,italy_starter_preview,schedule_italy_day
        from attractions_model import load_attractions
        from datetime import date,timedelta
        catalog=load_attractions()
        plan=adopt_italy_starter(new_plan(),catalog,"balanced",confirmed=True,
                configuration=dict(rome_nights=4,coast_nights=8,naples_nights=0,coast_base="maiori"))
        visit_date=(date.fromisoformat(plan["departure_date"])+timedelta(days=5)).isoformat()
        plan=schedule_italy_day(plan,catalog,"italy_amalfi",visit_date)
        before=deepcopy(plan)
        config=dict(rome_nights=5,coast_nights=7,naples_nights=0,coast_base="maiori",
                    reset_editorial=True)
        preview=italy_starter_preview(plan,catalog,"balanced",configuration=config)
        self.assertEqual(preview["italy_days_delta"],0)
        self.assertIn(visit_date,preview["conflict"])
        with self.assertRaisesRegex(ValueError,"deslocamento"):
            adopt_italy_starter(plan,catalog,"balanced",configuration=config,confirmed=True)
        self.assertEqual(plan,before)

    def test_removed_optional_visit_is_explicit_and_budget_tracks_candidate(self):
        from trip_plan_model import new_plan
        from itinerary_flow_model import adopt_italy_starter,italy_starter_preview,upsert_choice,schedule_italy_day
        from attractions_model import load_attractions
        from italy_honeymoon_model import ticket_sample
        catalog=load_attractions()
        plan=upsert_choice(new_plan(),catalog,"italy_capri",["italy_capri__1"],
                           "Durante a Costa Amalfitana")
        plan=schedule_italy_day(plan,catalog,"italy_capri","2027-09-15")
        config=dict(rome_nights=4,coast_nights=5,naples_nights=0,coast_base="maiori")
        retained=italy_starter_preview(plan,catalog,"balanced",configuration=config)
        removed=italy_starter_preview(plan,catalog,"balanced",configuration=config,
                                      remove_destinations=["italy_capri"])
        self.assertEqual(retained["retained_outside"][0]["destination_id"],"italy_capri")
        self.assertEqual(removed["removed"][0]["exact_date"],"2027-09-15")
        self.assertFalse(removed["retained_outside"])
        def ids(p):
            return {x["id"] for x in ticket_sample(self.data,"balanced",snapshot=p["snapshot"],
                                      visits=p["candidate_visits"])["items"]}
        self.assertIn("capri_landing",ids(retained))
        self.assertNotIn("capri_landing",ids(removed))
        self.assertEqual(adopt_italy_starter(plan,catalog,"balanced",configuration=config,
                         remove_destinations=["italy_capri"]),plan)
        final=adopt_italy_starter(plan,catalog,"balanced",configuration=config,
                                 remove_destinations=["italy_capri"],confirmed=True)
        self.assertEqual(final["revision"],plan["revision"]+1)
        self.assertEqual(final["flexible_visits"],removed["candidate_visits"])
        with self.assertRaises(ValueError):
            italy_starter_preview(plan,catalog,"balanced",configuration=config,
                                  remove_destinations=["italy_rome"])

    def test_added_optional_destination_keeps_existing_editorial_rows(self):
        initial=self.make(4,7,0)
        initial["days_detail"][5][2]="Jantar especial"
        ids=initial["itinerary_place_ids"]+["italy_capri","italy_naples"]
        expanded=self.make(4,8,0,previous_snapshot=initial,itinerary_place_ids=ids)
        self.assertEqual(expanded["days_detail"][5][2],"Jantar especial")
        self.assertIn("italy_naples",expanded["itinerary_place_ids"])
        self.assertEqual(self.make(4,8,0,previous_snapshot=expanded),expanded)


class FlexibleItalyAppTests(unittest.TestCase):
    def test_edit_cancel_confirm_15_days_and_restore_on_rerun(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120).run()
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        def field(suffix):
            return next(w for w in app.number_input if w.key and
                        w.key.startswith("ita01_") and w.key.endswith(suffix))
        clean()
        original=deepcopy(app.session_state["advisor_plan"])
        next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days")).set_value(15).run()
        field("_rome").set_value(5).run()
        clean()
        app.button(key="ita05c_edit_day_5").click().run()
        custom=next(w for w in app.text_area if w.key and
                    w.key.startswith("ita01_editor_") and w.key.endswith("_5_note"))
        custom.set_value("Dia livre para gastronomia").run()
        next(w for w in app.button if w.key and w.key.endswith("_5_save")).click().run()
        app.button(key="italy_starter_open").click().run()
        app.button(key="italy_starter_cancel").click().run()
        clean()
        self.assertEqual(app.session_state["advisor_plan"],original)
        app.button(key="italy_starter_open").click().run()
        app.button(key="italy_starter_confirm").click().run()
        clean()
        adopted=app.session_state["advisor_plan"]
        self.assertEqual(adopted["italy_days"],15)
        self.assertIn("Dia livre para gastronomia",adopted["italy_proposal"]["days_detail"][4][2])
        self.assertEqual(adopted["revision"],original["revision"]+1)
        self.assertEqual(app.session_state["advisor_plan"]["italy_proposal"]["coast_nights"],9)
        app.run()
        clean()
        self.assertEqual(app.session_state["advisor_plan"],adopted)

    def test_working_edits_survive_extension_and_manual_cost_isolated(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
""",default_timeout=120).run()
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        def field(suffix):
            return next(w for w in app.number_input if w.key and
                        w.key.startswith("ita01_") and w.key.endswith(suffix))
        def day(index):
            if not any(w.key and w.key.endswith(f"_{index}_note") for w in app.text_area):
                app.button(key=f"ita05c_edit_day_{index}").click().run()
            return next(w for w in app.text_area if w.key and
                        w.key.startswith("ita01_editor_") and w.key.endswith(f"_{index}_note"))
        def price():
            return next(w for w in app.text_input if w.key and
                        w.key.startswith("italy_budget_") and w.key.endswith("_coast_hotel_night"))
        clean()
        original=deepcopy(app.session_state["advisor_plan"])
        day(7).set_value("Passeio personalizado na costa").run()
        next(w for w in app.button if w.key and w.key.endswith("_7_save")).click().run()
        price().set_value("123").run()
        next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days")).set_value(11).run()
        field("_rome").set_value(5).run()
        clean()
        self.assertEqual(day(8).value,"Passeio personalizado na costa")
        self.assertEqual(price().value,"")
        next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days")).set_value(13).run()
        clean()
        self.assertEqual(day(8).value,"Passeio personalizado na costa")
        self.assertEqual(app.session_state["advisor_plan"],original)
