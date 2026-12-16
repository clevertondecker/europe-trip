"""Guided planning screen: reuse canonical bulk inclusion, editing and private save."""
from __future__ import annotations

import streamlit as st
from html import escape
from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE, UNASSIGNED
from planning_session import active_plan
from itinerary_financial_review_ui import reviewed_action, batch_candidate, discard_review
from ux502_destination_interests_model import empty_interests, LABELS
from ux61_destination_board_ui import _discovery
from ux_planning_journey_model import project_planning, clear_planning_context
from ux_planning_journey_presentation import (
    project_visual_state, header_html, metric_html, next_html,
)

VIEW="flow_journey_view"
STAGES=(ITALY_STAGE,FRANCE_STAGE)
LABELS_STAGE={ITALY_STAGE:"Lua de mel na Itália",FRANCE_STAGE:"Temporada europeia"}
LABELS_ACTION={"choose":"Escolher destinos","build":"Montar meu roteiro",
               "organize":"Organizar visitas","review":"Revisar e salvar rascunho"}


def _show(action, *, navigate=True):
    state=st.session_state
    # UX83: the same canonical flow lives in the public task responsible for it.
    # No separate TripPlan, session copy, or second organizer is introduced.
    if navigate and action in ("build","review","organize"):
        from ux64_navigation_model import select_public_task
        destination="Organizar" if action=="organize" else "Meus destinos"
        select_public_task(state,"Planejar",destination)
    state[VIEW]=action
    state.pop("flow_journey_visit_focus",None)
    state.pop("flow_journey_visit_pending",None)
    state["flow_organize_open"]=action=="organize"
    state["flow_add_open"]=False
    state["flow_save_open"]=False
    if action!="organize":
        state.pop("flow_edit_target",None)


def request_planning(state, action="build", stage=None, *, destination=None):
    """Session-only intent shared by wishlist and future REC03B handoffs."""
    if action not in ("build","organize","review") or stage not in (None,*STAGES):
        raise ValueError("Encaminhamento inválido")
    if destination is not None and (action!="organize" or stage not in STAGES):
        raise ValueError("Foco de visita inválido")
    state["flow_journey_intent"]={"action":action,"stage":stage,
                                  "identity":state.get("rec03a_identity"),
                                  "plan_id":state.get("advisor_plan",{}).get("plan_id")}
    if destination is not None:
        state["flow_journey_intent"]["destination"]=destination


def apply_planning_request(state):
    intent=state.pop("flow_journey_intent",None)
    if not isinstance(intent,dict):
        return
    if (intent.get("identity")!=state.get("rec03a_identity") or
            intent.get("plan_id")!=state.get("advisor_plan",{}).get("plan_id")):
        return
    action,stage=intent.get("action"),intent.get("stage")
    if action not in ("build","organize","review") or stage not in (None,*STAGES):
        return
    from ux64_navigation_model import select_public_task
    select_public_task(state,"Planejar",
                       "Organizar" if action=="organize" else "Meus destinos")
    identity=(state.get("rec03a_identity"),state["advisor_plan"]["plan_id"])
    if state.get("flow_journey_identity")!=identity:
        clear_planning_context(state)
    state[VIEW]=action
    state.pop("flow_journey_visit_focus",None)
    state.pop("flow_journey_visit_pending",None)
    state["flow_journey_identity"]=(state.get("rec03a_identity"),state["advisor_plan"]["plan_id"])
    state["flow_organize_open"]=action=="organize"
    state["flow_add_open"]=False
    state["flow_save_open"]=False
    state.pop("flow_edit_target",None)
    state["ux_organize_view"]="Por período ou data"
    state["flow_journey_stage_hint"]=stage
    if stage is not None:
        state["flow_active_stage"]=stage
        state["flow_stage"]=stage
    target=intent.get("destination")
    if action=="organize" and stage in STAGES and isinstance(target,str):
        from attractions_model import load_attractions
        from itinerary_flow_model import selected_rows
        if not any(row["id"]==target and row["stage"]==stage
                   for row in selected_rows(state["advisor_plan"],load_attractions())):
            return
        from ux129_visit_focus import FOCUS,_clear_widgets
        _clear_widgets(state)
        state[FOCUS]=(stage,target)
        state["flow_organize_destination"]=target


def _choose():
    from rec03a_session import request_navigation
    request_navigation(st.session_state,"wishlist")


def _discover():
    from ux504_guided_journey_ui import request_step
    request_step("discover")


def _select_all(key,ids):
    st.session_state[key]=list(ids)


def _selection(key,allowed):
    old=st.session_state.get(key,[])
    clean=list(dict.fromkeys(x for x in old if isinstance(x,str) and x in allowed)) if isinstance(old,list) else []
    if key in st.session_state and clean!=old:
        st.session_state[key]=clean


def _toggle_batch_choice(key, destination_id):
    selected=list(st.session_state.get(key,[]))
    if destination_id in selected:
        selected.remove(destination_id)
    elif len(selected)<50:
        selected.append(destination_id)
    st.session_state[key]=selected


def _workspace_photo(destination_id, name, place):
    """Reuse the licensed local/catalog photo priority, including UX118 Metz."""
    from destination_photo_assets import preferred_destination_photo
    from ux501_destination_photo_service import curated_destination_photo
    from ux47_photo_ui import photo_markup, photo_credit
    photo=preferred_destination_photo({**place,"id":destination_id},
                                      curated_destination_photo(destination_id))
    if not photo and place.get("stage") == ITALY_STAGE:
        from ux501_destination_discovery_ui import resolve_destination_photos
        photo=resolve_destination_photos([{**place,"id":destination_id,"name":name}]).get(destination_id)
    if photo and photo.get("local_path"):
        st.image(photo["local_path"],width="stretch")
        credit=photo_credit({**photo,"url":photo["source_page"]})
    else:
        st.html(photo_markup(photo,name))
        credit=photo_credit(photo)
    if credit:
        st.caption(credit)


def _render_batch_cards(key, by_id):
    search=st.text_input("Buscar na lista",key=key+"_search") if len(by_id)>8 else ""
    visible=[r for r in by_id.values()
             if search.casefold() in (r["name"]+" "+r["country"]).casefold()]
    limit=st.session_state.get(key+"_limit",8)
    selected=st.session_state.get(key,[])
    st.caption(f"{len(selected)} selecionados · até 50 por confirmação")
    for row in visible[:limit]:
        destination_id=row["id"]
        with st.container(border=True,key="ux137d_batch_"+destination_id):
            details,action=st.columns([3,2],gap="small",vertical_alignment="center")
            with details:
                st.markdown("**"+row["name"]+"**")
                st.caption(row["country"]+" · "+LABELS.get(row["priority"],"Quero conhecer"))
            chosen=destination_id in selected
            action.button("Selecionado · retirar" if chosen else "Selecionar",
                          key=key+"_card_"+destination_id,
                          disabled=not chosen and len(selected)>=50,
                          on_click=_toggle_batch_choice,args=(key,destination_id),width="stretch")
    if len(visible)>limit:
        st.button(f"Mostrar mais {len(visible)-limit} destinos",key=key+"_more",
                  on_click=lambda:st.session_state.update({key+"_limit":limit+8}))
    if not visible:
        st.caption("Nenhum destino encontrado com esse filtro.")


def render_build(plan, catalog, view):
    st.markdown("#### Montar roteiro a partir da minha lista")
    st.caption("Escolha em lote os lugares de cada etapa. Nenhuma data, atração ou reserva será inventada.")
    stage_hint=st.session_state.get("flow_journey_stage_hint")
    stages=tuple(sorted(STAGES,key=lambda stage:stage!=stage_hint))
    for stage in stages:
        eligible=view["batches"][stage]["eligible"]
        with st.container(border=True):
            st.markdown("**"+LABELS_STAGE[stage]+"**")
            if stage==ITALY_STAGE:
                from ita04_stage_navigation import open_italian_task
                st.button("Configurar lua de mel",key="ita05a_build_proposal",
                          on_click=open_italian_task,args=(st.session_state,"Configurar lua de mel"))
            included=[row["name"] for row in view["rows"] if row["stage"]==stage]
            if included:
                st.caption("Já no roteiro: "+", ".join(included))
            if not eligible:
                st.caption("Nenhum novo destino compatível nesta etapa.")
                continue
            by_id={r["id"]:r for r in eligible}
            key="flow_journey_batch_"+stage
            _selection(key,by_id)
            a,b=st.columns(2)
            a.button("Selecionar todos",key=key+"_all",on_click=_select_all,
                     args=(key,list(by_id)[:50]))
            b.button("Limpar seleção",key=key+"_clear",on_click=_select_all,args=(key,[]))
            if len(by_id)>50:
                st.caption("Inclua até 50 destinos por confirmação; os demais continuam disponíveis.")
            _render_batch_cards(key,by_id)
            picked=st.multiselect("Destinos para incluir",list(by_id),key=key,
                                  max_selections=50,
                                  format_func=lambda x:by_id[x]["name"]+" · "+LABELS.get(by_id[x]["priority"],""), placeholder="Escolha uma ou mais opções")
            available=tuple(sorted(by_id))
            ok,_=reviewed_action(f"Incluir {len(picked)} destino(s) no roteiro · "+LABELS_STAGE[stage],
                key=key+"_confirm",disabled=not picked,signature=(stage,picked,available),
                prepare=lambda: batch_candidate(catalog,picked,stage,available))
            if ok:
                st.session_state["flow_journey_notice"]=f"{len(picked)} destino(s) incluído(s) sem data."
                after=project_planning(active_plan(),st.session_state.get("ux502_interests",empty_interests()),
                                       _discovery(),catalog)
                if not after["eligible_count"]:
                    _show("review", navigate=False)
                st.rerun()
    st.button("Cancelar seleção não confirmada",key="flow_journey_cancel_batch",on_click=_cancel_batch)
    _render_unavailable(view)
    if view["rows"]:
        st.button("Revisar destinos já incluídos",key="flow_journey_review_after_build",on_click=_show,args=("review",))
    else:
        from ux502_destination_interests_ui import _discover_destinations
        st.button("Descobrir destinos",key="flow_journey_edit_wishes",on_click=_discover_destinations)


def _render_unavailable(view):
    if view["unsupported"]:
        with st.expander(f'Ainda não disponíveis para o roteiro ({len(view["unsupported"])})'):
            for row in view["unsupported"]:
                st.caption(row["name"]+" · "+row["eligibility"]["reason"])
            st.caption("Continuam na sua lista e podem ser considerados ao comparar bases.")


def _open_catalog():
    _show("organize")
    from itinerary_flow_ui import _show_add
    st.session_state["ux_organize_view"]="Por período ou data"
    _show_add()


def _cancel_batch():
    discard_review()
    for key in list(st.session_state.keys()):
        if key.startswith("flow_journey_batch_"):
            st.session_state.pop(key,None)
    _show("review")


def _workspace_cancel_edit():
    discard_review()
    state=st.session_state
    old=state.pop("flow_journey_workspace_edit",None)
    if old:
        state.pop("flow_edit_attr_"+old,None)
        state.pop("flow_edit_period_"+old,None)
    state.pop("flow_removing",None)


def _workspace_edit(destination_id):
    _workspace_cancel_edit()
    st.session_state["flow_journey_workspace_edit"]=destination_id


def _workspace_organize(destination_id, stage, *, date_mode=False):
    from itinerary_flow_ui import _organize_destination_changed
    _workspace_cancel_edit()
    _show("organize")
    state=st.session_state
    state["ux_organize_view"]="Por período ou data"
    state["flow_active_stage"]=stage
    state["flow_stage"]=stage
    state["flow_organize_destination"]=destination_id
    state["flow_journey_visit_focus"]=(stage,destination_id)
    from ux129_visit_focus import _clear_widgets
    _clear_widgets(state)
    _organize_destination_changed()
    if date_mode:
        from ux129_visit_focus import DRAFTS
        draft=state.get(DRAFTS,{}).get((stage,destination_id))
        if isinstance(draft,dict):
            draft["flow_organize_mode"]="Definir data"
        state["flow_organize_mode"]="Definir data"


def _workspace_base(plan):
    from base_scenario_model import base_options
    return next((x["name"] for x in base_options(include_candidates=True)
                 if x["id"]==plan["base_city"]),plan["base_city"])


WORKSPACE_LIMIT=24


def _workspace_matches(entry, query, status):
    """Filter canonical agenda entries without changing timing or order."""
    from unicodedata import normalize, combining
    def folded(value):
        return "".join(c for c in normalize("NFKD",value.casefold()) if not combining(c))
    return (folded(query.strip()) in folded(entry["row"]["name"])
            and (status=="Todos" or bool(entry["timing"]["organized"])==(status=="Organizados")))


def _reset_workspace_filters():
    state=st.session_state
    state["flow_journey_filter_stage"]="Todas"
    state["flow_journey_filter_status"]="Todos"
    state["flow_journey_filter_query"]=""
    for stage in STAGES:
        state.pop("ux154_workspace_limit_"+stage,None)


def _workspace_cards(plan,catalog,view,*,full_workspace=False):
    from itinerary_flow_model import get_choice
    from itinerary_flow_ui import _edit_destination, _navigate, _period_label
    from ux_planning_journey_model import review_agenda
    places={r["id"]:r for r in _discovery()["destinations"]}
    primary_places={r["id"]:r for r in catalog["destinations"]}
    stages=tuple(sorted(STAGES,key=lambda stage:stage!=st.session_state.get("flow_journey_stage_hint")))
    focus=st.session_state.get("flow_journey_workspace_edit")
    if full_workspace:
        # Disable filter changes while an unsaved inline editor is open.
        # The user must explicitly save or cancel that edit first.
        with st.container(key="ux154_workspace_filters",gap="small"):
            cols=st.columns([1,1,2],gap="small")
            stage_filter=cols[0].selectbox("Etapa",("Todas",*STAGES),
                format_func=lambda v:LABELS_STAGE.get(v,v),key="flow_journey_filter_stage",disabled=bool(focus))
            status_filter=cols[1].selectbox("Organização",("Todos","Organizados","A organizar"),
                key="flow_journey_filter_status",disabled=bool(focus))
            query=cols[2].text_input("Buscar destino",key="flow_journey_filter_query",disabled=bool(focus))
            st.button("Limpar filtros",key="flow_journey_filter_reset",on_click=_reset_workspace_filters,
                      disabled=bool(focus) or (stage_filter=="Todas" and status_filter=="Todos" and not query))
            if focus:
                st.caption("Finalize ou cancele a edição antes de alterar os filtros.")
        agendas={stage:review_agenda(view["rows"],view["board"],stage) for stage in stages}
        matches={stage:[e for e in agendas[stage] if _workspace_matches(e,query,status_filter)]
                 for stage in stages if stage_filter=="Todas" or stage==stage_filter}
        # Keep the editing row mounted even if external state changes.
        if focus:
            for stage,entries in agendas.items():
                if any(e["row"]["id"]==focus for e in entries):
                    matches[stage]=[e for e in entries if e["row"]["id"]==focus or e in matches.get(stage,[])]
        count=sum(len(rows) for rows in matches.values())
        st.caption(f"{count} de {len(view['rows'])} destinos · filtros não alteram o roteiro.")
        if not count and view["rows"]:
            st.info("Nenhum destino corresponde aos filtros.")
        stages=tuple(stage for stage in stages if stage in matches)
    for stage in stages:
        with st.container(key="ux149_review_stage_"+stage,gap="small"):
            entries=agendas[stage] if full_workspace else review_agenda(view["rows"],view["board"],stage)
            days=plan["italy_days"] if stage==ITALY_STAGE else plan["total_days"]-plan["italy_days"]
            organized=sum(e["timing"]["organized"] for e in entries)
            with st.container(key="ux149_stage_header_"+stage,gap="xxsmall"):
                st.markdown("##### "+LABELS_STAGE[stage])
                st.caption(f"{days} dias · {len(entries)} incluídos · {organized} organizados"+
                           (" · Base: "+_workspace_base(plan) if stage==FRANCE_STAGE else ""))
            if stage==ITALY_STAGE:
                from ita04_stage_navigation import open_italian_task
                st.button("Revisar proposta italiana" if plan.get("italy_proposal") else "Configurar lua de mel",
                          key="flow_workspace_italy",on_click=open_italian_task,
                          args=(st.session_state,"Configurar lua de mel"))
            if not entries:
                st.info("Nenhum destino incluído nesta etapa.")
                if stage==FRANCE_STAGE:
                    st.button("Explorar destinos",key="flow_workspace_empty_france",on_click=_discover)
            if full_workspace:
                q=query
                visible=matches[stage]
                step=WORKSPACE_LIMIT
            else:
                q=st.text_input("Buscar destino nesta etapa",key="flow_journey_workspace_search_"+stage) if len(entries)>8 else ""
                visible=[e for e in entries if q.casefold() in e["row"]["name"].casefold()]
                step=8
            limit_key=("ux154_workspace_limit_" if full_workspace else "flow_journey_workspace_limit_")+stage
            limit=max(step,st.session_state.get(limit_key,step))
            # Do not reorder a chronological agenda when an editor is opened.
            shown=visible[:limit]
            if focus and not any(e["row"]["id"]==focus for e in shown):
                shown=[e for i,e in enumerate(visible) if i<limit or e["row"]["id"]==focus]
            previous=None
            with st.container(gap="xxsmall",key="flow_review_agenda_"+stage):
                for entry in shown:
                    row,timing=entry["row"],entry["timing"]
                    key=row["id"]
                    if entry["group_key"]!=previous and entry["heading"]:
                        st.markdown('<div class="ux147-agenda-period"><strong>'+escape(_period_label(entry["heading"]))+'</strong></div>',unsafe_allow_html=True)
                    previous=entry["group_key"]
                    place=places.get(key,{})
                    photo_place={**primary_places.get(key,{}),**place}
                    if not photo_place.get("photo"):
                        photo_place["photo"]=primary_places.get(key,{}).get("photo")
                    choice=get_choice(catalog,key)
                    names={a["id"]:a["name"] for a in choice["attractions"]}
                    with st.container(gap="xxsmall",key="flow_review_line_"+key):
                        day,content=st.columns([1,5],gap="small",vertical_alignment="top")
                        day_state=" ux148-agenda-day--flexible" if entry["day"]=="Flexível" else " ux148-agenda-day--pending" if entry["day"]=="A organizar" else ""
                        day.markdown('<div class="ux147-agenda-day'+day_state+'"><strong>'+escape(entry["day"])+'</strong></div>',unsafe_allow_html=True)
                        with content:
                            with st.container(gap="xxsmall",key="flow_review_actions_"+key):
                                with st.container(width="stretch",key="flow_review_name_"+key):
                                    name_html='<div class="ux147-agenda-name"><strong>'+escape(row["name"])+'</strong></div>'
                                    if full_workspace:
                                        from ux_shared_ui_presentation import country_flag
                                        flag=country_flag(timing.get("country"))
                                        if flag:
                                            # Keep the canonical name node unchanged for search,
                                            # accessibility and the existing agenda parity contract.
                                            name_html=('<div style="display:flex;align-items:center;gap:.4rem;min-width:0">'
                                                       '<span aria-hidden="true" class="ux155-country-flag">'+flag+'</span>'
                                                       +name_html+'</div>')
                                    st.markdown(name_html,unsafe_allow_html=True)
                                with st.container(horizontal=True,gap="xxsmall",vertical_alignment="center",key="ux148_agenda_controls_"+key):
                                    st.button(entry["action"],key="flow_workspace_organize_"+key,
                                              on_click=_workspace_organize,args=(key,stage),
                                              kwargs={"date_mode":entry["action"]!="Organizar"},width="stretch")
                                    with st.popover("Detalhes",key="flow_review_details_"+key,width="stretch"):
                                        st.button("Editar passeio",key="flow_workspace_edit_"+key,
                                                  on_click=_workspace_edit,args=(key,))
                                        if timing["individual_period"] and stage!=ITALY_STAGE:
                                            st.caption("Período individual: "+_period_label(timing["individual_period"]))
                                        st.caption(timing["country"] or ("Itália" if stage==ITALY_STAGE else "País a verificar"))
                                        if st.checkbox("Foto e fonte",key="flow_journey_workspace_photo_"+key):
                                            _workspace_photo(key,row["name"],photo_place)
                                        if st.checkbox("Logística e custos",key="flow_journey_workspace_logistics_"+key):
                                            from attractions_model import load_base_routes
                                            from ux47_destination_card_model import destination_card_view
                                            try:
                                                routes=load_base_routes() if stage==FRANCE_STAGE else None
                                                details=destination_card_view(plan,catalog,routes,row)
                                                st.caption(details["transport"])
                                                st.caption("Referência de logística: "+details["cost"])
                                                st.caption(details["data_basis"])
                                                if stage==FRANCE_STAGE and st.button("Consultar parcelas consideradas",
                                                        key="fin12b_context_cost_"+key):
                                                    from itinerary_financial_review_ui import contextual_cost,finance_context
                                                    from financial_adoption_model import decisions
                                                    from quote_research_ui import projection_quote_collection
                                                    from route_budget_model import grounded_itinerary_projection
                                                    from data_model import money_brl
                                                    records=decisions(st.session_state,plan)
                                                    data,live=finance_context()
                                                    report=grounded_itinerary_projection(data,live,plan,adoptions=records,
                                                        groups=st.session_state.get("ux48_weekend_groups"),
                                                        private_quote_collection=projection_quote_collection(records))
                                                    cost=contextual_cost(report,key)
                                                    if cost:
                                                        st.caption(cost["label"]+" · "+(money_brl(cost["amount"]) if cost["amount"] is not None else "A pesquisar")+
                                                            (" · inclui parcelas compartilhadas" if cost["shared"] else "")+
                                                            " · parcelas consideradas, cobertura parcial.")
                                                        if cost["pending"]:
                                                            st.caption(cost["pending"][0])
                                                    else:
                                                        st.caption("Não há atribuição monetária inequívoca para este passeio.")
                                                if stage==FRANCE_STAGE:
                                                    from ux64_navigation_model import select_public_task
                                                    st.button("Consultar em Visão financeira",key="fin12b_context_finance_"+key,
                                                        on_click=select_public_task,args=(st.session_state,"Orçamento","Visão financeira"))
                                                if stage==ITALY_STAGE:
                                                    st.button("Consultar proposta e logística da Itália",
                                                              key="flow_workspace_italy_research_"+key,
                                                              on_click=_navigate,args=("Meu roteiro","Itália"))
                                            except (ValueError,KeyError):
                                                st.caption("Referências de logística ou custos ainda indisponíveis.")
                            with st.container(key="flow_review_experiences_"+key):
                                st.markdown(" · ".join(names.get(a,a) for a in row["attractions"]) or "Atrações a escolher")
                    if focus==key:
                        _edit_destination(row,catalog,force_expanded=True)
                        st.button("Cancelar edição",key="flow_workspace_cancel_"+key,on_click=_workspace_cancel_edit)
            if len(visible)>limit:
                st.button(f"Mostrar mais {len(visible)-limit} destinos",key="flow_workspace_more_"+stage,
                          on_click=lambda k=limit_key,n=step:st.session_state.update(
                              {k:max(n,st.session_state.get(k,n))+n}))
            if visible and ((not full_workspace and q) or len(shown)<len(visible)):
                st.caption(f"Exibindo {len(shown)} de {len(visible)} destinos")
            elif not full_workspace and q:
                st.caption("Nenhum destino encontrado com esse filtro.")


def render_review(plan,catalog,view,*,global_continuity=False,workspace_header=False):
    from continuity_ui import render_primary_private_save,render_continuity_panel
    if not workspace_header:
        st.markdown("#### Revisar e salvar meu rascunho")
        st.caption(f'{plan["italy_days"]} dias de lua de mel · {plan["total_days"]-plan["italy_days"]} dias de temporada europeia · Base oficial de referência: {_workspace_base(plan)}. Nenhuma reserva confirmada.')
    if not global_continuity:
        render_primary_private_save(plan,catalog,compact=True,save_label="Salvar rascunho")
    elif not workspace_header:
        from continuity_ui import resolve_private_status, _private_store
        status=resolve_private_status(plan,catalog,store_available=_private_store() is not None)
        if status["saved"]:
            with st.container(key="ux149_review_saved",gap="xxsmall"):
                st.success("Rascunho salvo · confirmado pelo servidor")
        else:
            st.caption(status["label"]+" · "+status["hint"]+
                       (" Use Salvar minha viagem no painel Minha viagem." if status["can_save"] else ""))
    if not view["rows"]:
        st.info("Nenhum destino incluído. Você pode manter sua lista de desejos sem inventar passeios.")
    _workspace_cards(plan,catalog,view,full_workspace=workspace_header)
    from contextlib import nullcontext
    has_pending=bool(view["pending"] or view["eligible_count"] or view["unsupported"])
    panel=st.container(key="ux154_workspace_pending",gap="small") if workspace_header and has_pending else nullcontext()
    with panel:
        if workspace_header and has_pending:
            st.markdown("#### Pendências do roteiro")
        if view["pending"]:
            st.info(f'{len(view["pending"])} destino(s) ainda sem período ou data. Isso não impede salvar o rascunho.')
        if view["eligible_count"]:
            st.caption(f'{view["eligible_count"]} desejo(s) compatíveis ainda não incluídos.')
            for stage in STAGES:
                if view["batches"][stage]["eligible"]:
                    st.write(LABELS_STAGE[stage]+": "+", ".join(r["name"] for r in view["batches"][stage]["eligible"]))
            st.button("Voltar a incluir destinos",key="flow_journey_review_build",on_click=_show,args=("build",))
        _render_unavailable(view)
        if view["unsupported"] and not workspace_header:
            st.button("Consultar minha lista",key="flow_workspace_research_only",on_click=_choose)
    st.caption("Retornos, reservas, moradia e custos de 2027 ainda precisam de confirmação. "
               "Salvar registra decisões, não confirma reservas.")
    # Finishing a useful draft does not require selecting days or opening
    # research assistants. Keep the canonical cloud save in the primary path.
    if not workspace_header:
        st.button("Organizar períodos e datas (opcional)",key="flow_journey_review_organize",
                  on_click=_show,args=("organize",),disabled=not bool(view["rows"]))
    # The existing recovery panel is itself an expander. Keep it at the same
    # level as the save action so emergency export is never nested twice.
    if not global_continuity:
        render_continuity_panel(plan,catalog)


def render_planning_journey(plan,catalog,trip_data=None,finance_live=False,eurfx=6.3,chffx=7.1,*,summary_only=False,organizer_stage=None,global_continuity=False):
    from continuity_ui import private_status_label
    from itinerary_flow_ui import (_render_organize,_render_add,_selected_stage,
                                  _active_stage_changed,_stage_label,_show_add,_show_organize,_compact_budget)
    from ux61_destination_board_ui import render_destination_board
    from ux64_navigation_model import select_public_task
    from rec03a_session import request_navigation
    label,hint=private_status_label(("Rascunho nesta sessão","Salve quando quiser; datas são opcionais."), detailed=summary_only)
    try:
        discovery=_discovery()
        interests=st.session_state.get("ux502_interests",empty_interests())
        view=project_planning(plan,interests,
                              discovery,catalog,private_saved=label=="Salvo em espaço privado",
                              weekend_groups=st.session_state.get("ux48_weekend_groups"))
    except (ValueError,KeyError,TypeError):
        st.error("A lista precisa de revisão. Seu roteiro foi preservado.")
        st.button("Abrir minha lista",key="flow_journey_invalid",on_click=_choose)
        return
    if summary_only:
        from ux121_overview_ui import render_overview
        from ux502_destination_interests_ui import wishlist_base_context
        comparison=wishlist_base_context(st.session_state,interests,plan,discovery,catalog)
        render_overview(plan,catalog,view,label,hint,trip_data,finance_live,eurfx,chffx,
                        comparison=comparison)
        return
    counts=view["counts"]
    state=st.session_state
    # Prevent stale bulk selections when an account or restored plan changes.
    identity=(state.get("rec03a_identity"),plan["plan_id"])
    if state.get("flow_journey_identity")!=identity:
        clear_planning_context(state)
        from ux129_visit_focus import _clear_widgets
        _clear_widgets(state)
        state["flow_journey_identity"]=identity
    if state.get(VIEW) not in ("build","organize","review"):
        state[VIEW]=None
    if organizer_stage in STAGES:
        state[VIEW]="organize"
    # Respect existing explicit edit deep links and the canonical organizer.
    if state.get("flow_edit_target") or state.get("flow_add_open"):
        state[VIEW]="organize"
    if state.get(VIEW)=="build" and not view["eligible_count"]:
        state[VIEW]="review" if view["rows"] else None
    organizing=(state.get("ux_area"),state.get("ux_section"))==(
        "Meu roteiro","Organizar viagem")
    # The overview and unfiltered destination workspace retain global counts.
    metric_stage=None
    if organizer_stage in STAGES:
        metric_stage=organizer_stage
    elif organizing and state[VIEW]=="organize":
        if state.get("flow_active_stage") not in STAGES:
            stages={r["stage"] for r in view["rows"]}
            state["flow_active_stage"]=next(iter(stages)) if len(stages)==1 else ITALY_STAGE
        metric_stage=state["flow_active_stage"]
    visual=project_visual_state({**view,"next":view["editor_next"]},label,
                                focused=state[VIEW],stage=metric_stage)
    action=visual["action"]
    compact_organizer=(organizer_stage in STAGES and state[VIEW]=="organize"
                       and any(r["stage"]==organizer_stage for r in view["rows"]))
    workspace = (not organizing and organizer_stage is None
                 and state.get("ux_section")=="Meu planejamento")
    if compact_organizer:
        from ux_shared_ui_presentation import page_header
        st.markdown(page_header("Organizar nossa viagem", "NOSSA EUROPA 2027 · PLANEJAMENTO",
                                f'{view["stages"][organizer_stage]["wished"]} desejados nesta etapa',
                                status_label=label,status_hint=hint,saved=visual["saved"],
                                variant="compact"),unsafe_allow_html=True)
    else:
        if workspace:
            from ux_shared_ui_presentation import page_header
            with st.container(key="ux154_workspace_header",gap="xxsmall"):
                st.markdown(page_header(
                    "Meus destinos","NOSSA EUROPA 2027 · PLANEJAMENTO",
                    f'{_workspace_base(plan)} · {plan["total_days"]} dias · reservas não confirmadas',
                    status_label=label,status_hint=hint,saved=visual["saved"],variant="compact",
                ),unsafe_allow_html=True)
        else:
            st.markdown(header_html(
                label,hint,saved=visual["saved"],
            title="Organizar nossa viagem" if organizing else "Meus destinos" if state.get("ux_section")=="Meu planejamento" else "Meu roteiro",
            tag=("Visitas · "+_stage_label(metric_stage)) if metric_stage else
                "Visitas por período ou data" if organizing else "Gerencie os lugares da sua viagem",
        ),unsafe_allow_html=True)
        with st.container(key="flow_journey_metrics"):
            metric_columns=st.columns(3,gap="small")
            metrics=visual["metrics"]
            if metric_stage is None and state.get("ux_section")=="Meu planejamento":
                metrics=[
                    {"id":"planned","icon":"▣","name":"Incluídos","value":counts["planned"],
                     "hint":"No roteiro","highlight":False},
                    {"id":"organized","icon":"▤","name":"Organizados","value":counts["organized"],
                     "hint":"Com período ou data","highlight":False},
                    {"id":"pending","icon":"◎","name":"A organizar","value":counts["planned"]-counts["organized"],
                     "hint":"Período ou data opcionais","highlight":bool(view["pending"])},
                ]
            for column,metric in zip(metric_columns,metrics):
                column.markdown(metric_html(metric),unsafe_allow_html=True)
        # The review workspace is already visible. A saved/reviewable draft
        # needs neither a giant callout nor a button to reopen the same review.
        if workspace and action=="review" and view["rows"] and state[VIEW] in (None,"review"):
            with st.container(key="ux154_workspace_context",gap="xxsmall"):
                if view["eligible_count"]:
                    st.caption(f'{view["eligible_count"]} destino(s) compatíveis ainda podem entrar no roteiro.')
                    st.button("Montar meu roteiro",key="flow_journey_primary",type="primary",
                              on_click=_show,args=("build",))
        else:
            with st.container(key="flow_journey_next"):
                if workspace:
                    from ux_shared_ui_presentation import next_action
                    st.markdown(next_action(visual["headline"],visual["explanation"],variant="compact"),
                                unsafe_allow_html=True)
                else:
                    st.markdown(next_html(visual),unsafe_allow_html=True)
                if action=="choose":
                    st.button(LABELS_ACTION[action],key="flow_journey_primary",
                              type="primary",on_click=_discover)
                elif action=="exploratory":
                    if not state.get("flow_add_open"):
                        st.button("Adicionar pelo catálogo de passeios",key="flow_journey_primary",
                                  type="primary",on_click=_open_catalog)
                        st.button("Comparar cidades-base",key="ux130_planning_compare",
                                  on_click=request_navigation,args=(state,"suggestions"))
                    else:
                        st.caption("Escolha um passeio no catálogo abaixo.")
                elif action=="review" and state[VIEW]=="review":
                    st.markdown('<a class="journey-next__anchor" href="#journey-review-anchor">'
                                'Ir para a revisão ↓</a>',unsafe_allow_html=True)
                elif action=="build" and state[VIEW]=="build":
                    st.markdown('<a class="journey-next__anchor" href="#journey-build-anchor">'
                                'Ir para a seleção de destinos ↓</a>',unsafe_allow_html=True)
                elif action=="organize" and state[VIEW]=="organize":
                    st.markdown('<a class="journey-next__anchor" href="#journey-organize-anchor">'
                                'Ir para a organização ↓</a>',unsafe_allow_html=True)
                else:
                    st.button(visual["primary_label"] or LABELS_ACTION[action],
                              key="flow_journey_primary",type="primary",
                              on_click=_show,args=(action,))
    if workspace:
        with st.container(key="ux154_workspace_actions",gap="small"):
            with st.container(horizontal=True,gap="small"):
                st.button("Consultar minha lista",key="flow_workspace_research_only" if view["unsupported"] else "ux154_workspace_wishlist",
                          on_click=_choose)
                if action!="exploratory":
                    st.button("Adicionar pelo catálogo de passeios",key="ux131_open_catalog",on_click=_open_catalog)
                if view["rows"] and state[VIEW] in (None,"review"):
                    st.button("Organizar períodos e datas (opcional)",key="flow_journey_review_organize",
                              on_click=_show,args=("organize",))
                st.button("Revisar orçamento",key="flow_journey_budget",
                          on_click=select_public_task,args=(state,"Orçamento","Visão financeira"))
        if state[VIEW] is None and not view["rows"]:
            _render_unavailable(view)
    note=state.pop("flow_journey_notice",None) or state.pop("flow_notice",None)
    if note:
        st.success(note)
    origin=state.get("ux45_origin")
    if origin and origin.get("destination_id"):
        from itinerary_flow_ui import _ux45_return_to_research
        st.button("Voltar à pesquisa de origem",key="ux45_back_to_origin",on_click=_ux45_return_to_research)
    if state[VIEW]=="build":
        st.markdown('<span id="journey-build-anchor"></span>',unsafe_allow_html=True)
        render_build(plan,catalog,view)
    elif state[VIEW]=="review":
        st.markdown('<span id="journey-review-anchor"></span>',unsafe_allow_html=True)
        render_review(plan,catalog,view,global_continuity=global_continuity,workspace_header=workspace)
    elif state[VIEW] is None and state.get("ux_section")=="Meu planejamento" and view["rows"]:
        render_review(plan,catalog,view,global_continuity=global_continuity,workspace_header=workspace)
    elif state[VIEW]=="organize":
        st.markdown('<span id="journey-organize-anchor"></span>',unsafe_allow_html=True)
        st.markdown("#### Organizar visitas")
        if organizer_stage not in STAGES:
            st.caption("Escolha a etapa: Lua de mel na Itália ou Temporada europeia.")
        if state.get("flow_active_stage") not in STAGES:
            stages={r["stage"] for r in view["rows"]}
            state["flow_active_stage"]=next(iter(stages)) if len(stages)==1 else ITALY_STAGE
        stage=organizer_stage if organizer_stage in STAGES else st.segmented_control(
            "Etapa da viagem",list(STAGES),key="flow_active_stage",
            format_func=_stage_label,on_change=_active_stage_changed,selection_mode="single")
        if stage not in STAGES:
            stage=ITALY_STAGE
        if organizer_stage not in STAGES:
            st.markdown("##### "+("Etapa 1 · Lua de mel na Itália" if stage==ITALY_STAGE else "Etapa 2 · Temporada europeia"))
        if stage==ITALY_STAGE:
            from ita04_stage_navigation import open_italian_task
            st.button("Configurar lua de mel",key="ita05a_organize_proposal",
                      on_click=open_italian_task,args=(state,"Configurar lua de mel"))
            st.caption("Consulte a proposta de hospedagens e o programa sugerido antes de organizar datas individuais.")
        if organizer_stage in STAGES and not state.get("flow_edit_target"):
            from ux129_visit_focus import FOCUS,PENDING,DRAFTS,_clear_widgets,request_focus,render_editor
            from ux63_timeline_ui import render_timeline
            rows=[r for r in view["rows"] if r["stage"]==stage]
            by_id={r["id"]:r for r in rows}
            # Keep drafts by destination across stage/mode changes, but never for removed visits.
            valid={(r["stage"],r["id"]) for r in view["rows"]}
            drafts=state.get(DRAFTS,{})
            if not isinstance(drafts,dict):
                drafts={}
            state[DRAFTS]={k:v for k,v in drafts.items() if k in valid and isinstance(v,dict)}
            focus=state.get(FOCUS)
            if not isinstance(focus,tuple) or len(focus)!=2 or focus[0]!=stage or focus[1] not in by_id:
                if focus is not None:
                    _clear_widgets(state)
                state.pop(FOCUS,None)
                state.pop(PENDING,None)
                focus=None
            if state.get("flow_add_open"):
                selected=state.get("flow_active_destination") or state.get("flow_add_destination")
                st.button("Organizar períodos e datas",key="flow_go_calendar",
                          on_click=request_focus,args=(selected if selected in by_id else None,stage,rows))
                _render_add(active_plan(),catalog)
                focus=None
            else:
                st.button("Adicionar passeio ou editar atrações",key="flow_add_open_button",
                          on_click=request_focus,args=("catalog",stage,rows))
            places={r["id"]:r for r in _discovery()["destinations"]}
            primary={r["id"]:r for r in catalog["destinations"]}
            def card_photo(row):
                key=row["id"]
                from destination_identity import canonical_destination_id
                place={**primary.get(key,{}),**places.get(canonical_destination_id(key),{})}
                if not place.get("photo"):
                    place["photo"]=primary.get(key,{}).get("photo")
                _workspace_photo(key,row["name"],place)
            def card_editor(row):
                render_editor(active_plan(),catalog,stage,by_id[row["id"]],rows=rows)
            render_timeline(active_plan(),catalog,stage,
                            on_organize=lambda key:request_focus(key,stage,rows),
                            pending_first=True,focused_id=focus[1] if focus else None,
                            render_editor=card_editor,render_photo=card_photo,
                            places=places,compact=True)
        else:
            if state.get("flow_add_open"):
                st.button("Organizar períodos e datas",key="flow_go_calendar",on_click=_show_organize)
                _render_add(active_plan(),catalog)
            else:
                state["flow_organize_open"]=True
                _render_organize(active_plan(),catalog,stage,show_wishlist=False,review_on_close=True,
                                 on_close=(lambda:_show("review")) if organizer_stage in STAGES else None)
                st.button("Adicionar passeio ou editar atrações",key="flow_add_open_button",on_click=_show_add)
            if organizer_stage is None and st.checkbox("Ver calendário e agrupamento de visitas",key="flow_journey_calendar"):
                from ux63_timeline_ui import render_timeline
                render_timeline(active_plan(),catalog,stage)
                if stage==FRANCE_STAGE:
                    from ux48_weekend_groups_ui import render_weekend_planner
                    render_weekend_planner(active_plan(),catalog)
            _selected_stage(view["rows"],stage,catalog)
        st.button("Revisar e salvar sem definir outras datas",key="flow_journey_skip_dates",
                  on_click=_show,args=("review",))
    # Full editors remain in their owning tasks; avoid a second board or budget.
    if not workspace:
        st.button("Revisar orçamento",key="flow_journey_budget",
                  on_click=select_public_task,args=(state,"Orçamento","Visão financeira"))
        st.caption("Organizar não confirma reservas. Salve quando quiser.")
