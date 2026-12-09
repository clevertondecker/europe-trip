"""UX113: non-redundant housing, daily-life and pilot context for UX87 selection.

The canonical UX87 matrix already owns travel-time evidence. This panel adds
only researched dimensions that are not in the matrix; missing values remain
unknown and no research-only city is silently promoted into the official plan.
"""
from __future__ import annotations

import logging
from html import escape

import streamlit as st

from base_research_expanded_model import observed_housing
from city_research_round2 import load_round2, dining_references, dining_reference_label, dinner_menu_range_label, coworking_alternatives


_LOG = logging.getLogger(__name__)


PILOT_BASES = frozenset({"mulhouse", "strasbourg", "freiburg"})


def coworking_night_status(coworking: dict | None) -> str:
    """Three-valued 2026 observation, NEVER a promise of access in 2027."""
    if not coworking:
        return "Não pesquisado"
    observed=coworking.get("late_work_compatible")
    if observed is True:
        return "Compatibilidade observada em 2026 · confirmar acesso em 2027"
    if observed is False:
        return "Horário publicado não cobre todo o turno · verificar condições"
    return "Compatibilidade ainda não confirmada"


def project_comparison_panorama(projection: dict, research: dict, round2: dict) -> dict:
    """Project the SAME selected cities without inventing cost or viability.

    Historical offers are heterogeneous rental advertisements, not verified
    comparable furnished 2027 stays. Residential €/m² is a separate indicator.
    """
    cities = {city["id"]: city for city in research["cities"]}
    costs = {city["id"]: city for city in round2["cities"]}
    dining = dining_references(round2)
    bases = projection["base_ids"]
    total = len(projection["destinations"])
    logistics, living, routine, sources, housing_sources = [], [], [], [], []
    for base in bases:
        city = cities[base]
        evidence = projection["counts"][base]
        timed = evidence.get("historical", 0) + evidence.get("reference_only", 0)
        # Retained for backward-compatible research projections; intentionally
        # NOT rendered as a second logistics table beside the UX97 matrix.
        logistics.append({
            "Cidade-base": city["name"],
            "Idas com tempo documentado": f"{timed}/{total}",
            "Acesso local a verificar": evidence.get("local", 0),
            "Sem tempo pesquisado": evidence.get("no_time", 0),
            "Retorno e última milha": "Não validados",
        })
        housing = observed_housing(city)
        for offer in city["housing_offers"]:
            housing_sources.append((
                city["name"] + " · anúncio histórico " + str(offer["listing_ref"]),
                offer["catalogue_url"],
            ))
        specific = costs.get(base)
        coworking = specific["coworking"] if specific else None
        living.append({
            "Cidade-base": city["name"],
            "Amostra de anúncios (2026)": housing["count"],
            "Mínimo observado (€ / mês)": housing["minimum_eur_month"],
            "Mediana observada (€ / mês)": housing["median_eur_month"],
            "Máximo observado (€ / mês)": housing["maximum_eur_month"],
            "Anúncios para dois adultos": housing["two_adult_listings_documented"],
            "Aluguel residencial (€/m²/mês)": (
                specific["residential_rent_eur_sqm_month"] if specific else None
            ),
            "Jantar para dois (€)": (
                dining[base]["amount_eur_two"] if base in dining else None
            ),
            "Qualidade da referência de alimentação": dining_reference_label(dining.get(base)),
            "Opções qualificadas (€ por casal; perfis variados)": dinner_menu_range_label(dining.get(base)),
        })
        routine.append({
            "Cidade-base": city["name"],
            "Coworking pesquisado": coworking["name"] if coworking else None,
            "Preço de referência (€)": coworking["price_eur"] if coworking else None,
            "Modalidade": coworking["price_basis"] if coworking else None,
            "Horário publicado": coworking["schedule"] if coworking else None,
            "Expediente noturno (ref. 2026)": coworking_night_status(coworking),
            "Ressalva sobre acesso": coworking["note"] if coworking else None,
        })
        if base in dining:
            if dining[base]["source_url"]:
                sources.append((city["name"] + " · alimentação",
                                dining[base]["source_url"]))
            sources.extend((city["name"] + " · " + m["name"], m["source_url"])
                           for m in dining[base].get("direct_dinner_menus", []))
        if coworking:
            sources.append((city["name"] + " · coworking",
                            coworking["source_url"]))
    return {
        "base_ids": list(bases),
        "logistics": logistics,
        "living": living,
        "routine": routine,
        "living_sources": sources,
        "housing_sources": housing_sources,
        "residential_source": round2["common_sources"][0]["url"],
        "pilot_bases": [base for base in bases if base in PILOT_BASES],
        "covered_living_count": sum(base in costs for base in bases),
        "comparison_has_full_trip_logistics": False,
        "cost_of_stay_2027_quoted": False,
        "selected_base_for_itinerary": None,
    }


def _pilot_context(projection: dict, research: dict, pilot: list[str]) -> None:
    """Only expose pilot observations overlapping the user's actual destinations."""
    from dq21_decision_model import decision_research

    names = {city["id"]: city["name"] for city in research["cities"]}
    with st.expander("Pesquisa histórica do piloto · detalhes opcionais", expanded=False):
        st.caption("Estudo independente de Mulhouse, Strasbourg e Freiburg. "
                   "Apenas destinos em comum com a sua seleção aparecem aqui; "
                   "nenhum horário, retorno ou aeroporto é uma reserva para 2027.")
        data = decision_research(pilot)
        if data["status"] != "available":
            st.info("Pacote piloto adicional indisponível; a comparação principal permanece válida.")
            return
        selected_destinations = {d["id"] for d in projection["destinations"]}
        matched = [r for r in data["routes"] if r["destination_id"] in selected_destinations]
        if not matched:
            st.info("O piloto não pesquisou os destinos deste escopo. "
                    "Não usamos tempos de outras viagens como evidência pessoal.")
        else:
            rows = []
            names_dest = {d["id"]: d["name"] for d in projection["destinations"]}
            for item in matched:
                rows.append({
                    "Cidade-base": names[item["base_id"]],
                    "Destino do seu escopo": names_dest[item["destination_id"]],
                    "Mínimo histórico (min)": item.get("minimum_rail_minutes_2026"),
                    "Volta em 2027": "Não validada",
                })
            st.dataframe(rows, hide_index=True, width="stretch")
            st.caption("Observações históricas, sem confirmação de estações, frequência, "
                       "retornos, última milha ou disponibilidade em 2027.")
        if st.checkbox("Consultar aeroportos e vida urbana · pesquisa geral",
                       key="ux113_pilot_general"):
            st.caption("Estas informações descrevem as cidades pesquisadas em 2026; "
                       "não pertencem necessariamente aos destinos do seu escopo.")
            for record in data["airports"]:
                options=record.get("airport_options",[])
                names_airport=list(dict.fromkeys(
                    str(a.get("airport_code")) for a in options if a.get("airport_code")
                ))
                st.markdown("**"+names[record["base_id"]]+"** · aeroportos investigados: "+
                            (", ".join(names_airport) or "sem pesquisa"))
                st.caption("Acesso completo porta a porta, conexões aéreas e tarifas "
                           "do casal para 2027 não verificados.")
            for record in data["urban"]:
                st.markdown("**"+names[record["city_id"]]+"** · rotina e mobilidade")
                link=record.get("late_transit_service")
                if isinstance(link,str) and link.startswith("https://"):
                    st.link_button("Referência de transporte urbano · "+
                                   names[record["city_id"]],link)
                st.caption("Internet do imóvel, segurança na vizinhança, "
                           "horário do coworking para o seu contrato e última milha "
                           "exigem confirmação individual.")
            st.caption("Hipóteses de fins de semana e roteiro combinado belga "
                       "permanecem no estudo histórico DQ20/DQ21 da área de "
                       "cidades favoritas; não são passeios confirmados de 2027.")


def _render_logistics_fallback(projection):
    """Keep qualified logistics visible if the economic domain is unavailable."""
    from recommendation_metrics import comparison_time_eligible
    st.markdown("#### Resumo logístico · custos indisponíveis")
    bases=projection["base_ids"]
    names=projection["names"]
    destinations=projection["destinations"]
    cells=projection["cells"]
    common=projection["common_timed_destination_ids"]
    rows=[]
    for base in bases:
        qualified=[d for d in destinations if comparison_time_eligible(cells[base,d["id"]])]
        local=[d for d in destinations if cells[base,d["id"]]["category"]=="local"]
        pending=[d["name"] for d in destinations if d["priority"]=="must_visit"
                 and not comparison_time_eligible(cells[base,d["id"]])]
        rows.append({"Cidade-base":names[base],
                     "Idas qualificadas":f"{len(qualified)}/{len(destinations)}",
                     "Até 1h (ida)":sum(cells[base,d["id"]]["display_min"]<=60 for d in qualified),
                     "Locais (acesso a verificar)":len(local),
                     "Imperdíveis a confirmar":", ".join(pending) or "Nenhum"})
    st.dataframe(rows,hide_index=True,width="stretch")
    st.caption(f"{len(common)} de {len(destinations)} destinos têm idas qualificadas em todas as bases. "
               "Mínimos de ida não comprovam retorno, última milha ou viabilidade em 2027. "
               "Consulte Logística para comparar as fontes; sem conclusão financeira ou ranking.")


def _render_summary(projection,research,plan,recommendation,practical):
    from rec09_base_fit_ui import render_decision_summary
    economic=preview=origins=decision=round2=samples=None
    try:
        round2=load_round2()
    except (KeyError,ValueError,TypeError,OSError,ImportError):
        _LOG.exception("UX136BC routine context unavailable")
    try:
        from rec08_economic_comparison_ui import project_comparison_economics
        economic=project_comparison_economics(projection,research,plan)
    except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
        _LOG.exception("UX136BC economic projection unavailable")
        st.info("Comparação econômica indisponível; indicadores logísticos preservados.")
    if economic is not None:
        try:
            from rec08_economic_comparison_ui import preview_stay_scenarios
            from rec08_economic_comparison_model import scenario_housing_options,housing_sample_sensitivity
            options=scenario_housing_options(economic)
            samples=housing_sample_sensitivity(options)
            preview,origins=preview_stay_scenarios(economic,plan,with_origins=True,options=options)
        except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
            st.warning("Prévia financeira inválida ou indisponível. Revise as premissas em Custos.")
        if recommendation is not None and round2 is not None:
            state=st.session_state
            hypotheses=None
            try:
                from rec08_economic_comparison_ui import _context
                from rec08_economic_comparison_model import planning_entries,compare_explicit_hypotheses
                context=_context(economic)
                if state.get("rec08_hypotheses_context")==context and (state.get("rec08_hypotheses") or state.get("rec08_common_grocery")):
                    hypotheses=compare_explicit_hypotheses(economic,planning_entries(
                        economic,state.get("rec08_hypotheses",{}),state.get("rec08_common_grocery")))
            except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
                st.warning("Hipóteses exploratórias REC08 inválidas; revise em Custos.")
            try:
                from rec09_base_fit_model import compose_base_decision
                from ux105_base_city_context import context_for_base
                decision=compose_base_decision(recommendation,economic,round2,hypotheses=hypotheses,
                    local_context={b:context_for_base(b) or {} for b in economic["base_ids"]})
            except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
                _LOG.exception("UX136BC REC09 details unavailable")
                st.caption("Detalhes legados REC09 indisponíveis; síntese preservada.")
    basket=economic["basket"] if economic else None
    if basket is None:
        try:
            from rec08_economic_comparison_model import comparison_basket
            basket=comparison_basket([d["id"] for d in projection["destinations"]],plan)
        except (KeyError,ValueError,TypeError,AttributeError,ImportError):
            pass
    render_decision_summary(projection,practical=practical,preview=preview,origins=origins,decision=decision,
        basket=basket,samples=samples,
        coworking={c["id"]:c.get("coworking") for c in round2["cities"]} if round2 is not None else None)


def routine_cards_html(rows: list[dict]) -> str:
    """Render the same documentary rows without requiring sideways scrolling."""
    cards = []
    for row in rows:
        fields = "".join(
            f"<div><dt>{escape(str(key))}</dt><dd>{escape(str(value if value is not None else 'Pendente'))}</dd></div>"
            for key, value in row.items() if key != "Cidade-base"
        )
        cards.append(
            f'<article class="ux137c-routine-card"><h3>{escape(str(row["Cidade-base"]))}</h3>'
            f'<dl>{fields}</dl></article>'
        )
    return '<div class="ux137c-routine">' + "".join(cards) + "</div>"


def render_comparison_panorama(projection: dict, research: dict, *, recommendation=None, area="Resumo", practical=None) -> None:
    """One active comparison area; each domain can fail independently."""
    plan=st.session_state.get("advisor_plan")
    if area=="Resumo":
        _render_summary(projection,research,plan,recommendation,practical)
        return
    if area=="Rotina":
        try:
            round2=load_round2()
            panorama=project_comparison_panorama(projection,research,round2)
        except (KeyError,ValueError,TypeError,OSError,ImportError):
            _LOG.exception("UX135 routine unavailable")
            st.info("Pesquisa de rotina indisponível.")
            return
        st.markdown("#### Trabalho remoto e rotina")
        st.markdown(routine_cards_html(panorama["routine"]),unsafe_allow_html=True)
        st.caption("Coworking e horários são referências dos provedores. Internet no imóvel, acesso ao turno noturno e condições para 2027 não confirmados.")
        with st.expander("Fontes dos horários e coworkings",expanded=False):
            for label,url in panorama["living_sources"]:
                if label.endswith(" · coworking"):
                    st.link_button(label,url)
        alternatives = [(base, row) for base in projection["base_ids"]
                        for row in coworking_alternatives(round2, base)]
        if alternatives:
            with st.expander("Outras opções de coworking pesquisadas", expanded=False):
                for base, row in alternatives:
                    tax = "sem IVA" if row["price_basis"] == "per_person_month_excluding_vat" else "IVA não aplicável"
                    st.write(f'{projection["names"][base]} · {row["name"]} · €{row["price_eur"]:g}/pessoa/mês ({tax})')
                    st.caption(row["schedule"]+" · "+coworking_night_status(row)+" · "+row["note"])
                    st.link_button("Fonte do provedor", row["source_url"])
                st.caption("Referências publicadas, não cotação de dois postos nem disponibilidade em 2027.")
        # Housing/internet details belong here; a failure must not hide the
        # independent coworking panel. No financial editor is mounted.
        try:
            from rec08_economic_comparison_ui import project_comparison_economics
            from rec09_base_fit_model import stay_work_evidence
            from rec09_base_fit_ui import render_work_details
            economic=project_comparison_economics(projection,research,plan)
            with st.expander("Condições dos imóveis para trabalho remoto",expanded=False):
                for base in economic["base_ids"]:
                    row=economic["cities"][base]
                    render_work_details(row["name"],stay_work_evidence(row,None))
                st.caption("Internet anunciada não comprova conexão estável nem dois postos de trabalho.")
        except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
            # Routine remains independently usable.
            st.caption("Detalhes de imóveis indisponíveis; referências de coworking acima permanecem válidas.")
        return
    # Arrival/return evidence is independent of interurban economics.
    if area=="Logística":
        try:
            from log02b3_connectivity_ui import render_comparison_access
            render_comparison_access(projection["base_ids"],projection["names"],plan,compact=True)
        except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
            _LOG.exception("LOG02B3 arrival and return unavailable")
            st.info("Pesquisa de chegada e retorno indisponível; a matriz de destinos permanece válida.")
    economic=None
    try:
        from rec08_economic_comparison_ui import project_comparison_economics
        economic=project_comparison_economics(projection,research,plan)
        if area=="Logística":
            from log01d_fare_planning_ui import render_fare_planning
            render_fare_planning(economic,compact=True)
            return
        if area=="Custos":
            from rec08_economic_comparison_ui import render_from_comparison
            render_from_comparison(projection,research,plan,result=economic,include_fares=False)
    except (KeyError,ValueError,TypeError,AttributeError,OSError,ImportError):
        _LOG.exception("UX135 economic or decision projection unavailable")
        st.info("Comparação econômica indisponível; referências de pesquisa preservadas.")
        if area=="Resumo":
            _render_logistics_fallback(projection)
        if area!="Custos":
            return

    # Cost sources and older observations remain available only in Custos.
    if area=="Custos":
        try:
            panorama=project_comparison_panorama(projection,research,load_round2())
        except (KeyError,ValueError,TypeError,OSError,ImportError):
            _LOG.exception("UX135 documentary panorama unavailable")
            st.info("Indicadores históricos indisponíveis.")
            return
        with st.expander("Indicadores locais e amostras históricas",expanded=False):
            st.dataframe(panorama["living"],hide_index=True,width="stretch")
            st.caption("Amostras heterogêneas; não equivalem a hospedagem mobiliada para duas pessoas.")
        with st.expander("Fontes e limitações de custos",expanded=False):
            st.link_button("Indicador de aluguel residencial (2026)",panorama["residential_source"])
            for label,url in panorama["living_sources"]:
                if not label.endswith(" · coworking"):
                    st.link_button(label,url)
            if st.checkbox("Ver anúncios históricos consultados",key="ux113_housing_sources"):
                for label,url in panorama["housing_sources"]:
                    st.link_button(label,url)
                st.caption("Anúncios observados em 2026; disponibilidade em 2027 não confirmada.")
            st.caption("Indicadores residenciais, jantar e anúncios usam metodologias distintas; não some como orçamento real.")
        if len(panorama["pilot_bases"])>=2:
            _pilot_context(projection,research,panorama["pilot_bases"])
