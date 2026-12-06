"""Integrated itinerary builder: find → choose → organize → review → save.

This UI edits only the canonical TripPlan in session. Private cloud save is
owner-gated; Italian proposals are not confirmed reservations.
"""
from __future__ import annotations

from formatting import brl, REQUIRED
from html import escape
from dataclasses import asdict
from datetime import date,timedelta
import streamlit as st

from itinerary_flow_model import (
    destinations,get_choice,selected_rows,selected_rows_for_stage,choice_counts,is_selected,
    period_options,UNASSIGNED,ITALY_STAGE,FRANCE_STAGE,EUROPE_STAGE_LABEL
)
from planning_session import (active_plan,commit_outing,commit_undated_destinations,delete_outing,
                              schedule_italy_visit,
                              schedule_package,unschedule_package)
from travel_advisor_ui import _owner_signed_in
from attractions_model import load_base_routes,package_cost
from official_budget_model import official_budget_for_plan
from data_model import money_brl
from continuity_ui import render_primary_private_save, private_status_label


def _navigate(area:str,task:str)->None:
    from ux_navigation import set_task
    from attractions_model import load_attractions
    from itinerary_flow_model import get_choice
    state=st.session_state
    stage=state.get("flow_active_stage",state.get("flow_stage",ITALY_STAGE))
    state["flow_return_stage"]=stage
    state["flow_return_destination"]=state.get("flow_active_destination")
    state["flow_return_add_open"]=bool(state.get("flow_add_open",False))
    chosen=state.get("flow_active_destination")
    if chosen:
        try:
            state["flow_return_city"]=get_choice(load_attractions(),chosen)["name"]
        except (KeyError,ValueError):
            state["flow_return_city"]=None
    set_task(state,area,task)


def _ux45_return_to_research()->None:
    """Return from editor via callback, before task selector is instantiated."""
    from ux45_navigation_context import return_to_origin
    return_to_origin(st.session_state)


def _stage_changed()->None:
    st.session_state["flow_active_stage"]=st.session_state["flow_stage"]
    st.session_state.pop("flow_active_destination", None)
    st.session_state.pop("flow_add_destination", None)
    st.session_state["flow_search"] = ""
    st.session_state["flow_search_saved"] = ""


def _chosen_destination_changed()->None:
    st.session_state["flow_active_destination"]=st.session_state["flow_add_destination"]


def _search_changed()->None:
    st.session_state["flow_search_saved"]=st.session_state["flow_search"]


def _picks_changed(destination:str)->None:
    st.session_state.setdefault("flow_pending_attractions",{})[destination]=list(
        st.session_state["flow_pick_"+destination])


def _period_changed(destination:str)->None:
    st.session_state.setdefault("flow_pending_periods",{})[destination]=(
        st.session_state["flow_period_"+destination])



def _active_stage_changed()->None:
    state=st.session_state
    state["flow_stage"]=state["flow_active_stage"]
    state["flow_active_destination"]=None
    state.pop("flow_edit_target",None)
    state.pop("flow_journey_visit_focus",None)
    state.pop("flow_journey_visit_pending",None)
    state.pop("flow_organize_mode",None)
    # Reconcile stage-dependent organizer widgets before they are rendered.
    state.pop("flow_organize_destination",None)
    state.pop("flow_organize_period",None)
    _clear_organize_date_draft(state,ITALY_STAGE)
    _clear_organize_date_draft(state,FRANCE_STAGE)



def _show_add()->None:
    st.session_state["flow_add_open"]=True
    st.session_state["flow_stage"]=st.session_state.get(
        "flow_active_stage",ITALY_STAGE)
    st.session_state["flow_save_open"]=False
    st.session_state["flow_organize_open"]=False


def _show_organize()->None:
    st.session_state["flow_organize_open"]=True
    st.session_state["flow_add_open"]=False
    st.session_state["flow_save_open"]=False


def _stage_label(stage:str)->str:
    return EUROPE_STAGE_LABEL if stage==FRANCE_STAGE else stage


def _period_label(value:str)->str:
    return {"Durante a estadia na França":"Durante a temporada europeia",
             "Instalação na França":"Instalação na cidade-base",
            "Primeiro fim de semana na França":
                "Primeiro fim de semana da temporada europeia"}.get(value,value)


def _show_save()->None:
    st.session_state["flow_save_open"]=True
    st.session_state["flow_add_open"]=False
    st.session_state["flow_organize_open"]=False


def _money(n:float)->str:
    return brl(n, decimals=0, missing=REQUIRED)


def _render_add(plan:dict,catalog:dict)->None:
    if not st.session_state.get("flow_add_open",False):
        return
    with st.container(border=True):
        st.markdown("#### Explorar e escolher um passeio")
        st.caption("Veja a foto do destino, conheça as atrações e escolha o que visitar. "
                   "Datas e reservas podem ser definidas depois.")
        stage=st.segmented_control(
            "Em qual etapa?",[ITALY_STAGE,FRANCE_STAGE],default=ITALY_STAGE,
            key="flow_stage",selection_mode="single",
            format_func=_stage_label,on_change=_stage_changed)
        if stage == FRANCE_STAGE:
            st.button("Abrir explorador completo de passeios →",
                      key="ux55_open_explorer",
                      on_click=_navigate,args=("Explorar","Passeios"))
        if "flow_search" not in st.session_state:
            st.session_state["flow_search"]=st.session_state.get(
                "flow_search_saved","")
        term=st.text_input("Buscar cidade ou atração",key="flow_search",
                           on_change=_search_changed,
                           placeholder="Ex.: Amalfi, Ravello, Colmar, Vaticano")
        all_choices=[d for d in destinations(catalog) if d["stage"]==stage]
        if term.strip():
            q=term.strip().casefold()
            all_choices=[d for d in all_choices if
                         q in d["name"].casefold() or
                         any(q in a["name"].casefold() for a in d["attractions"])]
        if not all_choices:
            st.info("Nenhum lugar encontrado. Tente outra busca ou etapa.")
        else:
            lookup={d["id"]:d for d in all_choices}
            previous=st.session_state.get("flow_active_destination")
            selected=st.session_state.get("flow_add_destination")
            if previous in lookup and selected != previous:
                st.session_state["flow_add_destination"] = previous
            elif selected not in lookup:
                st.session_state["flow_add_destination"] = next(iter(lookup))
            dest_id=st.selectbox("Lugar",list(lookup),
                                 format_func=lambda key:lookup[key]["name"],
                                 key="flow_add_destination",
                                 on_change=_chosen_destination_changed)
            dest=lookup[dest_id]
            st.session_state["flow_active_destination"]=dest_id
            already=is_selected(plan,dest_id)
            current=next((row for row in selected_rows(plan,catalog)
                          if row["id"]==dest_id),None)
            if already:
                st.info(dest["name"]+" já está no seu roteiro. "
                        "Você pode editar suas atrações abaixo.")
            labels={a["id"]:a["name"] for a in dest["attractions"]}
            defaults=(current["attractions"] if current else [])
            draft=st.session_state.get("flow_pending_attractions",{}).get(
                dest_id,defaults)
            pick_key="flow_pick_"+dest_id
            if pick_key not in st.session_state:
                st.session_state[pick_key]=[x for x in draft if x in labels]
            from ux55_visual_outing_ui import render_destination_preview
            render_destination_preview(dest,catalog,st.session_state[pick_key])
            if stage==ITALY_STAGE:
                from italy_honeymoon_ui import render_italy_activity_details
                from italy_honeymoon_model import load_honeymoon
                with st.expander("Detalhes das experiências · tempo, esforço e fontes"):
                    research=load_honeymoon()
                    render_italy_activity_details(dest["attractions"],research["prices"])
            st.markdown("##### Escolha as atrações para este passeio")
            picked=st.multiselect("Atrações desejadas (opcionais, até 5)",list(labels),
                                  format_func=lambda key:labels[key],
                                  key=pick_key,max_selections=5,
                                  on_change=_picks_changed,args=(dest_id,), placeholder="Escolha uma ou mais opções")
            periods=period_options(stage)
            period_key="flow_period_"+dest_id
            selected_period=st.session_state.get(
                "flow_pending_periods",{}).get(
                    dest_id,current["period"] if current else UNASSIGNED)
            if period_key not in st.session_state and selected_period in periods:
                st.session_state[period_key]=selected_period
            period=st.selectbox("Quando? (opcional)",periods,
                                key=period_key,on_change=_period_changed,
                                args=(dest_id,),format_func=_period_label)
            st.caption("Sem data obrigatória · Não adiciona reservas nem "
                       "altera o roteiro de outra cidade-base.")
            if not already:
                if st.button("Adicionar cidade ao roteiro",type="primary",
                             key="flow_add_confirm"):
                    try:
                        outcome=commit_outing(dest_id,picked,period,confirmed=True)
                        st.session_state["ux45_flow_result"]=asdict(outcome)
                        st.session_state["flow_notice"]=(
                            dest["name"]+" incluído em Meu roteiro. "
                            "Continue adicionando outros lugares.")
                        st.rerun()
                    except (ValueError,KeyError) as exc:
                        st.error(str(exc))
            else:
                if st.button("Atualizar atrações e período",key="flow_add_update"):
                    try:
                        outcome=commit_outing(dest_id,picked,period,confirmed=True)
                        st.session_state["ux45_flow_result"]=asdict(outcome)
                        st.session_state["flow_notice"]=(
                            dest["name"]+" atualizado no planejamento.")
                        st.rerun()
                    except (ValueError,KeyError) as exc:
                        st.error(str(exc))
        if st.button("Concluir adição",key="flow_add_close"):
            st.session_state["flow_add_open"]=False
            st.rerun()


def _edit_destination(row:dict,catalog:dict,*,force_expanded:bool=False)->None:
    item=get_choice(catalog,row["id"])
    labels={x["id"]:x["name"] for x in item["attractions"]}
    with st.expander("Editar "+item["name"],
                     expanded=force_expanded or st.session_state.get("flow_edit_target")==row["id"]):
        if row["stage"]==ITALY_STAGE:
            from italy_honeymoon_ui import render_italy_activity_details
            from italy_honeymoon_model import load_honeymoon
            with st.expander("Detalhes das experiências · tempo, esforço e fontes"):
                render_italy_activity_details(item["attractions"],load_honeymoon()["prices"])
        attractions=st.multiselect(
            "Atrações em "+item["name"],list(labels),
            default=[x for x in row["attractions"] if x in labels],
            format_func=lambda key:labels[key],
            key="flow_edit_attr_"+row["id"],max_selections=5, placeholder="Escolha uma ou mais opções")
        periods=period_options(row["stage"])
        chosen=st.selectbox("Período flexível",list(periods),
            index=periods.index(row["period"]) if row["period"] in periods else 0,
            key="flow_edit_period_"+row["id"],format_func=_period_label)
        a,b=st.columns(2)
        with a:
            if st.button("Salvar alterações",key="flow_edit_save_"+row["id"],
                         width="stretch"):
                try:
                    outcome=commit_outing(row["id"],attractions,chosen,confirmed=True)
                    st.session_state["ux45_flow_result"]=asdict(outcome)
                    st.session_state.pop("flow_edit_target",None)
                    st.session_state.pop("flow_journey_workspace_edit",None)
                    st.session_state["flow_notice"]=(
                        item["name"]+" atualizado no seu roteiro.")
                    st.rerun()
                except (ValueError,KeyError) as exc:
                    st.error(str(exc))
        with b:
            if st.button("Remover lugar",key="flow_remove_open_"+row["id"],
                         width="stretch"):
                st.session_state["flow_removing"]=row["id"]
        if st.session_state.get("flow_removing")==row["id"]:
            st.warning("Remover "+item["name"]+
                       " do seu planejamento? As datas desse destino, "
                       "se houver, também serão removidas.")
            groups=st.session_state.get("ux48_weekend_groups") or {}
            for group in groups.get("groups", []):
                if row["id"] in group["destinations"]:
                    st.caption("Também será retirado da viagem "+group["name"]+
                               (". O grupo ficará vazio e será removido."
                                if len(group["destinations"])==1 else ". Os demais destinos permanecem."))
            yes,no=st.columns(2)
            with yes:
                if st.button("Confirmar remoção",
                             key="flow_remove_confirm_"+row["id"],type="primary"):
                    try:
                        outcome=delete_outing(row["id"],confirmed=True)
                        st.session_state["ux45_flow_result"]=asdict(outcome)
                        st.session_state.pop("flow_edit_target",None)
                        st.session_state.pop("flow_journey_workspace_edit",None)
                        st.session_state.pop("flow_removing",None)
                        st.session_state["flow_notice"]=item["name"]+" removido."
                        st.rerun()
                    except (ValueError,KeyError) as exc:
                        st.error(str(exc))
            with no:
                if st.button("Cancelar",key="flow_remove_cancel_"+row["id"]):
                    st.session_state.pop("flow_removing",None)
                    st.rerun()


def _render_integrated_destination(row:dict,item:dict,catalog:dict,
                                   plan:dict,routes:dict)->None:
    """One photo + facts + existing editor in the same canonical destination card."""
    from ux47_destination_card_model import destination_card_view
    view=destination_card_view(plan,catalog,routes,row)
    if row["stage"]==ITALY_STAGE and not view["photo"]:
        from ux501_destination_discovery_ui import resolve_destination_photos
        view["photo"]=resolve_destination_photos([{"id":row["id"],"name":view["name"]}]).get(row["id"])
    from ux47_photo_ui import photo_markup,photo_credit
    with st.container(border=True):
        image_col,details_col=st.columns([1,2],gap="medium",
                                          vertical_alignment="top")
        with image_col:
            # Locally scoped photo surface: fixed 4:5 aspect, neutral browser
            # fallback if Wikimedia redirects fail. No server HTTP per rerun.
            st.html(photo_markup(view["photo"],view["name"]))
            credit=photo_credit(view["photo"])
            if credit:
                st.caption(credit)
        with details_col:
            title,status=st.columns([3,1],gap="small")
            with title:
                st.markdown("##### "+escape(view["name"])+" · "+escape(view["country"]))
            with status:
                st.caption("Data definida" if view["dates"] else
                           "Período definido" if view["period"] else "Escolhido")
            st.caption("Período: "+(_period_label(view["period"]) if view["period"]
                       else "a definir"))
            if view["dates"]:
                st.caption("Data(s): "+", ".join(view["dates"]))
            st.markdown("**"+str(view["attraction_count"])+" atração(ões) escolhida(s)**")
            st.write(" · ".join(view["attractions"]) or "Atrações a escolher")
            st.caption(("🚆 " if row["stage"]==FRANCE_STAGE else "Deslocamento: ")+view["transport"])
            st.caption("💳 "+view["cost"])
        # Existing canonical editor fills the full card width, not the
        # narrow text column, with the same editor for both stages.
        st.divider()
        _edit_destination(row,catalog)


def _selected_stage(rows:list[dict],stage:str,catalog:dict)->None:
    stage_rows=[r for r in rows if r["stage"]==stage]
    focus=st.session_state.get("flow_edit_target")
    if focus:
        stage_rows.sort(key=lambda row:row["id"]!=focus)
    if stage==ITALY_STAGE:
        proposal=active_plan().get("italy_proposal")
        if proposal:
            st.caption("**Proposta adotada para estudo:** "+proposal["label"]+
                       " · Roma "+str(proposal["rome_nights"])+" noites · Costa "+
                       str(proposal["coast_nights"])+" noites · Nápoles "+
                       str(proposal["naples_nights"])+" noites · Base costeira proposta: "+
                       proposal["coast_base_proposed"].title()+
                       ". Nenhuma hospedagem ou reserva confirmada.")
            if proposal["days"]!=active_plan()["italy_days"]:
                st.warning("O período italiano do plano foi alterado depois "
                           "da escolha desta proposta. Revise a distribuição "
                           "de noites antes de marcar dias.")
    if not stage_rows:
        if stage==ITALY_STAGE:
            st.caption("**Proposta de ponto de partida:** Roma (~4 noites) e "
                       "Costa Amalfitana (~5 noites), sujeitas à revisão. "
                       "Ainda não estão incluídas no seu plano.")
            st.button("Revisar proposta italiana",key="flow_italy_starter",
                      on_click=_navigate,args=("Meu roteiro","Itália"))
        else:
            st.info("Nenhum lugar escolhido na temporada europeia. "
                    "Você pode adicionar passeios mesmo sem decidir a cidade-base.")
        return
    count=st.session_state.get("flow_visible_"+stage,4)
    routes=load_base_routes() if stage==FRANCE_STAGE else None
    for row in stage_rows[:count]:
        item=get_choice(catalog,row["id"])
        _render_integrated_destination(row,item,catalog,active_plan(),routes)
    if len(stage_rows)>count:
        if st.button("Ver mais lugares ("+str(len(stage_rows)-count)+")",
                     key="flow_more_"+stage):
            st.session_state["flow_visible_"+stage]=count+4
            st.rerun()


def _compact_budget(plan:dict,catalog:dict,trip_data:dict,
                    finance_live:bool,*,show_link=True,visual=False)->None:
    if trip_data is None:
        st.caption("Custos disponíveis em Orçamento; ainda há valores sem cotação.")
        return
    snapshot=official_budget_for_plan(trip_data,finance_live,plan,catalog=catalog)
    if snapshot["country_budget_notice"]:
        st.warning(snapshot["country_budget_notice"])
    if not snapshot["outings_available"]:
        st.warning("Referência da planilha, sem recálculo dos passeios do roteiro; revise a seleção antiga.")
    if visual:
        from route_budget_model import itinerary_cost_basis, itinerary_cost_composition, route_budget_projection
        try:
            basis=itinerary_cost_basis(trip_data,finance_live,plan)
            report=route_budget_projection(plan,basis,catalog=catalog,
                composition=itinerary_cost_composition(trip_data,finance_live,plan,basis),
                target=snapshot["cap"])
            if report["available"]:
                st.metric("Subtotal das despesas consideradas",money_brl(report["partial_total_brl"]))
                st.caption("Estimativa do roteiro; inclui reserva e ainda tem custos pendentes. "
                           "Consulte o orçamento para hipóteses adicionais.")
            else:
                st.warning("Estimativa do roteiro indisponível para a seleção atual.")
        except (ValueError,KeyError,TypeError):
            st.warning("Estimativa do roteiro indisponível nesta consulta.")
        st.caption("Referência histórica ajustada — não somar à estimativa do roteiro.")
        st.caption("Projeção do casal")
        st.markdown("## "+money_brl(snapshot["total"]))
        a,b=st.columns(2)
        a.caption("Teto oficial")
        a.markdown("**"+money_brl(snapshot["cap"])+"**")
        b.caption("Margem nominal")
        b.markdown("**"+money_brl(snapshot["margin"])+"**")
        st.caption(str(len(snapshot["missing"]))+" componente(s) de passeio com preço pendente.")
    else:
        st.caption("**Orçamento oficial:** projeção do casal "+
                   money_brl(snapshot["total"])+
                   " · margem nominal "+money_brl(snapshot["margin"])+
                   " · "+str(len(snapshot["missing"]))+
                   " componente(s) de passeio com preço pendente.")
    if snapshot["margin"]<0:
        st.warning("A projeção parcial excede o teto; as escolhas continuam editáveis.")
    if snapshot["planned_days"]!=snapshot["reference_days"]:
        st.caption(f'Verba de referência para {snapshot["reference_days"]} dias; '
                   f'roteiro atual de {snapshot["planned_days"]} dias, sem reprecificação automática.')
    st.caption("A Itália permanece na verba agregada, sem somar novamente ingressos. "
               "Valores faltantes não são €0; a margem não é dinheiro livre.")
    if show_link:
        st.button("Ver orçamento detalhado",key="flow_go_budget",
                  on_click=_navigate,args=("Orçamento","Detalhamento"))


def _clear_organize_date_draft(state,stage:str)->None:
    """Forget the staged date, not the confirmed date in TripPlan."""
    state.pop("flow_organize_date_"+stage,None)


def _reconcile_organize_state(state,rows:list[dict],stage:str)->None:
    """Invalidate only incompatible widget state; never mutate TripPlan."""
    by_id={r["id"]:r for r in rows}
    selected=state.get("flow_organize_destination")
    if selected not in by_id:
        selected=next(iter(by_id),None)
        state.pop("flow_organize_period",None)
        _clear_organize_date_draft(state,stage)
        if selected is None:
            state.pop("flow_organize_destination",None)
        else:
            state["flow_organize_destination"]=selected
    if selected is None:
        return
    row=by_id[selected]
    allowed=period_options(stage)
    if state.get("flow_organize_period") not in allowed:
        state["flow_organize_period"]=(
            row["period"] if row["period"] in allowed else UNASSIGNED)


def _organize_destination_changed()->None:
    # Reset only transient widget values; confirmed dates remain per destination.
    state=st.session_state
    state.pop("flow_organize_period",None)
    _clear_organize_date_draft(state,ITALY_STAGE)
    _clear_organize_date_draft(state,FRANCE_STAGE)


def _assert_organize_stage(catalog:dict,destination_id:str,stage:str)->None:
    """Defense in depth for organization writes, including stale callbacks."""
    if get_choice(catalog,destination_id)["stage"]!=stage:
        raise ValueError("Este passeio não pertence à etapa selecionada")


def _render_organizer_wishlist(plan:dict,catalog:dict,stage:str)->None:
    """Promote several wishlist destinations explicitly, without dates."""
    from ux502_destination_interests_model import empty_interests, LABELS
    from ux61_destination_board_model import organizer_wishlist_candidates
    from ux61_destination_board_ui import _discovery
    wishes=st.session_state.get("ux502_interests",empty_interests())
    try:
        candidates=organizer_wishlist_candidates(wishes,plan,_discovery(),catalog,stage)
    except ValueError:
        st.warning("A lista de lugares precisa ser revisada antes de montar o roteiro.")
        return
    eligible=candidates["eligible"]
    if eligible:
        st.markdown("##### Incluir lugares da minha lista")
        st.caption("Selecione várias cidades para o roteiro, mesmo sem decidir "
                   "as atrações, os períodos ou as datas. Nada será reservado.")
        by_id={row["id"]:row for row in eligible}
        select_key="flow_wishlist_to_plan_"+stage
        # Widget values can outlive a plan edit or a wishlist removal.
        current=st.session_state.get(select_key)
        if current is not None:
            if not isinstance(current,list):
                st.session_state.pop(select_key,None)
            else:
                updated=[dest_id for dest_id in current if dest_id in by_id]
                if updated!=current:
                    st.session_state[select_key]=updated
        picked=st.multiselect("Destinos para incluir no roteiro",
            list(by_id),key=select_key,max_selections=50,
            format_func=lambda dest:by_id[dest]["name"]+" · "+
                LABELS.get(by_id[dest]["priority"],"Quero conhecer"), placeholder="Escolha uma ou mais opções")
        if st.button("Incluir selecionados no roteiro",type="primary",
                     disabled=not bool(picked),key="flow_wishlist_confirm_"+stage):
            try:
                # Revalidate the wishlist against current state before writing.
                latest=organizer_wishlist_candidates(
                    st.session_state.get("ux502_interests",empty_interests()),
                    active_plan(),_discovery(),catalog,stage)
                available={row["id"] for row in latest["eligible"]}
                if not set(picked)<=available:
                    raise ValueError("Sua lista mudou; revise a seleção.")
                commit_undated_destinations(list(picked),stage,confirmed=True)
                st.session_state["flow_notice"]=(
                    str(len(picked))+" destino(s) incluído(s) no roteiro sem data. "
                    "Salve sua viagem na nuvem para preservar as alterações.")
                # Do not mutate a rendered widget key. On the next rerun the
                # stale selection is filtered before the multiselect is created.
                st.rerun()
            except (ValueError,KeyError) as exc:
                st.error(str(exc))
    if candidates["unsupported"]:
        names = ", ".join(row["name"] for row in candidates["unsupported"])
        st.info("Ainda não podem ser incluídos no roteiro: " + names +
                ". Continuam disponíveis para pesquisa na sua lista.")
        with st.expander("Lugares sem passeio compatível ("+
                         str(len(candidates["unsupported"]))+")",expanded=False):
            st.caption("Seus desejos continuam guardados na lista; "
                       "nenhuma correspondência de ID será inventada.")
            st.write(", ".join(row["name"] for row in candidates["unsupported"][:15])+
                     ("…" if len(candidates["unsupported"])>15 else ""))
            st.button("Explorar passeios disponíveis",
                      key="flow_wishlist_explore_unsupported_"+stage,
                      on_click=_navigate,args=("Explorar","Passeios"))
    if candidates["other_stage"]:
        st.caption(str(len(candidates["other_stage"]))+
                   " destino(s) desejados pertencem à outra etapa.")


def _render_organize_fields(plan,catalog,stage,row,*,on_draft_change=None,on_date_change=None,on_saved=None):
    """Single canonical period/date editor, also mounted inside a focused card."""
    dest_id=row["id"]
    mode=st.segmented_control(
        "Como organizar?",["Por período","Definir data"],
        default="Por período",key="flow_organize_mode",
        selection_mode="single",on_change=on_draft_change)
    if mode!="Definir data":
        options=period_options(row["stage"])
        if st.session_state.get("flow_organize_period") not in options:
            st.session_state["flow_organize_period"]=row["period"] if row["period"] in options else UNASSIGNED
        value=st.selectbox("Período sugerido",options,
            index=options.index(row["period"]) if row["period"] in options else 0,
            key="flow_organize_period",format_func=_period_label,on_change=on_draft_change)
        if st.button("Guardar período",key="flow_organize_save_period",
                     type="primary"):
            try:
                _assert_organize_stage(catalog,dest_id,stage)
                outcome=commit_outing(dest_id,row["attractions"],value,confirmed=True)
                st.session_state["ux45_flow_result"]=asdict(outcome)
                st.session_state["flow_notice"]="Período de "+row["name"]+" atualizado."
                if on_saved is not None:
                    on_saved()
                st.rerun()
            except (ValueError,KeyError) as exc:
                st.error(str(exc))
    else:
        start=date.fromisoformat(plan["departure_date"])
        if row["stage"]==FRANCE_STAGE:
            start+=timedelta(days=plan["italy_days"])
            end=date.fromisoformat(plan["departure_date"])+timedelta(
                days=plan["total_days"]-1)
        else:
            end=start+timedelta(days=plan["italy_days"]-1)
        previous=next((date.fromisoformat(d) for d in row["exact_dates"]
                       if start<=date.fromisoformat(d)<=end),start)
        date_key="flow_organize_date_"+row["stage"]
        existing_date=st.session_state.get(date_key)
        if isinstance(existing_date,date) and not start<=existing_date<=end:
            st.session_state[date_key]=previous
        chosen=st.date_input("Data proposta",value=previous,
            min_value=start,max_value=end,
            key=date_key,on_change=on_date_change)
        st.caption("Datas baseadas na partida planejada; sujeitas a alterações. "
                   "A data deve permanecer dentro da etapa selecionada.")
        if st.button("Definir data",key="flow_organize_save_date",
                     type="primary"):
            try:
                _assert_organize_stage(catalog,dest_id,stage)
                if not start<=chosen<=end:
                    raise ValueError("Data fora da etapa selecionada")
                if row["stage"]==ITALY_STAGE:
                    schedule_italy_visit(dest_id,chosen.isoformat())
                else:
                    schedule_package(chosen.isoformat(),dest_id)
                st.session_state["flow_notice"]="Data proposta registrada para "+row["name"]+"."
                if on_saved is not None:
                    on_saved()
                st.rerun()
            except (ValueError,KeyError) as exc:
                st.error(str(exc))
        if row["exact_dates"]:
            if st.button("Retirar data definida",key="flow_organize_remove_date"):
                try:
                    _assert_organize_stage(catalog,dest_id,stage)
                    if row["stage"]==ITALY_STAGE:
                        schedule_italy_visit(dest_id,None)
                    else:
                        unschedule_package(row["exact_dates"][0])
                    st.session_state["flow_notice"]="Data removida; o lugar permanece escolhido."
                    if on_saved is not None:
                        on_saved()
                    st.rerun()
                except (ValueError,KeyError) as exc:
                    st.error(str(exc))


def _render_organize(plan:dict,catalog:dict,stage:str,*,show_wishlist:bool=True,review_on_close:bool=False,on_close=None)->None:
    """Organize by flexible period or precise day without leaving this editor."""
    if not st.session_state.get("flow_organize_open",False):
        return
    with st.container(border=True):
        st.markdown("#### Montar meu roteiro" if show_wishlist else "#### Definir período ou data")
        st.caption("Inclua destinos agora e defina os dias só quando quiser. "
                   "Você pode salvar o roteiro sem nenhuma data." if show_wishlist else
                   "Escolha uma visita. Período e data são opcionais.")
        if show_wishlist:
            _render_organizer_wishlist(plan,catalog,stage)
        rows=selected_rows_for_stage(plan,catalog,stage)
        _reconcile_organize_state(st.session_state,rows,stage)
        if not rows:
            st.info("Nenhum destino confirmado nesta etapa. Selecione lugares da lista acima "
                    "ou explore destinos; você pode organizar as datas depois.")
        else:
            st.markdown("##### Organizar períodos ou dias (opcional)")
            by_id={r["id"]:r for r in rows}
            dest_id=st.selectbox("Lugar do meu roteiro",list(by_id),
                                 format_func=lambda key:by_id[key]["name"],
                                 key="flow_organize_destination",
                                 on_change=_organize_destination_changed)
            row=by_id[dest_id]
            _render_organize_fields(plan,catalog,stage,row)
        if on_close is None:
            st.button("Abrir calendário completo",key="flow_organize_full_calendar",
                      on_click=_navigate,args=("Meu roteiro","Calendário"))
        if on_close is not None:
            st.button("Voltar a Meus destinos",key="flow_organize_close",on_click=on_close)
        elif st.button("Concluir organização",key="flow_organize_close"):
            st.session_state["flow_organize_open"]=False
            if review_on_close:
                st.session_state["flow_journey_view"]="review"
                st.session_state.pop("flow_edit_target",None)
                st.session_state["flow_add_open"]=False
            st.rerun()


def _save_panel(plan:dict,catalog:dict)->None:
    if not st.session_state.get("flow_save_open"):
        return
    with st.container(border=True):
        st.markdown("#### Salvar minha viagem")
        st.caption("Suas escolhas ficam na sua nuvem privada quando ela está configurada.")
        render_primary_private_save(plan, catalog)
        if st.button("Fechar",key="flow_save_close"):
            st.session_state["flow_save_open"]=False
            st.rerun()


def render_itinerary_workbench(plan:dict,catalog:dict,
                               trip_data:dict|None=None,finance_live:bool=False,
                               eurfx:float=6.3,chffx:float=7.1,
                               show_weekend_planner:bool=False,*,global_continuity=False)->None:
    """Continuously edit a single TripPlan, with no automatic remote write."""
    stats=choice_counts(plan,catalog)
    saved=st.session_state.get("advisor_saved_snapshot")
    signed_in=_owner_signed_in()
    # The itinerary status follows private cloud acknowledgement, never a
    # previously published public GitHub plan.
    label,hint=private_status_label(
        ("Apenas nesta sessão", "Use Salvar minha viagem para confirmar na nuvem privada"))
    if not signed_in:
        label="Apenas nesta sessão"
        hint="Entre com a conta autorizada para usar a nuvem privada"
    st.markdown("### Meu planejamento")
    st.caption("Organize a viagem sem precisar decidir datas e reservas agora.")
    if "flow_active_stage" not in st.session_state:
        st.session_state["flow_active_stage"]=st.session_state.get(
            "flow_stage",ITALY_STAGE)
    stage=st.segmented_control("Etapa que estou planejando",
        [ITALY_STAGE,FRANCE_STAGE],
        key="flow_active_stage",selection_mode="single",
        format_func=_stage_label,on_change=_active_stage_changed)
    city=st.session_state.get("flow_active_destination")
    if city:
        try:
            city=get_choice(catalog,city)["name"]
        except (ValueError,KeyError):
            city=None
    st.caption(" › ".join(["Meu roteiro","Meu planejamento",
                           _stage_label(stage)]+([city] if city else [])))
    metrics=st.columns(3)
    metrics[0].metric("Itália",str(plan["italy_days"])+" dias")
    metrics[1].metric("Temporada europeia",str(plan["total_days"]-plan["italy_days"])+" dias")
    metrics[2].metric("Lugares escolhidos",stats["destinations"])
    st.caption(label+" · "+hint+" · "+
               str(stats["organized"])+" lugar(es) organizado(s) por período ou data")
    # UX 6.1: show saved wishes here without confirming any outing.
    from ux61_destination_board_ui import render_destination_board
    render_destination_board(plan, catalog)
    a,b,c=st.columns(3,gap="small")
    a.button("＋ Explorar e adicionar passeio",key="flow_add_open_button",
             on_click=_show_add,type="primary",width="stretch")
    b.button("Montar e organizar roteiro",key="flow_go_calendar",
             on_click=_show_organize,width="stretch")
    if not global_continuity:
        c.button("Salvar planejamento",key="flow_open_save",
                 on_click=_show_save,width="stretch")
    # Keep the organizer next to its triggering button, instead of placing
    # it below the stage editor where the click can appear to do nothing.
    _render_organize(active_plan(),catalog,stage)
    if st.session_state.get("flow_notice"):
        st.success(st.session_state.pop("flow_notice"))
    latest=st.session_state.pop("ux45_flow_result",None)
    if latest:
        st.caption(latest["name"]+" · "+str(latest["attraction_count"])+" atração(ões) · "+
                   ("período ainda não definido" if latest["period"]==UNASSIGNED
                    else "período "+latest["period"])+
                   (" · "+str(len(latest["dates"]))+" data(s) preservada(s)"
                    if latest["dates"] else " · sem data definida")+
                   (" · retorno de transporte pendente" if latest["transport_pending"] else "")+
                   " · alterações apenas na sessão até salvar explicitamente.")
    origin=st.session_state.get("ux45_origin")
    if origin and origin.get("destination_id"):
        st.info("Você veio de "+("Explorar passeios" if origin["area"]=="Explorar"
                else "Descobrir sugestões")+
                ". Pode editar aqui e voltar sem perder sua pesquisa.")
        st.button("Voltar à pesquisa de origem",key="ux45_back_to_origin",
                  on_click=_ux45_return_to_research)
    rows=selected_rows(active_plan(),catalog)
    st.markdown("#### Etapa "+("1 · Lua de mel na Itália" if stage==ITALY_STAGE
                              else "2 · Temporada europeia"))
    st.caption(str(len(selected_rows_for_stage(active_plan(),catalog,stage)))+
               " passeio(s) selecionado(s) nesta etapa")
    _render_add(active_plan(),catalog)
    if (st.session_state.get("ux_section") in ("Organizar viagem","Organizar")
            and st.session_state.get("ux_area") in ("Meu roteiro","Planejar")):
        from ux63_timeline_ui import render_timeline
        render_timeline(active_plan(),catalog,stage)
    if not global_continuity:
        _save_panel(active_plan(),catalog)
    _selected_stage(selected_rows(active_plan(),catalog),stage,catalog)
    # Render the optional European planner AFTER the stage heading and outings.
    if show_weekend_planner and stage==FRANCE_STAGE:
        from ux48_weekend_groups_ui import render_weekend_planner
        render_weekend_planner(active_plan(),catalog)
    other=FRANCE_STAGE if stage==ITALY_STAGE else ITALY_STAGE
    other_count=sum(x["stage"]==other for x in rows)
    st.caption(str(other_count)+" lugar(es) na etapa "+_stage_label(other)+
               ". Troque a etapa acima sem perder a busca ou suas escolhas.")
    with st.expander("Melhorar meu roteiro",expanded=False):
        st.caption("As sugestões abaixo não alteram suas escolhas automaticamente.")
        if not any(r["stage"]==ITALY_STAGE for r in rows):
            st.write("• Comece por Roma e Costa Amalfitana, que fazem parte da lua de mel.")
        if any(r["period"]==UNASSIGNED for r in rows):
            st.write("• Organize os períodos dos lugares que ainda estão sem previsão.")
        st.write("• Compare deslocamentos e distribua os dias antes de reservar.")
        st.button("Abrir sugestões detalhadas",key="flow_go_suggestions",
                  on_click=_navigate,args=("Meu roteiro","Sugestões"))
    with st.expander("Ver impacto financeiro estimado",expanded=False):
        _compact_budget(active_plan(),catalog,trip_data,finance_live)
    st.caption("Escolhido = incluído no plano · Organizado = com período ou data "
               "· Reservado = somente com confirmação externa (não inferida).")
