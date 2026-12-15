"""UX 3.5 integrated smart calendar, keeping one canonical TripPlan.

Advanced research/budget links return to this task. Proposed dates are not
operator bookings, rail timetables or payment events.
"""
from __future__ import annotations

from datetime import date
from html import escape
import json
import streamlit as st

from planning_session import active_plan,accept_approved_plan
from itinerary_flow_model import selected_rows,selected_rows_for_stage,ITALY_STAGE,FRANCE_STAGE
from smart_calendar_model import (
    availability_matrix,validate_calendar_preferences,suggest_calendar,
    manual_calendar_move,review_calendar_change,apply_calendar_change,
)
from planning_status import save_label


def _jump(area:str,task:str)->None:
    from ux_navigation import set_task
    state=st.session_state
    state["ux35_return"]=True
    state["flow_return_stage"]=state.get("ux35_stage",FRANCE_STAGE)
    state["flow_return_destination"]=state.get("ux35_destination")
    set_task(state,area,task)


def _weekday(iso:str)->str:
    names=("Seg","Ter","Qua","Qui","Sex","Sáb","Dom")
    return names[date.fromisoformat(iso).weekday()]


def _names(catalog,plan):
    return {r["id"]:r["name"] for r in selected_rows(plan,catalog)}


def _preferences():
    with st.expander("Meu horário de trabalho na Europa · opcional",expanded=False):
        st.caption("Não inferimos seu horário europeu do expediente no Brasil. "
                   "Em dias úteis de trabalho, passeios longos ficam bloqueados. "
                   "Atividades à noite não são agendadas automaticamente sem "
                   "horários de abertura e retorno confirmados.")
        timezone=st.selectbox("Fuso dos dias na Europa",
                              ["Europe/Paris","Europe/Rome","Europe/Luxembourg"],
                              key="ux35_timezone")
        custom=st.checkbox("Já sei o horário local do meu expediente",
                           key="ux35_known_hours")
        start=end=None
        if custom:
            start=st.text_input("Início do trabalho (HH:MM, horário europeu)",
                                value="09:00",key="ux35_work_start")
            end=st.text_input("Fim do trabalho (HH:MM, horário europeu)",
                              value="18:00",key="ux35_work_end")
    return validate_calendar_preferences({
        "timezone":st.session_state.get("ux35_timezone","Europe/Paris"),
        "work_start":start,"work_end":end,"allow_evenings":False,
    })


def calendar_week_html(rows):
    """Read-only cards: every displayed field belongs to the original day."""
    # A single-stage week shares its stage label; mixed rows keep their own.
    stages={row.get("Etapa") for row in rows}
    common_stage=next(iter(stages)) if len(stages)==1 and None not in stages else None
    cards=[]
    for row in rows:
        heading=escape(str(row["Dia"])+" · "+str(row["Data"]))
        fields="".join(
            f"<div><dt>{escape(str(key))}</dt><dd>{escape(str(value))}</dd></div>"
            for key,value in row.items()
            if key not in ("Dia","Data") and not (key=="Etapa" and common_stage is not None))
        # Only classify states explicitly represented by the existing projection.
        context=str(row.get("Contexto",""))
        status=str(row.get("Situação",""))
        grouped=str(row.get("Viagem/descanso",""))
        tone=("visit" if status=="Aprovado no roteiro (não reservado)" else
              "rest" if grouped=="Descanso escolhido" else
              "group" if grouped.startswith("Viagem: ") else
              "work" if "Trabalho remoto" in context else
              "setup" if context=="Instalação" else "neutral")
        cards.append(f'<article class="ux137d-day" data-ux149-day="{tone}"><h3>{heading}</h3><dl>{fields}</dl></article>')
    heading=(f'<p class="ux137d-week-stage">Etapa: {escape(str(common_stage))}</p>'
             if common_stage is not None else "")
    return heading+'<div class="ux137d-week">'+"".join(cards)+"</div>"


def _calendar_overview(plan,catalog,preferences,stage=None,*,actions_slot=None):
    days=availability_matrix(plan,preferences)
    bydate={r["date"]:r for r in days}
    selected=selected_rows(plan,catalog)
    names={r["id"]:r["name"] for r in selected}
    italy=sum(r["stage"]==ITALY_STAGE for r in days)
    setup=sum(r["setup"] for r in days)
    work=sum(r["workday"] for r in days)
    from ux48_weekend_groups_model import validate_groups, _trip_days, _rest_days
    sidecar=st.session_state.get("ux48_weekend_groups")
    occupied={}
    if sidecar is not None:
        sidecar=validate_groups(sidecar,plan,catalog)
        for group in sidecar["groups"]:
            if group["start_date"]:
                for day in _trip_days(group["start_date"],group["nights"]):
                    occupied[day]="Viagem: "+group["name"]
        for start in sidecar["rest_weekends"]:
            for day in _rest_days(start):
                occupied[day]="Descanso escolhido"
    weekend=sum("Fim de semana" in r["activity"] and r["date"] not in occupied
                and not r["occupied_by"] for r in days)
    st.caption(f"Viagem inteira · Itália: {italy} dias · Instalação: {setup} dias · "
               f"Trabalho: {work} dias · Dias de fim de semana livres: {weekend}")
    if "ux35_stage" not in st.session_state:
        st.session_state["ux35_stage"]=st.session_state.get("flow_active_stage",ITALY_STAGE)
    if stage not in (ITALY_STAGE,FRANCE_STAGE):
        stage=st.segmented_control("Etapa",[ITALY_STAGE,FRANCE_STAGE],
                                  default=ITALY_STAGE,
                                  format_func=lambda x:"Temporada europeia" if x==FRANCE_STAGE else x,
                                  key="ux35_stage")
    filtered=[r for r in days if r["stage"]==stage]
    weeks=sorted({(date.fromisoformat(r["date"])-date.fromisoformat(
        plan["departure_date"])).days//7 for r in filtered})
    if st.session_state.get("ux35_week") not in weeks:
        st.session_state["ux35_week"]=weeks[0]
    chosen=st.selectbox("Semana da viagem",weeks,
                        format_func=lambda i:("Semana "+str(i+1)),
                        key="ux35_week")
    week=[r for r in filtered if (date.fromisoformat(r["date"])-date.fromisoformat(
         plan["departure_date"])).days//7==chosen]
    rows=[{"Dia":_weekday(r["date"]),
                   "Data":date.fromisoformat(r["date"]).strftime("%d/%m/%Y"),
                   "Etapa":("Itália" if r["stage"]==ITALY_STAGE else "Temporada europeia"),
                   "Contexto":r["activity"],
                   **({"Programa sugerido":r["italy_editorial"][0]+" · "+r["italy_editorial"][1]+" — "+r["italy_editorial"][2]
                       if r.get("italy_editorial") else "Sem programa editorial"} if stage==ITALY_STAGE else {}),
                   "Passeio":names.get(r["occupied_by"],"Sem data aprovada")
                               if r["occupied_by"] else "Livre/sem passeio",
                   "Viagem/descanso":occupied.get(r["date"],"—"),
                   "Situação":r["date_status"]} for r in week]
    # Reserve the action area immediately after the week selector. Fill it only
    # after the availability projection succeeds, keeping writers outside it.
    if actions_slot is not None:
        actions_slot.append(st.container(key="ux137d_calendar_actions"))
    st.markdown(calendar_week_html(rows),unsafe_allow_html=True)
    st.caption("Datas **aprovadas no roteiro** não são reservas. A grade mostra "
               "um período ilustrativo segundo as premissas atuais. "
               "Horários de 2027, ingressos e transportes precisam de confirmação.")
    unscheduled=[r for r in selected if r["stage"]==stage and not r["exact_dates"]]
    st.caption(str(len(unscheduled))+" lugar(es) selecionado(s) sem dia definido. "
               "Podem continuar organizados só por período flexível.")
    return bydate,selected


def _draft_download(proposal):
    with st.expander("Rascunho portátil (JSON) · avançado"):
        st.caption("Este estudo fica somente na sessão. O download é opcional "
                   "e não publica seus dados no GitHub.")
        raw=json.dumps(proposal,ensure_ascii=False,indent=2).encode("utf-8")
        st.download_button("Baixar proposta",
                           data=raw,file_name="nossa-europa-datas-propostas.json",
                           mime="application/json",key="ux35_download_draft")
        st.caption("Arquivo .json exportado por este app")
        file=st.file_uploader("Reabrir proposta JSON",type=["json"],
                              key="ux35_draft_import", max_upload_size=5)
        if file and st.button("Validar rascunho importado",
                              key="ux35_import_review"):
            try:
                data=file.getvalue()
                if not 0<len(data)<=100_000:
                    raise ValueError("Arquivo inválido ou maior que 100 kB")
                imported=json.loads(data.decode("utf-8"))
                # Validate against current plan and current selected catalog before
                # storing; a public JSON cannot bypass revision/plan safeguards.
                _review_current_calendar(active_plan(),imported,
                                         st.session_state["ux35_catalog"])
                st.session_state.pop("ux35_confirm_ack",None)
                st.session_state["ux35_review_proposal"]=imported
                st.session_state["ux35_message"]=(
                    "Rascunho importado e validado, aguardando confirmação.")
                st.rerun()
            except (ValueError,TypeError,KeyError,UnicodeError) as exc:
                st.error("Não foi possível recuperar: "+str(exc))


def _review_current_calendar(plan,proposal,catalog):
    report=review_calendar_change(plan,proposal,catalog)
    sidecar=st.session_state.get("ux48_weekend_groups")
    if sidecar is not None:
        from ux48_weekend_groups_model import validate_groups
        validate_groups(sidecar,report["candidate"],catalog)
    return report


def _review_panel(plan,catalog):
    proposal=st.session_state.get("ux35_review_proposal")
    if not proposal:return
    with st.container(border=True):
        st.markdown("#### Revisar antes de aplicar")
        try:
            report=_review_current_calendar(plan,proposal,catalog)
        except (ValueError,TypeError,KeyError) as exc:
            st.warning("Proposta precisa ser recalculada: "+str(exc))
            st.session_state.pop("ux35_review_proposal",None)
            return
        names=_names(catalog,plan)
        if proposal.get("research_mode"):
            st.warning("Referências de ida orientam o rascunho, não confirmam operação, retorno ou viabilidade.")
        st.caption("Proposta baseada na revisão "+str(report["base_revision"])+
                   ". A confirmação altera exclusivamente as datas desta sessão.")
        for item in report["changes"]:
            before=item["from_date"] or "Sem data"
            after=item["to_date"] or "Voltar ao período flexível"
            st.markdown("**"+names.get(item["destination_id"],item["destination_id"])+
                        "** · "+before+" → "+after)
            st.caption(item["reason"])
            for warning in item["warnings"]:st.caption("A confirmar: "+warning)
            if item.get("source"):st.markdown("[Fonte da rota]("+item["source"]+")")
        if report["unresolved"]:
            st.warning(str(len(report["unresolved"]))+
                       " passeio(s) permanecem sem data: "+
                       "; ".join(item["reason"] for item in report["unresolved"]))
        from itinerary_financial_review_ui import reviewed_action,discard_review
        st.caption("Tarifas de 2027 ainda não confirmadas; a revisão considera somente as parcelas sustentadas pelo cálculo.")
        st.caption("Inalterados: "+", ".join(report["unchanged"])+". "
                   "Nenhuma reserva foi criada.")
        approved=st.checkbox("Revisei as datas e quero aplicá-las somente ao roteiro",
                             key="ux35_confirm_ack",value=False)
        a,b=st.columns(2)
        def prepare_calendar():
            if active_plan()["revision"]!=report["base_revision"]:
                raise ValueError("Revisão mudou; revise novamente")
            return apply_calendar_change(active_plan(),proposal,catalog,confirmed=True),None,None
        ok,_=reviewed_action("Revisar impacto das datas",key="ux35_confirm",signature=proposal,
            prepare=prepare_calendar,button_container=a,type="primary",disabled=not approved)
        if ok:
            st.session_state.pop("ux35_review_proposal",None)
            st.session_state.pop("ux35_proposals",None)
            st.session_state["ux35_message"]=(
                "Datas aprovadas no roteiro desta sessão. Ainda não foram salvas remotamente nem reservadas.")
            st.rerun()
        if b.button("Cancelar proposta",key="ux35_cancel"):
            discard_review("ux35_confirm")
            st.session_state.pop("ux35_review_proposal",None)
            st.rerun()


def _suggest(plan,catalog,routes,preferences):
    st.markdown("#### Sugerir dias para meus passeios")
    st.caption("Um rascunho não muda o plano. Férias e fins de semana são "
               "priorizados; instalação e expediente ficam protegidos. "
               "As viagens com retorno desconhecido continuam condicionais.")
    def clear_calendar_drafts():
        st.session_state.pop("ux35_proposals",None)
        review=st.session_state.get("ux35_review_proposal")
        if review and "research_mode" in review:
            st.session_state.pop("ux35_review_proposal",None)
            st.session_state.pop("ux35_confirm_ack",None)
    use_research=st.checkbox("Considerar referências ferroviárias qualificadas em rascunhos",
                             value=False,key="ux35_research_drafts",on_change=clear_calendar_drafts,
                             help="Ida + visitas até 7h como margem editorial; retorno e horários não confirmados. "
                                  "Opções integrais e pernoites precisam de bloco próprio.")
    if st.button("Sugerir dias",key="ux35_suggest",type="primary"):
        try:
            plans=suggest_calendar(plan,catalog,routes,preferences,
                                   weekend_groups=st.session_state.get("ux48_weekend_groups"),
                                   stage=st.session_state.get("ux35_stage"),
                                   use_research_references=use_research,include_unresolved_only=True)
            from copy import deepcopy
            st.session_state["ux35_proposal_groups"]=deepcopy(st.session_state.get("ux48_weekend_groups"))
            st.session_state["ux35_proposals"]=plans
            st.session_state.pop("ux35_review_proposal",None)
            if not plans:
                st.session_state["ux35_message"]=(
                    "Não há novas datas sugeríveis com as informações atuais. "
                    "Confira se os passeios já têm datas ou se faltam rotas.")
            st.rerun()
        except (ValueError,KeyError) as exc:
            st.warning(str(exc))
    proposals=st.session_state.get("ux35_proposals",[])
    if proposals and (st.session_state.get("ux35_proposal_groups")!=st.session_state.get("ux48_weekend_groups")
                      or any(bool(x.get("research_mode"))!=use_research for x in proposals)):
        clear_calendar_drafts()
        proposals=[]
        st.info("Premissas alteradas. Gere uma nova sugestão.")
    if proposals and proposals[0].get("status")=="diagnostic_only":
        names=_names(catalog,plan)
        st.warning("Sem data por enquanto: "+"; ".join(
            names.get(x["destination_id"],x["destination_id"])+" — "+x["reason"]
            for x in proposals[0]["unresolved"]))
        return
    if proposals:
        selected=st.selectbox("Escolha uma sugestão para avaliar",
                              list(range(len(proposals))),
                              format_func=lambda i:"Opção "+str(i+1)+" · "+
                               str(len(proposals[i]["changes"]))+" passeios",
                              key="ux35_variant")
        proposal=proposals[selected]
        names=_names(catalog,plan)
        for change in proposal["changes"]:
            st.markdown("**"+names.get(change["destination_id"],
                                      change["destination_id"])+
                        "** · "+change["to_date"])
            st.caption(change["reason"])
            for warning in change["warnings"]:st.caption("A confirmar: "+warning)
            if change["source"]:st.markdown("[Fonte da rota]("+change["source"]+")")
        if proposal["unresolved"]:
            st.warning("Sem data por enquanto: "+"; ".join(
                names.get(x["destination_id"],x["destination_id"])+
                " — "+x["reason"] for x in proposal["unresolved"]))
        if st.button("Revisar esta sugestão",key="ux35_review"):
            st.session_state["ux35_review_proposal"]=proposal
            st.session_state.pop("ux35_confirm_ack",None)
            st.rerun()
        _draft_download(proposal)


def _manual(plan,catalog):
    with st.expander("Mover um passeio ou retirar a data",expanded=False):
        stage=st.session_state.get("ux35_stage",ITALY_STAGE)
        rows=selected_rows_for_stage(plan,catalog,stage)
        if not rows:
            st.caption("Escolha um passeio em Meu planejamento antes de marcar dias.")
            return
        lookup={r["id"]:r for r in rows}
        if st.session_state.get("ux35_destination") not in lookup:
            st.session_state.pop("ux35_destination",None)
            st.session_state.pop("ux35_from_date",None)
            st.session_state.pop("ux35_to_date",None)
        chosen=st.selectbox("Passeio",list(lookup),
                            format_func=lambda key:lookup[key]["name"],
                            key="ux35_destination")
        row=lookup[chosen]
        existing=row["exact_dates"]
        if st.session_state.get("ux35_from_date","") not in [""]+existing:
            st.session_state["ux35_from_date"]=""
        old=st.selectbox("Visita a reorganizar",
                         [""]+existing,key="ux35_from_date",
                         format_func=lambda key:key or "Sem data / nova visita")
        valid=[r for r in availability_matrix(plan)
               if r["stage"]==row["stage"]]
        choices=[""]+[r["date"] for r in valid]
        if st.session_state.get("ux35_to_date","") not in choices:
            st.session_state["ux35_to_date"]=""
        target=st.selectbox("Nova data",choices,key="ux35_to_date",
                            format_func=lambda key:key or "Sem data / retirar dia")
        st.caption("Datas que conflitam com trabalho, instalação, etapa ou "
                   "outro passeio serão rejeitadas antes de aplicar.")
        if st.button("Revisar alteração manual",key="ux35_manual_review"):
            try:
                proposal=manual_calendar_move(
                    plan,catalog,chosen,row["stage"],target or None,
                    from_day=old or "")
                _review_current_calendar(plan,proposal,catalog)
                st.session_state["ux35_review_proposal"]=proposal
                st.session_state.pop("ux35_confirm_ack",None)
                st.rerun()
            except (ValueError,KeyError) as exc:
                st.warning(str(exc))


def render_smart_calendar(plan:dict,catalog:dict,routes:dict,
                          trip_data:dict|None=None,
                          sync_sources:dict|None=None,*,stage=None,show_groups=True)->None:
    """One contextual route, no extra top-level tab or automatic booking."""
    st.markdown("### Organizar a nossa viagem")
    st.caption("Meu roteiro › Organizar viagem · Planejamento, não reserva")
    st.session_state["ux35_catalog"]=catalog
    if st.session_state.get("ux35_message"):
        st.success(st.session_state.pop("ux35_message"))
    with st.container(key="ux137d_calendar_context"):
        st.caption("**Plano oficial** · "+plan["base_city"].capitalize()+
                   " · partida proposta "+plan["departure_date"]+
                   " · R$ "+plan["budget_scenario"].replace("k"," mil")+
                   " · datas sujeitas a revisão")
        state=st.session_state
        a,b=st.columns(2)
        a.button("Ver orçamento",key="ux35_go_budget",
                 on_click=_jump,args=("Orçamento","Resumo financeiro"))
        b.button("Pesquisar passeios",key="ux35_go_research",
                 on_click=_jump,args=("Explorar","Passeios"))
    try:
        preferences=_preferences()
    except (ValueError,KeyError,TypeError) as exc:
        st.warning(str(exc));return
    actions_slot=[]
    try:
        _calendar_overview(plan,catalog,preferences,stage,actions_slot=actions_slot)
    except (ValueError,KeyError,TypeError) as exc:
        st.error("Revise os agrupamentos antes de organizar: "+str(exc))
        return
    if show_groups and st.session_state.get("ux35_stage")==FRANCE_STAGE:
        from ux48_weekend_groups_ui import render_weekend_planner
        render_weekend_planner(active_plan(),catalog)
    with actions_slot[0]:
        _suggest(plan,catalog,routes,preferences)
        _manual(plan,catalog)
        _review_panel(active_plan(),catalog)
    st.caption("**Salvar:** decisões confirmadas atualizam o TripPlan nesta sessão. "
               "Para manter entre sessões, use Salvar planejamento ou um backup "
               "local em Meu planejamento. GitHub público nunca recebe "
               "rascunhos automaticamente.")
