"""REC03A: session-only recommendation UI; no decisions or persistence."""
from __future__ import annotations

import logging
import streamlit as st
from rail_reference_projection_model import format_minutes

_LOG = logging.getLogger(__name__)
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from recommendation_scope_model import confirm_scope
from comparison_destinations_model import from_state, comparison_items, PRIORITY_LABELS, ORDER
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import (
    empty_interests, ordered_interests, LABELS,
)
from rec03a_session import (SCOPE, DRAFT, ACTIVITY, ACTIVITIES, MANUAL, SUGGESTED,
                            request_navigation, reconcile_session_scope, reconcile_time_limit, clear_time_limit)
from ux_shared_ui_presentation import page_header, section_heading
from ux_widget_state import remember as _remember, restore_widget as _restore_widget, navigation_widget_state

_REASON = {
    "menor_minimo_ponderado_no_mesmo_escopo_completo": (
        "Entre alternativas com referências para os mesmos trajetos, "
        "esta tem tempos mínimos de ida menores. A viagem completa ainda precisa ser verificada."
    ),
    "fronteira_documental_do_escopo": (
        "Esta cidade reúne informações úteis de deslocamento, "
        "mas isso não significa que seja a melhor opção."
    ),
    "menor_minimo_ponderado_no_mesmo_subconjunto": (
        "Há tempos mínimos de ida menores nos trajetos pesquisados em comum. "
        "Os demais destinos não entram nessa comparação."
    ),
    "imperdiveis_identificados": (
        "Existem referências ou identificação local para todos os destinos imperdíveis."
    ),
    "imperdiveis_com_evidencia_pendente": (
        "Ainda faltam informações para alguns destinos imperdíveis."
    ),
    "acesso_local_a_verificar": "O acesso dentro da cidade ainda precisa de confirmação.",
    "alternativa_individual_sem_grupo_completo": (
        "Esta cidade tem dados úteis, mas falta uma comparação equivalente com outras bases."
    ),
    "comparacao_condicional_disponivel": (
        "Há referências para comparar alguns trajetos em comum, com ressalvas."
    ),
    "sem_tempo_ou_identificacao_local": (
        "Ainda não temos tempos de deslocamento ou acesso local pesquisados nesta cidade."
    ),
    "destinos_com_tempo_pendente": "Há destinos sem tempo de deslocamento pesquisado.",
}


def _go(target):
    request_navigation(st.session_state, target)


# A contextual review borrows the EXISTING UX34 workspace and restores its
# prior filters on return. No new plan/persistence model is introduced.
_UX34_CONTEXT_KEYS=(
    "ux34_candidates","ux34_destinations","ux34_apply_candidate",
)
_UX34_CONFIRMATION_KEYS=(
    "ux34_apply_ack","ux34_review","ux34_review_candidate",
    "ux34_review_signature",
)


def _review_destinations(scope_destinations):
    """Never hide destinations that the legacy UX34 catalog cannot compare."""
    from base_change_model import destination_catalog, _canonical_destination
    catalog=destination_catalog()
    supported,unsupported=[],[]
    for item in dict.fromkeys(scope_destinations):
        normalized=_canonical_destination(item)
        if normalized in catalog:
            if normalized not in supported:
                supported.append(normalized)
        else:
            unsupported.append(item)
    return supported,unsupported


def _open_base_review(base,scope_destinations):
    """Start a validated one-base handoff; never write the official TripPlan."""
    from copy import deepcopy
    from trip_plan_model import BASES
    from rec03b_handoffs import CHOICE
    state=st.session_state
    plan=state.get("advisor_plan",{})
    scope=state.get(SCOPE)
    if (base not in BASES or base==plan.get("base_city")
            or not isinstance(scope,dict) or not scope.get("confirmed")
            or tuple(scope.get("destination_ids",()))!=tuple(scope_destinations)
            or base not in state.get(CHOICE,[])):
        return
    from rec03b_handoffs import validate_handoff
    from ux502_destination_interests_model import empty_interests
    from base_research_expanded_model import load_research
    try:
        validate_handoff(scope,from_state(state,build_exploration_discovery()),
                         build_exploration_discovery(),
                         load_research(include_candidates=True),[],"planning")
    except (ValueError,KeyError,TypeError):
        return
    supported,unsupported=_review_destinations(scope_destinations)
    state["ux114_saved_workspace"]={
        key:deepcopy(state[key]) for key in _UX34_CONTEXT_KEYS if key in state
    }
    state["ux114_review_context"]={
        "base":base,
        "identity":state.get("rec03a_identity"),
        "plan_id":plan["plan_id"],"revision":plan["revision"],
        "official":plan["base_city"],"scope":deepcopy(scope),
        "scope_destinations":list(scope_destinations),
        "supported_destinations":supported,"unsupported_destinations":unsupported,
        "approved_destinations":(
            list(supported) if supported and len(supported)<=8 and not unsupported
            else None),
    }
    state["ux114_review_base"]=base
    if len(supported)>8:
        state["ux114_review_overlimit"]=len(supported)
    else:
        state.pop("ux114_review_overlimit",None)
    state["ux34_candidates"]=[base]
    state["ux34_destinations"]=list(
        state["ux114_review_context"]["approved_destinations"] or [])
    for key in ("ux34_review","ux34_review_candidate","ux34_review_signature",
                "ux34_apply_ack","ux34_apply_candidate","ux114_scope_choice"):
        state.pop(key,None)


def close_base_review():
    """Restore the advanced decision filters; never alter the TripPlan."""
    from copy import deepcopy
    state=st.session_state
    if "ux114_review_context" in state or "ux114_saved_workspace" in state:
        previous=state.get("ux114_saved_workspace",{})
        for key in _UX34_CONTEXT_KEYS+_UX34_CONFIRMATION_KEYS:
            state.pop(key,None)
        for key,value in previous.items():
            state[key]=deepcopy(value)
    for key in ("ux114_review_base","ux114_review_overlimit",
                "ux114_review_context","ux114_saved_workspace",
                "ux114_scope_choice"):
        state.pop(key,None)


def validate_base_review(plan):
    """Reuse the REC03B scope contract; fail closed when any identity/plan
    revision, selected base, wishlist priority or confirmed scope changes.
    """
    from rec03b_handoffs import CHOICE,validate_handoff
    from ux502_destination_interests_model import empty_interests
    from base_research_expanded_model import load_research
    state=st.session_state
    ctx=state.get("ux114_review_context")
    if not isinstance(ctx,dict):
        return None
    if (ctx.get("base")!=state.get("ux114_review_base")
            or ctx.get("identity")!=state.get("rec03a_identity")
            or ctx.get("plan_id")!=plan.get("plan_id")
            or ctx.get("revision")!=plan.get("revision")
            or ctx.get("official")!=plan.get("base_city")
            or ctx.get("scope")!=state.get(SCOPE)
            or ctx.get("base") not in state.get(CHOICE,[])):
        return None
    try:
        validate_handoff(ctx["scope"],
                         from_state(state,build_exploration_discovery()),
                         build_exploration_discovery(),
                         load_research(include_candidates=True),[],"planning")
    except (ValueError,KeyError,TypeError):
        return None
    return ctx


def _confirm_base_review_scope(supported):
    state=st.session_state
    context=state.get("ux114_review_context")
    selected=state.get("ux114_scope_choice",[])
    if (not isinstance(context,dict) or not isinstance(selected,list)
            or not 1<=len(selected)<=8 or len(selected)!=len(set(selected))
            or not set(selected)<=set(supported)):
        return
    context["approved_destinations"]=list(selected)
    state["ux34_destinations"]=list(selected)


def render_base_review_scope(ctx):
    """Make subset/unsupported data explicit; never use UX34's defaults."""
    from base_change_model import destination_catalog
    from city_decision_model import MAX_DESTINATIONS
    supported=ctx["supported_destinations"]
    unsupported=ctx["unsupported_destinations"]
    if unsupported:
        visible_names={d["id"]:d["name"]
                       for d in build_exploration_discovery()["destinations"]}
        st.warning(str(len(unsupported))+" destino(s) do seu escopo não são "
                   "suportados pela pesquisa legada: "+
                   ", ".join(visible_names.get(item,item) for item in unsupported)+
                   ". Eles continuam na lista e no roteiro.")
    if not supported:
        st.error("Nenhum destino do escopo é compatível com esta ferramenta. "
                 "Não abriremos uma comparação usando passeios de exemplo.")
        return False
    if ctx.get("approved_destinations") is not None:
        st.caption("Escopo da revisão: "+str(len(ctx["approved_destinations"]))+
                   " destino(s) explicitamente escolhidos. "
                   "A lista original e o roteiro permanecem intactos.")
        return True
    if len(supported)>MAX_DESTINATIONS:
        st.info("O comparador oficial aceita até "+str(MAX_DESTINATIONS)+
                " destinos por revisão. Selecione explicitamente quais usar; "
                "nenhum foi escolhido automaticamente.")
    else:
        st.info("A ferramenta não pesquisa todos os destinos da sua lista. "
                "Confirme o subconjunto antes de avaliar a mudança.")
    catalog=destination_catalog()
    st.multiselect("Destinos compatíveis para esta revisão",supported,
                   format_func=lambda x:catalog[x],max_selections=MAX_DESTINATIONS,
                   key="ux114_scope_choice", placeholder="Escolha uma ou mais opções")
    chosen=st.session_state.get("ux114_scope_choice",[])
    st.button("Confirmar destinos da revisão",key="ux114_confirm_scope",
              disabled=not chosen,on_click=_confirm_base_review_scope,
              args=(tuple(supported),))
    return False


def _scope_select(ids, interests, discovery):
    if not ids:
        return
    st.session_state[SCOPE] = confirm_scope(interests, list(ids), discovery)
    reconcile_time_limit(st.session_state, st.session_state[SCOPE])
    st.session_state.pop(DRAFT, None)
    st.session_state.pop("rec03a_edit_scope", None)
    st.session_state.pop("rec03a_page", None)
    st.session_state.pop("rec03a_page_shadow", None)


def _draft_changed():
    st.session_state[DRAFT] = list(st.session_state["rec03a_scope_widget"])


def _edit():
    st.session_state["rec03a_edit_scope"] = True
    scope = st.session_state.get(SCOPE) or {}
    st.session_state[DRAFT] = list(scope.get("destination_ids", []))


def _render_scope(interests, discovery, active, names, checked):
    state = st.session_state
    scope = checked["scope"]
    active_ids = [x["destination_id"] for x in active]
    priorities = {x["destination_id"]: PRIORITY_LABELS[x["priority"]]+" · "+x.get("origin","Minha lista") for x in active}
    with st.container(key="ux151_scope_header"):
        st.markdown(section_heading(
        "CONFIRME O ESCOPO", "Quais destinos vamos considerar?",
        "Escolha os lugares desta pesquisa, sem alterar a wishlist ou o roteiro.",
        variant="compact",
    ), unsafe_allow_html=True)
    st.caption("A temporada não é inferida pelo país: revise o conjunto antes de analisar.")
    st.caption("Esta seleção não altera sua lista nem o roteiro. A análise vale somente nesta sessão.")
    if scope and scope.get("pending_ids"):
        st.info("Novos destinos precisam de revisão: " + ", ".join(names[x] for x in scope["pending_ids"]))
    default = scope["destination_ids"] if scope else active_ids
    draft = state.get(DRAFT, default)
    if not isinstance(draft, list):
        draft = default
    draft = list(dict.fromkeys(x for x in draft if isinstance(x,str) and x in active_ids))
    state[DRAFT] = draft
    if state.get("rec03a_scope_widget") != draft:
        state["rec03a_scope_widget"] = draft
    st.multiselect("Destinos considerados", active_ids,
                   format_func=lambda x: names[x]+" · "+priorities[x],
                   key="rec03a_scope_widget", on_change=_draft_changed, placeholder="Escolha uma ou mais opções")
    st.caption(f"{len(draft)} de {len(active_ids)} destinos selecionados.")
    label = "Atualizar análise" if scope and scope.get("confirmed") else "Confirmar destinos e analisar"
    st.button(label, key="rec03a_confirm_subset", type="primary",
              disabled=not draft, on_click=_scope_select, args=(draft,interests,discovery))
    if scope and scope.get("confirmed"):
        st.button("Cancelar edição do escopo", key="rec03a_cancel_edit", on_click=_cancel_edit)


def _cancel_edit():
    st.session_state.pop("rec03a_edit_scope",None)
    st.session_state.pop(DRAFT,None)


def _label_ids(ids,names):
    return ", ".join(names.get(x,x) for x in ids) or "Nenhum"


def evidence_examples(candidate, destinations, limit=3):
    """Presentation only: priority, then canonical ID; never sort by speed."""
    priority = ORDER
    ordered = sorted(destinations, key=lambda d: (priority[d["priority"]], d["id"]))
    return [(d["id"], candidate["evidence"][d["id"]]) for d in ordered
            if candidate["evidence"][d["id"]]["category"] in ("historical","reference_only","local")][:limit]


def _overview_caveats(cell):
    """Only factual qualifications from the existing canonical projection."""
    caveats=[]
    if cell.get("legacy_divergent_sources"):
        caveats.append("Tempos publicados divergentes")
    if cell.get("station_caveat") or cell.get("station_comparability")=="city_level_ambiguous":
        caveats.append("Estações a verificar")
    if cell.get("evidence_notes"):
        caveats.append("Observações da fonte")
    # The canonical label also carries qualifications not present as flags.
    label=str(cell.get("label") or "").lower()
    if any(word in label for word in ("outra referência", "fonte original não reproduzida")):
        caveats.append("Ressalva documental")
    return list(dict.fromkeys(caveats))


def _overview_cell(cell):
    """Short one-way evidence label with an accessible caveat indicator."""
    category = cell["category"]
    if category == "historical":
        label="Histórico · "+format_minutes(cell["display_min"])
    elif category == "reference_only":
        label=("Composição indicativa · "+format_minutes(cell["display_min"])+" · não é mínimo"
               if cell.get("comparison_minimum_eligible") is False
               else "Indicativo · "+format_minutes(cell["display_min"]))
    elif category == "local":
        label="Local · acesso pendente"
    else:
        label="Sem tempo pesquisado"
        if cell.get("rec06_reference"):
            label=cell.get("label",label)
    return label + (" · ver ressalvas" if _overview_caveats(cell) else "")


def comparison_overview_rows(result, names, cities, base_ids):
    """Project identical confirmed destinations across each visible base.

    This is a view only: no ranking, no average across different subsets,
    no assumed return journey, and no new selection state.
    """
    candidates = {row["base_id"]: row for row in result["candidates"]}
    chosen = [base for base in dict.fromkeys(base_ids) if base in candidates]
    rows = []
    for destination in result["destinations"]:
        destination_id = destination["id"]
        label = names.get(destination_id, destination_id)
        if destination["priority"] == "must_visit":
            label = "★ " + label
        record = {"Destino desejado": label}
        for base in chosen:
            meta = cities[base]
            heading = meta["name"] + " · " + meta["country"]
            record[heading] = _overview_cell(candidates[base]["evidence"][destination_id])
        rows.append(record)
    return rows


def _render_quick_comparison(result, names, cities, base_ids, selected=()):
    """Discovery preview, not CHOICE. UX87 is authoritative for chosen cities."""
    if not base_ids:
        return
    single=len(base_ids)==1
    title=("Dados disponíveis para "+cities[base_ids[0]]["name"] if single
           else "Prévia das cidades sugeridas")
    subtitle=("Uma cidade visível no filtro; consulte os dados pesquisados."
              if single else "Estas são as cidades visíveis nesta página, não necessariamente as suas selecionadas.")
    # Once CHOICE has enough bases for UX87, avoid a second open comparison.
    with st.container(key="ux96_preview_documentary"):
        with st.expander("Prévia das sugestões · não é sua seleção",
                         expanded=False):
            st.markdown(section_heading(
                "VISÃO DOCUMENTAL" if single else "PRÉVIA DE PESQUISA",title,
                subtitle,variant="compact",
            ),unsafe_allow_html=True)
            rows=comparison_overview_rows(result,names,cities,base_ids)
            if not rows:
                st.info("Nenhum destino confirmado neste escopo.")
                return
            st.dataframe(rows,hide_index=True,width="stretch",
                         height=min(450,70+37*len(rows)),key="rec03a_quick_matrix")
            st.caption("★ Imperdível · Histórico = registro anterior · Indicativo = referência "
                       "não confirmada · Local = acesso urbano a verificar. "
                       "'Ver ressalvas' remete às evidências no cartão da cidade. "
                       "Os tempos são mínimos de ida, não duração de ida e volta; "
                       "sem tempo pesquisado não significa rota inviável.")

def highlight_explanation(candidate):
    """Explain REC02's existing highlight classification, without scoring."""
    if not candidate.get("highlight"):
        return None
    kind = candidate.get("highlight_kind")
    reasons = candidate.get("reasons", ())
    if kind == "complete_reference_group":
        return "Destaque automático · " + _REASON["menor_minimo_ponderado_no_mesmo_escopo_completo"]
    if kind == "individual_complete":
        return ("Destaque automático · Referências para todos os destinos do escopo, "
                "sem grupo completo equivalente para afirmar vantagem logística.")
    if kind == "local_investigation":
        return "Destaque automático · Destino local identificado. " + _REASON["acesso_local_a_verificar"]
    if kind == "conditional_investigation":
        reason = ("menor_minimo_ponderado_no_mesmo_subconjunto"
                  if "menor_minimo_ponderado_no_mesmo_subconjunto" in reasons
                  else "fronteira_documental_do_escopo")
        return "Destaque automático · " + _REASON[reason]
    return None


def _card(candidate, result, names, cities, official, options, discovery_row=None, time_limit=None):
    """Compact choice card; documentary details stay available on demand."""
    from rec03b_handoff_ui import render_card_choice

    base=candidate["base_id"]
    meta=cities[base]
    from rec03b_handoff_ui import selected_card_bases
    from ux96_comparison_visual_ui import city_card_header
    with st.container(border=True,key="ux96_city_"+base):
        from ux100_base_card_photos import render_base_card_photo
        render_base_card_photo(base,meta["name"])
        from trip_plan_model import BASES
        st.markdown(city_card_header(
            candidate,meta,
            is_selected=base in selected_card_bases(st.session_state,options),
            is_official=base==official,
            official_supported=base in BASES,
            compact=candidate.get("logistics") is not None,
        ),unsafe_allow_html=True)
        candidate_only = meta.get("base04b_research_only", False)
        if time_limit is not None:
            st.caption(_time_limit_label(time_limit))
        from ux98_base_insights_presentation import project_base_insights, logistics_card_facts
        from ux99_base_cards_presentation import insight_panels
        facts = logistics_card_facts(candidate, names, cities,
            candidates={c["base_id"]:c for c in result.get("candidates",[])},
            priorities={d["id"]:d["priority"] for d in result.get("destinations",[])},
            selected=selected_card_bases(st.session_state,options))
        if facts is None:
            explanation = highlight_explanation(candidate)
            if explanation:
                st.caption(explanation)
            st.markdown(insight_panels(project_base_insights(candidate)),unsafe_allow_html=True)
        else:
            qualification = candidate.get("qualification")
            if qualification:
                if discovery_row:
                    st.markdown("**"+discovery_row["label"]+"**")
                    observed = discovery_row["observed_proximity"]
                    assessed, total = discovery_row["assessed_count"], discovery_row["scope_count"]
                    st.markdown(f'**{assessed}/{total} destinos · {discovery_row["coverage"]:.0%} utilizável**')
                else:
                    st.markdown("**"+qualification["label"]+"**")
            else:
                st.markdown("**"+facts["heading"]+"**")
            coverage = (f'{facts["rail_count"]} de {facts["scope_count"]} com tempo ferroviário')
            if facts["local_count"]:
                coverage += f' · {facts["local_count"]} locais'
            if facts["nonrail_count"]:
                coverage += f' · {facts["nonrail_count"]} outros modos'
            if facts["gap_count"]:
                coverage += f' · {facts["gap_count"]} pendentes'
            if qualification:
                doc, usable = qualification["documented"], qualification["assessed"]
                same_coverage = (doc["numerator"], doc["denominator"], doc["value"]) == (
                    usable["numerator"], usable["denominator"], usable["value"])
                if not discovery_row or not same_coverage:
                    label = (f'Cobertura documental: {doc["numerator"]}/{doc["denominator"]} '
                             f'({doc["value"]:.0%})')
                    if not same_coverage:
                        label += (f' · Utilizável: {usable["numerator"]}/{usable["denominator"]} '
                                  f'({usable["value"]:.0%})')
                    else:
                        label += " · Utilizável: mesma cobertura"
                    st.caption(label + ". Retorno e 2027 não confirmados.")
                else:
                    st.caption("Cobertura documental: igual à exibida acima · Utilizável: mesma cobertura. Retorno e 2027 não confirmados.")
            else:
                st.caption(coverage+". Retorno e 2027 não confirmados.")
            from ux99_base_cards_presentation import logistics_distribution
            st.markdown("**Proximidade dos seus destinos**")
            st.markdown(logistics_distribution(facts),unsafe_allow_html=True)
            if qualification:
                from practical_trip_comparison_ui import cumulative_counts, PROXIMITY_LABELS
                # REC10 already selected these minutes; do not project returns
                # or reinterpret proximity as another recommendation score.
                durations=[candidate["evidence"][d]["display_min"] for d in qualification["rail_ids"]]
                durations+=list(qualification["integral_other_minutes"].values())
                n=facts["scope_count"]-facts["local_count"]
                counts = dict(zip(PROXIMITY_LABELS, cumulative_counts(durations)))
                st.markdown("**"+str(counts["1h"])+"** até 1h · **"+
                            str(counts["1h30"])+"** até 1h30")
                st.caption("Idas utilizáveis · trem e outros modos integrais. Retornos não avaliados.")
                with st.expander("Mais faixas de proximidade", expanded=False):
                    st.caption("Idas utilizáveis (trem e outros modos integrais) · "+
                               " · ".join(f"até {label}: {count}" for label,count in counts.items())+
                               f" · {n} não locais de {facts['scope_count']} ({facts['local_count']} locais). Retornos não avaliados aqui.")
            else:
                st.caption("Referências mínimas de ida por trem; locais e outros modos separados.")
            if facts["advantage"]:
                st.markdown("**Ponto observado:** "+facts["advantage"])
            if facts["limitation"]:
                st.markdown("**Atenção:** "+facts["limitation"])
            if qualification and qualification["unfavorable_signal"] and qualification["category"] != "low":
                st.caption("Sinal desfavorável: deslocamentos acima de 3h predominam nas referências utilizáveis.")
            if not qualification:
                st.caption(facts["summary"])
            elif not discovery_row:
                st.caption(qualification["reason"])
                proximity = qualification.get("proximity_scope")
                if proximity and proximity["value"] is not None:
                    st.caption(f'Índice de proximidade gradual: {proximity["value"]:.1%} do escopo. '
                               "Até 2h contribui integralmente; entre 2h e 3h, gradualmente. "
                               "Não é percentual de destinos próximos nem de confiança.")
            if qualification and discovery_row:
                st.caption(discovery_row["reason"])
                if observed is not None:
                    st.caption(f"Proximidade gradual: {observed:.0%} nos {assessed} destinos avaliados (não é confiança).")
                if discovery_row["strict_category"] == "recommended" and discovery_row["group"] != "recommended":
                    st.caption("Qualificação documental REC10 preservada: recomendada para investigação logística.")
                gaps = discovery_row["research_gaps"]
                if gaps:
                    st.markdown(f"**Pesquisa complementar · {len(gaps)} destino(s)**")
                    if discovery_row["mandatory_gap_count"]:
                        st.caption(f'{discovery_row["mandatory_gap_count"]} imperdível(is) sem referência utilizável.')
                    from rec13a_discovery_model import GAP_LABELS
                    def gap_text(gap):
                        return ("Imperdível · " if gap["mandatory"] else "") + names.get(
                            gap["destination_id"], gap["destination_id"]) + " · " + GAP_LABELS[gap["reason"]]
                    for gap in gaps[:2]:
                        st.caption(gap_text(gap))
                    if len(gaps) > 2:
                        with st.expander(f"Ver todas as {len(gaps)} lacunas"):
                            for gap in gaps:
                                st.caption(gap_text(gap))
                    minimum = discovery_row["minimum_ideal_additions_to_recommended"]
                    if discovery_row["research_focus"] == "complete_strong":
                        st.caption("Prioridade de investigação: completar uma forte candidata.")
                    if minimum is not None and minimum > 0:
                        st.caption(f"Para atingir REC10: pelo menos {minimum} lacuna(s) em cenário ideal; não é previsão.")
        from ux105_base_city_context import render_base_context_summary
        if facts is None and not candidate_only:
            render_base_context_summary(base)
        from rec06_base_research_model import complete_nonrail_reference
        missing=candidate["must_visit"]["missing"]
        nonrail = [d for d in candidate["missing_destination_ids"]
                   if complete_nonrail_reference(candidate["evidence"].get(d, {}))]
        pending = (candidate["qualification"]["must_pending_ids"] if candidate.get("qualification")
                   else [d for d in missing if d not in nonrail])
        with st.container(key="ux138b_card_actions_"+base):
            render_card_choice(base,options,show_selection_hint=False)
            # UX112: primary investigation handoffs must not be hidden behind research details.
            from rec03b_handoff_ui import render_card_actions
            if not candidate_only:
                render_card_actions(base,"card",compact=True)
        if st.checkbox("Detalhes da pesquisa e fontes",
                       key="rec03a_details_"+base):
            from ux105_base_city_context import render_base_context_details
            if candidate_only:
                from base04b_research_comparison_ui import render_candidate_housing_references
                from base04d_evaluation_model import evaluation_catalog
                render_candidate_housing_references(evaluation_catalog(), [base], {base: meta["name"]})
            else:
                render_base_context_details(base)
                from ux105_base_city_context import render_rec06_living_details
                render_rec06_living_details(base)
            reasons=candidate["reasons"]
            q=candidate.get("qualification")
            if q:
                if discovery_row:
                    st.caption("Qualificação documental REC10: "+q["label"]+" · "+q["reason"])
                    st.caption(f'Cobertura ponderada: {discovery_row["weighted_coverage"]:.0%} · proximidade do escopo total: {discovery_row["scope_proximity"]:.1%}. Teto teórico: {discovery_row["upper_proximity_bound"]:.1%}. Não são tempos previstos.')
                assessed=q["assessed"]
                st.caption(f'Referências utilizáveis para avaliar proximidade: {assessed["numerator"]}/{assessed["denominator"]}.')
                for field,label in (("gap_ids","Sem referência"),("disputed_ids","Referências com ressalvas críticas"),
                                    ("nonrail_pending_assessment_ids","Outros modos a avaliar"),
                                    ("partial_ids","Trechos sem conexão integral"),
                                    ("inconclusive_ids","Modalidade ou referência inconclusiva"),
                                    ("must_long_ids","Imperdíveis distantes: pernoite a avaliar"),
                                    ("must_pending_ids","Imperdíveis a verificar")):
                    if q[field]:
                        st.write("**"+label+":** "+_label_ids(q[field],names))
                for d, minutes in q["integral_other_minutes"].items():
                    st.caption(names.get(d,d)+": "+format_minutes(minutes)+" · opção integral publicada; condições e retorno a verificar.")
                st.caption("Moradia, custos e trabalho remoto são avaliados separadamente na ficha e em Minha comparação.")
            if facts is not None:
                st.caption(f'{candidate["historical_count"]} históricos · '
                           f'{candidate["indicative_count"]} indicativos · '
                           f'{len(candidate["local_destination_ids"])} locais · '
                           f'{len(candidate["missing_destination_ids"])} sem tempo ferroviário.')
                if candidate.get("planning_only_destination_ids"):
                    st.caption("Amostras compostas fora da comparação de mínimos: "+
                               _label_ids(candidate["planning_only_destination_ids"],names))
                _render_logistics_details(candidate,result,names,cities)
            else:
                st.write(_REASON.get(reasons[0],"Alternativa para investigação.") if reasons
                         else "Alternativa para investigar com os dados disponíveis.")
            if pending:
                st.write("**O que falta pesquisar?** Referências de conexão para os imperdíveis: "+
                         _label_ids(pending,names)+".")
            if nonrail:
                st.caption("Conexões integrais por outros modos (fora da métrica de trem): "+_label_ids(nonrail,names)+".")
            if candidate["must_visit"]["local"]:
                st.caption("Imperdíveis na própria cidade: "+_label_ids(candidate["must_visit"]["local"],names)+". Acesso urbano a verificar.")
            elif not pending and candidate["local_destination_ids"]:
                st.write("**O que falta pesquisar?** Acesso dentro da cidade e última milha.")
            elif not pending:
                st.write("**O que falta pesquisar?** Retorno, acesso às atrações e horários de 2027.")
            st.caption("Referências de ida pesquisadas; não são duração total nem preços confirmados.")
            coverage=candidate["weighted_coverage"]
            if coverage["value"] is not None:
                st.write(f'Cobertura documental ponderada: {coverage["value"]:.0%} '
                         f'({coverage["numerator"]}/{coverage["denominator"]} pesos de destinos não locais).')
            else:
                st.caption("Cobertura ferroviária não aplicável.")
            st.caption(candidate["coverage_limitation"])
            if facts is None:
                for reason in reasons[1:]:
                    st.write(_REASON.get(reason,"Informação a investigar."))
            for destination,cell in candidate["evidence"].items():
                st.write(names.get(destination,destination)+" · "+
                         cell.get("label","Sem referência"))
                for caveat in _overview_caveats(cell):
                    st.caption("Ressalva: "+caveat)
                for field,prefix in (("station_caveat","Estações"),
                                     ("evidence_notes","Observação")):
                    if cell.get(field):
                        st.caption(prefix+": "+str(cell[field]))
                if cell.get("source_url"):
                    st.link_button("Fonte de "+names.get(destination,destination),
                                   cell["source_url"])
                extra=cell.get("rec06_reference")
                if extra:
                    from ux105_base_city_context import render_rec06_route_detail
                    render_rec06_route_detail(extra)
                raw=candidate["raw_rail_evidence"].get(destination,{})
                date=cell.get("gap_checked_at") or raw.get("source_date")
                if date:
                    st.caption("Data registrada: "+str(date))
                for observation in raw.get("observations",[]):
                    st.caption("Observação original: "+
                               str(observation.get("evidence_date") or "data não informada")
                               +" · "+format_minutes(observation.get("minimum_oneway_min")))
                    if observation.get("source_url"):
                        st.link_button("Fonte da observação",observation["source_url"])
            st.caption(candidate["limitation"])


def _render_logistics_details(candidate,result,names,cities):
    from base_recommendation_model import comparison_routes
    by_id={c["base_id"]:c for c in result["candidates"]}
    priorities={d["id"]:d["priority"] for d in result["destinations"]}
    v = candidate["logistics"]
    st.markdown("**Distribuição dos tempos mínimos de ida**")
    labels = {"up_to_60":"Até 1h","61_to_120":"1–2h","121_to_180":"2–3h",
              "over_180":"Mais de 3h","local":"Local","nonrail":"Outros modos",
              "inconclusive":"Modalidade inconclusiva","unknown":"Sem referência integral"}
    for key,ids in v["bands"].items():
        if ids:
            st.caption(labels[key]+": "+str(len(ids))+" · "+_label_ids(ids,names))
    if v["must_visit_pending"]:
        st.caption("Imperdíveis sem referência integral: "+_label_ids(v["must_visit_pending"],names))
    st.markdown("**Comparações de mínimos nos mesmos trajetos**")
    if v["pairs"]:
        st.dataframe([{"Base comparada":cities[p["peer_id"]]["name"],
                       "Escopo":"Equivalente" if p["equivalent"] else "Parcial",
                       "Trajetos":_label_ids(p["destination_ids"],names),
                       "Menor / igual / maior":f'{p["wins"]} / {p["ties"]} / {p["losses"]}',
                       "Média ponderada (min)":round(p["weighted_minimum"],1),
                       "Outra base (min)":round(p["peer_weighted_minimum"],1),
                       "Fora da comparação":_label_ids(p["omitted_destination_ids"],names),
                       "Imperdíveis fora":_label_ids(p["must_visit_omitted"],names),
                       "Locais desta base":_label_ids(p["local_ids"],names),
                       "Locais da outra base":_label_ids(p["peer_local_ids"],names)}
                      for p in v["pairs"]],hide_index=True,width="stretch")
        for p in v["pairs"]:
            st.caption(cities[p["peer_id"]]["name"]+" · "+"; ".join(
                names.get(x["destination_id"],x["destination_id"])+": "+
                format_minutes(x["minutes"])+" / "+format_minutes(x["peer_minutes"])
                for x in comparison_routes(candidate,by_id[p["peer_id"]],p,priorities)))
    else:
        st.caption("Nenhum conjunto de trajetos comum suficiente para comparação.")
    if v["uncomparable_peer_ids"]:
        st.caption("Sem comparação suficiente com: "+", ".join(
            cities[b]["name"] for b in v["uncomparable_peer_ids"]))
    st.caption("Não equivale a uma classificação geral, retorno ou bate-volta confirmado.")


def _featured_ids(result):
    """Project REC02 sections without another ranking or truncating tied highlights."""
    valid = set(result["highlight_ids"])
    return list(dict.fromkeys(
        base for group in ("complete_reference_groups","conditional_all_must_identified",
                           "conditional_must_pending")
        for base in result["highlight_sections"].get(group,[]) if base in valid))


_CATALOG_MODES = ("Sugestões automáticas", "Todas as cidades")
_EVIDENCE_GROUPS = {"Comparáveis":"comparable", "Condicionais":"conditional",
                    "Para investigar":"investigate"}


def _catalog_filter_changed(key):
    _remember(key, key + "_shadow")
    st.session_state["rec03a_page_shadow"] = 1


def _clear_catalog_filters():
    _invalidate_discovery_widgets()
    state = st.session_state
    clear_time_limit(state)
    for key, default in (("rec03a_catalog_mode", _CATALOG_MODES[0]),
                         ("rec03a_country", None), ("rec03a_city", None),
                         ("rec03a_category", "Todas"), ("rec03a_discovery_group", "all"),
                         ("rec03a_discovery_destination", "all"), ("rec03a_page", 1)):
        state[key + "_shadow"] = default
        state.pop(key, None)


def _restore_filter(key, default, options):
    state = st.session_state
    previous = state.get(key + "_shadow", default)
    current = _restore_widget(key, key + "_shadow", default, lambda x: x in options)
    if previous != current:
        state["rec03a_page_shadow"] = 1
    return current


def _invalidate_discovery_widgets():
    """End a gallery mount, not its canonical filter choices."""
    for key in ("rec03a_discovery_group", "rec03a_discovery_destination"):
        st.session_state.pop(key + "_active_widget", None)


def _discovery_filter_changed(key, widget, allowed):
    """Ignore events for previous mounts; only user changes update the shadow."""
    state = st.session_state
    if (state.get(key + "_active_widget") != widget
            or key + "_shadow" not in state or widget not in state):
        return
    value = state[widget]
    if value in allowed and value != state[key + "_shadow"]:
        state[key + "_shadow"] = value
        state["rec03a_page_shadow"] = 1


def _discovery_selectbox(label, key, options, format_func):
    """Mount a fresh widget with the saved default, not stale browser state.

    Keep a stable container for the visual contract. The widget identity is
    disposable when the gallery is unmounted or its available options change.
    """
    state = st.session_state
    options = tuple(options)
    shadow = key + "_shadow"
    value = state.get(shadow, "all")
    if value not in options:
        value = "all"
        state["rec03a_page_shadow"] = 1
    state[shadow] = value
    active = key + "_active_widget"
    widget = state.get(active)
    if (not widget or widget not in state or state.get(key + "_options") != options):
        generation = state.get(key + "_generation", 0) + 1
        state[key + "_generation"] = generation
        widget = f"{key}_mount_{generation}"
        state[active] = widget
        state[key + "_options"] = options
        state[key + "_mount_default"] = value
    # Keep the default fixed throughout one mount; changes belong to callbacks.
    # On a fresh mount its explicit index initializes both frontend and server.
    with st.container(key=key):
        st.selectbox(label, options, index=options.index(state[key + "_mount_default"]),
                     format_func=format_func, key=widget,
                     on_change=_discovery_filter_changed, args=(key, widget, options))
    return value


def catalog_filter_options(candidates, cities, country=None):
    ids = list(dict.fromkeys(c["base_id"] for c in candidates))
    countries = sorted({cities[b]["country"] for b in ids}, key=str.casefold)
    available = sorted((b for b in ids if country is None or cities[b]["country"] == country),
                       key=lambda b: (cities[b]["name"].casefold(), b))
    return countries, available


def render_catalog_filters(candidates, cities):
    # This is a presentation mode, independent of the comparison selection.
    mode = st.segmented_control("Cidades a explorar", _CATALOG_MODES,
                                **navigation_widget_state("rec03a_catalog_mode", _CATALOG_MODES))
    mode = mode or st.session_state["rec03a_catalog_mode_shadow"]
    if mode == _CATALOG_MODES[0]:
        return False, []
    countries, _ = catalog_filter_options(candidates, cities)
    country_options = [None, *countries]
    _restore_filter("rec03a_country", None, country_options)
    flags = {"França":"🇫🇷", "Alemanha":"🇩🇪", "Bélgica":"🇧🇪", "Luxemburgo":"🇱🇺",
             "Suíça":"🇨🇭", "Países Baixos":"🇳🇱"}
    left, right = st.columns(2)
    country = left.selectbox("País", country_options,
                             format_func=lambda x: "Todos os países" if x is None else
                             (flags.get(x, "") + " " + x).strip(),
                             key="rec03a_country", on_change=_catalog_filter_changed,
                             args=("rec03a_country",))
    _, available = catalog_filter_options(candidates, cities, country)
    city_options = [None, *available]
    _restore_filter("rec03a_city", None, city_options)
    city = right.selectbox("Cidade-base", city_options,
                           format_func=lambda x: "Todas as cidades" if x is None else cities[x]["name"],
                           key="rec03a_city", on_change=_catalog_filter_changed,
                           args=("rec03a_city",))
    st.button("Limpar filtros", key="rec03a_clear_filters", on_click=_clear_catalog_filters)
    matching = [c for c in candidates if c["base_id"] in available]
    groups = {c["group"] for c in matching}
    categories = ["Todas", *[label for label, group in _EVIDENCE_GROUPS.items() if group in groups]]
    category = _restore_filter("rec03a_category", "Todas", categories)
    if city is not None:
        # Explicit city lookup wins; only clear an incompatible category.
        chosen = next(c for c in matching if c["base_id"] == city)
        if category != "Todas" and _EVIDENCE_GROUPS[category] != chosen["group"]:
            _restore_filter("rec03a_category", "Todas", ["Todas"])
        return True, [chosen]
    category = st.selectbox("Disponibilidade de evidências", categories,
                            key="rec03a_category", on_change=_catalog_filter_changed,
                            args=("rec03a_category",))
    return True, [c for c in matching if category == "Todas" or
                  c["group"] == _EVIDENCE_GROUPS[category]]


def catalog_page(filtered, size=4):
    pages = max(1, (len(filtered) + size - 1) // size)
    _restore_widget("rec03a_page", "rec03a_page_shadow", 1,
                    lambda x: type(x) is int and 1 <= x <= pages)
    page = st.number_input("Página", min_value=1, max_value=pages, step=1,
                           key="rec03a_page", on_change=_remember,
                           args=("rec03a_page", "rec03a_page_shadow"))
    return filtered[(page-1)*size:page*size]


def _time_limit_changed(key):
    _remember(key, key+"_shadow")
    st.session_state["rec03a_page_shadow"] = 1
    st.session_state.pop("rec03a_page",None)


def _time_limit_widget(key, default, valid):
    _restore_widget(key,key+"_shadow",default,valid)
    return {"key":key,"on_change":_time_limit_changed,"args":(key,)}


def _time_limit_controls(result,names):
    ids=[d["id"] for d in result["destinations"]]
    with st.expander("Limite de deslocamento (opcional)",expanded=False):
        key="rec03a_time_limit_destination"
        widget=_time_limit_widget(key,None,lambda v:v in [None,*ids])
        # A changed option set can remount a selectbox. Explicitly seed
        # its value before mounting, including when the old widget value
        # equals the shadow, so a still-valid destination is retained.
        if st.session_state.get(key+"_options") != tuple(ids):
            st.session_state[key]=st.session_state[key+"_shadow"]
            st.session_state[key+"_options"]=tuple(ids)
        destination=st.selectbox("Destino com limite de tempo",[None,*ids],
            format_func=lambda d: names[d] if d is not None else "Sem limite",
            **widget)
        if destination is not None:
            st.number_input("Tempo máximo por sentido (min)",min_value=1,max_value=1440,step=1,
                **_time_limit_widget("rec03a_time_limit_minutes",180,
                                     lambda v:type(v) is int and 1<=v<=1440))
            st.radio("Sentidos considerados",("both","outbound"),
                format_func=lambda x:"Ida e retorno" if x=="both" else "Somente ida",
                horizontal=True,**_time_limit_widget("rec03a_time_limit_role","both",
                                                     lambda v:v in ("both","outbound")))
            st.caption("Nas sugestões, ocultamos apenas cidades que não atendem às referências. "
                       "As indeterminadas e o catálogo completo continuam disponíveis.")


def _active_time_limit(result,names,bases,projection_options):
    state=st.session_state
    destination=state.get("rec03a_time_limit_destination_shadow")
    if destination not in {d["id"] for d in result["destinations"]}:
        return None
    minutes=state.get("rec03a_time_limit_minutes_shadow",180)
    role=state.get("rec03a_time_limit_role_shadow","both")
    if type(minutes) is not int or not 1<=minutes<=1440 or role not in ("both","outbound"):
        st.info("Limite inválido; revise o filtro em Explorar alternativas. Seleção preservada.")
        return None
    both=role=="both"
    label=names[destination]+" · até "+format_minutes(minutes)+" por sentido · "+(
        "ida e retorno" if both else "somente ida")
    st.caption("Limite ativo: "+label+". Referências indicativas; não garantem duração ou disponibilidade em 2027.")
    if not bases:
        return {}
    try:
        from practical_trip_comparison_model import project_destination_time_limit
        return project_destination_time_limit(result,bases,destination,minutes,
                    include_return=both,projection_options=projection_options)
    except Exception:
        _LOG.exception("REC14A time limit unavailable")
        st.info("Filtro de deslocamento indisponível; sugestões e seleção manual preservadas.")
        return None


def _time_limit_label(row):
    if row["local"]:
        return "Limite: indeterminado · acesso local a verificar"
    parts=[]
    for role,label in (("outbound","Ida"),("inbound","Retorno")):
        d=row[role]
        if d is not None:
            outcome,reason=row["direction_outcomes"][role]
            value=format_minutes(d["minutes"]) if d["minutes"] is not None else "sem referência"
            parts.append(label+": "+value+(" ("+reason+")" if outcome=="unknown" else ""))
    status={"met":"Atende às referências","not_met":"Não atende às referências",
            "indeterminate":"Indeterminado"}[row["status"]]
    return "Limite: "+status+" · "+" · ".join(parts)


def _open_candidate_research():
    st.session_state["base04b_research_requested"]=True
    st.session_state["ux112_active_view"]="Minha comparação"
    st.session_state["ux112_active_view_shadow"]="Minha comparação"


def _close_candidate_research():
    for key in ("base04b_research_requested",
                "base04b_research_bases","base04b_sample_date","base04b_detail_destination"):
        st.session_state.pop(key,None)


def render_suggestions(*,plan,discovery=None,research=None):
    st.markdown(page_header(
        "Comparar cidades-base", "NOSSA EUROPA 2027 · EXPLORAR",
        "Encontre cidades para investigar a partir dos destinos que vocês escolheram.",
        tag="Pesquisa, não reserva",variant="compact",
    ),unsafe_allow_html=True)
    try:
        discovery=discovery if discovery is not None else build_exploration_discovery()
        wishes=st.session_state.get("ux502_interests",empty_interests())
        interests=from_state(st.session_state,discovery)
        if interests.unmatched:
            st.warning("Destinos do roteiro sem correspondência na pesquisa: "+", ".join(interests.unmatched))
        active=[x for x in comparison_items(interests,discovery)
                if x["priority"]!="discarded"]
        names={x["id"]:x["name"] for x in discovery["destinations"]}
        checked=reconcile_session_scope(st.session_state,interests,discovery)
        if checked["state"]=="no_destinations":
            _invalidate_discovery_widgets()
            st.info("Nenhum destino ativo. Adicione lugares ou revise as prioridades em Minha lista.")
            st.button("Abrir minha lista",key="rec03a_back_wishlist",
                      on_click=_go,args=("wishlist",))
            return
        if checked["state"]!="ready" or st.session_state.get("rec03a_edit_scope"):
            _invalidate_discovery_widgets()
            _render_scope(interests,discovery,active,names,checked)
            return
        from base04d_evaluation_model import evaluation_catalog, evaluation_projection_options
        from rec06_base_research_model import current_projection_options
        # Explicit fixtures and historical views keep their injected universe.
        unified_evaluation = research is None
        base_research = load_research(include_candidates=True) if research is None else research
        research = evaluation_catalog(base_research) if unified_evaluation else base_research
        projection_options = (evaluation_projection_options(current_projection_options())
                              if unified_evaluation else current_projection_options())
        result=recommend_bases(interests,checked["scope"],
                               discovery=discovery,research=research,
                               projection_options=projection_options)
        cities={x["id"]:x for x in research["cities"]}
    except ImportError:
        _LOG.exception("REC03A incompatible module version")
        st.error("A pesquisa está temporariamente indisponível. "
                 "Seus destinos e roteiro permanecem intactos.")
        return
    except Exception:
        _LOG.exception("REC03A analysis failed")
        st.error("Não foi possível carregar a análise. Suas escolhas permanecem intactas.")
        st.button("Tentar novamente",key="rec03a_retry")
        return

    # Only expose distinct research modes once their shared prerequisite is
    # satisfied. The shadow remains untouched while editing the scope.
    modes=("Explorar alternativas","Minha comparação")
    view=st.segmented_control("Área da pesquisa",list(modes),
                              **navigation_widget_state("ux112_active_view", modes)) or st.session_state["ux112_active_view_shadow"]

    # The confirmed scope is summarized in both modes. Editing stays
    # immediately available without a full gallery-sized scope panel.
    scope_container=st.expander(f'Destinos da comparação · {len(result["destinations"])} selecionados · '
                    f'{sum(d["priority"]=="must_visit" for d in result["destinations"])} imperdíveis',expanded=False)
    with scope_container:
        st.markdown(section_heading(
            "SEUS DESTINOS", f'Temporada europeia · {len(result["destinations"])} destinos',
            "Este conjunto foi confirmado para pesquisa, não para o roteiro oficial.",
            variant="compact",
        ),unsafe_allow_html=True)
        from ux99_base_cards_presentation import scope_chips
        st.markdown(scope_chips([x["id"] for x in result["destinations"]],names),
                    unsafe_allow_html=True)
    with st.container(key="ux151_scope_actions",gap="small"):
        a,b=st.columns(2,gap="small")
        a.button("Editar destinos",key="rec03a_edit",on_click=_edit,width="stretch")
        b.button("Minha lista",key="rec03a_back_wishlist",
                 on_click=_go,args=("wishlist",),width="stretch")
    # The qualification limits must remain visible even when the scope is closed.
    with st.container(key="ux137d_comparison_caveat"):
        st.caption("Os dados mostram mínimos de ida pesquisados. "
                   "Retorno, última milha, horários e custos de 2027 não confirmados.")
    # Keep consequential evidence warnings visible even with scope closed.
    if result["state"]=="insufficient_evidence":
        st.info("Ainda não há referências suficientes para uma comparação conclusiva.")
    elif result["state"]=="partial_evidence":
        st.info("As evidências são parciais. Não há grupo completo equivalente.")
    if result["has_local_only"]:
        st.caption("Destinos locais têm acesso urbano ainda não confirmado.")

    options=[c["base_id"] for c in result["candidates"]]
    by_id={c["base_id"]:c for c in result["candidates"]}
    from rec03b_handoff_ui import selected_card_bases, render_selection_toolbar, render_planning_handoff
    selected=selected_card_bases(st.session_state,options)
    from rec03b_handoffs import reconcile_comparison_selection
    reconcile_comparison_selection(st.session_state,selected)
    if view=="Explorar alternativas":
        st.caption("Compare até cinco cidades; a base oficial só muda após uma confirmação explícita.")
    if view=="Explorar alternativas":
        st.markdown(section_heading(
            "EXPLORAR ALTERNATIVAS", "Cidades-base para investigar",
            "Escolha manualmente as cidades que quer comparar. Nenhuma sugestão é adicionada automaticamente.",
            variant="compact",
        ),unsafe_allow_html=True)
        render_selection_toolbar(options,cities,navigation="explore")
        if not unified_evaluation:
            st.button("Comparar novas candidatas da Alsácia",key="base04b_open_research",
                      on_click=_open_candidate_research,help="Consulta logística de pesquisa, sem seleção oficial ou custos.")
        from rec13a_discovery_model import project_discovery, research_summary, GAP_LABELS, GROUPS, VISIBLE_GROUPS
        potential = project_discovery(result)
        _time_limit_controls(result,names)
        time_limits = _active_time_limit(result,names,options,projection_options)
        if time_limits is not None:
            st.caption("Todas as bases · "+" · ".join(f"{sum(r['status']==status for r in time_limits.values())} {label}"
                for status,label in (("met","atendem"),("not_met","não atendem"),
                                     ("indeterminate","indeterminadas"))))
        browsing, filtered = render_catalog_filters(result["candidates"], cities)
        if browsing:
            _invalidate_discovery_widgets()
            st.markdown("#### Catálogo de cidades-base")
            st.caption(f"{len(filtered)} de {len(result['candidates'])} cidades-base encontradas. Não é uma classificação das melhores bases.")
            if filtered:
                visible = catalog_page(filtered)
                with st.container(key="ux99_base_gallery_all"):
                    for offset in range(0,len(visible),2):
                        columns=st.columns(2,gap="medium")
                        for column,candidate in zip(columns,visible[offset:offset+2]):
                            with column:
                                _card(candidate,result,names,cities,plan["base_city"],options,
                                      potential["by_base"][candidate["base_id"]],
                                      time_limit=(time_limits or {}).get(candidate["base_id"]))
            else:
                st.info("Nenhuma cidade corresponde aos filtros.")
        else:
            sections = potential["groups"]
            st.markdown("#### Sugestões automáticas para seus destinos")
            st.caption("Potencial observado e cobertura são dimensões distintas. Um imperdível sem pesquisa gera uma prioridade, não uma exclusão.")
            with st.expander("Como as sugestões são escolhidas?"):
                st.write("O grupo completo exige os mesmos trajetos e destinos locais. O mínimo ponderado em comum é apenas evidência complementar; vitórias e empates parciais não qualificam uma cidade isoladamente.")
                st.write("Recomendadas: qualificação documental REC10 e cobertura completa. Fortes candidatas: pelo menos 80% de cobertura utilizável simples e proximidade favorável nos trajetos avaliados, com lacunas. Promissoras: pelo menos 50% e sinais favoráveis. A cobertura ponderada continua visível; um imperdível pendente não veta a descoberta.")
                st.write("Alternativas: cobertura de pelo menos 80%, ou pelo menos 50% e possibilidade teórica de atingir o limiar de proximidade ao resolver lacunas. O teto não estima tempos ausentes. Uma maioria de trajetos conhecidos acima de 3h no escopo inteiro indica baixa compatibilidade observada.")
                st.write("Proximidade: destinos locais e idas até 120 min contribuem integralmente; entre 120 e 180 min, a contribuição diminui linearmente até zero. Lacunas não contribuem e referências disputadas não qualificam proximidade.")
                st.caption("Não avalia preços de passagens, moradia, custo de vida ou trabalho remoto como pontuação. Consulte a ficha e Minha comparação; retorno, frequência e 2027 não estão confirmados.")
            remaining = sum(len(sections[k]) for k in ("insufficient","low"))
            st.caption(" · ".join(f"{len(sections[k])} {label}" for k,label in (
                ("recommended","recomendadas"), ("strong","fortes candidatas"),
                ("promising","promissoras"), ("alternative","alternativas")))
                + f" · {remaining} outras no catálogo.")
            if potential["recovered_ids"]:
                st.caption(f'{len(potential["recovered_ids"])} cidade(s) adicionais para investigar em relação à qualificação documental anterior.')
            if not sections["recommended"]:
                st.info("Ainda não temos evidências suficientes para recomendar uma cidade-base com confiança. Consulte as candidatas disponíveis ou Todas as cidades.")
            display_groups = VISIBLE_GROUPS
            display_potential = potential
            if unified_evaluation:
                # Include newly evaluated profiles in their actual groups,
                # not in a parallel gallery or as artificial recommendations.
                sections = {**sections, **{
                    group: [base for base in sections[group]
                            if cities[base].get("base04b_research_only")]
                    for group in ("insufficient", "low")}}
                display_groups = (*VISIBLE_GROUPS, "insufficient", "low")
                display_potential = {**potential, "groups": sections}
                for group in ("insufficient", "low"):
                    if sections[group]:
                        st.caption(GROUPS[group] + " · candidatas: " +
                                   ", ".join(cities[b]["name"] for b in sections[group]) +
                                   ". Use o filtro por potencial para selecioná-las.")
            available_groups = ["all", *[g for g in display_groups if sections[g]]]
            group_filter = _discovery_selectbox(
                "Filtrar sugestões por potencial", "rec03a_discovery_group", available_groups,
                lambda g: "Todos os grupos" if g == "all" else f"{GROUPS[g]} ({len(sections[g])})")
            groups = display_groups if group_filter == "all" else (group_filter,)
            research = research_summary(display_potential, groups)
            gaps_by_dest = {r["destination_id"]: r for r in research["rows"]}
            options_dest = ["all", *gaps_by_dest]
            with st.container(key="rec13a_research_summary",gap="small"):
                st.caption(f'{research["pair_count"]} lacuna(s) direcionada(s) de ida nas categorias escolhidas. Não inclui retornos nem autoriza nova coleta.')
                destination_filter = _discovery_selectbox(
                    "Investigar lacunas por destino", "rec03a_discovery_destination", options_dest,
                    lambda d: "Todos os destinos" if d == "all" else
                        f'{names.get(d,d)} ({gaps_by_dest[d]["pair_count"]} cidades)')
                if destination_filter != "all":
                    st.caption("Filtro de lacunas ativo: "+names.get(destination_filter,destination_filter)+". Selecione Todos os destinos para limpar.")
                with st.expander("Onde aprofundar a pesquisa? · detalhes"):
                    for item in research["rows"][:3]:
                        dest = item["destination_id"]
                        reasons = ", ".join(f"{GAP_LABELS[k]}: {v}" for k,v in item["reason_counts"].items())
                        st.caption(f'{names.get(dest,dest)} · {item["pair_count"]} cidade(s) · {item["strong_pair_count"]} forte(s) · {item["mandatory_pair_count"]} imperdível(is) · {reasons}')
            matching = ({p["base_id"] for p in gaps_by_dest[destination_filter]["pairs"]}
                        if destination_filter in gaps_by_dest else None)
            ordered = [base for group in groups for base in sections[group]
                       if matching is None or base in matching]
            if time_limits is not None:
                before=len(ordered)
                ordered=[base for base in ordered if time_limits[base]["status"]!="not_met"]
                st.caption(f"{before-len(ordered)} cidade(s) ocultadas neste recorte pelo limite ativo; "
                           "consulte Todas as cidades para selecioná-las manualmente.")
            st.caption(f"{len(ordered)} cidade(s) neste recorte.")
            if not ordered:
                st.info("Nenhuma candidata neste recorte. Todas as cidades continuam disponíveis no catálogo.")
            visible = catalog_page(ordered) if ordered else []
            for group in groups:
                ids = [base for base in visible if base in sections[group]]
                if ids:
                    st.markdown("##### "+GROUPS[group])
                    with st.container(key="ux99_base_gallery_"+group):
                        for offset in range(0,len(ids),2):
                            columns=st.columns(2,gap="medium")
                            for column,base in zip(columns,ids[offset:offset+2]):
                                with column:
                                    _card(by_id[base],result,names,cities,plan["base_city"],options,
                                          potential["by_base"][base],
                                          time_limit=(time_limits or {}).get(base))
            if remaining:
                st.caption("Potencial indeterminado ou baixa compatibilidade observada: consulte Todas as cidades. A seleção manual permanece disponível.")
        from rec12c_grouped_outings_ui import render_grouped_outing_preview
        render_grouped_outing_preview(result, names, selected)
    else:
        _invalidate_discovery_widgets()
        if unified_evaluation and st.session_state.get("base04b_research_requested") is True:
            # A previous session's opt-in view must not hide the main comparison.
            _close_candidate_research()
        if not unified_evaluation and st.session_state.get("base04b_research_requested") is True:
            from base04b_research_comparison_ui import render_candidate_research
            selected=selected_card_bases(st.session_state,options)
            render_candidate_research(interests,checked["scope"],discovery=discovery,research=research,selected=selected)
            st.button("Fechar consulta de novas candidatas",key="base04b_close_research",on_click=_close_candidate_research)
            return
        st.markdown("#### Comparar minhas cidades")
        from fin22_sensitivity_ui import render_sensitivity
        render_sensitivity(checked["scope"]["destination_ids"], base_research, plan,
                           recommendation=result, projection_options=projection_options)
        render_selection_toolbar(options,cities,navigation="compare")
        selected=selected_card_bases(st.session_state,options)
        time_limits = _active_time_limit(result,names,selected,projection_options)
        if time_limits is not None:
            for base,row in time_limits.items():
                st.caption(cities[base]["name"]+" · "+_time_limit_label(row))
        review_slot=None
        if 2<=len(selected)<=5:
            from ux87_inline_base_comparison_ui import render_inline_comparison
            review_slot=render_inline_comparison(interests,checked["scope"],selected,
                                     discovery=discovery,research=research,recommendation=result)
        elif len(selected)>5:
            st.warning("Seleção anterior acima do limite de cinco cidades. "
                       "Remova as excedentes sem perder suas escolhas restantes.")
        elif len(selected)==1:
            st.info("Uma cidade selecionada. Explore e adicione outra para comparar.")
        else:
            st.info("Selecione de duas a cinco cidades na aba Explorar alternativas.")
        from trip_plan_model import BASES
        eligible=[base for base in selected if base in BASES and base!=plan["base_city"]]
        unsupported=[base for base in selected if base not in BASES]
        area=st.session_state.get("ux135_area") or st.session_state.get("ux135_area_shadow")
        compact=review_slot is not None and area=="Resumo"
        if compact:
            with review_slot:
                st.markdown("#### Continuar planejamento")
                with st.container(key="ux136e_actions"):
                    review_target,planning_target=st.columns(2,gap="small")
        else:
            review_target=review_slot if review_slot is not None else st.container()
        with review_target:
            st.markdown("**Revisar cidade-base**" if compact else "#### Próxima ação · revisar a cidade-base")
            if eligible and len(selected)<=5:
                preferred=st.selectbox(
                    "Cidade-base para revisão oficial",eligible,
                    format_func=lambda base:cities[base]["name"],
                    key="ux114_preferred_base")
                st.button("Revisar esta cidade-base no meu plano",
                          key="ux114_open_review",type="primary",
                          on_click=_open_base_review,
                          args=(preferred,tuple(checked["scope"]["destination_ids"])),
                          **({"width":"stretch"} if compact else {}))
                st.caption("Abre a revisão existente. Nada muda até você confirmar "
                           "explicitamente a alteração e salvar o roteiro.")
            elif 2<=len(selected)<=5:
                st.info("Nenhuma das alternativas selecionadas pode substituir a base "
                        "oficial atual. Continue investigando ou adicione uma base elegível.")
            if unsupported:
                st.caption("Somente pesquisa · sem integração ao roteiro nesta versão do app (não é avaliação logística): "+
                           ", ".join(cities[base]["name"] for base in unsupported)+".")
        if compact:
            with planning_target:
                st.markdown("**Organizar meus destinos**")
                render_planning_handoff(plan,interests=wishes,discovery=discovery,research=research,
                                        button_type="secondary" if eligible else "primary",compact=True)
        else:
            st.divider()
            st.markdown("#### Próximo passo")
            render_planning_handoff(plan,interests=wishes,
                                    discovery=discovery,research=research)



def render_recommendation_activity(*,plan,discovery=None,research=None):
    """One public comparison; historical intents are migrated before rendering."""
    render_suggestions(plan=plan,discovery=discovery,research=research)
    st.session_state[ACTIVITY]=SUGGESTED
    return SUGGESTED
