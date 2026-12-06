"""UX93: map only projects existing wishlist/plan decisions; it never writes them."""
import unittest
from copy import deepcopy

from ux93_map_projection import annotate_map_places,filter_map_places,map_identity,unmapped_wishes,unmapped_planned_places,ITALY_TO_MAP
from trip_plan_model import new_plan


class MapDecisionProjectionTests(unittest.TestCase):
    def test_wishlist_itinerary_and_candidates_without_mutation(self):
        places=[
            {"id":"colmar","name":"Colmar","country":"França","phase":"france",
             "role":"Cidade","status":"opcional"},
            {"id":"metz","name":"Metz","country":"França","phase":"france",
             "role":"Base","status":"candidata"},
            {"id":"rome","name":"Roma","country":"Itália","phase":"italy",
             "role":"Roteiro","status":"opcional"},
        ]
        plan=new_plan()
        plan["flexible_visits"]=[{"destination_id":"colmar","stage":"França",
                                  "attractions":[],"period":"Não definido"}]
        wishes={"items":[{"destination_id":"colmar","priority":"must_visit"},
                         {"destination_id":"metz","priority":"discarded"},
                         {"destination_id":"rome","priority":"interested"}]}
        original=deepcopy((places,plan,wishes))
        output=annotate_map_places(places,wishes,plan)
        self.assertEqual([p["ux93_group"] for p in output],
                         ["No roteiro","Base candidata","Na minha lista"])
        self.assertIn("No roteiro",output[0]["role"])
        self.assertEqual((places,plan,wishes),original)
        self.assertEqual([p["id"] for p in
            filter_map_places(output,group="Na minha lista")],["colmar","rome"])
        self.assertEqual([p["id"] for p in
            filter_map_places(output,stage="Itália")],["rome"])

    def test_real_catalog_italy_identifiers_and_missing_geometry(self):
        from data_model import load_data
        from itinerary_planner import load_itinerary
        from attractions_model import load_attractions
        from catalog import build_catalog
        from italy_honeymoon_model import load_honeymoon
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests,set_interest

        real_places=build_catalog(load_data()["places"],load_itinerary(),
                                  load_attractions()["destinations"])
        geometry={map_identity(p["id"]) for p in real_places}
        italy={r["id"] for r in load_honeymoon()["itinerary_places"]}
        self.assertTrue(set(ITALY_TO_MAP)<=italy)
        self.assertTrue(set(ITALY_TO_MAP.values())<=geometry)
        self.assertEqual(map_identity("roma"),map_identity("italy_rome"))
        self.assertEqual(map_identity("napoles"),map_identity("italy_naples"))
        self.assertNotIn(map_identity("italy_ravello"),geometry)
        self.assertNotIn(map_identity("italy_pompeii"),geometry)

        plan=new_plan()
        plan["flexible_visits"]=[
            {"destination_id":"italy_rome","stage":"Itália",
             "attractions":[],"period":"Ainda não definido"},
            {"destination_id":"colmar","stage":"França",
             "attractions":[],"period":"Ainda não definido"},
        ]
        # The packages mapping uses destination IDs as keys and attraction
        # IDs as values. Attraction IDs must never become map locations.
        plan["packages"]={"strasbourg":["strasbourg_cathedral"]}
        wishes=empty_interests()
        discovery=build_exploration_discovery()
        wishes=set_interest(wishes,"obernai","must_visit",discovery)
        wishes=set_interest(wishes,"colmar","interested",discovery)
        original=deepcopy((real_places,plan,wishes))
        rows=annotate_map_places(real_places,wishes,plan)
        by_id={map_identity(p["id"]):p for p in rows}
        self.assertEqual(by_id["rome"]["ux93_group"],"No roteiro")
        self.assertEqual(by_id["colmar"]["ux93_group"],"No roteiro")
        self.assertEqual(by_id["strasbourg"]["ux93_group"],"No roteiro")
        self.assertEqual((real_places,plan,wishes),original)
        self.assertIn("obernai",unmapped_wishes(real_places,wishes))
        self.assertNotIn("colmar",unmapped_wishes(real_places,wishes))
        self.assertFalse(unmapped_wishes(real_places,empty_interests()))
        self.assertFalse(unmapped_planned_places(real_places,plan))
        plan_with_unmapped=deepcopy(plan)
        plan_with_unmapped["flexible_visits"].append({
            "destination_id":"italy_ravello","stage":"Itália",
            "attractions":[],"period":"Ainda não definido"})
        self.assertEqual(unmapped_planned_places(real_places,plan_with_unmapped),
                         {"italy_ravello"})

    def test_map01_full_discovery_and_all_planning_choices_are_mapped(self):
        from data_model import load_data
        from itinerary_planner import load_itinerary
        from attractions_model import load_attractions
        from catalog import build_catalog
        from itinerary_flow_model import destinations
        from trip01_supplemental_discovery import build_trip_discovery
        from ux93_map_projection import build_planning_map_catalog
        from ux502_destination_interests_model import empty_interests,set_interest

        catalog=load_attractions()
        historical=build_catalog(load_data()["places"],load_itinerary(),catalog["destinations"])
        discovery=build_trip_discovery()
        before=deepcopy((historical,discovery))
        full=build_planning_map_catalog(historical,discovery)
        geometry={map_identity(p["id"]):p for p in full}
        self.assertEqual(len(geometry),len(full))
        self.assertTrue({map_identity(p["id"]) for p in discovery["destinations"]} <= set(geometry))
        self.assertTrue({map_identity(p["id"]) for p in destinations(catalog)} <= set(geometry))
        for p in historical:
            self.assertEqual(geometry[map_identity(p["id"])],p)
        self.assertEqual((historical,discovery),before)
        for key in ("obernai","lucerne","italy_ravello","italy_pompeii","paris",
                    "dinan","saumur","saint_malo","angers","selestat","esch"):
            self.assertTrue(geometry[map_identity(key)]["coordinate_source_url"].startswith("https://"))
        for key in ("italy_ravello","italy_pompeii"):
            self.assertEqual(geometry[map_identity(key)]["phase"],"italy")
        wishes=empty_interests()
        for key in ("obernai","lucerne","italy_ravello","paris"):
            wishes=set_interest(wishes,key,"interested",discovery)
        plan=new_plan()
        plan["flexible_visits"]=[{"destination_id":"italy_ravello","stage":"Itália",
                                   "attractions":[],"period":"Ainda não definido"},
                                  {"destination_id":"obernai","stage":"França",
                                   "attractions":[],"period":"Ainda não definido"}]
        self.assertFalse(unmapped_wishes(full,wishes))
        self.assertFalse(unmapped_planned_places(full,plan))
        annotated=annotate_map_places(full,wishes,plan)
        self.assertEqual([r["id"] for r in filter_map_places(annotated,group="No roteiro",stage="Itália")],
                         ["italy_ravello"])

    def test_map01_does_not_guess_missing_or_mismatched_geometry(self):
        from ux93_map_projection import extend_map_catalog,missing_destination_names
        discovery={"destinations":[{"id":"x","name":"Cidade X","country":"França","stage":"França"}]}
        points=[("fixture.json",[{"id":"x","country":"Bélgica","lat":50,"lon":5},
                                 {"id":"other","country":"França","lat":48,"lon":2}])]
        self.assertEqual(extend_map_catalog([],discovery,points),[])
        self.assertEqual(missing_destination_names({"x","legacy"},discovery),"Cidade X, legacy")
        with self.assertRaises(ValueError):
            extend_map_catalog([],discovery,[("fixture.json",[{"id":"x","country":"França",
                                                               "lat":float("nan"),"lon":2}])])

    def test_map01_independent_membership_uses_registered_base_roster(self):
        from data_model import load_data
        from itinerary_planner import load_itinerary
        from attractions_model import load_attractions
        from catalog import build_catalog
        from itinerary_flow_model import add_undated_choices, FRANCE_STAGE
        from ux93_map_projection import build_planning_map_catalog, planning_base_ids, map_group_counts
        from trip01_supplemental_discovery import build_trip_discovery
        from ux502_destination_interests_model import empty_interests,set_interest

        catalog=load_attractions()
        discovery=build_trip_discovery()
        full=build_planning_map_catalog(build_catalog(load_data()["places"],load_itinerary(),
                                                      catalog["destinations"]),discovery)
        plan=add_undated_choices(new_plan(),catalog,["colmar"],FRANCE_STAGE)
        wishes=set_interest(empty_interests(),"colmar","interested",discovery)
        candidates=planning_base_ids()
        rows=annotate_map_places(full,wishes,plan,candidate_ids=candidates)
        self.assertEqual({map_identity(p["id"]) for p in filter_map_places(rows,group="Base candidata")},
                         candidates)
        colmar=next(p for p in rows if p["id"]=="colmar")
        self.assertEqual(set(colmar["ux93_groups"]),{"Na minha lista","No roteiro","Base candidata"})
        for group in colmar["ux93_groups"]:
            self.assertIn(colmar,filter_map_places(rows,group=group))
        self.assertEqual(map_group_counts(rows)["Base candidata"],len(candidates))
        self.assertEqual(map_group_counts(rows)["Na minha lista"],1)
        self.assertEqual(map_group_counts(rows)["No roteiro"],1)
        self.assertNotIn("Base candidata",next(p for p in rows if p["id"]=="maiori")["ux93_groups"])
        self.assertEqual(colmar["status"],"opcional")  # historical color unchanged

    def test_map01_real_app_filters_and_warnings(self):
        from pathlib import Path
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        from attractions_model import load_attractions
        from itinerary_flow_model import add_undated_choices, FRANCE_STAGE, ITALY_STAGE
        from trip01_supplemental_discovery import build_trip_discovery
        from ux502_destination_interests_model import empty_interests,set_interest

        catalog=load_attractions()
        discovery=build_trip_discovery()
        with patch("destination_photo_assets.preferred_destination_photo",return_value=None):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),
                                  default_timeout=120).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            plan=add_undated_choices(app.session_state["advisor_plan"],catalog,["colmar","obernai"],FRANCE_STAGE)
            plan=add_undated_choices(plan,catalog,["italy_ravello"],ITALY_STAGE)
            wishes=empty_interests()
            for key in ("colmar","obernai","italy_ravello","paris"):
                wishes=set_interest(wishes,key,"interested",discovery)
            app.session_state["advisor_plan"]=deepcopy(plan)
            app.session_state["ux502_interests"]=deepcopy(wishes)
            app.button(key="ux_sidebar_nav_1").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Mapa").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertFalse(any("sem ponto no mapa" in x.value for x in [*app.caption,*app.warning]))
            self.assertTrue(any("4 lugar(es) da lista" in x.value and "3 no roteiro" in x.value
                                for x in app.caption))
            for group in ("Na minha lista","No roteiro","Base candidata"):
                app.selectbox(key="ux93_map_focus").set_value(group).run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertIn("Colmar · França",app.selectbox(key="ux93_map_detail").options)
            app.selectbox(key="ux93_map_focus").set_value("No roteiro").run()
            app.selectbox(key="ux93_map_stage").set_value("Itália").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.selectbox(key="ux93_map_detail").options,["Ravello · Itália"])
            self.assertEqual(app.session_state["advisor_plan"],plan)
            self.assertEqual(app.session_state["ux502_interests"],wishes)

    def test_invalid_group_rejected_and_empty_selection_is_safe(self):
        with self.assertRaises(ValueError):
            filter_map_places([],group="Reservados")
        with self.assertRaises(ValueError):
            filter_map_places([],stage="Outros")
        self.assertEqual(filter_map_places([]),[])


if __name__=="__main__":
    unittest.main()
