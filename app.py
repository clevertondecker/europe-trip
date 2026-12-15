"""Europa 2027 — Streamlit travel + planning dashboard (read-only MVP)."""
from __future__ import annotations

from html import escape
import logging
from pathlib import Path

import streamlit as st

from data_model import STATUS_LABEL, calculate_scenario, get_scenario, load_data, money_brl, select_places
from map_presentation_ui import render_map_view
from drive_sync import load_live_updates, update_map_places
from city_compare import load_cities
from city_research import load_audit
from city_market import load_market, observed_rent_summary
from city_research_round2 import load_round2
from itinerary_planner import load_itinerary, select_outings, basket_totals, visible_map_places
from italy_honeymoon_ui import render_italy_honeymoon
from catalog import build_catalog, filter_catalog
from unified_budget import resolve_french_budget, scenario_total
from official_budget_model import (official_budget_for_plan, official_simulation_result,
                                   REFERENCE_EUR_BRL, REFERENCE_CHF_BRL)
from calendar_model import calendar_plan
from route_preview import route_endpoints
from attractions_ui import render_explorer
from ux501_destination_discovery_ui import render_independent_destination_discovery
from rec03a_suggestions_ui import render_recommendation_activity
from rec03a_session import apply_navigation as apply_recommendation_navigation, sync_identity, identity_token, SUGGESTED
from rec03b_handoff_ui import render_notice, render_profile_context, render_contextual_map, render_planning_return
from rec03b_handoffs import CONTEXT
from rec04_simulation_handoff import apply_simulation_request
from rec04_simulation_ui import (render_simulation_context,render_optional_housing_commitments)
from sidebar_account_ui import account_view_state, _logged_in_user
from travel_advisor_ui import _owner_config
from travel_advisor_ui import render_advisor, _recover_saved_plan, _secure_save, _owner_signed_in
from sidebar_account_ui import render_sidebar_account
from ux64_navigation_model import public_area, select_public_area
from ux64_navigation_ui import render_public_task_tabs
from travel_dashboard_ui import render_trip_dashboard
from itinerary_flow_ui import render_itinerary_workbench
from ux_planning_journey_ui import render_planning_journey, apply_planning_request
from smart_calendar_ui import render_smart_calendar
from ux37_next_actions_ui import render_next_actions,render_return_to_summary
from continuity_ui import (apply_pending_restore,render_continuity_panel,
                           restore_private_on_start,autosave_private_if_requested,private_status_label)
from planning_context_ui import (render_context,render_home_continue,
                                 render_breadcrumb,return_to_edit,show_settings)
from base_explorer_ui import render_base_explorer
from base_change_ui import render_base_change
from city_decision_ui import render_city_decision
from budget_sections_ui import render_budget_summary, render_budget_details
from ux_shared_ui_presentation import page_header, kpi_cards, section_heading
from base_scenario_model import base_options, hypothetical_city_name, expanded_rail_routes
from base_research_expanded_model import load_research, find_city, observed_housing
from base_scenario_ui import render_scenario_impact
from exploratory_selection import sync_city_widget, set_city_from_widget
from ux_navigation import (AREAS as UX_AREAS, SECTIONS as UX_SECTIONS, DESCRIPTIONS as UX_DESCRIPTIONS,
                           LEGACY_PAGES, LEGACY_ITINERARY, RESEARCH_OPTIONS, SUGGESTION_OPTIONS,
                           GUIDES as UX_GUIDES,
                           bootstrap as bootstrap_ux, apply as apply_ux,
                           set_task as set_ux_task, set_area as set_ux_area,
                           set_from_legacy as set_ux_legacy, route as ux_route)
from planning_session import bootstrap as bootstrap_trip, active_plan, update_fields
from planning_store import summary as planning_summary
from ux504_guided_journey_model import apply_navigation_request
from ux504_guided_journey_ui import render_guided_home, render_contextual_shortcuts
from planning_status import save_label
from attractions_model import load_attractions, load_base_routes, places_for_base, excursions_overage_brl, package_cost

st.set_page_config(page_title="Nossa Europa 2027", page_icon="🌍", layout="wide", initial_sidebar_state="expanded")

# Initialize the single plan before any page-specific widgets.
# Authenticated new sessions recover the latest saved GitHub plan.
_recover_saved_plan()
bootstrap_trip()
_rec_config = _owner_config()
_rec_user = (_logged_in_user() if _rec_config.get('google_configured') and _rec_config.get('owner_email') else None)
sync_identity(st.session_state, identity_token(account_view_state(_rec_config, _rec_user), _rec_user))
# Manual recovery is committed before nav/widgets; no automatic cloud writes.
apply_pending_restore(load_attractions())
restore_private_on_start(load_attractions())
from comparison_destinations_model import guard_comparison_revision_context
guard_comparison_revision_context(st.session_state)
restored_mode=st.session_state.pop("ux_pending_mode",None)
if restored_mode in ("Oficial","Simulação"):
    st.session_state["ux_mode"]=restored_mode
    st.session_state["ux_mode_value"]=restored_mode
# Restore saved exploratory durations before any Streamlit widget is rendered.
restored_days=st.session_state.pop("ux_pending_days",None)
if restored_days is not None:
    st.session_state["ux_days"]=max(30,min(80,int(restored_days)))
    st.session_state["ux_days_value"]=st.session_state["ux_days"]
    st.session_state["unified_stay"]=st.session_state["ux_days"]
if st.session_state.pop("fin12b_preset_navigation",None)==(st.session_state.get("advisor_plan") or {}).get("plan_id") and st.session_state.get("advisor_plan"):
    st.session_state["itinerary_section"]="Meus passeios"
bootstrap_ux(st.session_state)
apply_navigation_request(st.session_state)
apply_recommendation_navigation(st.session_state)
apply_planning_request(st.session_state)
if apply_simulation_request(st.session_state):
    st.session_state["ux127_custom_simulation"]=True
from financial_quote_handoff import (apply_reference_request, restore_simulation,
    remember_simulation, ACTIVE as FIN05D_ACTIVE)
if apply_reference_request(st.session_state,active_plan()):
    st.session_state["ux127_custom_simulation"]=True
from financial_review_handoff import (apply_review, review_focus, confirm_reset, cancel_review, enter_simulations,
    STAGES, STAGE_WIDGET, restore_review_stage, remember_review_stage)
_fin06b1_pending_review=apply_review(st.session_state,active_plan())
# Legacy outing handoffs must reach the single editor rather than the summary.
if ((st.session_state.get("ux_area"),st.session_state.get("ux_section"))==("Meu roteiro","Meu planejamento")
        and st.session_state.get("ux45_origin") and st.session_state.get("flow_edit_target")):
    set_ux_task(st.session_state,"Meu roteiro","Organizar viagem")
    st.session_state["flow_journey_view"]="organize"
    st.session_state["ux_organize_view"]="Por período ou data"
# One global exploratory base, separate from the approved TripPlan.
_all_bases=base_options(include_candidates=True)
_base_details={item["id"]:item for item in _all_bases}
_candidate=st.session_state.get("scenario_base_selected",active_plan()["base_city"])
if _candidate not in _base_details:
    _candidate=active_plan()["base_city"]
st.session_state["scenario_base_selected"]=_candidate
st.session_state.setdefault("ux_mode","Oficial")
st.session_state.setdefault("ux_mode_value",st.session_state["ux_mode"])
st.session_state.setdefault("ux_days",active_plan()["total_days"]-active_plan()["italy_days"])
st.session_state.setdefault("ux_days_value",st.session_state["ux_days"])
st.session_state.setdefault("unified_stay",st.session_state["ux_days"])
if st.session_state.get("scenario_sidebar")!=_candidate:
    st.session_state["scenario_sidebar"]=_candidate
# UX75: clear any stale legacy public-autosave intent without publishing.
st.session_state.pop("advisor_autosave_pending", None)
st.session_state["advisor_autosave_optin"] = False
autosave_private_if_requested(load_attractions())
data = load_data()

@st.cache_data(ttl=300, show_spinner=False)
def fetch_live():
    # st.secrets does not exist locally until configured; never log secret contents.
    credentials = dict(st.secrets["gcp_service_account"])
    return load_live_updates(credentials)

sync_status = "snapshot"
sync_time = ""
sync_error = ""
sync_sources = {name: {"status": "snapshot"} for name in ("decisions", "tasks", "finance")}
sync_issues = []
try:
    if "gcp_service_account" in st.secrets:
        live = fetch_live()
        sync_time = live["synced_at"]
        sync_sources.update(live["source_status"])
        sync_issues = live["issues"]
        if sync_sources["decisions"]["status"] == "live":
            data["decisions"] = live["decisions"]
            data["places"] = update_map_places(data["places"], data["decisions"])
        if sync_sources["tasks"]["status"] == "live":
            data["tasks"] = live["tasks"]
        if sync_sources["finance"]["status"] == "live":
            data["budget_scenarios"] = live["budget_scenarios"]
            data["timeline"] = live["timeline"]
            data.update(live["trip_metadata"])
        if all(value["status"] == "live" for value in sync_sources.values()):
            sync_status = "live"
        elif any(value["status"] == "live" for value in sync_sources.values()):
            sync_status = "partial"
except Exception as exc:
    sync_error = type(exc).__name__

# FIN12B uses the same current financial inputs as Despesas, not a stale snapshot.
st.session_state["fin12b_finance_context"]={"data":data,"source_live":sync_sources["finance"]["status"]=="live"}

st.markdown("<style>" + (Path(__file__).resolve().parent / "assets" / "styles.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)


def link(label: str, key: str) -> None:
    url = data["sources"].get(key)
    if url:
        st.link_button(label, url, width="stretch")


def note(msg: str) -> None:
    st.markdown(f'<div class="note">{escape(msg)}</div>', unsafe_allow_html=True)


def section(text: str) -> None:
    st.markdown(f'<div class="section-title">{escape(text)}</div>', unsafe_allow_html=True)


def map_view(places: list[dict], height: int = 430, show_labels: bool = True,
             center: tuple[float, float] | None = None, zoom: float = 4.0) -> None:
    """Backward-compatible app entrypoint forwarding to isolated renderer."""
    render_map_view(places,height=height,show_labels=show_labels,
                    center=center,zoom=zoom)


def render_source_documents() -> None:
    """Global provenance links, mounted only in sidebar Drive details."""
    for title,key in [("Estado atual","decisions"),("Planilha financeira","spreadsheet"),
                       ("Markdown completo","knowledge"),("Pendências","tasks"),
                       ("Guia do projeto","guide"),("Proveniência de pesquisas","evidence")]:
        st.markdown(f"- [{title}]({data['sources'][key]})")
    st.markdown(f"Crédito da fotografia: [{data['hero_image_credit']}]({data['hero_image_credit_url']}).")
    st.caption("Finanças: estimativas, não cotações ou reservas. Mapa: referências geográficas, não rotas contratadas.")


def navigate_to_base_explorer() -> None:
    """Change navigation in a widget callback, before the sidebar is rendered."""
    st.session_state["main_navigation"] = "Roteiro"
    st.session_state["itinerary_section"] = "Explorar bases"
    st.session_state["base_explorer_mode"] = "Destinos próximos"


def navigate_to_consultor() -> None:
    """Open the contextual planning tools through the canonical internal route."""
    st.session_state.pop("ux125b_focused_guide", None)
    st.session_state["ux_improve_view"] = "Consultor de passeios"
    set_ux_task(st.session_state, "Meu roteiro", "Melhorar meu roteiro")


def _ux64_legacy_sidebar_clicked(area: str) -> None:
    # Original indexed controls remain reachable in advanced navigation.
    st.session_state.pop("ux125b_focused_guide", None)
    st.session_state.pop("ux45_origin", None)
    st.session_state.pop("flow_edit_target", None)
    set_ux_area(st.session_state, area)


def _ux_sidebar_button_clicked(area: str) -> None:
    """Public navigation uses the preexisting legacy router, not a second plan."""
    st.session_state.pop("ux45_origin",None)
    st.session_state.pop("flow_edit_target",None)
    select_public_area(st.session_state,area)


def _ux_section_changed() -> None:
    # A repeated click may yield None in Streamlit. Preserve the return
    # handoff unless the user actually selects a different task.
    requested=st.session_state["ux_section"]
    if requested is not None and requested!=st.session_state.get("_ux_last_section"):
        st.session_state.pop("ux125b_focused_guide",None)
    if requested is not None and requested!=st.session_state.get("_ux_last_section"):
        st.session_state.pop("ux45_origin",None)
        st.session_state.pop("flow_edit_target",None)
    set_ux_task(st.session_state,st.session_state["ux_area"],requested)


def _ux_aux_changed() -> None:
    if st.session_state.get("ux_organize_view")=="Calendário inteligente":
        st.session_state["ux35_stage"]=st.session_state.get("flow_active_stage","Itália")
    apply_ux(st.session_state)


def _ux_legacy_page_changed() -> None:
    set_ux_legacy(st.session_state,st.session_state["main_navigation"],
                  st.session_state.get("itinerary_section"),
                  st.session_state.get("guide_section"))


def _ux_budget_days_changed() -> None:
    st.session_state["ux_days"]=st.session_state["unified_stay"]
    st.session_state["ux_days_value"]=st.session_state["unified_stay"]


def _ux_next_task(area:str,task:str) -> None:
    set_ux_task(st.session_state,area,task)


def _ux125b_open_base_studies() -> None:
    """Open specialist research without competing with the public comparison."""
    st.session_state["ux_improve_view"]="Guias especializados"
    st.session_state["ux_guide_view"]="Estudos de cidades-base"
    st.session_state["ux125b_focused_guide"]="Estudos de cidades-base"
    set_ux_task(st.session_state,"Meu roteiro","Melhorar meu roteiro")


def _ux125b_open_base_outings() -> None:
    """Keep the legacy itinerary actions available without mounting a second catalog."""
    st.session_state["ux_improve_view"]="Guias especializados"
    st.session_state["ux_guide_view"]="Explorar atrações"
    st.session_state["ux125b_focused_guide"]="Explorar atrações"
    set_ux_task(st.session_state,"Meu roteiro","Melhorar meu roteiro")


def _ux_mode_changed() -> None:
    st.session_state["ux_mode_value"]=st.session_state["ux_mode"]
    if (st.session_state.get("ux_area"),st.session_state.get("ux_section"))==("Orçamento","Simulações"):
        st.session_state["ux127_custom_simulation"]=st.session_state["ux_mode"]=="Simulação"
    official=active_plan()["base_city"]
    if st.session_state["ux_mode"]=="Oficial":
        previous=st.session_state.get("scenario_base_selected",official)
        if previous!=official:
            st.session_state["ux_last_candidate"]=previous
        st.session_state["scenario_base_selected"]=official
        st.session_state["scenario_sidebar"]=official
    else:
        candidate=st.session_state.get("ux_last_candidate",official)
        if candidate not in _base_details:
            candidate=official
        st.session_state["scenario_base_selected"]=candidate
        st.session_state["scenario_sidebar"]=candidate


with st.sidebar:
    if "advisor_autosave_notice" in st.session_state:
        st.success(st.session_state.pop("advisor_autosave_notice"))
    if "advisor_autosave_error" in st.session_state:
        st.warning(st.session_state.pop("advisor_autosave_error"))
    st.markdown("""<div class='sidebar-brand'>
      <small>TRAVEL JOURNAL · 2027</small>
      <strong>✧ Nossa Europa</strong>
      <span>Lua de mel & temporada europeia</span></div>""", unsafe_allow_html=True)
    # Native buttons provide real hit targets, icons, keyboard focus and a
    # visible active state without relying on Streamlit radio DOM internals.
    # UX_AREAS and ux_area remain the only navigation source of truth.
    sidebar_items = (
        ("Explorar", "Explorar", ":material/explore:"),
        ("Planejar", "Planejar", ":material/calendar_month:"),
        ("Orçamento", "Orçamento", ":material/account_balance_wallet:"),
    )
    with st.container(gap="xxsmall"):
        for index, (area, label, icon) in enumerate(sidebar_items):
            selected = public_area(st.session_state["ux_area"]) == area
            st.button(label, key=f"ux64_sidebar_nav_{index}",
                      type="primary" if selected else "secondary",
                      icon=icon, width="stretch",
                      help=("Seção atual: " if selected else "Abrir seção: ") + label,
                      on_click=_ux_sidebar_button_clicked, args=(area,))

    # Keep account access visible before expandable Drive/legacy sections.
    st.divider()
    render_sidebar_account()
    # A single private persistence action is available from every area.
    from continuity_ui import render_global_private_save
    render_global_private_save(active_plan(), load_attractions())

    live_count = sum(state["status"] == "live" for state in sync_sources.values())
    if sync_status == "live":
        sync_summary = "Dados sincronizados · 3/3 fontes"
    elif sync_status == "partial":
        sync_summary = f"Sincronização parcial · {live_count}/3 fontes"
    else:
        sync_summary = "Dados locais · nenhuma fonte ativa"
    st.caption(sync_summary)
    # The sync operation time and each source's modified_at are distinct.
    # A successful fetch must never imply every Drive source changed today.
    with st.expander("Google Drive · detalhes", expanded=False):
        if sync_time:
            st.caption(f"Consulta ao Drive: {sync_time} (UTC)")
        else:
            st.caption(f"Snapshot local: {data['snapshot_date']}")
        for source_name, source_label in (
            ("decisions", "Decisões"),
            ("tasks", "Pendências"),
            ("finance", "Financeiro e roteiro"),
        ):
            state = sync_sources[source_name]
            modified_at = state.get("modified_at")
            date_info = f" · fonte: {modified_at[:10]}" if modified_at else " · data não informada"
            label = "sincronizada" if state["status"] == "live" else "snapshot"
            st.caption(f"{'✅' if state['status'] == 'live' else '⚪'} {source_label}: {label}{date_info}")
        if st.button("Atualizar dados do Drive", width="stretch"):
            fetch_live.clear()
            st.rerun()
        st.link_button("Abrir pasta no Drive", data["sources"]["project_folder"],
                       width="stretch")
        if sync_error:
            # Exception class only; never expose keys, tokens or raw API errors.
            st.warning("Sincronização indisponível; exibindo snapshot.")
            diagnosis = {
                "StreamlitSecretNotFoundError": "Secrets ausentes: configure [gcp_service_account] em Settings → Secrets.",
                "KeyError": "O campo [gcp_service_account] ou um campo obrigatório está ausente.",
                "ValueError": "Formato da credencial inválido. Confira especialmente os caracteres de nova linha na chave privada.",
                "MalformedError": "A chave privada não pôde ser interpretada.",
                "RefreshError": "O Google rejeitou a autenticação. Confira se a chave está ativa.",
            }.get(sync_error, "Verifique os logs do aplicativo no Streamlit Cloud.")
            st.error(f"Diagnóstico: {sync_error}. {diagnosis}")
        elif live_count == 0:
            st.caption("Nenhuma fonte ao vivo. Verifique a configuração de sincronização.")
        if sync_issues:
            with st.expander(f"Avisos de sincronização ({len(sync_issues)})"):
                for issue in sync_issues:
                    st.warning(issue)

        render_source_documents()

    # Retain legacy tools for compatibility without competing with main areas.
    with st.expander("Fontes e ferramentas", expanded=False):
        st.radio("Acesso à navegação anterior", list(LEGACY_PAGES),
                 key="main_navigation", on_change=_ux_legacy_page_changed)
        st.caption("Acesso avançado às pesquisas e ferramentas anteriores.")
        # Keep the legacy task widget reachable only in sidebar tools.
        # Rendering it before the public tabs avoids duplicate navigation.
        legacy_area=st.session_state.get("ux_area","Minha viagem")
        if legacy_area in UX_SECTIONS and (legacy_area!="Minha viagem" or st.session_state.get("ux_section")!="Resumo"):
            st.segmented_control("Atividade legada",list(UX_SECTIONS[legacy_area]),
                                 key="ux_section",on_change=_ux_section_changed,
                                 selection_mode="single")
        # Simulation inputs live only in Orçamento → Simulações;
        # legacy route IDs and restored context remain available.
        # Compatibility: old indexed controls still work, but are not top-level tabs.
        for old_index,old_area in enumerate(("Minha viagem","Explorar",
                                             "Meu roteiro","Orçamento")):
            st.button("Abrir "+old_area,key=f"ux_sidebar_nav_{old_index}",
                      on_click=_ux64_legacy_sidebar_clicked,args=(old_area,))
    st.caption("ⓘ Planejamento em andamento")

# One configuration/comparison entrypoint. The TripPlan is the only official
# state; exploratory controls inside the shared panel are never official edits.
official_id=active_plan()["base_city"]
ux_area=st.session_state["ux_area"]
ux_section=st.session_state["ux_section"]
focused_guide=((ux_area,ux_section)==("Meu roteiro","Melhorar meu roteiro") and
               st.session_state.get("ux125b_focused_guide") in ("Estudos de cidades-base","Explorar atrações"))
# UX137A: show the public planning task before secondary configuration.
# Forms keep their existing route, keys and confirmation callbacks.
_planning_task_first=ux_area in ("Minha viagem","Meu roteiro")
if _planning_task_first:
    render_public_task_tabs()
if ux_area!="Orçamento" and not focused_guide:
    render_context(active_plan(),area=ux_area)
if (ux_area in ("Explorar","Orçamento") and
    st.session_state.get("flow_return_stage")):
    render_breadcrumb(stage=st.session_state.get("flow_return_stage"),
                      city=st.session_state.get("flow_return_city"),
                      show_return=True)

# UX 6.4: three public areas with route IDs retained for saved workspaces.
if not _planning_task_first:
    render_public_task_tabs()
render_notice()
if (st.session_state.get(CONTEXT) or {}).get("kind")=="planning" and (
        ux_area=="Meu roteiro" or (ux_area,ux_section)==("Explorar","Passeios")):
    render_planning_return()
if ux_area=="Meu roteiro" and ux_section=="Organizar viagem":
    from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE, selected_rows
    from itinerary_flow_ui import _active_stage_changed, _stage_label
    from ux120_organizer_navigation import organizer_mode, legacy_mode, GROUPS, FULL
    from ux64_navigation_model import select_public_task
    state=st.session_state
    if state.get("flow_active_stage") not in (ITALY_STAGE,FRANCE_STAGE):
        stages={r["stage"] for r in selected_rows(active_plan(),load_attractions())}
        state["flow_active_stage"]=next(iter(stages)) if len(stages)==1 else ITALY_STAGE
    def _organizer_stage_change():
        _active_stage_changed()
        if state.get("flow_active_stage")==ITALY_STAGE and state.get("ux_organize_view")==GROUPS:
            state["ux_organize_view"]="Por período ou data"
        _ux_aux_changed()
    stage=st.segmented_control("Etapa da viagem",[ITALY_STAGE,FRANCE_STAGE],
                               key="flow_active_stage",format_func=_stage_label,
                               on_change=_organizer_stage_change)
    stage=stage or ITALY_STAGE
    modes=["Visitas","Calendário"]+([GROUPS] if stage==FRANCE_STAGE else [])
    state["ux120_mode"]=organizer_mode(state.get("ux_organize_view"),stage)
    def _organizer_mode_change():
        state["ux_organize_view"]=legacy_mode(state["ux120_mode"],stage)
        _ux_aux_changed()
    st.segmented_control("Organizar por",modes,key="ux120_mode",on_change=_organizer_mode_change)
    if state["ux120_mode"]=="Calendário":
        state["ux120_calendar_layout"]="Completo" if state.get("ux_organize_view")==FULL else "Semanal"
        def _organizer_calendar_change():
            state["ux_organize_view"]=legacy_mode("Calendário",stage,state["ux120_calendar_layout"])
            _ux_aux_changed()
        st.segmented_control("Visualização do calendário",["Semanal","Completo"],
                             key="ux120_calendar_layout",on_change=_organizer_calendar_change)
        st.caption("Semanal: dias do roteiro e revisão de datas. Completo: pesquisa, alertas e sugestões do consultor.")
    state["ux35_stage"]=stage
    current=active_plan()
    stage_rows=[r for r in selected_rows(current,load_attractions()) if r["stage"]==stage]
    days=current["italy_days"] if stage==ITALY_STAGE else current["total_days"]-current["italy_days"]
    st.caption(f"{days} dias · {len(stage_rows)} destinos incluídos"+
               (" · Base: "+_base_details.get(current["base_city"],{}).get("name",current["base_city"]) if stage==FRANCE_STAGE else ""))
    if not stage_rows:
        st.button("Incluir destinos nesta etapa",key="ux120_empty_stage",
                  on_click=select_public_task,args=(state,"Planejar","Meus destinos"))
elif ux_area=="Meu roteiro" and ux_section=="Melhorar meu roteiro" and not focused_guide:
    st.selectbox("Escolha uma ferramenta de apoio",[
        "Descobrir","Simular roteiros","Itália",
        "Temporada europeia","Calendário completo","Consultor de passeios","Guias especializados"],
        key="ux_improve_view",on_change=_ux_aux_changed)
    if st.session_state.get("ux_improve_view")=="Guias especializados":
        st.selectbox("Qual guia?",list(UX_GUIDES),
                     format_func=lambda name: "Passeios por cidade-base" if name=="Explorar atrações" else name,
                     key="ux_guide_view",on_change=_ux_aux_changed)
# Initialize the organizer on navigation entry, never on each Streamlit rerun.
_organize_activity=(ux_area,ux_section)==("Meu roteiro","Organizar viagem")
if _organize_activity and not st.session_state.get("_flow_organize_activity",False):
    st.session_state["flow_organize_open"]=True
    # UX83: entering Organizar focuses the canonical organizer; no extra editor.
    st.session_state["flow_journey_view"]="organize"
st.session_state["_flow_organize_activity"]=_organize_activity
page,itinerary_target,guide_target,base_target=ux_route(
    ux_area,ux_section,
    research=("Calendário completo" if
              st.session_state.get("ux_organize_view")=="Calendário completo"
              and (ux_area,ux_section)==("Meu roteiro","Organizar viagem")
              else st.session_state.get("ux_research","Pesquisa ampliada")),
    suggestion=(st.session_state.get("ux_improve_view","Descobrir") if
                (ux_area,ux_section)==("Meu roteiro","Melhorar meu roteiro")
                else st.session_state.get("ux_suggestion","Descobrir")),
    france=st.session_state.get("ux_france_view","Meus passeios"),
    city_view=st.session_state.get("ux_city_view","Visão da cidade"),
    guide_view=st.session_state.get("ux_guide_view","Itália e Costa Amalfitana"))
# Contextual UX114 review ends on navigation away. Its candidate and scope
# must not reappear as an apparently active approval on a later visit.
if page!="Comparar cidades" and st.session_state.get("ux114_review_context"):
    from rec03a_suggestions_ui import close_base_review
    close_base_review()
if not focused_guide and ux_area!="Minha viagem" and (ux_area,ux_section)!=("Explorar","Cidades-base"):
    st.caption(UX_DESCRIPTIONS.get((ux_area,ux_section),"Continue o planejamento."))
if (not focused_guide and ux_area=="Meu roteiro" and ux_section=="Melhorar meu roteiro" and
    st.session_state.get("flow_return_stage")):
    render_breadcrumb(stage=st.session_state.get("flow_return_stage"),
                      city=st.session_state.get("flow_return_city"),
                      show_return=True)
if page != "Visão geral" and not focused_guide:
    render_return_to_summary()
if page == "Visão geral":
    render_planning_journey(active_plan(),load_attractions(),data,
                            sync_sources["finance"]["status"]=="live",
                            st.session_state.get("advisor_eurfx",6.3),
                            st.session_state.get("advisor_chffx",7.1),summary_only=True,global_continuity=True)
    # Decisions, research tasks and recovery have their own purpose; do not
    # repeat Explore's map, comparison or destination tabs here.
    with st.expander("Pendências e continuidade", expanded=False):
        render_home_continue(active_plan())
        render_next_actions(active_plan(),load_attractions())
        left,right=st.columns(2)
        left.button("Pendências de pesquisa",key="home_next_tasks",
                    on_click=_ux_next_task,args=("Minha viagem","Pendências"))
        right.button("Decisões oficiais",key="ux125_home_decisions",
                     on_click=_ux_next_task,args=("Minha viagem","Decisões"))
        st.button("Consultar propostas de roteiro e guias",key="home_open_consultor",
                  on_click=navigate_to_consultor)
        st.button("Pesquisa de passeios por cidade-base",key="ux125b_home_base_outings",
                  on_click=_ux125b_open_base_outings)

elif page == "Mapa & destinos" and (st.session_state.get(CONTEXT) or {}).get("kind")=="map":
    render_contextual_map(active_plan(), map_data=data)
    if st.button("Abrir mapa geral", key="rec03a_handoff_general_map"):
        st.session_state.pop(CONTEXT,None)
        st.rerun()

elif page == "Mapa & destinos":
    from ux93_map_projection import (annotate_map_places,filter_map_places,unmapped_wishes,
                                     unmapped_planned_places,build_planning_map_catalog,
                                     missing_destination_names, planning_base_ids, map_group_counts)
    from trip01_supplemental_discovery import build_trip_discovery
    from rail_evidence_unified_model import canonical_place
    from destination_photo_assets import preferred_destination_photo
    from ux501_destination_discovery_ui import _render_destination_media
    st.markdown(page_header(
        "Mapa e destinos", "NOSSA EUROPA 2027 · EXPLORAR",
        "Encontre seus desejos, visitas no roteiro e possíveis cidades-base no mesmo mapa.",
        variant="compact",
    ),unsafe_allow_html=True)
    catalog_destinations = load_attractions()["destinations"]
    enriched_catalog = build_catalog(data["places"],load_itinerary(),
                                     catalog_destinations)
    discovery = build_trip_discovery()
    enriched_catalog = build_planning_map_catalog(enriched_catalog, discovery)
    enriched_catalog = annotate_map_places(
        enriched_catalog, st.session_state.get("ux502_interests"), active_plan(),
        candidate_ids=planning_base_ids())
    countries_all = sorted({p["country"] for p in enriched_catalog})
    counts = map_group_counts(enriched_catalog)
    st.caption(
        f'{counts["Na minha lista"]} lugar(es) da lista · '
        f'{counts["No roteiro"]} no roteiro · '
        f'{counts["Base candidata"]} bases candidatas no catálogo. '
        "As categorias podem se sobrepor; nenhum marcador significa reserva confirmada."
    )
    unavailable=unmapped_wishes(
        enriched_catalog,st.session_state.get("ux502_interests"))
    if unavailable:
        st.caption(f'{len(unavailable)} destino(s) desejados sem ponto no mapa: '
                   + missing_destination_names(unavailable, discovery)
                   + '. Continuam salvos em Minha lista.')
    outside=unmapped_planned_places(enriched_catalog,active_plan())
    if outside:
        st.warning(f'{len(outside)} visita(s) já incluídas no roteiro sem ponto no mapa: '
                   + missing_destination_names(outside, discovery)
                   + '. O roteiro está preservado.')
    st.markdown(section_heading("NAVEGUE PELO MAPA","Filtre os lugares",
                                variant="compact"),unsafe_allow_html=True)
    a,b=st.columns([1,1],gap="medium")
    with a:
        countries=st.multiselect("Países",countries_all,default=countries_all,
                                 key="map_countries", placeholder="Escolha uma ou mais opções")
        group=st.selectbox("Mostrar",["Todos","Na minha lista","No roteiro",
                                     "Base candidata","Outros destinos"],
                           key="ux93_map_focus")
    with b:
        statuses=st.multiselect("Classificação de pesquisa",list(STATUS_LABEL),
                                default=list(STATUS_LABEL),
                                format_func=lambda key:STATUS_LABEL[key],
                                key="map_statuses", placeholder="Escolha uma ou mais opções")
        stage=st.selectbox("Etapa da viagem",["Todas","Itália","Temporada europeia"],
                           key="ux93_map_stage")
    current=filter_map_places(
        filter_catalog(enriched_catalog,countries=countries,statuses=statuses),
        group=group,stage=stage)
    st.caption(f"{len(current)} ponto(s) no mapa · cores refletem o estado de pesquisa; "
               "o campo Mostrar filtra papéis independentes. Não há trajetos desenhados.")
    if current:
        map_view(current,460,show_labels=False)
        st.caption("Passe o cursor sobre um marcador para ver a classificação. "
                   "Escolha um lugar abaixo para consultar seus detalhes.")
        by_id={p["id"]:p for p in current}
        chosen_id=st.selectbox("Detalhes de um lugar",list(by_id),
                               format_func=lambda key:by_id[key]["name"]+
                                  " · "+by_id[key]["country"],
                               key="ux93_map_detail")
        chosen=by_id[chosen_id]
        with st.container(border=True):
            st.markdown("#### "+chosen["name"]+" · "+chosen["country"])
            st.caption(" · ".join(chosen["ux93_groups"])+" · "+
                       STATUS_LABEL[chosen["status"]])
            editorial = next((row for row in catalog_destinations
                              if canonical_place(row["id"]) == canonical_place(chosen_id)),None)
            photo = preferred_destination_photo({
                "id":chosen_id,"photo":editorial.get("photo") if editorial else None})
            if photo:
                _render_destination_media(chosen,photo)
            st.write(chosen.get("description") or "Descrição ainda não pesquisada.")
            if chosen.get("duration") and chosen["duration"]!="A verificar":
                st.caption("Duração de referência: "+chosen["duration"]+
                           " · não é tempo de trajeto.")
            else:
                st.caption("Duração ainda não verificada.")
            source_url=data["sources"].get(chosen.get("source",""))
            if chosen.get("source") in {"itinerary_research_2026",
                                        "attractions_research_2026"}:
                source_url="https://github.com/clevertondecker/europe-trip/blob/main/data/itinerary_options_2027.json"
            if chosen.get("coordinate_source_url"):
                st.caption("Ponto geográfico aproximado; não representa uma estação, hotel ou entrada.")
                st.link_button("Consultar fonte geográfica", chosen["coordinate_source_url"])
            elif source_url:
                st.link_button("Consultar fonte",source_url)
    else:
        st.info("Nenhum ponto atende aos filtros. Ajuste país, tipo ou etapa para visualizar.")
    from ux64_navigation_model import select_public_task
    st.button("Descobrir destinos", key="map_go_attractions",
              on_click=select_public_task,
              args=(st.session_state,"Explorar","Descobrir"),width="stretch")
    with st.expander("Como interpretar o mapa",expanded=False):
        st.caption("O mapa reúne pontos geográficos de pesquisa, incluindo referências aproximadas. "
                   "Desejado = wishlist; no roteiro = visita incluída; base candidata "
                   "= opção em estudo. Reservas, horários e rotas não são inferidos.")

elif page == "Cobertura dos dados":
    from ux132_coverage_page import render_research_coverage
    render_research_coverage()

elif page == "Comparar cidades":
    # UX114: an explicit candidate can enter the EXISTING official review
    # without exposing the entire legacy comparison below the main journey.
    preferred_base=st.session_state.get("ux114_review_base")
    if preferred_base:
        from rec03a_suggestions_ui import (
            close_base_review,validate_base_review,render_base_review_scope
        )
        context=validate_base_review(active_plan())
        if context is None:
            # Changes of plan, identity, wishes or scope invalidate the review.
            # The existing UX34 workspace is restored rather than reused stale.
            close_base_review()
            if st.session_state.get("ux34_notice"):
                st.success(st.session_state.pop("ux34_notice"))
            else:
                st.warning("A revisão anterior não corresponde mais ao planejamento "
                           "ou à pesquisa atual. Escolha a cidade novamente.")
        else:
            st.button("← Voltar à minha comparação",key="ux114_review_back",
                      on_click=close_base_review)
            st.caption("REVISÃO OFICIAL · Confirme o impacto antes de trocar "
                       "a cidade-base da etapa. Nada foi alterado nem salvo.")
            if render_base_review_scope(context):
                render_city_decision(active_plan(),data,
                                     sync_sources["finance"]["status"]=="live",
                                     int(st.session_state.get("ux_days_value",60)),
                                     contextual_base=context["base"])
            st.stop()
    # UX85: the recommended task and its results come before technical tools.
    # Both legacy widgets retain their keys, callbacks and optional access.
    _rec_activity = render_recommendation_activity(plan=active_plan())
    if st.session_state.get("ux112_active_view_shadow")=="Minha comparação":
        with st.expander("Outras ações e estudos",expanded=False):
            render_contextual_shortcuts("comparison")
            st.button("Consultar estudos e referências de cidades-base",
                      key="ux125b_open_base_studies",on_click=_ux125b_open_base_studies)
    else:
        render_contextual_shortcuts("comparison")
        st.button("Consultar estudos e referências de cidades-base",
                  key="ux125b_open_base_studies",on_click=_ux125b_open_base_studies)

elif page == "Roteiro":
    itinerary = load_itinerary()
    # The page title follows the current task, rather than showing a giant
    # generic trip dashboard above every single tool.
    task_title={
        "Passeios":"Minha lista" if st.session_state.get("ux502_view")=="Minha lista"
                  else "Descobrir lugares",
        "Cidades-base":"Explorar cidades-base",
        "Passeios e destinos":"O que podemos conhecer?",
        "Mais pesquisas":"Detalhes das pesquisas",
        "Meu planejamento":"Meu roteiro",
        "Organizar viagem":"Organizar nossa viagem",
        "Melhorar meu roteiro":"Melhorar nosso roteiro",
    }.get(ux_section,"Meu roteiro")
    # A contextual city profile has its own title; suppress only this global heading.
    profile_context=st.session_state.get(CONTEXT)
    individual_base_profile=False
    if (ux_area=="Explorar" and ux_section=="Cidades-base"
            and isinstance(profile_context,dict)
            and profile_context.get("kind")=="profile"):
        # Reuse REC03B's validated handoff instead of trusting stale session data.
        # A stale/invalid profile must retain the normal page heading.
        from rec03b_handoff_ui import context_for
        individual_base_profile=context_for("profile")[0] is not None
    if not focused_guide and not individual_base_profile and ux_section not in ("Meu planejamento","Organizar viagem") and not (
            ux_area=="Explorar" and ux_section=="Passeios"):
        st.markdown("<div class='page-eyebrow'>NOSSA EUROPA · "+escape(ux_area.upper())+"</div>"
                "<div class='page-title'>"+escape(task_title)+"</div>"
                "<div class='page-subtitle'>"+escape(
                    UX_DESCRIPTIONS.get((ux_area,ux_section),"Planeje sua viagem."))+
                "</div>",unsafe_allow_html=True)
    if not focused_guide and ux_area=="Meu roteiro" and ux_section not in ("Meu planejamento","Organizar viagem"):
        render_scenario_impact(active_plan(),data,
                               sync_sources["finance"]["status"]=="live")
    # UX 4.8: only task-based navigation is user-visible. Keep legacy routing
    # adapter internally for old deep links and session-state compatibility.
    # The modern task selector resolves guide/research access without a second
    # competing nine-item navigation menu.
    itinerary_section=itinerary_target or st.session_state.get("itinerary_section","Meus passeios")
    if itinerary_section=="Guias e pesquisas":
        itinerary_section=guide_target or st.session_state.get("guide_section","Explorar atrações")
    if itinerary_section=="Calendário de pesquisa":
        itinerary_section="Calendário legado"

    def itinerary_map(phase: str, zoom: float, center: tuple[float,float], height: int=400) -> None:
        # Convert research-place roles into existing project status colors; no fake route lines.
        markers=[]
        for point in visible_map_places(itinerary,phase):
            status=("roteiro_proposto" if point["role"] in
                    ("Cidade principal","Logística","Passeio desejado") else
                    "candidata" if "Base candidata" in point["role"] else "opcional")
            markers.append({**point,"status":status})
        map_view(markers,height=height,show_labels=False,zoom=zoom,center=center)

    if itinerary_section == "Visão geral":
        if (ux_area,ux_section)==("Meu roteiro","Meu planejamento"):
            # Stable presentation scope, including an empty destination list.
            with st.container(key="ux147_destinations_surface"):
                render_planning_journey(active_plan(),load_attractions(),data,
                                        sync_sources["finance"]["status"]=="live",
                                        st.session_state.get("advisor_eurfx",6.3),
                                        st.session_state.get("advisor_chffx",7.1),global_continuity=True)
        elif (ux_area,ux_section)==("Meu roteiro","Organizar viagem") and (
            st.session_state.get("ux_organize_view")=="Calendário inteligente"):
            render_smart_calendar(
                active_plan(),load_attractions(),load_base_routes(),data,sync_sources,
                stage=st.session_state.get("flow_active_stage"),show_groups=False)
        elif (ux_area,ux_section)==("Meu roteiro","Organizar viagem") and (
            st.session_state.get("ux_organize_view")=="Viagens agrupadas"):
            from ux48_weekend_groups_ui import render_weekend_planner
            render_weekend_planner(active_plan(),load_attractions())
        elif (ux_area,ux_section)==("Meu roteiro","Organizar viagem"):
            render_planning_journey(active_plan(),load_attractions(),data,
                                    sync_sources["finance"]["status"]=="live",
                                    st.session_state.get("advisor_eurfx",6.3),
                                    st.session_state.get("advisor_chffx",7.1),
                                    organizer_stage=st.session_state.get("flow_active_stage"),global_continuity=True)
        else:
            render_itinerary_workbench(
                active_plan(),load_attractions(),data,
                sync_sources["finance"]["status"]=="live",
                st.session_state.get("advisor_eurfx",6.3),
                st.session_state.get("advisor_chffx",7.1),
                show_weekend_planner=(ux_area,ux_section)==("Meu roteiro","Organizar viagem"),
                global_continuity=True)

    elif itinerary_section == "Itália":
        render_italy_honeymoon()

    elif itinerary_section == "Estudos de cidades-base":
        from ux64_navigation_model import select_public_task
        st.button("← Voltar à comparação de bases",key="ux125b_return_comparison",
                  on_click=select_public_task,
                  args=(st.session_state,"Explorar","Comparar bases"))
        st.caption("Estudos salvos, revisão de alternativas e fontes históricas. "
                   "Para comparar os destinos desejados, use Comparar bases. "
                   "As referências de 2026 não são cotações para 2027.")
        # Migrate stale widget preferences without touching the official plan.
        preserved_modes = ["Estudos de troca","Referências históricas"]
        legacy_modes = {"Impacto da troca":"Estudos de troca",
                        "Pesos das 30 cidades":"Referências históricas",
                        "Evidências e lacunas":"Referências históricas",
                        "Estudo histórico":"Referências históricas",
                        "Comparar mesmas viagens":"Referências históricas",
                        "Uma ou duas bases":"Estudos de troca"}
        current_mode=st.session_state.get("ux_compare_mode")
        if current_mode not in preserved_modes:
            st.session_state["ux_compare_mode"]=legacy_modes.get(current_mode,"Estudos de troca")
        compare_mode=st.segmented_control(
            "Consultar",preserved_modes,key="ux_compare_mode",selection_mode="single")
        if compare_mode in ("Estudos de troca",None):
            render_city_decision(active_plan(),data,
                                 sync_sources["finance"]["status"]=="live",
                                 int(st.session_state.get("ux_days_value",60)))
        else:

            import pandas as pd
            city_data = load_cities()
            all_exploratory_bases=base_options(include_candidates=True)
            compare_names={item["id"]:item["name"] for item in all_exploratory_bases}
            current_candidate=st.session_state.get("scenario_base_selected",active_plan()["base_city"])
            if current_candidate not in compare_names:
                current_candidate=active_plan()["base_city"]
            sync_city_widget("compare_exploratory_base",list(compare_names))
            selected_candidate=st.selectbox(
                "Cidade-base hipotética compartilhada", list(compare_names),
                index=list(compare_names).index(current_candidate),
                format_func=lambda k:compare_names[k],key="compare_exploratory_base",
                on_change=set_city_from_widget,args=("compare_exploratory_base",))
            st.caption("Seleção exploratória compartilhada com Explorar bases e Orçamento. "
                       "As quatro cidades do comparador histórico continuam com métricas "
                       "mais detalhadas; outras cidades podem não ter cotações equivalentes.")
            st.button("Abrir passeios e rotas desta base",
                      key="compare_open_base",on_click=navigate_to_base_explorer)
            if selected_candidate not in {"mulhouse","strasbourg","metz","nancy"}:
                research=find_city(load_research(include_candidates=True),selected_candidate)
                observed=observed_housing(research)
                rails=expanded_rail_routes(selected_candidate)
                with st.expander("Pesquisa da candidata · "+
                                 compare_names[selected_candidate],expanded=True):
                    st.caption("Região: "+research["corridor"]+
                               " · "+str(observed["count"])+" anúncios observados em 2026"
                               " · 0 cotações completas de 2027.")
                    if observed["minimum_eur_month"] is not None:
                        st.caption("Menor anúncio histórico: € "+
                                   f'{observed["minimum_eur_month"]:,.0f}'+
                                   "/mês. Sem contrato e taxas verificados; NÃO é "
                                   "preço para 56–60 noites.")
                    if rails:
                        st.dataframe([{
                            "Destino":line["destination_name"],
                            "Trem mais rápido (min)":line["oneway_minutes"],
                            "Tarifa publicada desde (€ / pessoa / trecho)":
                                line["fare_eur_person_oneway"] if line["fare_eur_person_oneway"]
                                is not None else "Não cotada",
                            "Retorno 2027":"Não verificado",
                        } for line in rails],hide_index=True,width="stretch")
                    else:
                        st.caption("Rotas base → destino ainda não pesquisadas no "
                                   "mesmo padrão do comparador histórico.")
                    st.warning("Esta cidade não possui dados suficientes para o ranking "
                               "histórico das quatro bases. Não comparar totais parciais "
                               "como economias garantidas.")
            city_audit = load_audit()
            market = load_market()
            round2 = load_round2()
            audit_by_name = {city["name"]: city for city in city_audit["cities"]}

            st.markdown(
                "<div class='page-eyebrow'>PLANEJAMENTO 2027 · FRANÇA</div>"
                "<div class='page-title'>Qual cidade combina mais com a nossa viagem?</div>"
                "<div class='page-subtitle'>Um resumo claro de quatro opções, com moradia, deslocamentos e "
                "preferências separados. Os dados históricos ajudam a pesquisar, mas não autorizam reservas.</div>",
                unsafe_allow_html=True,
            )
            total_observed = sum(len(city["offers"]) for city in market["cities"])
            for col, title, value, info, tone in zip(
                st.columns(4, gap="small"),
                ["Cidades pesquisadas", "Anúncios observados", "Cotações válidas para 2027", "Última coleta"],
                [str(len(market["cities"])), str(total_observed),
                 str(sum(city["rental_quote_eligible_2027"] for city in market["cities"])), "14/11/2026"],
                ["Todas usam o mesmo padrão", "Apenas amostra de catálogo",
                 "Imóvel, datas e contrato não verificados", "Fotografia histórica do mercado"],
                ["blue", "mint", "cream", "blue"],
            ):
                with col:
                    st.markdown(
                        f"<div class='page-stat page-stat--{tone}'>"
                        f"<div class='page-stat__label'>{escape(title)}</div>"
                        f"<div class='page-stat__value'>{escape(value)}</div>"
                        f"<div class='page-stat__hint'>{escape(info)}</div></div>",
                        unsafe_allow_html=True,
                    )
            # Native segmented control has its own selected-state visual; it does not rely
            # on fragile CSS selectors for Streamlit tab internals.
            sections = ["Visão rápida", "Moradia", "Transporte e custos"]
            if st.session_state.get("city_compare_section") not in (None,*sections):
                st.session_state["city_compare_section"]="Visão rápida"
            active_section = st.segmented_control(
                "Seção do comparador", sections, default="Visão rápida",
                selection_mode="single", key="city_compare_section",
                label_visibility="collapsed",
                format_func=lambda section: {
                    "Visão rápida": "◉  Visão rápida",
                    "Moradia": "⌂  Moradia",
                    "Transporte e custos": "⇄  Transporte e custos",
                }[section],
            )
            if active_section is None:
                active_section = "Visão rápida"

            if active_section == "Visão rápida":
                st.markdown("<div class='page-section'>Quatro cidades, principais indicadores</div>",
                            unsafe_allow_html=True)
                st.caption("Aluguel: mediana de somente três anúncios observados em 2026, não média de mercado "
                           "nem custo para dois meses. Passe: tarifa publicada de 2025–26 por pessoa/mês.")
                # Cards are informative; no rank or “winner” is inferred from a non-representative sample.
                for group_start in range(0, len(market["cities"]), 2):
                    for col, city in zip(st.columns(2, gap="medium"),
                                         market["cities"][group_start:group_start + 2]):
                        summary = observed_rent_summary(city)
                        audit = audit_by_name[city["name"]]
                        risks = audit["risks"]
                        with col:
                            st.markdown(
                                "<div class='city-digest'>"
                                "<div class='city-digest__top'>"
                                f"<span class='city-digest__name'>{escape(city['name'])}</span>"
                                "<span class='city-digest__status'>● 2027 pendente</span></div>"
                                "<div class='city-digest__metrics'>"
                                "<div><div class='city-digest__label'>Mediana de 3 anúncios</div>"
                                f"<div class='city-digest__big'>€ {summary['sample_median_eur_month']:,.0f}"
                                "<small>/mês</small></div></div>"
                                "<div><div class='city-digest__label'>Passe urbano publicado</div>"
                                f"<div class='city-digest__big'>€ {city['urban_pass']['fare_eur_month_person']:.2f}"
                                "<small>/pessoa</small></div></div></div>"
                                "<div class='city-digest__foot'>"
                                f"<span>Faixa da amostra: € {summary['min_eur_month']:,.0f}–"
                                f"{summary['max_eur_month']:,.0f}/mês</span>"
                                f"<span>{len(city['offers'])} anúncios observados</span></div>"
                                f"<div class='city-digest__alert'><strong>A verificar</strong> · "
                                f"{escape(risks[0])}</div></div>",
                                unsafe_allow_html=True,
                            )


                st.markdown("<div class='page-section'>Custos ilustrativos do mesmo estilo de vida</div>",
                            unsafe_allow_html=True)
                st.caption("Cenário de R$70 mil, casal, 60 dias na França, duas saídas de €60 por semana "
                           "e câmbio hipotético R$6,30/€. Substitui apenas o aluguel e a verba de restaurantes "
                           "pelas hipóteses indicadas; não inclui taxas adicionais de locação nem comprova disponibilidade.")
                example_scenario=get_scenario(data,"70k")
                example_split=resolve_french_budget(example_scenario,sync_sources["finance"]["status"]=="live")
                quick=[]
                for city in city_data["cities"]:
                    guess=scenario_total(example_scenario,example_split,french_days=example_split["french_days"],
                            outings_weekly=2,outing_couple_eur=60,fx_brl_per_eur=6.3,
                            rent_override_eur_month=city["reference_rent_eur"])
                    quick.append({"Cidade":city["name"],
                                  "Aluguel hipotético €/mês":city["reference_rent_eur"],
                                  "Viagem simulada (R$)":guess["total"],
                                  "Margem até o teto (R$)":guess["margin"],
                                  "Confiabilidade":"Referência histórica — não cotada"})
                st.dataframe(pd.DataFrame(quick),hide_index=True,width="stretch",
                             column_config={
                                "Aluguel hipotético €/mês":st.column_config.NumberColumn(format="€ %.0f"),
                                "Viagem simulada (R$)":st.column_config.NumberColumn(format="R$ %.0f"),
                                "Margem até o teto (R$)":st.column_config.NumberColumn(format="R$ %.0f"),
                             })
                st.caption("Esta comparação é uma análise de sensibilidade, não uma previsão verificável do "
                           "custo completo. O indicador de confiabilidade para reserva continua insuficiente.")

                st.markdown("<div class='page-section'>O que já sabemos — e o que não sabemos</div>",
                            unsafe_allow_html=True)
                known, unknown = st.columns(2, gap="medium")
                with known:
                    st.markdown(
                        "<div class='city-fact city-fact--good'>"
                        "<strong>✓ Evidências já coletadas</strong>"
                        "<p>Três anúncios de catálogo por cidade, exemplos ferroviários e tarifas de "
                        "transporte local publicadas. O ranking editorial histórico permanece disponível.</p>"
                        "</div>", unsafe_allow_html=True)
                with unknown:
                    st.markdown(
                        "<div class='city-fact city-fact--warn'>"
                        "<strong>! Ainda não é uma cotação de viagem</strong>"
                        "<p>Faltam preços totais para 55–65 noites, contas, casal permitido, internet, "
                        "contrato adequado e deslocamentos completos. Nenhuma cidade foi escolhida.</p>"
                        "</div>", unsafe_allow_html=True)
                st.caption("Use Moradia e Transporte para examinar evidências. "
                           "Use Comparar e ajustar para recalcular somente as notas editoriais de 2026.")

            elif active_section == "Moradia":
                st.markdown("<div class='page-section'>Aluguéis observados por cidade</div>",
                            unsafe_allow_html=True)
                st.markdown(
                    "<div class='city-fact city-fact--warn'><strong>! Preço anunciado ≠ cotação elegível</strong>"
                    "<p>Estes 12 registros são observações de catálogos de novembro/2026, não links únicos "
                    "de imóveis confirmados para duas pessoas. Contas variam; nenhuma estadia para "
                    "setembro–novembro/2027 foi confirmada.</p></div>",
                    unsafe_allow_html=True,
                )
                hcity = st.selectbox("Cidade", ["Todas"] + [c["name"] for c in market["cities"]],
                                     key="city_housing_filter")
                housing_rows = []
                for city in market["cities"]:
                    if hcity != "Todas" and city["name"] != hcity:
                        continue
                    for offer in city["offers"]:
                        utilities = {"included": "Incluídas (anúncio)",
                                     "excluded": "Não incluídas",
                                     "partial": "Parciais"}.get(offer["utilities"], "Não informado")
                        housing_rows.append({
                            "Cidade": city["name"], "Local / rua": offer["street"],
                            "Área (m²)": offer["size_m2"], "€/mês": offer["observed_eur_month"],
                            "Contas": utilities, "Fonte": city["housing_catalogue"],
                        })
                st.dataframe(pd.DataFrame(housing_rows), hide_index=True, width="stretch",
                             column_config={
                                 "€/mês": st.column_config.NumberColumn(format="€ %.0f"),
                                 "Área (m²)": st.column_config.NumberColumn(format="%d m²"),
                                 "Fonte": st.column_config.LinkColumn("Catálogo", display_text="Abrir"),
                             })
                st.caption("Uma URL de catálogo pode mudar ou deixar de mostrar o anúncio. "
                           "A mediana apresentada na Visão rápida resume apenas os três itens coletados.")
                with st.expander("O que precisamos confirmar em cada imóvel", expanded=False):
                    st.markdown(
                        "Para duas pessoas e 55–65 noites: datas, disponibilidade, preço total, "
                        "taxas, contas, limpeza e caução; ocupação autorizada, modalidade contratual, "
                        "internet e local para home office. O aluguel mensal observado não pode "
                        "ser multiplicado por dois e apresentado como oferta real.")
                with st.expander("Divergências das referências financeiras originais", expanded=False):
                    for audit in city_audit["cities"]:
                        st.markdown(f"**{escape(audit['name'])}**")
                        st.caption(
                            f"Modelo editorial: €{audit['historic_reference_rent_eur']}/mês · "
                            f"Premissa logística: €{audit['alternative_logistics_rent_eur']}/mês. "
                            "São parâmetros diferentes, não duas cotações equivalentes.")

            elif active_section == "Transporte e custos":
                st.markdown("<div class='page-section'>Passes urbanos publicados</div>",
                            unsafe_allow_html=True)
                pass_rows = [
                    {"Cidade": city["name"],
                     "€/pessoa/mês": city["urban_pass"]["fare_eur_month_person"],
                     "Período": city["urban_pass"]["price_period"],
                     "Operadora": city["urban_pass"]["source_url"]}
                    for city in market["cities"]
                ]
                st.dataframe(pd.DataFrame(pass_rows), hide_index=True, width="stretch",
                             column_config={
                                 "€/pessoa/mês": st.column_config.NumberColumn(format="€ %.2f"),
                                 "Operadora": st.column_config.LinkColumn("Fonte oficial", display_text="Consultar"),
                             })
                st.caption("Tarifas nominais de 2025–26: verificar requisitos de acesso e quantidade "
                           "de meses cobrados para dois adultos; valores não confirmados para 2027.")
                st.markdown("<div class='page-section'>Trem: duração e tarifa ilustrativa</div>",
                            unsafe_allow_html=True)
                rail_rows = []
                for city in market["cities"]:
                    for route in city["rail"]:
                        rail_rows.append({
                            "Origem": city["name"], "Destino": route["destination"],
                            "Trem (min)": route["train_minutes"],
                            "€/pessoa/trecho*": route["discounted_eur_leg_person"],
                            "Fonte": route["source_url"],
                        })
                st.dataframe(pd.DataFrame(rail_rows), hide_index=True, width="stretch",
                             column_config={
                                 "Trem (min)": st.column_config.NumberColumn(format="%d min"),
                                 "€/pessoa/trecho*": st.column_config.NumberColumn(format="€ %.2f"),
                                 "Fonte": st.column_config.LinkColumn("Fonte TER", display_text="Consultar"),
                             })
                st.markdown(
                    "<div class='city-fact city-fact--info'><strong>* Tarifa reduzida Carte Fluo</strong>"
                    "<p>É uma referência de preço por pessoa e por trecho, que pode exigir cartão. "
                    "Os minutos são de estação a estação, sem conexões locais. Faltam horários, "
                    "tarifas e retornos efetivos para a viagem de 2027.</p></div>",
                    unsafe_allow_html=True)
                st.markdown("<div class='page-section'>Supermercado e lazer</div>",
                            unsafe_allow_html=True)
                basket = market["common_costs"]
                st.markdown(
                    "<div class='city-fact city-fact--info'>"
                    "<strong>Hipótese compartilhada para as quatro cidades</strong>"
                    f"<div class='city-cost-highlight'>€ {basket['groceries_eur_week_couple']:.2f}"
                    "<span> / semana para duas pessoas</span></div>"
                    "<p>Cesta histórica ilustrativa do projeto, não quatro pesquisas locais. "
                    "Restaurantes, academia e lazer ainda precisam de levantamento equivalente "
                    "por bairro. Evitar somar essa referência novamente ao orçamento oficial.</p>"
                    "</div>", unsafe_allow_html=True)
                st.link_button("Consultar origem da cesta no Drive", basket["source_url"])

                st.markdown("<div class='page-section'>Novas evidências de custo de vida</div>",unsafe_allow_html=True)
                st.markdown(
                    "<div class='city-fact city-fact--info'><strong>Leitura correta dos preços</strong>"
                    "<p>Os aluguéis abaixo são estimativas de contratos residenciais comuns em €/m²/mês "
                    "(não hospedagem de temporada). O jantar para dois é um dado colaborativo do Numbeo, "
                    "não preço de reserva ou média estatisticamente comprovada.</p></div>",
                    unsafe_allow_html=True)
                economic_rows = []
                for rec in round2["cities"]:
                    economic_rows.append({
                        "Cidade":rec["name"],
                        "Aluguel residencial €/m²/mês":rec["residential_rent_eur_sqm_month"],
                        "Jantar para dois €":rec["restaurant_two_midrange_eur"],
                        "Fonte jantar":rec["restaurant_source_url"]
                    })
                st.dataframe(pd.DataFrame(economic_rows), hide_index=True, width="stretch",
                             column_config={
                                 "Aluguel residencial €/m²/mês":st.column_config.NumberColumn(format="€ %.2f"),
                                 "Jantar para dois €":st.column_config.NumberColumn(format="€ %.2f"),
                                 "Fonte jantar":st.column_config.LinkColumn("Numbeo", display_text="Consultar"),
                             })
                st.link_button("Metodologia e dados do aluguel residencial",
                               round2["common_sources"][0]["url"])
                st.caption("Indicador de aluguel do MeilleursAgents em 01/11/2026, apartamento residencial "
                           "comum; o jantar é um item comparável nas páginas consultadas em novembro/2026. "
                           "Metz possui lacunas de amostra em vários produtos. Não converter esses valores "
                           "em custo real da viagem.")

                st.markdown("<div class='page-section'>Plano B para o trabalho remoto</div>",unsafe_allow_html=True)
                st.markdown("<div class='page-subtitle'>Opções de coworking publicadas: preços, modalidades "
                            "e horários não equivalentes. Não garantem videoconferências até o fim "
                            "do expediente brasileiro.</div>", unsafe_allow_html=True)
                coworking_rows = []
                for rec in round2["cities"]:
                    office = rec["coworking"]
                    coworking_rows.append({
                        "Cidade":rec["name"], "Espaço":office["name"],
                        "Preço publicado €":office["price_eur"],
                        "Modalidade":office["price_basis"],
                        "Compatível até 22–23h":("Não" if office["late_work_compatible"] is False else "A confirmar"),
                        "Fonte":office["source_url"]
                    })
                st.dataframe(pd.DataFrame(coworking_rows), hide_index=True, width="stretch",
                             column_config={
                                 "Preço publicado €":st.column_config.NumberColumn(format="€ %.2f"),
                                 "Fonte":st.column_config.LinkColumn("Fonte", display_text="Consultar")
                             })
                with st.expander("Horários, disponibilidade e condições de cada coworking"):
                    for rec in round2["cities"]:
                        office = rec["coworking"]
                        st.markdown(f"**{escape(rec['name'])} — {escape(office['name'])}**")
                        st.caption("Horário: " + (office["schedule"] or "não verificado") +
                                   " · " + office["note"])
                st.markdown("<div class='city-fact city-fact--warn'><strong>Alojamento e contrato continuam bloqueantes</strong>"
                            "<p>O bail mobilité francês pode servir para contratos temporários, "
                            "mas depende de uma situação legal qualificadora. Não assumir que "
                            "trabalhar remotamente para uma empresa brasileira seja suficiente. "
                            "Nenhuma oferta foi confirmada para a janela de 2027.</p></div>",
                            unsafe_allow_html=True)
                st.link_button("Ver regras de contrato no Service-Public",
                               round2["common_sources"][1]["url"])



            with st.expander("Requisitos e documentos históricos", expanded=False):
                st.caption("Amostras de mercado e avaliações históricas não são cotações para 2027.")
                for gate in city_audit["standards"]:
                    st.markdown(f"**{escape(gate['label'])}**")
                    st.caption(gate["gate"])
                st.link_button("Ver relatório e lacunas",
                    "https://github.com/clevertondecker/europe-trip/blob/main/RELATORIO_PRIMEIRA_COMPARACAO_REAL.md")
                st.link_button("Abrir matriz original no Drive", city_data["source"]["url"])
                st.link_button("Decisão D-004 no Drive", data["sources"]["decisions"])
                for city in city_data["cities"]:
                    st.markdown("**"+escape(city["name"])+" · contexto editorial de 2026**")
                    for item in city["advantages"]+city["risks"]:
                        st.caption(item)
                    for ad in city["sample_ads"]:
                        st.markdown("["+ad["label"]+"]("+ad["url"]+")")


    elif itinerary_section == "Explorar atrações":
        if (ux_area,ux_section)==("Meu roteiro","Melhorar meu roteiro"):
            from ux64_navigation_model import select_public_task
            st.button("← Voltar a Descobrir",key="ux125b_return_discovery",
                      on_click=select_public_task,
                      args=(st.session_state,"Explorar","Descobrir"))
            st.caption("Pesquisa de passeios, conexões e custos a partir de uma base. "
                       "O catálogo independente continua em Explorar → Descobrir.")
            render_explorer(data,sync_sources,map_view)
        else:
            # UX501/126B: destination-first catalog; no second base-specific renderer.
            from rec03b_handoff_ui import render_profile_discovery_return
            focused_destination=render_profile_discovery_return()
            render_independent_destination_discovery(focused_destination=focused_destination)
            if st.session_state.get("ux502_view","Descobrir lugares")=="Descobrir lugares":
                render_contextual_shortcuts("discovery")

    elif itinerary_section == "Explorar bases":
        if ((st.session_state.get(CONTEXT) or {}).get("kind")!="profile"
                or not render_profile_context(active_plan())):
            render_base_explorer(active_plan(),data,sync_sources["finance"]["status"]=="live",
                                 st.session_state.get("advisor_eurfx",6.3),
                                 focused=(ux_area=="Explorar" and ux_section=="Cidades-base"))

    elif itinerary_section in ("Meus passeios","Descobrir","Orçamento","Calendário","Simular roteiros"):
        if itinerary_section=="Calendário":
            from itinerary_flow_model import selected_rows,ITALY_STAGE
            italian=[
                {"Data planejada":day,"Lugar":visit["name"],
                 "Etapa":"Lua de mel na Itália"}
                for visit in selected_rows(active_plan(),load_attractions())
                if visit["stage"]==ITALY_STAGE
                for day in visit["exact_dates"]
            ]
            if italian:
                st.markdown("#### Dias definidos na Itália")
                st.dataframe(italian,hide_index=True,width="stretch")
                st.caption("Visitas italianas organizadas pelo novo roteiro, sem "
                           "reserva confirmada. Edite datas em Meu roteiro → Visão geral "
                           "→ Organizar dias.")
        if itinerary_section=="Calendário" and (ux_area,ux_section)==("Meu roteiro","Organizar viagem"):
            st.info("Calendário completo · pesquisa e sugestões. Para organizar os dias do roteiro, use Semanal.")
        render_advisor(data,sync_sources,workspace_area=itinerary_section)

    elif itinerary_section == "Itália e Costa Amalfitana":
        st.markdown("<div class='page-section'>Roma e Costa Amalfitana</div>",unsafe_allow_html=True)
        itinerary_map("italy",6.5,(40.98,13.7),390)
        st.caption("Roma 3–4 dias; costa 5–6 dias dentro da etapa de aproximadamente 10 dias. "
                   "Portos, ferry e clima exigem confirmação para setembro/2027.")
        coast_base=st.radio("Onde ficar na Costa Amalfitana?",["salerno","maiori"],
                            format_func=lambda x:"Salerno · base prática" if x=="salerno"
                            else "Maiori · base à beira-mar",horizontal=True,key="route_italy_base")
        available=select_outings(itinerary,"italy",coast_base)
        for outing in available:
            fare=(f"€ {outing['price_eur_person_leg'] * outing['legs'] * 2:.2f} / casal"
                  if outing["price_eur_person_leg"] is not None else "A cotar")
            time_info=(f"{outing['duration_minutes_one_way']} min/trecho (sem espera)"
                       if outing["duration_minutes_one_way"] is not None else "Tempo a cotar")
            st.markdown(
                "<div class='page-panel'><div class='page-panel__title'>"
                f"{escape(outing['title'])}</div><div class='page-panel__desc'>"
                f"🚢 {escape(outing['mode'])} · {escape(time_info)} · "
                f"<strong>{escape(fare)}</strong></div>"
                f"<div class='page-panel__meta'>{escape(outing['notes'])}</div></div>",
                unsafe_allow_html=True)
            st.link_button("Consultar operadora / atração",outing["source_url"])
        st.markdown("<div class='city-fact city-fact--warn'><strong>Reservas ainda necessárias</strong>"
                    "<p>Hospedagem e bilhetes para 2027, transporte Roma → costa, deslocamento ao porto, "
                    "Capri, ingressos e bagagens. A tarifa Travelmar é por pessoa em 2026; "
                    "ela não inclui transporte até o ferry nem eventuais mudanças de rota.</p></div>",
                    unsafe_allow_html=True)
        st.link_button("Horários Travelmar 2026",itinerary["sources"]["travelmar_schedule"])
        st.markdown("#### Revisão crítica e alternativas de 10 dias")
        render_italy_honeymoon()

    elif itinerary_section == "França e escapadas":
        st.markdown("<div class='page-section'>Passeios a partir da nossa futura base</div>",
                    unsafe_allow_html=True)
        itinerary_map("france",5.6,(48.05,7.1),390)
        french_base=st.selectbox("Cidade-base para explorar (não é escolha definitiva)",
                                  ["mulhouse","strasbourg","metz","nancy"],
                                  format_func=lambda x:x.capitalize(),
                                  key="route_france_base")
        options=select_outings(itinerary,"france",french_base)
        for outing in options:
            price=outing["price_eur_person_leg"]
            cost=("Sem bilhete cotado" if price is None else
                  f"{outing['currency']} {price*outing['legs']*2:.2f} / casal")
            time=(str(outing["duration_minutes_one_way"])+" min/trecho"
                  if outing["duration_minutes_one_way"] is not None else "Tempo total a verificar")
            st.markdown(
                "<div class='page-panel'><div class='page-panel__title'>"
                f"{escape(outing['title'])}</div>"
                f"<div class='page-panel__desc'>{escape(outing['mode'])} · "
                f"{escape(time)} · <strong>{escape(cost)}</strong></div>"
                f"<div class='page-panel__meta'>{escape(outing['notes'])}</div></div>",
                unsafe_allow_html=True)
            st.link_button("Ver fonte / operador",outing["source_url"])
        st.markdown("<div class='city-fact city-fact--info'><strong>Alpes suíços precisam de planejamento próprio</strong>"
                    "<p>Oeschinensee é uma viagem sazonal e pode exigir pernoite. "
                    "A tarifa do teleférico não inclui trem desde a base francesa. "
                    "Priorizar as montanhas durante as férias e confirmar o clima e a operação em 2027.</p></div>",
                    unsafe_allow_html=True)

    elif itinerary_section == "Transportes e custos":
        st.markdown("<div class='page-section'>Simulador de passeios para o casal</div>",
                    unsafe_allow_html=True)
        a,b=st.columns(2,gap="medium")
        with a:
            phase=st.radio("Etapa",["italy","france"],format_func=lambda x:"Itália" if x=="italy" else "França",
                           horizontal=True,key="route_cost_phase")
        with b:
            choices=["salerno","maiori"] if phase=="italy" else ["mulhouse","strasbourg","metz","nancy"]
            base=st.selectbox("Base de comparação",choices,format_func=lambda x:x.capitalize(),
                              key=f"route_cost_base_{phase}")
        available=select_outings(itinerary,phase,base)
        selected=st.multiselect("Escolha os passeios a incluir",
                                [x["id"] for x in available],
                                format_func=lambda x:next(o["title"] for o in available if o["id"]==x),
                                default=[],key=f"route_cost_options_{phase}_{base}", placeholder="Escolha uma ou mais opções")
        subtotal=basket_totals(available,selected)
        eur=subtotal["known_ticket_subtotals"]["EUR"]
        chf=subtotal["known_ticket_subtotals"]["CHF"]
        p1,p2,p3=st.columns(3,gap="medium")
        for col,(title,value,detail) in zip((p1,p2,p3),[
            ("Bilhetes EUR conhecidos",f"€ {eur:.2f}","Tarifas publicadas, condicionais"),
            ("Bilhetes CHF conhecidos",f"CHF {chf:.2f}","Não convertido em EUR"),
            ("Passeios sem preço",str(len(subtotal["unpriced"])),"Ainda precisam de cotação")
        ]):
            with col:
                st.markdown("<div class='page-stat page-stat--mint'>"
                            f"<div class='page-stat__label'>{escape(title)}</div>"
                            f"<div class='page-stat__value'>{escape(value)}</div>"
                            f"<div class='page-stat__hint'>{escape(detail)}</div></div>",
                            unsafe_allow_html=True)
        known_route_choices=[x for x in available if len(route_endpoints(itinerary,x))==2]
        if known_route_choices:
            st.markdown("<div class='page-section'>Visualizar origem e destino no mapa</div>",
                        unsafe_allow_html=True)
            selected_route=st.selectbox("Deslocamento pesquisado",
                                        known_route_choices,
                                        format_func=lambda item:item["title"],
                                        key=f"route_preview_{phase}_{base}")
            pins=route_endpoints(itinerary,selected_route)
            center=(sum(p["lat"] for p in pins)/2,sum(p["lon"] for p in pins)/2)
            map_view(pins,height=300,show_labels=True,center=center,
                     zoom=7.5 if phase=="italy" else 6.8)
            st.caption("Mapa apenas com pontos de partida e chegada, não o traçado real do "
                       "trem ou do ferry. Tempo publicado, quando existente, é entre "
                       "estações/portos e não porta a porta.")
            st.link_button("Consultar trajeto na fonte original",
                           selected_route["source_url"])
        if subtotal["discount_conditional"]:
            st.warning("Parte das tarifas de trem exige Carte Fluo (não incluída): "
                       + ", ".join(subtotal["discount_conditional"]))
        if subtotal["unpriced"]:
            st.info("Sem preço completo: "+", ".join(subtotal["unpriced"]))
        st.markdown("<div class='city-fact city-fact--warn'><strong>Este não é o orçamento total dos passeios</strong>"
                    "<p>O cálculo soma SOMENTE os bilhetes com tarifa histórica publicada "
                    "para duas pessoas e pernas informadas. Não inclui refeições, hospedagem, "
                    "transfers, ingressos não cotados, impostos ou descontos elegíveis. "
                    "EUR e CHF não são somados entre si. Não adicionar automaticamente ao orçamento "
                    "oficial: a rubrica passeios da França já tem verba prevista.</p></div>",
                    unsafe_allow_html=True)
        with st.expander("Ver tarifas e fontes de cada opção"):
            for entry in available:
                amount=("A cotar" if entry["price_eur_person_leg"] is None
                        else f"{entry['currency']} {entry['price_eur_person_leg']:.2f} / pessoa "
                        f"{'ida e volta' if entry['fare_kind']=='roundtrip_price' else '/ trecho'}")
                st.markdown(f"**{escape(entry['title'])}** · {escape(amount)}")
                st.caption(entry["season"]+" · "+entry["notes"])
                st.link_button("Abrir fonte",entry["source_url"])

    elif itinerary_section == "Calendário legado":
        from datetime import date
        import pandas as pd
        st.markdown("<div class='page-section'>Calendário ilustrativo da viagem</div>",
                    unsafe_allow_html=True)
        st.caption("As etapas são projeções, não compromissos nem bilhetes. "
                   "Altere as premissas para identificar dias disponíveis aos passeios.")
        current=active_plan()
        col1,col2,col3 = st.columns(3,gap="medium")
        with col1:
            depart=st.date_input("Saída candidata",value=date.fromisoformat(current["departure_date"]),
                                 min_value=date(2027,9,5),key="itinerary_departure")
        with col2:
            from trip_plan_model import MIN_TOTAL_DAYS, MAX_TOTAL_DAYS
            total_days=st.slider("Duração total (dias)",MIN_TOTAL_DAYS,MAX_TOTAL_DAYS,current["total_days"],key="itinerary_total_days")
        with col3:
            vacation_days=st.slider("Férias iniciais (dias)",20,30,current["vacation_days"],key="itinerary_vacation_days")
        italy_days=st.slider("Etapa italiana (dias)",min(10,current["italy_days"]),15,current["italy_days"],
                             key="itinerary_italy_days")
        setup_days=st.slider("Instalação na cidade-base (dias)",1,5,current["setup_days"],key="itinerary_setup_days")
        st.caption("Simulação ilustrativa: não altera o plano. Para adotar datas ou duração, use as configurações do roteiro e da Itália.")
        if vacation_days<=italy_days+setup_days:
            st.warning("Férias insuficientes para Itália e instalação.")
            st.stop()
        schedule=calendar_plan(depart,total_days,italy_days,vacation_days,setup_days)
        explore_calendar=active_plan()["assignments"]
        destination_names={dest["id"]:dest["name"] for dest in load_attractions()["destinations"]}
        st.dataframe(pd.DataFrame([
            {"Dia":r["day"],"Data":r["date"],"Região":r["stage"],
             "Atividade sugerida":r["activity"],
             "Passeio escolhido":destination_names.get(
                 explore_calendar.get(r["date"],""),
                 explore_calendar.get(r["date"],""))} for r in schedule]),
            hide_index=True,width="stretch",height=450)
        if explore_calendar:
            st.caption("Passeios escolhidos aparecem pelo nome. As datas são sugestões de planejamento, "
                       "não reservas, nem confirmação dos horários de 2027.")
        breakdown={}
        for row in schedule:
            breakdown[row["activity"]]=breakdown.get(row["activity"],0)+1
        st.markdown("<div class='page-section'>Distribuição dos dias</div>",unsafe_allow_html=True)
        st.bar_chart(pd.DataFrame([{"Atividade":k,"Dias":v} for k,v in breakdown.items()]),
                     x="Atividade",y="Dias",horizontal=True)
        st.info("Este calendário distribui etapas por regras simples. Não agenda passeios individuais, "
                "não calcula horários locais de trabalho nem confirma operações para os dias específicos.")
        st.link_button("Ver cronograma original no Drive",data["sources"]["spreadsheet"],
                       width="stretch")

    elif itinerary_section == "Cronograma oficial":
        finance_live=sync_sources["finance"]["status"]=="live"
        st.markdown("<div class='page-section'>Cronograma do projeto</div>",unsafe_allow_html=True)
        st.caption("Origem: aba 04 do Excel no Drive" if finance_live
                   else "Mostrando snapshot de referência: falha na sincronização do Excel")
        for idx,entry in enumerate(data["timeline"],start=1):
            st.markdown(
                f"<div class='page-timeline'><div class='page-timeline__number'>{idx:02d}</div>"
                "<div class='page-timeline__content'>"
                f"<div class='page-timeline__period'>{escape(entry['period'])} · {escape(entry['status'].upper())}</div>"
                f"<div class='page-timeline__stage'>{escape(entry['stage'])}</div>"
                f"<div class='page-timeline__desc'>{escape(entry['details'])}</div></div></div>",
                unsafe_allow_html=True)
        col1,col2=st.columns(2)
        with col1:
            st.link_button("Documento de decisões no Drive",data["sources"]["decisions"],width="stretch")
        with col2:
            st.link_button("Planilha do cronograma no Drive",data["sources"]["spreadsheet"],width="stretch")

elif page == "Orçamento":
    if ux_section=="Simulações":
        render_simulation_context(active_plan())
    live_finance=sync_sources["finance"]["status"]=="live"
    if ux_area=="Orçamento" and ux_section=="Resumo financeiro":
        render_budget_summary(data,active_plan(),live_finance)
    elif ux_area=="Orçamento" and ux_section=="Cotações":
        from financial_quotes_ui import render_financial_quotes
        render_financial_quotes(data,active_plan(),live_finance)
    elif ux_area=="Orçamento" and ux_section=="Detalhamento":
        render_budget_details(data,active_plan(),live_finance)
    else:

        import pandas as pd
        with st.container(key="ux137f_sim_header",gap="small"):
            st.markdown("## Simulações financeiras")
            st.caption("Teste alternativas para dois adultos · o roteiro salvo permanece intacto.")
        live_finance = sync_sources["finance"]["status"] == "live"
        if not live_finance:
            st.caption("Referência histórica · valide no Drive antes de reservar.")
        else:
            st.caption("Valores das subcategorias são recalculados a partir da planilha sincronizada.")
        official=official_budget_for_plan(data,live_finance,active_plan())
        # An explicit simulation handoff from Explore is not a fresh visit.
        # Preserve the existing shared candidate and duration in that case.
        # Widget keys are discarded by Streamlit when navigating away. Rehydrate
        # from durable shared context before mounting, including explicit handoffs.
        enter_simulations(st.session_state,active_plan(),consult_first=True)
        local_assumptions_reset=restore_simulation(st.session_state,active_plan())
        st.session_state["ux127_custom_simulation"] = (
            st.session_state.get("ux_mode_value")=="Simulação")
        def _ux127_custom_changed():
            st.session_state["ux_mode"] = ("Simulação" if st.session_state["ux127_custom_simulation"] else "Oficial")
            _ux_mode_changed()
        focus=review_focus(st.session_state,active_plan()) if st.session_state.get("ux_mode_value")=="Simulação" else None
        # Keep the editor's position stable when the conflict prompt disappears.
        # A native tab remount at a different delta path can restore stale UI state.
        with st.container(key="ux140_review_prompt"):
            if _fin06b1_pending_review:
                st.warning("Existe uma alternativa em andamento. Para revisar esta categoria no roteiro atual, confirme a substituição do rascunho. As hipóteses adotadas permanecem.")
                a,b=st.columns(2)
                a.button("Revisar no contexto atual",key="fin06b1_confirm_review",on_click=confirm_reset,args=(st.session_state,active_plan(),_fin06b1_pending_review))
                b.button("Manter alternativa",key="fin06b1_cancel_review",on_click=cancel_review,args=(st.session_state,))
        custom=st.checkbox("Editar alternativa (desmarque para consultar o roteiro atual)",key="ux127_custom_simulation",
                           on_change=_ux127_custom_changed,
                           help="Desmarque para voltar à estimativa do roteiro atual, sem alterar o plano.")
        # UX145: read the result first in both modes, then personalize a stage.
        # Only placeholder placement changes; inputs still resolve before the
        # result is produced, and every stage mounts exactly once per rerun.
        workspace=st.container(key="ux139_edit_workspace") if custom else st
        decision=workspace.container(key="ux137f_decision")
        result_slot=decision.container(key="ux137f_result")
        controls_slot=decision.container(key="ux137f_controls",border=custom)
        with controls_slot.container(key="ux140_local_notice"):
            if local_assumptions_reset:
                st.info("Cidade ou duração alterada: revise moradia, taxas e transporte. Hipóteses locais anteriores foram descartadas.")
        comparison_slot=result_slot.container(key="fin05c_comparison")
        route_estimate_slot=result_slot.container(key="fin04b_primary_estimate")
        comparison_details=st.container(key="ux137f_comparison_details")
        from financial_review_handoff import select_review_stage, request_review
        from financial_quote_handoff import plan_scope
        focus_scope=plan_scope(active_plan(),st.session_state.get("rec03a_identity"))
        requested_focus=st.session_state.pop("ux145_priority_focus",None)
        visual_focus=(requested_focus[1] if requested_focus and requested_focus[0]==focus_scope
                      and requested_focus[2]==custom else focus)
        def focus_priority(kind):
            # Explicit action; only existing saved-plan review may enter edit mode.
            if not custom and kind in ("italy","flight","food"):
                request_review(st.session_state,active_plan(),kind)
                return
            select_review_stage(st.session_state,kind)
            st.session_state["ux145_priority_focus"]=(focus_scope,kind,custom)
        financial_audit=st.expander("Detalhes financeiros e auditoria")
        comparison_audit=financial_audit.container(key="ux145_comparison_audit")
        route_details_slot=financial_audit.container(key="fin04b_route_details")
        historical_details=financial_audit.expander("Referência histórica e conciliação")
        planned_days = active_plan()["total_days"] - active_plan()["italy_days"]
        if not custom:
            # Restore before mounting controls. No stale hypothetical inputs
            # may be displayed as if they were official or applied on re-entry.
            st.session_state.update({
                "unified_scenario":active_plan()["budget_scenario"],
                "unified_stay":planned_days,
                "ux_days":planned_days,
                "ux_days_value":planned_days,
                "ux127_use_budget_dining":True,
                "unified_style":"Equilibrado",
                "unified_outings":2,"unified_outing_cost":60,
                "unified_fx":official["french"]["reference_fx_eur"] or REFERENCE_EUR_BRL,
                "fin01_chf_fx":REFERENCE_CHF_BRL,"fin01_fx_override":False,
                "fin01_compare_target":False,"fin01_grocery_override":False,
                "fin01_reserve_override":False,
                "unified_override_rent":False,"unified_flight_extra":0,
                "unified_tour_extra":0,"unified_transit_extra":0,
                "unified_rent_extra":0,"budget_use_attraction_cost":True,
            })
        elif "unified_scenario" not in st.session_state:
            st.session_state["unified_scenario"]=active_plan()["budget_scenario"]
        controls_slot.markdown("#### Despesas por etapa")
        if custom:
            controls_slot.button("Restaurar alternativa ao orçamento atual",key="fin06b1_reset_alternative",
                                 on_click=confirm_reset,args=(st.session_state,active_plan()),width="stretch")
        selected_stage=restore_review_stage(st.session_state)
        italy_tab, stay_tab, general_tab = controls_slot.tabs(
            list(STAGES), key=STAGE_WIDGET, default=selected_stage, on_change=remember_review_stage,
            args=(st.session_state,))
        remember_review_stage(st.session_state)
        # Mount all tabs on every run. Placeholders decouple visual order from
        # the existing financial evaluation order below.
        italy_tab.markdown("##### Lua de mel na Itália")
        italy_summary = italy_tab.container(key="ux140_italy_summary")
        italy_duration = (italy_tab.expander("Personalizar duração da lua de mel", expanded=visual_focus=="italy")
                          if custom else italy_tab.container())
        italy_inherit = italy_tab.container()
        italy_section = italy_tab.container(key="ux137f_italy_expense")
        stay_tab.markdown("##### Temporada europeia")
        stay_summary = stay_tab.container(key="ux140_stay_summary")
        stay_context = stay_tab.container()
        stay_scope = stay_tab.expander("Cidade-base e duração", expanded=bool(local_assumptions_reset))
        housing_section = stay_tab.expander("Moradia e condições", expanded=bool(st.session_state.get(FIN05D_ACTIVE)) or visual_focus=="housing")
        food_section = stay_tab.expander("Alimentação e consumo — temporada europeia",
            expanded=visual_focus=="food" and not st.session_state.get(FIN05D_ACTIVE))
        stay_adjustments = stay_tab.expander("Transporte urbano e passeios europeus")
        general_tab.markdown("##### Despesas compartilhadas")
        general_summary = general_tab.container(key="ux140_general_summary")
        travel_section = general_tab.expander("Passagens aéreas",expanded=visual_focus=="flight")
        exchange_section = general_tab.expander("Câmbio")
        reserve_section = general_tab.expander("Reserva de emergência")
        target_section = general_tab.expander("Meta financeira opcional")
        general_advanced = general_tab.expander("Premissas históricas e controles avançados")
        with general_advanced:
            scenario_id = st.segmented_control(
                "Premissas históricas de partida (não limitam o custo)", ["60k","70k"], default="70k",
                format_func=lambda x:f"Referência {x[:-1]} mil", key="unified_scenario",selection_mode="single",disabled=not custom)
        scenario_id = scenario_id or "70k"
        if scenario_id!=active_plan()["budget_scenario"]:
            st.info("Premissas históricas alternativas, sem alterar o planejamento oficial. "
                    "O custo necessário será calculado independentemente do teto.")
        scenario = get_scenario(data,scenario_id)
        baseline = calculate_scenario(scenario)
        french = resolve_french_budget(scenario,live_finance)
        reference_context=st.session_state.get(FIN05D_ACTIVE)
        if reference_context:
            housing_section.info("Imóvel encaminhado de Cotações: revise as condições nesta etapa. Adoções anteriores só integram o cálculo quando compatíveis.")
        with general_advanced:
            grounded_simulation=(not custom or st.radio("Base do cálculo da alternativa",
                ["Projeção fundamentada","Referência histórica"],key="fin07a_simulation_mode",
                help="Na projeção fundamentada, valores manuais e decisões válidas prevalecem; o restante usa evidências compatíveis.")=="Projeção fundamentada")
        with italy_duration:
            if custom:
                st.session_state.setdefault("fin05c_italy_days",active_plan()["italy_days"])
                simulated_italy_days = st.slider("Dias na Itália (alternativa)", 8, 15,
                    key="fin05c_italy_days")
            else:
                simulated_italy_days = active_plan()["italy_days"]
        with target_section:
            compare_target=st.checkbox("Comparar com uma meta financeira opcional",key="fin01_compare_target",disabled=not custom)
            target=None
            if custom and compare_target:
                target=st.number_input("Meta financeira de comparação (R$)",min_value=1000,max_value=10000000,
                                       value=int(scenario["cap_brl"]),step=1000,key="fin01_target")
        with stay_scope:
            st.caption(f"Duração da etapa no roteiro atual: {planned_days} dias. A simulação pode ter outra duração.")
            if custom and 30<=planned_days<=80:
                st.button("Usar duração do roteiro atual",key="fin01_use_plan_duration",
                          on_click=lambda: st.session_state.update(ux_days_value=planned_days,ux_days=planned_days))
            # Restore the durable duration rather than the scenario default on re-entry.
            st.session_state["unified_stay"] = max(30,min(80,int(
                st.session_state.get("ux_days_value",french["french_days"]))))
            stay = st.slider("Dias na cidade-base",min_value=30,max_value=80,
                             step=1,key="unified_stay",
                             on_change=_ux_budget_days_changed,disabled=not custom)
            exploratory_options=base_options(include_candidates=True)
            city_ids=[item["id"] for item in exploratory_options]
            if custom:
                sync_city_widget("ux94_simulation_city",city_ids)
            else:
                st.session_state["ux94_simulation_city"]=active_plan()["base_city"]
            selected_base_id=st.selectbox(
                "Cidade-base hipotética",city_ids,key="ux94_simulation_city",
                format_func=lambda key:hypothetical_city_name(key,exploratory_options),
                on_change=set_city_from_widget,args=("ux94_simulation_city",),disabled=not custom)
            selected_city=hypothetical_city_name(selected_base_id,exploratory_options)
            selected_country=next(x["country"] for x in exploratory_options if x["id"]==selected_base_id)
            from official_budget_model import country_budget_notice
            notice=country_budget_notice(selected_country)
            if notice:
                st.warning(notice)
            st.caption("Esta escolha é apenas para a simulação. "
                       "O plano oficial continua em "+active_plan()["base_city"].capitalize()+".")
            from rec08_economic_comparison_model import housing_window
            window_plan={**active_plan(),"italy_days":simulated_italy_days,"total_days":simulated_italy_days+stay}
            window=housing_window(window_plan)
            st.caption(f"Dias de consumo: {stay} · noites de hospedagem: {window['nights']} · "
                       f"entrada {window['checkin']} / saída {window['checkout']}.")
            if stay != french["french_days"]:
                st.caption(f"A provisão histórica é para {french['french_days']} dias; a estimativa usa {stay} dias na base.")
            st.caption("Aluguel não pesquisado, retornos e bilhetes de 2027 "
                       "não devem ser interpretados como custo zero.")
        from financial_adoption_model import decisions, simulation_adoptions, LABELS
        saved_adoptions=decisions(st.session_state,active_plan())
        reuse_adopted=False
        inherited={}
        if custom and saved_adoptions:
            with general_advanced:
                reuse_adopted=st.radio("Premissas de partida da alternativa",
                    ["Orçamento adotado", "Referência histórica"], key="fin06b_simulation_basis")=="Orçamento adotado"
                hypothetical={**window_plan,"base_city":selected_base_id,"budget_scenario":scenario_id}
                compatible, adoption_status=simulation_adoptions(hypothetical,saved_adoptions,
                    french["reference_tax_provision_brl"],use_adopted=reuse_adopted)
                st.caption("Hipóteses preservadas mantêm os valores e câmbios revisados. Revise a preservação junto a cada editor.")
            adoption_slots={"italy":italy_inherit,"food":food_section,"housing":housing_section}
            for kind, item in adoption_status.items():
                if item["state"]=="review":
                    adoption_slots.get(kind,general_advanced).caption(
                        LABELS[kind]+": "+item["reason"]+". Provisão histórica até revisão.")
            for kind, record in compatible.items():
                if kind=="housing" and reference_context:
                    housing_section.caption("Imóvel encaminhado de Cotações será analisado nesta alternativa; a adoção anterior não é aplicada automaticamente.")
                    continue
                if adoption_slots.get(kind,general_advanced).checkbox(
                    "Preservar hipótese adotada de "+LABELS[kind],value=True,key="fin06b_inherit_"+kind):
                    inherited[kind]=record
        inherited_food=inherited.get("food",{}).get("value")
        inherited_housing=inherited.get("housing",{}).get("value")
        inherited_italy=inherited.get("italy",{}).get("value")
        with food_section:
            if focus=="food":
                st.markdown("#### Revisar alimentação do roteiro atual")
                st.caption("Informe seu consumo e compare. Adotar é uma ação separada.")
            use_budget_dining=st.checkbox("Usar verba da planilha para restaurantes e bares",value=True,
                                         key="ux127_use_budget_dining",disabled=not custom or inherited_food is not None)
            preset = st.segmented_control("Estilo",["Econômico","Equilibrado","Mais ativo","Personalizado"],
                default="Equilibrado",key="unified_style",selection_mode="single",
                disabled=not custom or use_budget_dining or inherited_food is not None)
            profiles={"Econômico":(1,35),"Equilibrado":(2,60),"Mais ativo":(4,75)}
            if preset in profiles and st.session_state.get("_unified_previous_style") != preset:
                st.session_state["unified_outings"] = profiles[preset][0]
                st.session_state["unified_outing_cost"] = profiles[preset][1]
            st.session_state["_unified_previous_style"] = preset
            outings = st.slider("Saídas por semana",0,7,value=2,key="unified_outings",disabled=not custom or use_budget_dining or inherited_food is not None)
            spend = st.slider("Gasto por saída (€ para o casal)",15,150,value=60,step=5,
                              key="unified_outing_cost",disabled=not custom or use_budget_dining or inherited_food is not None)
        with exchange_section:
            reference_fx=french["reference_fx_eur"]
            fx_override=st.checkbox("Aplicar hipótese cambial aos custos",key="fin01_fx_override",disabled=not custom)
            input_fx = st.number_input("Câmbio efetivo simulado (R$/€)",0.1,20.0,reference_fx or REFERENCE_EUR_BRL,0.05,
                                 key="unified_fx",disabled=not custom or not fx_override,format="%.5f")
            input_chf=st.number_input("Câmbio simulado (R$/CHF)",0.1,20.0,REFERENCE_CHF_BRL,0.05,
                                   key="fin01_chf_fx",disabled=not custom or not fx_override)
            fx=input_fx if custom and fx_override else (reference_fx or REFERENCE_EUR_BRL)
            chf_fx=input_chf if custom and fx_override else REFERENCE_CHF_BRL
            if not fx_override:
                st.caption("Sem hipótese cambial: despesas herdadas conservam os valores originais e passeios mantêm R$ 6,30/€ e R$ 7,10/CHF.")
            if reference_fx is not None:
                st.caption(f"Câmbio efetivo de origem R$ {reference_fx:.5f}/€; inclui a margem histórica da fonte. "
                           "A hipótese substitui essa taxa, sem acrescentar automaticamente outra margem.")
            else:
                st.warning("Câmbio de origem não documentado; provisões em reais não serão reprecificadas.")
        with food_section:
            review_food_fx=fx
            if focus=="food" and "fin06b1_review_fx" in st.session_state:
                review_food_fx=st.number_input("Câmbio da hipótese de alimentação (R$/€)",min_value=0.1,max_value=1000.,
                    value=float(st.session_state["fin06b1_review_fx"]),step=0.05,key="fin06b1_food_fx")
                st.caption("Este câmbio aplica-se apenas ao consumo personalizado, não às outras rubricas.")
            grocery_override=None
            common_basket=False
            researched_basket=False
            basket_reference=None
            if st.checkbox("Informar consumo de supermercado (€ por dia, casal)",key="fin01_grocery_override",disabled=not custom or inherited_food is not None) and custom and inherited_food is None:
                from financial_adoption_model import common_grocery_reference
                basket_reference=common_grocery_reference()
                if st.checkbox("Consultar referências de custo de vida",key="fin06c1_grocery_examples"):
                    from rec08_economic_comparison_ui import render_grocery_price_examples
                    render_grocery_price_examples()
                common_basket=st.checkbox(
                    f'Usar cesta histórica comum REC08 (€{basket_reference["weekly_eur_couple"]:g}/semana para dois)',
                    key="fin06b_common_grocery")
                if common_basket:
                    grocery_override=basket_reference["weekly_eur_couple"]/7
                    st.caption("Hipótese comum, não preço local comprovado. Aplicada aos dias de consumo; "
                               +basket_reference["checked_at"]+" · "+basket_reference["source_url"])
                else:
                    researched_basket=st.checkbox("Usar cesta ilustrativa FIN06C1 na simulação",key="fin06c1_use_basket")
                    if researched_basket:
                        from city_market import routine_grocery_reference
                        try:
                            basket_reference=routine_grocery_reference()
                        except (OSError, ValueError, KeyError, TypeError):
                            basket_reference=None
                            st.warning("Cesta pesquisada indisponível; a prévia mantém a provisão histórica. Desmarque para informar consumo manual.")
                        else:
                            grocery_override=basket_reference["weekly_eur_couple"]/7
                            st.caption(f"€{grocery_override:.2f}/dia · €{grocery_override*stay:.2f} por {stay} dias de consumo do casal (cálculo sem arredondamento intermediário).")
                    else:
                        grocery_override=st.number_input("Supermercado diário do casal (€)",min_value=0.,max_value=300.,
                        value=round(french["amounts"]["groceries"]/french["french_days"]/(reference_fx or REFERENCE_EUR_BRL),2),
                        step=1.,key="fin01_grocery_daily")
            if custom and inherited_food is None and (not researched_basket or basket_reference is not None and grocery_override is not None) and (grocery_override is not None or not use_budget_dining) and (
                    selected_base_id==active_plan()["base_city"] and stay==planned_days
                    and simulated_italy_days==active_plan()["italy_days"]
                    and scenario_id==active_plan()["budget_scenario"]):
                if st.button("Adotar alimentação no orçamento da viagem", key="fin06b_adopt_food"):
                    from financial_adoption_model import adopt_food
                    try:
                        adopt_food(st.session_state, active_plan(), base_id=selected_base_id,
                            window=window, scenario_id=scenario_id, fx=review_food_fx,
                            groceries_eur_day=grocery_override, common_basket=common_basket, researched_basket=researched_basket,
                            use_budget_dining=use_budget_dining, outings=outings, spend=spend)
                    except (ValueError, OSError, KeyError, TypeError) as exc:
                        st.warning(str(exc))
                    else:
                        st.success("Hipóteses de consumo adotadas. Salve o planejamento para recuperá-las; não são preços locais confirmados.")
            food_fx=review_food_fx
            if inherited_food is not None:
                grocery_override=inherited_food["groceries_eur_day"]
                use_budget_dining=inherited_food["use_budget_dining"]
                outings,spend=inherited_food["outings"],inherited_food["spend"]
                food_fx=inherited["food"]["eur_fx"]
                st.caption(f"Alimentação adotada preservada · câmbio R$ {food_fx:g}/€; parcelas não adotadas continuam como provisões.")
        with reserve_section:
            reserve_override=None
            if st.checkbox("Personalizar reserva de emergência",key="fin01_reserve_override",disabled=not custom) and custom:
                reserve_override=st.number_input("Reserva de emergência (R$)",min_value=0.,max_value=100000.,
                    value=float(scenario["emergency_reserve_brl"]),step=500.,key="fin01_reserve")
        catalog_eur_fx=fx if custom and fx_override else REFERENCE_EUR_BRL
        catalog_chf_fx=chf_fx if custom and fx_override else REFERENCE_CHF_BRL
        stay_context.caption(f'{selected_city} · {window["checkin"]} a {window["checkout"]} · '
                             f'{window["nights"]} noites · dois adultos')
        if not custom or inherited_housing is not None:
            from housing_finance_ui import render_housing_consultation
            with stay_context:
                render_housing_consultation(active_plan(),selected_base_id,window,catalog_eur_fx,catalog_chf_fx,
                                            custom=custom,focus=visual_focus=="housing")
        with housing_section:
            st.caption("A ausência de aluguel pesquisado não significa custo zero.")
            st.caption("O aluguel da cidade é um valor de referência editorial de 2026, NÃO uma oferta para 2027. "
                       "Ao preenchê-lo, ele **substitui** a verba de moradia — não é somado novamente.")
            city_data_budget = load_cities()
            selected_rent = next((float(c["reference_rent_eur"]) for c in
                                  city_data_budget["cities"] if c["name"] == selected_city
                                  and c.get("reference_rent_eur") is not None),None)
            if selected_rent is None:
                st.caption("Sem referência editorial de aluguel mensal para esta cidade. "
                           "Consulte as evidências abaixo ou mantenha a provisão histórica.")
            from housing_finance_ui import render_housing_evidence
            rent_reference=scenario_total(scenario,french,french_days=stay,outings_weekly=0,
                outing_couple_eur=0,fx_brl_per_eur=fx,use_budget_dining=True,
                reprice_euro_components=fx_override,lodging_nights=window["nights"],
                compare_historical_cap=False)["new_components"]["rent"] if custom else None
            if custom and grounded_simulation:
                from stay_financial_projection import researched_stay_estimate
                housing_scope={**window_plan,"base_city":selected_base_id,"budget_scenario":scenario_id}
                housing_reference=researched_stay_estimate(housing_scope,
                    fx if fx_override else REFERENCE_EUR_BRL,chf_fx,
                    manual_components=("groceries","dining","transport"))
                reference_component=housing_reference["components"]["rent"]
                if "rent" not in housing_reference["historical_fallback"]:
                    rent_reference=reference_component["amount_brl"]
                    if rent_reference is not None:
                        utilities=housing_reference["components"]["utilities"]["amount_brl"] or 0
                        rent_reference+=utilities
            adopted_housing=inherited_housing if inherited_housing is not None else render_housing_evidence(active_plan(),selected_base_id,window,fx,chf_fx,
                french["reference_tax_provision_brl"],disabled=not custom, rent_reference=rent_reference, scenario_id=scenario_id,
                focus_housing=visual_focus=="housing",
                catalog_fx=(catalog_eur_fx,catalog_chf_fx),
                allow_current_adoption=custom and selected_base_id==active_plan()["base_city"]
                and stay==planned_days and simulated_italy_days==active_plan()["italy_days"]
                and scenario_id==active_plan()["budget_scenario"])
            use_city_rent = st.checkbox("Informar aluguel mensal hipotético para esta cidade",
                                        value=False,key="unified_override_rent",disabled=not custom or adopted_housing is not None)
            quoted_rent = None
            charged_months = None
            if custom and use_city_rent:
                input_rent=st.number_input(
                    "Aluguel hipotético (€ por mês, sem taxas)",
                    min_value=0.,max_value=6000.,
                    value=selected_rent if selected_rent is not None else 0.,
                    step=50.,key="unified_rent_month_"+selected_base_id,disabled=adopted_housing is not None)
                if input_rent>0:
                    quoted_rent=float(input_rent)
                    if st.checkbox("Informar meses inteiros cobrados",key="fin01_months_enabled_"+selected_base_id+"_"+str(stay),disabled=adopted_housing is not None):
                        charged_months=st.number_input("Meses cobrados",min_value=1,max_value=12,
                            value=max(1,(window["nights"]+29)//30),step=1,key="fin01_months_"+selected_base_id+"_"+str(stay),disabled=adopted_housing is not None)
                    else:
                        st.caption("Hipótese proporcional de 30 dias, não condição contratual.")
                    st.caption("Provisão inserida manualmente. Não é uma cotação "
                               "confirmada para setembro–novembro de 2027.")
                else:
                    st.warning("Informe um aluguel maior que €0 para substituição. "
                               "Até lá, a verba geral do orçamento permanece como provisão.")
        with travel_section:
            flight_components=[row["amount"] for row in scenario["components"]
                               if row["name"].startswith("Passagens e deslocamentos aéreos")]
            flight_budget=flight_components[0] if flight_components else 0
            try:
                from log02b3_connectivity_ui import render_budget_access
                render_budget_access(selected_base_id,selected_city,window,fx,
                                     flight_components[0] if len(flight_components)==1 else None)
            except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
                logging.getLogger(__name__).exception("LOG02B3 budget references unavailable")
                st.caption("Referências de chegada e retorno indisponíveis; a verba de passagens não foi alterada.")
            if st.checkbox("Consultar referências de passagens, seguro e instalação",key="fin06c3_sim_context"):
                from financial_quotes_ui import render_trip_expense_references
                render_trip_expense_references()
            air_editor_slot=st.container()
            flight_slot=st.container()
        with stay_adjustments:
            st.caption("Ajustes negativos reduzem a provisão considerada; não comprovam economia. Nenhuma despesa final "
                       "pode ficar abaixo de zero; os valores continuam hipóteses.")
            ratio=stay/french["french_days"]
            factor=fx/reference_fx if reference_fx is not None and fx_override else 1
            minimum_rent=(quoted_rent*(charged_months if charged_months is not None else window["nights"]/30)*fx if quoted_rent is not None
                          else french["amounts"]["rent"]*ratio*factor)
            # A previous negative adjustment may exceed a revised base amount.
            # Clear invalid adjustments instead of rendering an impossible cost.
            for key,minimum in (("unified_tour_extra",-int(french["amounts"]["excursions"]*ratio)),
                ("unified_transit_extra",-int(french["amounts"]["transport"]*ratio*factor)),
                ("unified_rent_extra",-int(minimum_rent))):
                if st.session_state.get(key,0)<minimum:
                    st.session_state[key]=0
                    st.warning("Ajuste incompatível com as novas premissas removido; revise os valores.")
            if adopted_housing is not None:
                st.caption("Moradia selecionada substitui a provisão. Ajustes manuais ficam suspensos, sem serem apagados, para evitar duplicação.")
            extra2,extra3=st.columns(2,gap="small")
            with extra2:
                excursions_delta=st.number_input("Variação em passeios históricos (R$)",
                                                 help="Afeta apenas a referência histórica. Para despesas pendentes do roteiro, use a faixa de adicionais dos passeios.",
                                                 min_value=-int(french["amounts"]["excursions"]*ratio),
                                                 max_value=20000,value=0,step=250,key="unified_tour_extra",disabled=not custom)
            with extra3:
                transit_delta=st.number_input("Variação em transporte (R$)",
                                              min_value=-int(french["amounts"]["transport"]*ratio*factor),
                                              max_value=10000,value=0,step=250,key="unified_transit_extra",disabled=not custom)
        with housing_section:
            rent_delta=st.number_input("Variação em taxas/moradia (R$)",
                                       min_value=-int(minimum_rent),max_value=10000,
                                       value=0,step=250,key="unified_rent_extra",disabled=not custom or adopted_housing is not None)
            housing_terms=render_optional_housing_commitments(fx,selected_base_id,disabled=not custom,suspended=adopted_housing is not None,
                tax_provision_brl=french["reference_tax_provision_brl"])
            if adopted_housing is not None:
                quoted_rent=charged_months=None
                rent_delta=0
                housing_terms={"applied_fee_brl":adopted_housing["fees_brl"],
                    "included_fee_brl":adopted_housing["included_fee_brl"],
                    "refundable_deposit_brl":adopted_housing["deposit_brl"]}
        with italy_section:
            try:
                from italy_budget_ui import (render_italy_budget_hypothesis,
                    render_alternative_italy_budget, needs_exploratory_italy)
            except ImportError:
                # The optional FIN03B editor must not block the canonical budget,
                # including during a deployment with stale imported modules.
                logging.getLogger(__name__).exception("FIN03B Italy budget editor import failed")
                italy_hypothesis=None
                # An unavailable editor invalidates its previous adoption,
                # not the editable amounts or the official plan.
                for name in list(st.session_state.keys()):
                    if isinstance(name,str) and name.startswith("fin03b_apply_"):
                        st.session_state.pop(name,None)
                # Also revoke the durable approval, not just its widget.
                draft=st.session_state.get("fin03b_core_draft")
                if isinstance(draft,dict):
                    st.session_state["fin03b_core_draft"]={**draft,"values":{
                        k:v for k,v in draft.get("values",{}).items()
                        if not k.startswith("fin03b_apply_")}}
                st.session_state["fin03b_revoke_core_approval"]=True
                st.warning("Simulação detalhada da Itália temporariamente indisponível. "
                           "A provisão histórica foi mantida; os demais custos continuam disponíveis. "
                           "Se persistir após atualizar a página, reinicie o aplicativo.")
            else:
                if inherited_italy is not None:
                    italy_hypothesis=inherited_italy
                    st.caption("Hipótese italiana adotada preservada. Desmarque a opção de preservação acima para editar esta alternativa.")
                elif custom and needs_exploratory_italy(active_plan(),simulated_italy_days):
                    italy_hypothesis=render_alternative_italy_budget(scenario,active_plan(),fx,
                        simulated_italy_days,french_budget=french,expanded=visual_focus=="italy")
                    if italy_hypothesis is None:
                        st.warning("Duração italiana alternativa: distribuição e custos a revisar; "
                                   +("parcelas incompatíveis ficam pendentes na projeção fundamentada." if grounded_simulation else
                                     "provisão histórica mantida, sem rateio, até confirmar uma hipótese compatível."))
                else:
                    italy_hypothesis=render_italy_budget_hypothesis(scenario,active_plan(),fx,disabled=not custom,
                                                                     french_budget=french,
                        projection_data=data,projection_live=live_finance,
                        projection_eur_fx=fx if fx_override else REFERENCE_EUR_BRL,
                        projection_chf_fx=chf_fx if fx_override else REFERENCE_CHF_BRL,
                        expanded=visual_focus=="italy",
                        allow_current_adoption=custom and simulated_italy_days==active_plan()["italy_days"]
                        and scenario_id==active_plan()["budget_scenario"])
            # Render the earlier placeholders after FIN03B resolves the actual
            # hypothesis. A changed Italian allocation cannot reuse an old
            # structured airfare confirmation, including across navigation.
        with travel_section:
            from dq21_travel_model import airfare_handoff_scope, invalidate_airfare_handoff
            air_scope=airfare_handoff_scope(st.session_state.get("rec03a_identity"),active_plan(),
                simulated_italy_days,stay,selected_base_id,scenario_id,flight_budget,italy_hypothesis)
            if not custom:
                st.session_state.pop("fin06c3_airfare_handoff",None)
            elif invalidate_airfare_handoff(st.session_state,air_scope):
                with air_editor_slot:
                    st.info("Itinerário, provisão ou atribuição de despesas italianas alterados: ajuste preparado removido. Revise os trechos.")
            if st.session_state.get("unified_flight_extra",0)<-int(flight_budget):
                st.session_state["unified_flight_extra"]=0
            if custom and len(flight_components)==1:
                from financial_quotes_ui import render_airfare_hypothesis
                with air_editor_slot:
                    render_airfare_hypothesis(air_scope,flight_budget,italy_hypothesis=italy_hypothesis)
            with flight_slot:
                flight_delta=st.number_input("Variação em voos (R$)",min_value=-int(flight_budget),
                    max_value=100000,value=0,step=250,key="unified_flight_extra",disabled=not custom)
                if len(flight_components)==1:
                    st.caption("Total de Passagens hipotético do casal: "+money_brl(flight_budget+flight_delta)+". Não é cotação nem adoção persistida.")
        # Keep assumptions beside the inputs they describe; the summary slots
        # above still show the evaluated result. No widget is mounted twice.
        if custom:
            food_section.caption("Alimentação: "+("hipótese adotada preservada" if inherited_food is not None
                else "consumo personalizado" if grocery_override is not None or not use_budget_dining
                else "estimativa fundamentada" if grounded_simulation else "provisão histórica"))
            housing_section.caption("Moradia: "+("referência selecionada" if adopted_housing is not None
                else "aluguel mensal hipotético" if quoted_rent is not None else "estimativa fundamentada" if grounded_simulation else "provisão histórica"))
            italy_assumption_slot=italy_inherit.empty()
            italy_assumption_slot.caption("Itália: cálculo a reconciliar na composição.")
            exchange_section.caption("Câmbio: "+("hipótese aplicada" if fx_override else "referências de origem"))
            reserve_section.caption("Reserva: "+("personalizada" if reserve_override is not None else "referência histórica"))
            if any((flight_delta,transit_delta,rent_delta,excursions_delta)):
                general_advanced.caption("Há ajustes manuais adicionais; consulte a composição para verificar seu escopo.")
        # Reference is intentionally only a known ticket subtotal. It must never
        # replace the entire tour allowance nor create a discount for missing quotes.
        catalog_extra=0.0
        attraction_ref=None
        current_plan=active_plan()
        official_cities=list(official["destination_ids"])
        if official["outings_available"] and official_cities:
            attraction_ref={
                "eur":official["known_by_currency"]["EUR"],
                "chf":official["known_by_currency"]["CHF"],
                "fx_eur":fx if custom and fx_override else REFERENCE_EUR_BRL,
                "fx_chf":chf_fx if custom else REFERENCE_CHF_BRL,
                "base":current_plan["base_city"],
                "incomplete":official["has_unknown_outing_costs"],
                "destinations":official_cities}

        if attraction_ref:
            with stay_tab.expander("Ajustes de passeios da referência histórica"):
                st.caption("Estes controles alteram somente a referência histórica. "
                           "O subtotal do roteiro usa suas próprias referências de passeios para a base selecionada.")
                st.info(
                    f"Da base {escape(attraction_ref['base'].capitalize())}: bilhetes conhecidos "
                    f"€{attraction_ref['eur']:.2f} + CHF{attraction_ref['chf']:.2f} para dois. "
                    "A verba de passeios já está incluída no orçamento base; tarifas "
                    "reduzidas e ingressos desconhecidos não estão garantidos para 2027.")
                use_catalog=st.checkbox(
                    "Considerar apenas eventual excedente dos bilhetes conhecidos sobre a verba de passeios",
                    value=True,key="budget_use_attraction_cost",disabled=not custom)
                if use_catalog:
                    allocated_tours=french["amounts"]["excursions"]*stay/french["french_days"]+(excursions_delta if custom else 0)
                    catalog_extra=excursions_overage_brl(
                        attraction_ref["eur"],attraction_ref["chf"],
                        attraction_ref["fx_eur"],attraction_ref["fx_chf"],allocated_tours)
                    if attraction_ref["incomplete"]:
                        st.warning("A cesta de passeios tem preços faltantes. A ausência de excedente NÃO "
                                   "significa que todos os passeios caibam na verba disponível.")
                    st.caption(f"Verba de passeios após ajustes: "
                               f"{money_brl(allocated_tours)}. "
                               f"Excedente conhecido somado uma vez: {money_brl(catalog_extra)}.")
        simulation_inputs=dict(french_days=stay,outings_weekly=outings,
            outing_couple_eur=spend,fx_brl_per_eur=fx,food_fx_brl_per_eur=food_fx,
            rent_override_eur_month=quoted_rent,flight_delta_brl=flight_delta,
            rent_override_total_brl=adopted_housing["rent_brl"] if adopted_housing is not None else None,
            excursions_delta_brl=excursions_delta+catalog_extra,local_transport_delta_brl=transit_delta,
            rent_delta_brl=rent_delta,
            housing_fee_brl=housing_terms["applied_fee_brl"],included_housing_fee_brl=housing_terms["included_fee_brl"],
            lodging_nights=window["nights"],
            use_budget_dining=use_budget_dining,reprice_euro_components=fx_override,
            groceries_override_eur_day=grocery_override,rent_override_charge_months=charged_months,
            reserve_override_brl=reserve_override,comparison_cap_brl=target,compare_historical_cap=False,
            italy_override_brl=italy_hypothesis["replacement_brl"] if italy_hypothesis else None,
            italy_override_origin="adopted" if inherited_italy is not None else "manual")
        result=scenario_total(scenario,french,**simulation_inputs) if custom else official_simulation_result(official)
        # Historical calculations still run on every rerun: composition and
        # origins below are inputs of the alternative projection.
        with historical_details:
            st.markdown("#### Referência histórica do planejamento")
            if official["country_budget_notice"]:
                st.warning(official["country_budget_notice"])
            if not official["outings_available"]:
                st.warning("Referência da planilha, sem recálculo dos passeios do roteiro; revise a seleção antiga. A margem é incompleta.")
            st.caption("Projeção histórica da planilha · não é a estimativa do roteiro exibida acima")
            official_cards=kpi_cards([
                {"name":"Total oficial","value":money_brl(official["total"]),
                 "hint":"Projeção parcial","icon":"▤"},
                {"name":"Margem oficial","value":money_brl(official["margin"]),
                 "hint":"Teto menos projeção","icon":"◈"},
                {"name":"Teto oficial","value":money_brl(official["cap"]),
                 "hint":"Cenário oficial","icon":"◎"},
            ])
            with st.container(key="ux84_simulation_metrics"):
                for column,markup in zip(st.columns(3,gap="small"),official_cards):
                    column.markdown(markup,unsafe_allow_html=True)
            if official["margin"]<0:
                st.caption("A projeção supera a antiga meta de referência; isso não invalida a viagem.")
            if official["has_unknown_outing_costs"]:
                st.caption("Há preços de passeios pendentes; a margem não é dinheiro livre.")
            if official["planned_days"]!=official["reference_days"]:
                st.caption(f'Verba de referência para {official["reference_days"]} dias; roteiro atual de {official["planned_days"]} dias.')
        with historical_details:
            st.divider()
            st.markdown("#### Simulação da referência histórica")
            delta=round(result["total"]-official["total"],2)
            delta_label=("+" if delta>0 else "−" if delta<0 else "")+money_brl(abs(delta))
            st.caption("Simulação, não altera o oficial · "+delta_label+" vs. oficial")
            if grounded_simulation:
                st.caption("Somente referência histórica: estes valores e margens não representam a projeção fundamentada exibida no resultado principal.")
            stats=[
                ("Total simulado",money_brl(result["total"]),"Valor necessário estimado · inclui reserva" if custom else "Viagem completa · estimativa"),
                ("Margem simulada",money_brl(result["margin"]) if result["margin"] is not None else "Sem meta","Reserva de emergência já incluída"),
                ("Reserva protegida",money_brl(result["reserve_already_in_total"]),
                 "Não utilizar para lazer"),
                ("Uso da meta" if custom else "Uso do teto",(f"{result['budget_fraction']*100:.1f}%" if result["budget_fraction"] is not None else "Sem meta"),"Sem preços contratados")
            ]
            if custom and target is None:
                stats=[stats[0],stats[2]]
            for col,(label,value,hint) in zip(st.columns(len(stats),gap="small"),stats):
                with col:
                    st.markdown(f"<div class='page-stat page-stat--blue'>"
                                f"<div class='page-stat__label'>{escape(label)}</div>"
                                f"<div class='page-stat__value'>{escape(value)}</div>"
                                f"<div class='page-stat__hint'>{escape(hint)}</div></div>",
                                unsafe_allow_html=True)
            # FIN03A: explain the same canonical result without re-running the calculator.
            composition = None
            try:
                from budget_composition_ui import render_budget_composition, render_composition_margin_notice
                from budget_composition_model import simulation_origins
            except ImportError:
                logging.getLogger(__name__).exception("FIN03A budget composition import failed")
                st.warning("Composição detalhada temporariamente indisponível. "
                           "O total calculado foi preservado, mas a conciliação não pôde ser verificada. "
                           "A margem é apenas aritmética; não use como confirmação de orçamento reconciliado.")
            else:
                origins=simulation_origins(french,result,fx=fx,chf_fx=chf_fx,housing=adopted_housing,
                    quoted_rent=quoted_rent,charged_months=charged_months,window=window,
                    groceries_override=grocery_override,use_budget_dining=use_budget_dining,
                    outings=outings,spend=spend,rent_delta=rent_delta,transit_delta=transit_delta,
                    excursions_delta=excursions_delta,reserve_override=reserve_override,food_fx=food_fx,
                    housing_fx=inherited.get("housing",{}).get("eur_fx",(adopted_housing or {}).get("review_eur_fx")),
                    housing_chf_fx=inherited.get("housing",{}).get("chf_fx",(adopted_housing or {}).get("review_chf_fx"))) if custom else {}
                if custom and (common_basket or (researched_basket and grocery_override is not None) or (inherited_food is not None and inherited_food.get("reference"))):
                    from financial_adoption_model import grocery_origin
                    origins["groceries"]=grocery_origin(origins["groceries"],
                        inherited_food["reference"] if inherited_food is not None else basket_reference)
                composition=render_budget_composition(scenario,french,result,custom=custom,origins=origins,
                    housing=adopted_housing if custom else None,terms=housing_terms if custom else None,
                    country=selected_country if custom else official["base_country"],italy_days=simulated_italy_days,
                    outing_missing=official["missing"],outings_available=official["outings_available"],
                    hypothetical_base=custom and selected_base_id!=current_plan["base_city"],
                    catalog_extra=catalog_extra if custom else official["known_excursions_overage_brl"],
                    use_catalog=(not attraction_ref or use_catalog) if custom else True,window=window if custom else None,
                    italy=italy_hypothesis)
                if custom and target is not None:
                    render_composition_margin_notice(result,composition)
        # FIN04A: distinct estimate based on the actual selected itinerary,
        # not another interpretation of the historical allowance.
        from route_budget_ui import render_route_budget
        route_plan = {**current_plan, "base_city": selected_base_id,"budget_scenario":scenario_id,
                      "italy_days": simulated_italy_days, "total_days": simulated_italy_days + stay} if custom else current_plan
        route_result,route_composition=result,composition
        timing_conflicts=[]
        if custom:
            from planning_workflow_model import alternative_timing_conflicts
            timing_conflicts=alternative_timing_conflicts(current_plan,route_plan,
                groups=st.session_state.get("ux48_weekend_groups"))
        if custom and grounded_simulation and composition is not None and not timing_conflicts:
            from route_budget_model import simulation_evidence_inputs
            from budget_composition_model import compose_budget
            evidence_inputs=simulation_evidence_inputs(route_plan,simulation_inputs,
                eur_fx=fx if fx_override else REFERENCE_EUR_BRL,chf_fx=chf_fx,
                adopted_food=inherited_food is not None,deposit=housing_terms["refundable_deposit_brl"])
            route_result=scenario_total(scenario,french,**simulation_inputs,**evidence_inputs)
            route_composition=compose_budget(scenario,french,route_result,custom=True,origins=origins,
                housing=adopted_housing,terms=housing_terms,country=selected_country,italy_days=simulated_italy_days,
                outing_missing=official["missing"],outings_available=official["outings_available"],
                hypothetical_base=selected_base_id!=current_plan["base_city"],catalog_extra=catalog_extra,
                use_catalog=(not attraction_ref or use_catalog),window=window,italy=italy_hypothesis)
        from quote_research_ui import projection_quote_collection
        # Both sides of the comparison must see one authoritative collection.
        private_quote_snapshot=projection_quote_collection(saved_adoptions) if grounded_simulation or custom else None
        with route_estimate_slot:
            if timing_conflicts:
                st.warning("Comparação financeira bloqueada: passeios e grupos incompatíveis foram preservados. "
                           "Resolva as datas antes de comparar custos.")
                for conflict in timing_conflicts:
                    st.caption(conflict)
                alternative_report=None
            else:
                alternative_report = render_route_budget(data, live_finance, route_plan, context="simulation",
                                result=route_result if custom else None,
                                composition=route_composition if custom else None,
                                manual_outing_delta=excursions_delta if custom else 0,
                                catalog_excess=catalog_extra if custom else 0,
                                eur_fx=catalog_eur_fx,chf_fx=catalog_chf_fx,
                                target=target if custom else None, details_container=route_details_slot,
                                summary_in_comparison=custom,use_adopted_fares=reuse_adopted,grounded=grounded_simulation,
                                open_simulation_outings=visual_focus=="outings",
                                private_quote_collection=private_quote_snapshot)
        if custom:
            from italy_financial_status import italy_status
            italy_assumption_slot.caption("Itália: "+(italy_status(alternative_report)["short"] if alternative_report and alternative_report.get("available") else "estimativa indisponível"))
            from route_budget_model import grounded_itinerary_projection
            from financial_comparison_ui import render_financial_comparison
            try:
                from financial_adoption_model import decisions
                current_report = grounded_itinerary_projection(data, live_finance, current_plan,
                    adoptions=decisions(st.session_state,current_plan), groups=st.session_state.get("ux48_weekend_groups"),
                    private_quote_collection=private_quote_snapshot)
            except ValueError:
                current_report = None
            with comparison_slot:
                render_financial_comparison(current_report, alternative_report, primary_summary=True,
                                            details_container=comparison_details,audit_container=comparison_audit,
                                            priority_action=focus_priority)
                st.caption("Para consultar somente o roteiro atual, desmarque Editar alternativa. "
                           "A duração italiana alternativa não altera o roteiro salvo.")
        from financial_comparison_ui import render_stage_summaries
        render_stage_summaries(
            (italy_summary,stay_summary,general_summary),
            current_report if custom else alternative_report,
            alternative_report if custom else None, custom=custom,
            city_names={item["id"]:item["name"] for item in _all_bases})
        if not custom:
            # Use the same reconciled priority producer as the comparison and
            # dashboard; reading priorities must not create an alternative.
            from financial_dashboard_model import dashboard_projection
            from financial_dashboard_ui import render_financial_priorities
            from financial_quote_handoff import open_financial_quotes
            with comparison_details:
                st.markdown("#### Pendências prioritárias do roteiro salvo")
                try:
                    priority_view=dashboard_projection(alternative_report) if alternative_report is not None else None
                except ValueError:
                    priority_view=None
                if priority_view is None:
                    st.caption("Prioridades indisponíveis: consulte as limitações da estimativa.")
                else:
                    render_financial_priorities(priority_view["priorities"], compact=True,
                                                on_priority=focus_priority,context="official")
                st.button("Consultar cotações",key="ux145_official_quotes",on_click=open_financial_quotes,
                          args=(st.session_state,"official"))
        from financial_quote_handoff import housing_snapshot
        remember_simulation(st.session_state,current_plan,selected_base_id,stay,custom,
            housing=housing_snapshot(alternative_report) if custom else None)
        with historical_details:
            st.divider()
            st.markdown("#### Conciliação, origem e limitações da referência histórica")
            st.caption("Moradia herdada é provisão proporcional; aluguel manual usa noites ou meses cobrados. "
                       +("Projeção fundamentada: novos preços em EUR/CHF usam o câmbio da alternativa; adoções preservam seu câmbio. Provisões em reais não são convertidas como se fossem cotações." if grounded_simulation else
                         "A hipótese cambial reprecifica somente as quatro rubricas em euros com taxa efetiva conhecida; voos, Itália, passeios e demais provisões em reais não são reprecificados automaticamente."))
            st.markdown("##### Premissas históricas de referência")
            st.bar_chart([{"Categoria":part["name"],"Valor (R$)":part["amount"]}
                          for part in scenario["components"]],x="Categoria",y="Valor (R$)",
                         horizontal=True,height=385)
            st.caption(f"Origem das subcategorias: {'Drive sincronizado' if live_finance else 'snapshot histórico do GitHub'}. "
                       "A reserva emergencial já está dentro do total da planilha. "
                       "Nenhum valor exibido é uma cotação fechada para setembro–novembro/2027.")
            st.write(f"Total de referência: {money_brl(baseline['total'])} · "
                     f"teto: {money_brl(scenario['cap_brl'])} · "
                     f"saldo de referência: {money_brl(baseline['balance'])}")
            if abs(baseline["rounding_difference"]) > .1:
                st.warning("Há divergência entre o subtotal de componentes e o total do modelo. "
                           "Validar a planilha antes de compras.")
            st.link_button("Planilha financeira oficial",data["sources"]["spreadsheet"],
                           width="stretch")

elif page == "Pesquisas & decisões":
    st.markdown("<div class='page-eyebrow'>CENTRAL DE PLANEJAMENTO · FONTES DO DRIVE</div>"
                "<div class='page-title'>Pesquisas, decisões & próximos passos</div>"
                "<div class='page-subtitle'>O que falta resolver, por prioridade, e onde estão os "
                "registros oficiais. O painel é somente leitura.</div>",unsafe_allow_html=True)
    tasks=data["tasks"]
    completed=sum(task.get("status")=="concluído" for task in tasks)
    decision_pending=sum(d["status"].casefold() in {"aberta","não decidida","nao decidida"}
                         for d in data["decisions"])
    summaries=[
        ("Pesquisas registradas",str(len(tasks)),"Documento de pendências"),
        ("Por concluir",str(len(tasks)-completed),"Prioridades P0–P3"),
        ("Concluídas",str(completed),"Registradas no Drive"),
        ("Decisões abertas",str(decision_pending),"Sem aprovação automática")
    ]
    for col,(label,value,hint) in zip(st.columns(4,gap="small"),summaries):
        with col:
            st.markdown(f"<div class='page-stat page-stat--blue'>"
                        f"<div class='page-stat__label'>{escape(label)}</div>"
                        f"<div class='page-stat__value'>{escape(value)}</div>"
                        f"<div class='page-stat__hint'>{escape(hint)}</div></div>",
                        unsafe_allow_html=True)
    st.info("As pendências oficiais têm apenas status **pendente** ou **concluído**. "
            "Não inventei uma coluna 'Em andamento': será possível acrescentá-la "
            "quando a fonte registrar esse status.")
    if ux_area=="Minha viagem" and ux_section in ("Pendências","Decisões"):
        view="Fila por prioridade" if ux_section=="Pendências" else "Decisões oficiais"
    else:
        view=st.segmented_control("Navegar por",
            ["Fila por prioridade","Decisões oficiais","Fontes & atualização"],
            default="Fila por prioridade",key="tasks_view",
            selection_mode="single",label_visibility="collapsed")
        if view is None: view="Fila por prioridade"
    if view=="Fila por prioridade":
        # REC05 remains available in the research owner's page, not Meus destinos.
        from rec05_priority_research_ui import render_research_from_session
        render_research_from_session(key="rec05_plan")
        filters=st.columns([1,1],gap="medium")
        with filters[0]:
            priority=st.selectbox("Prioridade",["Todas","P0","P1","P2","P3"],
                                  key="tasks_priority_new")
        with filters[1]:
            situation=st.selectbox("Situação",["Pendentes","Todas","Concluídas"],
                                   key="tasks_status_new")
        labels={"P0":"Crítica · documentos e autorização",
                "P1":"Alta · gastos e reservas",
                "P2":"Média · passeios e refinamento",
                "P3":"Organização e evidências"}
        visible=[t for t in tasks
                if (priority=="Todas" or t["priority"]==priority)
                and (situation=="Todas" or
                     (situation=="Pendentes" and t.get("status")!="concluído") or
                     (situation=="Concluídas" and t.get("status")=="concluído"))]
        if not visible:
            st.info("Nenhuma pesquisa corresponde aos filtros escolhidos.")
        for cat in ("P0","P1","P2","P3"):
            grouped=[t for t in visible if t["priority"]==cat]
            if grouped:
                st.markdown(f"<div class='page-section'>{cat} · {escape(labels[cat])}"
                            f" <small style='color:#718796'>({len(grouped)})</small></div>",
                            unsafe_allow_html=True)
                for task in grouped:
                    done=task.get("status")=="concluído"
                    st.markdown(f"<div class='page-task page-task--{cat.lower()} "
                                f"{'page-task--done' if done else ''}'>"
                                f"<div class='page-task__tag'>{cat}</div>"
                                f"<div class='page-task__body'>{escape(task['title'])}</div>"
                                f"<div class='page-task__status'>{'✓ Concluída' if done else '○ Pendente'}"
                                "</div></div>",unsafe_allow_html=True)
        st.link_button("Atualizar pendências no Drive",data["sources"]["tasks"],
                       width="stretch")
    elif view=="Decisões oficiais":
        st.markdown("<div class='page-section'>Registro de decisões</div>",unsafe_allow_html=True)
        for decision in data["decisions"]:
            tone=("proposed" if decision["status"].casefold().startswith(("vigente","aprovada"))
                  else "candidate")
            st.markdown(f"<div class='page-panel'>"
                        f"<span class='page-chip page-chip--{tone}'>{escape(decision['status'])}</span>"
                        f"<div class='page-panel__title' style='margin-top:9px'>"
                        f"{escape(decision['id'])} · {escape(decision['title'])}</div>"
                        f"<div class='page-panel__desc'>{escape(decision.get('note',''))}</div>"
                        "</div>",unsafe_allow_html=True)
        st.link_button("Consultar documento de decisões",data["sources"]["decisions"],
                       width="stretch")
    else:
        st.markdown("<div class='page-section'>Integridade e origem</div>",unsafe_allow_html=True)
        for key,title in [("decisions","Decisões"),("tasks","Pendências"),("finance","Finanças e cronograma")]:
            src=sync_sources[key]
            st.markdown(f"**{escape(title)}:** {escape(src['status'])}" +
                        (f" · modificado {escape(src['modified_at'][:10])}" if src.get("modified_at") else
                         " · usando snapshot ou sem data verificada"))
        st.warning("Ranking e auditorias de cidades, anúncios, tarifas e roteiros detalhados "
                   "são pesquisas históricas versionadas no GitHub. "
                   "A sincronização do Drive não atualiza essas fontes automaticamente.")
        docs=[
            ("Guia do projeto","guide"),("Decisões e premissas","decisions"),
            ("Proveniência de pesquisas","evidence"),("Pendências","tasks"),
            ("Base de conhecimento","knowledge"),("Modelo financeiro","spreadsheet")]
        for col,(label,key) in zip(st.columns(2,gap="medium"),docs[:2]):
            with col: st.link_button(label,data["sources"][key],width="stretch")
        for col,(label,key) in zip(st.columns(2,gap="medium"),docs[2:4]):
            with col: st.link_button(label,data["sources"][key],width="stretch")
        for col,(label,key) in zip(st.columns(2,gap="medium"),docs[4:]):
            with col: st.link_button(label,data["sources"][key],width="stretch")

