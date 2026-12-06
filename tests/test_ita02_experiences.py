"""ITA02: documentary data is optional, source-aware and never a booking."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from italy_honeymoon_model import (
    load_honeymoon,validate_italy_details,flexible_proposal_snapshot,
    ticket_sample,italy_budget_preview,proposal_snapshot,load_italy_transfers,
    related_italy_experiences,capri_base_reference,optional_comparison,
)
from itinerary_flow_model import destinations,adopt_italy_starter,upsert_choice,validate_flow_backup
from attractions_model import load_attractions
from trip_plan_model import new_plan

ROOT=Path(__file__).resolve().parents[1]


class ItalyExperienceTests(unittest.TestCase):
    def setUp(self):
        self.data=load_honeymoon()

    def test_all_original_ids_are_preserved_and_details_cover_catalog(self):
        original={"rome":4,"amalfi":3,"ravello":2,"positano":2,"capri":2,
                  "pompeii":1,"maiori":2,"minori":2,"salerno":2,"naples":2}
        self.assertEqual({p["id"] for p in self.data["itinerary_places"]},
                         {"italy_"+k for k in original})
        for place in self.data["itinerary_places"]:
            ids={a["id"] for a in place["attractions"]}
            n=original[place["id"].removeprefix("italy_")]
            self.assertTrue({place["id"]+"__"+str(i) for i in range(1,n+1)}<=ids)
            for a in place["attractions"]:
                info=a["details"]
                self.assertFalse(info["valid_for_2027"])
                self.assertEqual(info["duration_status"],"editorial_assumption")
        self.assertGreater(sum(len(p["attractions"]) for p in self.data["itinerary_places"]),22)
        self.assertGreaterEqual(len(self.data["optional_groups"]),6)

    def test_validation_rejects_unconfirmed_future_price_and_broken_group(self):
        for mutation in ("future","bad_group","bad_price"):
            data=deepcopy(self.data)
            if mutation=="future":
                data["itinerary_places"][0]["attractions"][0]["details"]["valid_for_2027"]=True
            elif mutation=="bad_group":
                data["optional_groups"][0]["activity_ids"]=["unknown"]
            else:
                data["itinerary_places"][0]["attractions"][0]["details"]["price_ref"]="unknown"
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                validate_italy_details(data)

    def test_new_references_follow_selected_base_and_optional_visits(self):
        def sample(base,visits):
            snapshot=flexible_proposal_snapshot(self.data,"balanced",
                rome_nights=4,coast_nights=5,naples_nights=0,coast_base=base)
            return {r["id"]:r["couple_sample_eur"] for r in ticket_sample(
                self.data,"balanced",snapshot=snapshot,visits=visits)["items"]}
        capri={"destination_id":"italy_capri","attractions":["italy_capri__1"]}
        positano={"destination_id":"italy_positano","attractions":[]}
        a=sample("minori",[capri,positano])
        self.assertEqual(a["minori_capri_rt"],112)
        self.assertEqual(a["capri_landing"],10)
        self.assertEqual(a["minori_positano_rt"],60)
        self.assertNotIn("maiori_capri_rt",a)
        self.assertNotIn("minori_capri_rt",sample("minori",[]))
        b=sample("amalfi",[positano])
        self.assertEqual(b["salerno_amalfi"],24)
        self.assertEqual(b["amalfi_positano_rt"],40)
        self.assertNotIn("salerno_amalfi_rt",b)
        c=sample("salerno",[capri])
        self.assertEqual(c["salerno_capri_rt"],113)
        self.assertEqual(c["capri_landing"],10)
        self.assertNotIn("salerno_capri_rt",sample("salerno",[]))

    def test_commercial_price_is_not_automatically_added(self):
        snapshot=proposal_snapshot(self.data,"balanced")
        visits=[{"destination_id":"italy_amalfi","attractions":["italy_amalfi__6"]}]
        before=deepcopy(self.data)
        sample=ticket_sample(self.data,"balanced",snapshot=snapshot,visits=visits)
        self.assertNotIn("italy_amalfi__6",{r["id"] for r in sample["items"]})
        preview=italy_budget_preview(self.data,"balanced",{},6.3,
            italy_days=10,snapshot=snapshot,visits=visits)
        self.assertFalse(preview["eligible"])
        self.assertIsNone(preview["components_eur"]["additional_admissions"])
        self.assertTrue(any("Amalfi Lemon Experience" in s for s in preview["coverage_items"]))
        legacy=italy_budget_preview(self.data,"balanced",{},6.3,italy_days=10,visits=visits)
        self.assertTrue(any("Amalfi Lemon Experience" in s for s in legacy["coverage_items"]))
        self.assertIsNone(legacy["components_eur"]["additional_admissions"])
        self.assertEqual(self.data,before)

    def test_catalog_exposes_new_ids_without_auto_selecting_them(self):
        catalog=load_attractions()
        rows=destinations(catalog)
        minori=next(x for x in rows if x["id"]=="italy_minori")
        self.assertIn("italy_minori__5",{a["id"] for a in minori["attractions"]})
        plan=new_plan()
        adopted=adopt_italy_starter(plan,catalog,"balanced",confirmed=True)
        self.assertNotIn("italy_minori__5",
                         {a for v in adopted["flexible_visits"] for a in v["attractions"]})
        updated=upsert_choice(adopted,catalog,"italy_minori",["italy_minori__5"],
                              "Durante a Costa Amalfitana")
        self.assertEqual(updated["italy_proposal"],adopted["italy_proposal"])
        self.assertEqual(updated["packages"],adopted["packages"])

    def test_transport_observations_are_historical_and_unique(self):
        data=load_italy_transfers()
        legs={l["id"]:l for l in data["legs"]}
        self.assertEqual(len(legs),len(data["legs"]))
        self.assertTrue({"salerno_minori","maiori_minori","base_pompeii"}<=set(legs))
        for leg in legs.values():
            self.assertIsNone(leg["complete_door_to_door_minutes"])
            self.assertIsNone(leg["actual_2027_total_couple_eur"])
            self.assertFalse(leg["return_time_2027_confirmed"])
            for o in leg.get("observations",[]):
                self.assertFalse(o["valid_for_2027"])
                self.assertTrue(o["source_url"].startswith("https://"))
                self.assertTrue(o["period"])


    def test_logistics_rejects_future_confirmation(self):
        import tempfile
        data=load_italy_transfers()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"risks.json"
            data["legs"][0]["return_time_2027_confirmed"]=True
            path.write_text(json.dumps(data),encoding="utf-8")
            with self.assertRaises(ValueError):
                load_italy_transfers(path)

    def test_shared_experience_selection_and_unique_financial_scope(self):
        catalog=load_attractions()
        activity="italy_salerno__3"
        choices={p["id"]:{a["id"] for a in p["attractions"]} for p in destinations(catalog)}
        for place in ("italy_maiori","italy_amalfi","italy_salerno"):
            self.assertIn(activity,choices[place])
        self.assertNotIn(activity,choices["italy_minori"])
        plan=upsert_choice(new_plan(),catalog,"italy_maiori",[activity],
                           "Durante a Costa Amalfitana")
        self.assertEqual(len(plan["flexible_visits"]),1)
        self.assertEqual(plan["flexible_visits"][0]["destination_id"],"italy_maiori")
        validate_flow_backup(plan,catalog)
        before=deepcopy(plan)
        with self.assertRaisesRegex(ValueError,"já selecionada"):
            upsert_choice(plan,catalog,"italy_amalfi",[activity],"Durante a Costa Amalfitana")
        self.assertEqual(plan,before)
        preview=italy_budget_preview(self.data,"balanced",{},6.3,italy_days=10,
                                      visits=plan["flexible_visits"])
        coverage=preview["coverage_items"]
        self.assertEqual(sum("Passeio de barco ao pôr do sol" in s for s in coverage),1)
        self.assertTrue(any("mínimo 4 pessoas" in s for s in coverage))
        self.assertIsNone(preview["components_eur"]["additional_admissions"])
        cleared=upsert_choice(plan,catalog,"italy_maiori",[],"Durante a Costa Amalfitana")
        moved=upsert_choice(cleared,catalog,"italy_amalfi",[activity],"Durante a Costa Amalfitana")
        validate_flow_backup(moved,catalog)
        self.assertEqual(sum(activity in v["attractions"] for v in moved["flexible_visits"]),1)
        self.assertEqual(sum(a["id"]==activity for p in self.data["itinerary_places"]
                             for a in p["attractions"]),1)

    def test_capri_comparison_tracks_single_price_source(self):
        copy=deepcopy(self.data)
        for base,amount in (("maiori",122),("minori",122),("amalfi",106),("salerno",123)):
            self.assertEqual(capri_base_reference(copy,base)["couple_eur"],amount)
        fare=next(p for p in copy["prices"] if p["id"]=="salerno_capri_rt")
        fare["eur_per_person"]+=1
        self.assertEqual(capri_base_reference(copy,"salerno")["couple_eur"],125)
        optional={p["id"]:p for p in optional_comparison(copy)}
        self.assertEqual(optional["capri_from_salerno"]["known_ticket_reference_eur"],125)

    def test_shared_sunset_and_published_duration(self):
        related=related_italy_experiences(self.data,"italy_maiori")
        self.assertEqual([a["id"] for a in related],["italy_salerno__3"])
        self.assertEqual(related[0]["details"]["alternative_offers"][0]["amount"],400)
        cooking=next(a for p in self.data["itinerary_places"] for a in p["attractions"]
                     if a["id"]=="italy_amalfi__6")
        self.assertEqual(cooking["details"]["published_minutes_range"],[240,240])


class ItalyExperienceAppTests(unittest.TestCase):
    def test_research_experience_details_are_visible_without_plan_mutation(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_honeymoon_model import load_honeymoon
from italy_honeymoon_ui import render_italy_experiences
from planning_session import active_plan
active_plan()
render_italy_experiences(load_honeymoon())
""",default_timeout=100).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        before=deepcopy(app.session_state["advisor_plan"])
        app.selectbox(key="ita02_research_place").set_value("italy_minori").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Sotto i Limoni" in row.value for row in app.markdown))
        self.assertTrue(any("Preço anunciado" in row.value for row in app.caption))
        self.assertEqual(app.session_state["advisor_plan"],before)
        app.selectbox(key="ita02_research_place").set_value("italy_amalfi").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("duração publicada pelo operador" in row.value for row in app.caption))
        self.assertTrue(any("Privativo ao pôr do sol" in row.value for row in app.caption))
        self.assertEqual(app.session_state["advisor_plan"],before)
