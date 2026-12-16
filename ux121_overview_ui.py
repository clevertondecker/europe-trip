"""Read-only overview of the canonical planning projection."""
from datetime import date
import streamlit as st
from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
from ux_shared_ui_presentation import page_header


def _date(value):
    return date.fromisoformat(value).strftime("%d/%m/%Y")


def _italy_proposal():
    from ita04_stage_navigation import open_italian_task
    open_italian_task(st.session_state, "Configurar lua de mel")


def _discover_stage(stage):
    """Keep the two discovery filter snapshots isolated on a stage handoff."""
    from ux_planning_journey_ui import _discover
    from ux501_destination_discovery_ui import _FILTER_DEFAULTS

    state = st.session_state
    if stage not in (ITALY_STAGE, FRANCE_STAGE):
        raise ValueError("Etapa inválida")
    if state.get("ux501_active_stage") == ITALY_STAGE and stage == FRANCE_STAGE:
        state.setdefault("ux502_discovery_filters", {**_FILTER_DEFAULTS, "ux501_categories": []})
    state["ux501_active_stage"] = stage
    _discover()


def duration_markup(italy_days, total_days):
    """The strip is proportional to the official plan, not a completion score."""
    italy = int(italy_days)
    total = int(total_days)
    europe = total - italy
    return (
        f'<div role="img" aria-label="Itália: {italy} dias; Temporada europeia: {europe} dias" '
        'style="display:flex;height:12px;gap:3px;border-radius:8px;overflow:hidden">'
        f'<span style="flex:{italy};background:#b99776"></span>'
        f'<span style="flex:{europe};background:#298e88"></span></div>'
    )


def _stage_card(plan, catalog, view, stage, base):
    from ux_planning_journey_ui import request_planning
    from ux100_base_card_photos import render_base_card_photo

    state = st.session_state
    info = view["stages"][stage]
    italy = stage == ITALY_STAGE
    proposal = plan.get("italy_proposal") if italy else None
    places = {p["id"]: p["name"] for p in catalog["destinations"]}
    with st.container(border=True, key="ux121_stage_" + stage):
        with st.container(key="ux149_overview_stage_header_"+stage,gap="xxsmall"):
            st.caption("ETAPA 01" if italy else "ETAPA 02")
            st.markdown("### " + ("Lua de mel na Itália" if italy else "Temporada europeia"))
        if italy:
            photo_id = "italy_" + proposal["coast_base_proposed"] if proposal else "italy_amalfi"
            render_base_card_photo(photo_id, places.get(photo_id, "Costa Amalfitana"))
        else:
            render_base_card_photo(plan["base_city"], base)
        st.markdown("**" + str(info["days"]) + " dias**")
        if italy and proposal:
            coast = places.get(photo_id, proposal["coast_base_proposed"].capitalize())
            if proposal["days"] == info["days"]:
                stays = [f'Roma · {proposal["rome_nights"]} noites',
                         f'{coast} · {proposal["coast_nights"]} noites']
                if proposal["naples_nights"]:
                    stays.append(f'Nápoles · {proposal["naples_nights"]} noites')
                st.caption("Hospedagens propostas: " + " / ".join(stays))
            else:
                st.caption("Proposta adotada em duração anterior; revise a distribuição das noites.")
        elif italy:
            st.caption("Hospedagens ainda não definidas · imagem de referência da Costa Amalfitana.")
        else:
            st.caption("Base oficial: " + base)
            st.caption(f'{info["groups"]} viagens agrupadas')
        st.write(f'**{info["wished"]}** desejados · **{info["planned"]}** incluídos · '
                 f'**{info["organized"]}** organizados')

        actions = []
        if info["eligible"]:
            actions.append("build")
        if info["pending"]:
            actions.append("organize")
        if info["planned"]:
            actions.append("review")
        labels = {"build": (f'Incluir {info["eligible"]} destino(s)', "Incluir destinos da minha lista"),
                  "organize": (f'Organizar {info["pending"]} visita(s)', "Organizar visitas pendentes"),
                  "review": ("Ver destinos", "Consultar meus destinos")}
        keys = {"build": "ux121_include_", "organize": "ux121_organize_",
                "review": "ux121_destinations_"}
        for action in actions:
            # The global recommendation only controls emphasis, never availability.
            primary = view["next"] == action and view["next_stage"] == stage
            if primary and action in ("build", "organize"):
                # The same action now lives above the stage cards.
                continue
            st.button(labels[action][int(primary)],
                      key="flow_journey_primary" if primary else keys[action] + stage,
                      type="primary" if primary else "secondary", width="stretch",
                      on_click=request_planning, args=(state, action, stage))
        if not italy and not actions:
            st.button("Explorar destinos", key="ux121_europe_discover",
                      on_click=_discover_stage, args=(FRANCE_STAGE,), width="stretch")
        if italy:
            st.button("Revisar proposta italiana" if proposal else "Configurar lua de mel",
                      key="ux121_italy_proposal", on_click=_italy_proposal, width="stretch")



def _render_pending(view):
    from ux_planning_journey_ui import _discover, _open_catalog
    from rec03a_session import request_navigation
    state = st.session_state
    action = view["next"]
    parts = []
    if view["eligible_count"]:
        parts.append(f'{view["eligible_count"]} compatíveis ainda fora do roteiro')
    if view["unsupported"]:
        parts.append(f'{len(view["unsupported"])} somente pesquisa')
    if view["pending"]:
        parts.append("Organizar períodos ou datas é opcional; salve quando quiser.")
    if parts:
        st.markdown("**Pendências de planejamento**")
        st.caption(" · ".join(parts))
    if action == "choose":
        st.button("Escolher destinos", key="flow_journey_primary", type="primary", on_click=_discover)
    elif action == "exploratory":
        st.button("Adicionar pelo catálogo de passeios", key="flow_journey_primary",
                  type="primary", on_click=_open_catalog)
        st.button("Comparar cidades-base", key="ux130_overview_compare",
                  on_click=request_navigation, args=(state, "suggestions"))


def _render_commitments(view):
    from ux_planning_journey_ui import request_planning
    from itinerary_flow_ui import _period_label
    st.markdown("#### Próximos compromissos planejados")
    commitments = view["commitments"]
    if not commitments:
        st.caption("Nenhuma visita ou viagem com período ou data definidos. Agendar é opcional.")
        return
    for entry in commitments[:4]:
        label = ("Viagem agrupada" if entry["kind"] == "group" else
                 "Visita individual · data definida" if entry["start"] else "Visita individual · período definido")
        if entry["start"]:
            timing = _date(entry["start"])
            if entry["end"] != entry["start"]:
                timing += " a " + _date(entry["end"])
        else:
            timing = _period_label(entry["period"]) + " · data a definir"
        st.write(f'**{entry["name"]}** · {timing}')
        st.caption(label + " · não reservado")
    if len(commitments) > 4:
        st.caption(f'Mais {len(commitments)-4} compromissos em Organizar.')
    st.button("Abrir organização", key="ux121_open_organize", on_click=request_planning,
              args=(st.session_state, "organize", commitments[0]["stage"]))


def render_overview(plan, catalog, view, storage_label, storage_hint, trip_data, finance_live, eurfx, chffx, *, comparison=None):
    from ux_planning_journey_ui import request_planning, _workspace_base
    from ux64_navigation_model import select_public_task
    from itinerary_flow_ui import _compact_budget

    state = st.session_state
    counts = view["counts"]
    base = _workspace_base(plan)
    st.markdown(page_header("Nossa viagem", "NOSSA EUROPA 2027",
                            "Partida proposta: " + _date(plan["departure_date"]) +
                            " · " + str(plan["total_days"]) + " dias",
                            status_label=storage_label, status_hint=storage_hint,
                            saved=storage_label == "Salvo em espaço privado" and view["private_saved"],
                            variant="compact"), unsafe_allow_html=True)
    with st.container(key="ux137d_overview_next"):
        _render_pending(view)
        action = view["next"]
        stage = view["next_stage"]
        if action in ("build", "organize") and stage in (ITALY_STAGE, FRANCE_STAGE):
            info = view["stages"][stage]
            title = "Incluir destinos da minha lista" if action == "build" else "Organizar visitas pendentes"
            count = info["eligible"] if action == "build" else info["pending"]
            stage_name = "Lua de mel na Itália" if stage == ITALY_STAGE else "Temporada europeia"
            st.caption(f"Próxima ação · {stage_name} · {count} destino(s)")
            st.button(title, key="flow_journey_primary", type="primary",
                      width="stretch", on_click=request_planning, args=(state, action, stage))
        elif action == "review":
            st.caption("Próxima ação · revisar o roteiro; datas não são reservas")
            st.button("Consultar meus destinos", key="flow_journey_primary",
                      type="primary", width="stretch", on_click=request_planning,
                      args=(state, "review"))
        # Keep editor priority intact: research is an independent next
        # decision, never proof that the current base was recently reviewed.
        if comparison and comparison["active"] and action != "exploratory":
            from rec03a_session import request_navigation
            with st.container(key="ux151_overview_base_context",gap="small"):
                st.caption("Cidade-base configurada no roteiro: "+base+". "+
                           ("Revise os destinos considerados na pesquisa de base."
                            if comparison["needs_scope"] else
                            "Escopo de pesquisa definido; a escolha da base continua independente."))
                st.button("Comparar cidades-base",key="ux130_overview_compare",
                          on_click=request_navigation,args=(state,"suggestions"),width="stretch")
    st.markdown(duration_markup(plan["italy_days"], plan["total_days"]), unsafe_allow_html=True)
    a, b = st.columns(2)
    a.caption(f'Itália · {view["stages"][ITALY_STAGE]["days"]} dias')
    b.caption(f'Temporada europeia · {view["stages"][FRANCE_STAGE]["days"]} dias')
    with st.container(key="ux137d_overview_metrics"):
        for column, (label, value) in zip(st.columns(4, gap="small"), (
            ("Desejados", counts["wished"]), ("Incluídos", counts["planned"]),
            ("Organizados", counts["organized"]), ("A organizar", len(view["pending"])),
        )):
            column.metric(label, value)
    st.caption("Organizados = com período ou data · nenhuma reserva inferida")
    st.divider()
    st.markdown("#### Etapas da viagem")
    with st.container(key="ux121_stages"):
        for column, stage in zip(st.columns(2, gap="small"), (ITALY_STAGE, FRANCE_STAGE)):
            with column:
                _stage_card(plan, catalog, view, stage, base)
    with st.container(border=True, key="ux121_budget"):
        st.markdown("#### Orçamento da viagem")
        if trip_data is not None:
            _compact_budget(plan, catalog, trip_data, finance_live, show_link=False, visual=True)
        else:
            st.caption("Estimativa do roteiro: a verificar")
        st.button("Abrir orçamento", key="flow_journey_budget", on_click=select_public_task,
                  args=(state, "Orçamento", "Visão financeira"))
    with st.container(key="ux149_overview_commitments",gap="small"):
        _render_commitments(view)
    # Existing sidebar/review own all persistence.
    if view["next"] != "review":
        st.button("Consultar meus destinos", key="ux121_save_review",
                  on_click=request_planning, args=(state, "review"))
