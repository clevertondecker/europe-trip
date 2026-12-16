"""UX121 overview: group-aware projection, CTA routing and no persisted writes."""
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from attractions_model import load_attractions
from trip_plan_model import new_plan
from itinerary_flow_model import add_undated_choices, FRANCE_STAGE, ITALY_STAGE
from ux502_destination_interests_model import empty_interests,set_interest
from trip01_supplemental_discovery import build_exploration_discovery
from ux_planning_journey_model import project_planning
from ux45_outing_contract import apply_outing
from ux48_weekend_groups_model import empty_groups,create_group,available_weekends
from planning_store import add_assignment


class OverviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=load_attractions()
        cls.discovery=build_exploration_discovery()

    def setUp(self):
        self.plan=add_undated_choices(new_plan(base="metz"),self.catalog,
            ["basel","colmar","interlaken","obernai","strasbourg"],FRANCE_STAGE)
        self.wishes=set_interest(empty_interests(),"paris","interested",self.discovery)
        self.groups=empty_groups(self.plan)

    def project(self,saved=False):
        before=deepcopy((self.plan,self.wishes,self.groups))
        view=project_planning(self.plan,self.wishes,self.discovery,self.catalog,
                              private_saved=saved,weekend_groups=self.groups)
        self.assertEqual((self.plan,self.wishes,self.groups),before)
        return view

    def test_italian_duration_impact_matches_adoption_contract(self):
        from italy_honeymoon_ui import _duration_impact
        from itinerary_flow_model import italy_starter_preview, adopt_italy_starter
        from italy_honeymoon_model import load_honeymoon
        from datetime import date,timedelta
        plan=new_plan()
        before=deepcopy(plan)
        scenario=next(s for s in load_honeymoon()["scenarios"] if s["id"]=="balanced")
        for days in (10,15):
            config=dict(rome_nights=scenario["rome_nights"],naples_nights=scenario["naples_nights"],
                        coast_nights=days-1-scenario["rome_nights"]-scenario["naples_nights"],
                        coast_base=scenario["coast_base"])
            preview=italy_starter_preview(plan,self.catalog,"balanced",configuration=config)
            self.assertIsNone(preview["conflict"])
            adopted=adopt_italy_starter(plan,self.catalog,"balanced",configuration=config,confirmed=True)
            impact=_duration_impact(plan,days)
            self.assertEqual(impact["delta"],preview["italy_days_delta"])
            self.assertEqual(impact["total"],adopted["total_days"])
            self.assertEqual(impact["europe_after"],adopted["total_days"]-adopted["italy_days"])
            self.assertEqual(impact["remaining_vacation"],adopted["vacation_days"]-adopted["italy_days"]-adopted["setup_days"])
            self.assertEqual(impact["transition_after"],date.fromisoformat(adopted["departure_date"])+timedelta(days=adopted["italy_days"]))
            self.assertEqual(plan,before)

    def test_italian_duration_conflict_is_visible_before_adoption(self):
        from itinerary_flow_model import italy_starter_preview
        from italy_honeymoon_model import load_honeymoon
        from italy_honeymoon_ui import _duration_impact
        plan=new_plan()
        plan.update(vacation_days=20,setup_days=5)
        before=deepcopy(plan)
        scenario=next(s for s in load_honeymoon()["scenarios"] if s["id"]=="balanced")
        config=dict(rome_nights=scenario["rome_nights"],naples_nights=scenario["naples_nights"],
                    coast_nights=14-scenario["rome_nights"]-scenario["naples_nights"],
                    coast_base=scenario["coast_base"])
        self.assertEqual(_duration_impact(plan,15)["remaining_vacation"],0)
        self.assertIn("Férias insuficientes",italy_starter_preview(
            plan,self.catalog,"balanced",configuration=config)["conflict"])
        app=AppTest.from_string("from italy_honeymoon_ui import render_italy_honeymoon\nrender_italy_honeymoon()",default_timeout=120)
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.run()
        next(w for w in app.slider if w.label=="Duração da lua de mel").set_value(15).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Férias insuficientes para esta duração" in w.value for w in app.warning))
        self.assertTrue(app.button(key="italy_starter_open").disabled)
        self.assertEqual(app.session_state["advisor_plan"],before)

    def test_stale_public_task_event_cannot_leave_italian_context(self):
        from ux64_navigation_ui import apply_widget_change, PUBLIC_WIDGET, SECONDARY_WIDGET
        from ux_navigation import set_task
        from ux64_navigation_model import select_public_task
        state={}
        select_public_task(state,"Planejar","Visão geral")
        state["ux_improve_view"]="Itália"
        set_task(state,"Meu roteiro","Melhorar meu roteiro")
        # Simulate a late value delivered by the previous public selector.
        state[PUBLIC_WIDGET]="Visão geral"
        apply_widget_change(state,PUBLIC_WIDGET,"Planejar")
        self.assertEqual((state["ux_area"],state["ux_section"],state["ux_improve_view"]),
                         ("Meu roteiro","Melhorar meu roteiro","Itália"))
        state[SECONDARY_WIDGET]=None
        apply_widget_change(state,SECONDARY_WIDGET,"Planejar")
        self.assertEqual(state["ux_section"],"Melhorar meu roteiro")
        # An explicit selection in the currently rendered selector still exits.
        state[SECONDARY_WIDGET]="Meus destinos"
        apply_widget_change(state,SECONDARY_WIDGET,"Planejar")
        self.assertEqual((state["ux_area"],state["ux_section"]),
                         ("Meu roteiro","Meu planejamento"))
        # A delayed secondary event must not override the new public route.
        state[SECONDARY_WIDGET]="Visão geral"
        apply_widget_change(state,SECONDARY_WIDGET,"Planejar")
        self.assertEqual(state["ux_section"],"Meu planejamento")

    def test_italian_overview_handoff_generation_keeps_route_and_official_plan(self):
        from tests.nav_helpers import open_public
        from tools.visual_qa.global_qa.fixtures import build_fixture

        plan,wishes=build_fixture("filled")
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120)
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            app.session_state["advisor_plan"]=deepcopy(plan)
            app.session_state["ux502_interests"]=deepcopy(wishes)
            open_public(app,"Planejar","Visão geral")
            before=deepcopy(app.session_state["advisor_plan"])
            interests=deepcopy(app.session_state["ux502_interests"])
            app.button(key="ux121_italy_proposal").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual((app.session_state["ux_area"],app.session_state["ux_section"],
                              app.session_state["ux_improve_view"]),
                             ("Meu roteiro","Melhorar meu roteiro","Itália"))
            self.assertEqual(app.segmented_control(key="ux64_secondary_task").value,None)
            self.assertNotIn("ux64_public_task",{w.key for w in app.segmented_control})
            self.assertEqual(app.button(key="ita05c_apply_program").label,"Montar sugestão de roteiro")
            self.assertTrue(any(c.value=="Modelo inicial · personalize com os lugares que deseja conhecer."
                                for c in app.caption))
            app.button(key="ita05c_apply_program").click().run()
            for rerun in (False,True):
                if rerun:
                    app.run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertEqual((app.session_state["ux_area"],app.session_state["ux_section"],
                                  app.session_state["ux_improve_view"]),
                                 ("Meu roteiro","Melhorar meu roteiro","Itália"))
                self.assertTrue(any(c.value=="Sugestão personalizada · você pode editar dias e experiências antes de confirmar."
                                    for c in app.caption))
                self.assertEqual(app.session_state["advisor_plan"],before)
                self.assertEqual(app.session_state["ux502_interests"],interests)
                self.assertNotIn("ux121_italy_proposal",{b.key for b in app.button})
                self.assertIsNone(app.segmented_control(key="ux64_secondary_task").value)
            app.segmented_control(key="ux64_secondary_task").set_value("Meus destinos").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.segmented_control(key="ux64_public_task").value,"Meus destinos")
            self.assertEqual(app.session_state["advisor_plan"],before)
            self.assertEqual(app.session_state["ux502_interests"],interests)

    def test_overview_base_research_handoff_preserves_plan_and_wishes(self):
        from tests.nav_helpers import open_public
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from copy import deepcopy
        plan,wishes=build_fixture("filled")
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120)
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            app.session_state["advisor_plan"]=deepcopy(plan)
            app.session_state["ux502_interests"]=deepcopy(wishes)
            open_public(app,"Planejar","Visão geral")
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertIn("ux130_overview_compare",{b.key for b in app.button})
            self.assertEqual(app.session_state["advisor_plan"],plan)
            app.button(key="ux130_overview_compare").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["advisor_plan"],plan)
            self.assertEqual(app.session_state["ux502_interests"],wishes)
            self.assertEqual(app.session_state["ux64_public_task"],"Comparar bases")
            self.assertIn("rec03a_confirm_subset",{b.key for b in app.button})

    def test_duration_strip_uses_actual_days(self):
        from ux121_overview_ui import duration_markup
        markup=duration_markup(15,70)
        self.assertIn("Itália: 15 dias; Temporada europeia: 55 dias",markup)
        self.assertIn("flex:15;",markup)
        self.assertIn("flex:55;",markup)

    def test_saved_undated_trip_has_same_next_action(self):
        for saved in (False,True):
            view=self.project(saved)
            self.assertEqual(view["next"],"organize")
            self.assertEqual(view["next_stage"],FRANCE_STAGE)
            self.assertEqual((view["counts"]["planned"],view["counts"]["organized"],len(view["pending"])),(5,0,5))
            self.assertEqual(view["stages"][ITALY_STAGE]["days"],10)
            self.assertEqual(view["stages"][FRANCE_STAGE]["days"],60)
            self.assertEqual(view["stages"][ITALY_STAGE]["planned"],0)
            self.assertEqual(view["unsupported"][0]["id"],"paris")
            self.assertFalse(view["commitments"])

    def test_group_interval_is_not_individual_commitment(self):
        self.plan,_=apply_outing(self.plan,self.catalog,"colmar",[],"Férias restantes",confirmed=True)
        dates=[r["start"] for r in available_weekends(self.groups,self.plan,self.catalog)
               if r["status"]=="livre · não reservado"]
        self.plan=add_assignment(self.plan,dates[-1],"strasbourg")
        self.groups=create_group(self.groups,self.plan,self.catalog,name="Suíça",
                                 destinations=["basel","interlaken"])
        self.assertEqual(self.project()["counts"]["organized"],2)
        from ux48_weekend_groups_model import update_group
        self.groups=update_group(self.groups,self.plan,self.catalog,self.groups["groups"][0]["id"],
                                 start_date=dates[0])
        view=self.project(True)
        self.assertEqual(view["counts"]["organized"],4)
        self.assertEqual(view["counts"]["dated"],1)
        self.assertEqual(len(view["commitments"]),3)
        self.assertEqual([e["kind"] for e in view["commitments"]],["group","individual","individual"])
        period_only=view["commitments"][-1]
        self.assertEqual(period_only["name"],"Colmar")
        self.assertEqual(period_only["period"],"Férias restantes")
        self.assertIsNone(period_only["start"])
        self.assertIsNone(period_only["end"])
        self.assertEqual(view["stages"][FRANCE_STAGE]["groups"],1)
        self.assertEqual(view["stages"][FRANCE_STAGE]["pending"],1)
        self.plan,_=apply_outing(self.plan,self.catalog,"obernai",[],"Férias restantes",confirmed=True)
        self.assertEqual(self.project()["next"],"review")

    def test_eligible_before_organization(self):
        self.wishes=set_interest(self.wishes,"angers","interested",self.discovery)
        self.wishes=set_interest(self.wishes,"brussels","must_visit",self.discovery)
        self.assertEqual(self.project()["next"],"build")

    def test_overview_public_stage_navigation_and_local_finance(self):
        source="""
import streamlit as st
from planning_session import active_plan
from attractions_model import load_attractions
from ux_planning_journey_ui import render_planning_journey,apply_planning_request
apply_planning_request(st.session_state)
render_planning_journey(active_plan(),load_attractions(),summary_only=True)
"""
        app=AppTest.from_string(source,default_timeout=90)
        app.session_state["advisor_plan"]=deepcopy(self.plan)
        app.session_state["ux502_interests"]=deepcopy(self.wishes)
        app.session_state["ux36_cloud_status"]="Conflito de versão"
        app.session_state["ux48_weekend_groups"]=deepcopy(self.groups)
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual({m.label:int(m.value) for m in app.metric},
                             {"Desejados":1,"Incluídos":5,"Organizados":0,"A organizar":5})
            self.assertTrue(any("Metz" in c.value for c in app.caption))
            self.assertTrue(any("Conflito de versão" in m.value for m in app.markdown))
            self.assertTrue(any("Estimativa do roteiro: a verificar" == c.value for c in app.caption))
            self.assertIn("ux121_italy_proposal",{b.key for b in app.button})
            self.assertEqual(app.button(key="flow_journey_primary").label,"Organizar visitas pendentes")
            self.assertFalse(any((b.key or "").startswith("flow_edit_save_") for b in app.button))
            app.button(key="flow_journey_primary").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["ux_section"],"Organizar viagem")
            self.assertEqual(app.session_state["flow_active_stage"],FRANCE_STAGE)
            self.assertEqual(app.session_state["advisor_plan"],self.plan)
            self.assertEqual(app.session_state["ux502_interests"],self.wishes)
            self.assertEqual(app.session_state["ux48_weekend_groups"],self.groups)


    def overview_app(self,plan,wishes):
        source="""
import streamlit as st
from planning_session import active_plan
from attractions_model import load_attractions
from ux_planning_journey_ui import render_planning_journey, apply_planning_request
from ux504_guided_journey_model import apply_navigation_request
apply_navigation_request(st.session_state)
apply_planning_request(st.session_state)
if st.session_state.get("ux_area") == "Explorar":
    from ux501_destination_discovery_ui import render_independent_destination_discovery
    render_independent_destination_discovery()
else:
    render_planning_journey(active_plan(),load_attractions(),summary_only=True)
"""
        app=AppTest.from_string(source,default_timeout=90)
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.session_state["ux502_interests"]=deepcopy(wishes)
        return app

    def test_europe_discovery_handoff_preserves_italian_filters(self):
        plan=add_undated_choices(new_plan(),self.catalog,["italy_rome"],ITALY_STAGE)
        wishes=empty_interests()
        app=self.overview_app(plan,wishes)
        italian={"ux501_search":"Roma","ux501_country":"Itália","ux501_categories":[],"ux501_page":2}
        app.session_state["ux501_active_stage"]=ITALY_STAGE
        app.session_state["ux502_italy_discovery_filters"]=deepcopy(italian)
        app.session_state["ux501_search"]="Roma"
        with patch("continuity_ui._private_store",return_value=None), \
             patch("ux501_destination_discovery_ui.resolve_destination_photos",return_value={}):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.button(key="ux121_europe_discover").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["ux501_active_stage"],FRANCE_STAGE)
            self.assertEqual(app.session_state["ux_area"],"Explorar")
            self.assertEqual(app.session_state["ux502_italy_discovery_filters"],italian)
            self.assertEqual(app.session_state["ux502_discovery_filters"]["ux501_search"],"")
            self.assertEqual(app.segmented_control(key="ux501_stage_selector").value,FRANCE_STAGE)
            self.assertEqual(app.text_input(key="ux501_search").value,"")
            self.assertEqual(app.selectbox(key="ux501_country").value,"Todos os países")
            cards=[b.key.removeprefix("ux502_add_") for b in app.button
                   if b.key and b.key.startswith("ux502_add_")]
            self.assertTrue(cards)
            self.assertTrue(set(cards) <= {d["id"] for d in self.discovery["destinations"]})
            self.assertFalse(any(key.startswith("italy_") for key in cards))
            self.assertTrue(any("Descobrir destinos" in m.value for m in app.markdown))
            self.assertEqual(app.session_state["advisor_plan"],plan)
            self.assertEqual(app.session_state["ux502_interests"],wishes)

    def test_commitment_period_labels_use_public_european_names(self):
        source="""
from ux121_overview_ui import _render_commitments
_render_commitments({"commitments":[
    {"kind":"individual","name":"Colmar","stage":"França",
     "start":None,"end":None,"period":"Durante a estadia na França"},
    {"kind":"group","name":"Suíça","stage":"França",
     "start":None,"end":None,"period":"Primeiro fim de semana na França"},
    {"kind":"individual","name":"Roma","stage":"Itália",
     "start":None,"end":None,"period":"Durante Roma"},
]})
"""
        app=AppTest.from_string(source).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        content=" ".join(m.value for m in app.markdown)
        self.assertIn("Durante a temporada europeia · data a definir",content)
        self.assertIn("Primeiro fim de semana da temporada europeia · data a definir",content)
        self.assertIn("Durante Roma · data a definir",content)
        self.assertNotIn("na França",content)
        self.assertEqual(sum("não reservado" in c.value for c in app.caption),3)

    def test_inclusion_and_organization_are_independent(self):
        wishes=set_interest(self.wishes,"brussels","must_visit",self.discovery)
        app=self.overview_app(self.plan,wishes)
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.button(key="flow_journey_primary").label,"Incluir destinos da minha lista")
            self.assertIn("ux121_destinations_"+FRANCE_STAGE,{b.key for b in app.button})
            self.assertEqual([b.key for b in app.button if b.proto.type=="primary"],["flow_journey_primary"])
            app.button(key="ux121_organize_"+FRANCE_STAGE).click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["flow_journey_view"],"organize")
            self.assertEqual(app.session_state["flow_active_stage"],FRANCE_STAGE)
            self.assertEqual(app.session_state["advisor_plan"],self.plan)
            self.assertEqual(app.session_state["ux502_interests"],wishes)

    def test_review_primary_precedes_stage_actions_and_preserves_plan(self):
        plan=add_undated_choices(new_plan(),self.catalog,["colmar"],FRANCE_STAGE)
        plan,_=apply_outing(plan,self.catalog,"colmar",[],"Férias restantes",confirmed=True)
        wishes=empty_interests()
        app=self.overview_app(plan,wishes)
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            keys=[b.key for b in app.button]
            self.assertEqual(app.button(key="flow_journey_primary").label,"Consultar meus destinos")
            self.assertLess(keys.index("flow_journey_primary"),keys.index("ux121_italy_proposal"))
            self.assertEqual([b.key for b in app.button if b.proto.type=="primary"],["flow_journey_primary"])
            self.assertNotIn("ux121_save_review",keys)
            app.button(key="flow_journey_primary").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["ux_section"],"Meu planejamento")
            self.assertEqual(app.session_state["advisor_plan"],plan)

    def test_empty_and_missing_photos_remain_actionable(self):
        plan=new_plan()
        app=self.overview_app(plan,empty_interests())
        with patch("continuity_ui._private_store",return_value=None), \
             patch("ux100_base_card_photos.base_card_photo_record",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual([b.key for b in app.button if b.proto.type=="primary"],["flow_journey_primary"])
            self.assertIn("ux121_italy_proposal",{b.key for b in app.button})
            self.assertIn("ux121_europe_discover",{b.key for b in app.button})
            self.assertEqual(sum("ux100-photo-fallback" in m.value for m in app.markdown),2)
            self.assertTrue(any("Nenhuma visita ou viagem" in c.value for c in app.caption))
            self.assertEqual(app.session_state["advisor_plan"],plan)

    def test_legacy_proposal_with_different_duration_does_not_show_stale_stays(self):
        from italy_honeymoon_model import load_honeymoon, proposal_snapshot
        plan=new_plan()
        plan["italy_days"]=15
        plan["italy_proposal"]=proposal_snapshot(load_honeymoon(),"balanced")
        app=self.overview_app(plan,empty_interests())
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("duração anterior" in c.value for c in app.caption))
            self.assertFalse(any("Hospedagens propostas:" in c.value for c in app.caption))
            self.assertEqual(app.session_state["advisor_plan"],plan)

    def test_visual_budget_uses_route_estimate_and_preserves_local_cost_warnings(self):
        source="""
from itinerary_flow_ui import _compact_budget
from trip_plan_model import new_plan
from attractions_model import load_attractions
from data_model import load_data
plan = new_plan(base="freiburg")
plan.update(total_days=65, italy_days=15)
_compact_budget(plan, load_attractions(), load_data(), False, show_link=False, visual=True)
"""
        app=AppTest.from_string(source,default_timeout=90).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Subtotal das despesas consideradas" == m.label for m in app.metric))
        self.assertTrue(any("Nenhum passeio europeu selecionado" in c.value for c in app.caption))
        self.assertTrue(any("15 dias" in c.value and "10 dias" in c.value
                            and "não utilizada como substituição" in c.value for c in app.caption))
        self.assertTrue(any("Cálculo italiano bloqueado" in c.value
                            and "sem subtotal fundamentado" in c.value for c in app.caption))
        self.assertTrue(any("França" in w.value for w in app.warning))
        self.assertFalse(any("Margem nominal" == c.value or "Teto oficial" == c.value for c in app.caption))
        with patch("route_budget_model.route_budget_projection",return_value={"available":False}):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Estimativa do roteiro indisponível" in w.value for w in app.warning))
            self.assertFalse(any("Subtotal das despesas consideradas" == m.label for m in app.metric))

    def test_research_only_overview_opens_catalog_without_mutation(self):
        source="""
import streamlit as st
from planning_session import active_plan
from attractions_model import load_attractions
from ux_planning_journey_ui import render_planning_journey
render_planning_journey(active_plan(),load_attractions(),
    summary_only=st.session_state.get("ux_section")!="Organizar viagem")
"""
        app=AppTest.from_string(source,default_timeout=90)
        plan=new_plan()
        wishes=set_interest(empty_interests(),"angers","must_visit",self.discovery)
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.session_state["ux502_interests"]=deepcopy(wishes)
        app.session_state["ux_area"]="Meu roteiro"
        app.session_state["ux_section"]="Visão geral"
        app.session_state["flow_journey_identity"]=(None,plan["plan_id"])
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.button(key="flow_journey_primary").label,"Adicionar pelo catálogo de passeios")
            self.assertIn("ux130_overview_compare",{b.key for b in app.button})
            app.button(key="flow_journey_primary").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["ux_section"],"Organizar viagem")
            self.assertTrue(app.session_state["flow_add_open"])
            self.assertIn("flow_add_confirm",{b.key for b in app.button})
            self.assertEqual(app.session_state["advisor_plan"],plan)
            self.assertEqual(app.session_state["ux502_interests"],wishes)
