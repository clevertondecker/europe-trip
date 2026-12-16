"""UX87 — read-only same-page evidence comparison for confirmed REC03A scope.

Uses canonical UX503 and ROUTES7 projections; CHOICE remains the only
comparison selection. No timetable, fare, score or official-plan mutations.
"""
from __future__ import annotations

from collections import Counter
import logging

import streamlit as st

from recommendation_scope_model import reconcile_scope
from recommendation_metrics import comparison_time_eligible
from routes7_comparison_projection import format_minutes

_LOG = logging.getLogger(__name__)


def decorate_comparison(raw, **options):
    # Resolve the canonical callable at use time, not a retained facade alias.
    from rail_reference_projection_model import decorate_comparison as project
    return project(raw, **options)
from ux503_destination_base_comparison_model import compare_wishlist_bases
from ux_shared_ui_presentation import section_heading

CATEGORIES = ("historical", "reference_only", "local", "no_time")
TIMED = ("historical", "reference_only")
LABELS = {
    "historical": "Dados históricos de ida",
    "reference_only": "Referências indicativas de ida",
    "local": "Acesso local a verificar",
    "no_time": "Sem tempo pesquisado",
}


def project_inline_comparison(interests, scope, base_ids, *, discovery, research,
                              rail=None, exploration=None, references=None,
                              gap_overlay=None, rec06_overlay=None):
    """Project selected bases against exactly the confirmed, current scope.

    The optional evidence arguments are injection seams for deterministic tests;
    production calls rely on the existing UX503/ROUTES7 sources and precedence.
    """
    checked = reconcile_scope(interests, scope, discovery)
    if checked["state"] != "ready" or checked["scope"] != scope:
        raise ValueError("O escopo mudou. Revise os destinos antes de comparar.")
    if (not isinstance(base_ids, list) or not 2 <= len(base_ids) <= 5
            or any(not isinstance(x, str) for x in base_ids)
            or len(base_ids) != len(set(base_ids))):
        raise ValueError("Selecione de duas a cinco cidades-base distintas.")
    raw = compare_wishlist_bases(
        interests, base_ids, discovery=discovery, research=research, rail=rail,
        exploration=exploration, visible_destination_ids=list(scope["destination_ids"]),
    )
    params = {}
    if references is not None:
        params["references"] = references
    if gap_overlay is not None:
        params["gap_overlay"] = gap_overlay
    display = decorate_comparison(raw, rec06_overlay=rec06_overlay, **params)
    cells = display["cells"]
    names = {s["base_id"]: s["base_name"] for s in raw["summaries"]}
    destinations = raw["destinations"]
    expected = {(base, d["id"]) for base in base_ids for d in destinations}
    if set(cells) != expected:
        raise ValueError("Matriz incompleta ou com destinos além do escopo.")
    counts, missing_must, table = {}, {}, []
    for base in base_ids:
        categories = [cells[(base, d["id"])]["category"] for d in destinations]
        if any(c not in CATEGORIES for c in categories):
            raise ValueError("Categoria de evidência desconhecida.")
        counts[base] = dict(Counter(categories))
        missing_must[base] = [d["name"] for d in destinations
                              if d["priority"] == "must_visit"
                              and (cells[(base, d["id"])]["category"] == "no_time"
                                   or cells[(base, d["id"])].get("status") == "crosscheck_pending")]
    common = [d["id"] for d in destinations if all(
        comparison_time_eligible(cells[(base, d["id"])]) for base in base_ids)]
    for d in destinations:
        row = {"Destino": d["name"] + " · " + d["priority_label"]}
        for base in base_ids:
            cell = cells[(base, d["id"])]
            category = cell["category"]
            minutes = cell.get("display_min")
            if category in TIMED:
                if type(minutes) is not int or minutes <= 0:
                    raise ValueError("Tempo pesquisado inconsistente.")
                value = format_minutes(minutes)
                # Preserve the canonical evidence qualifier (including source
                # conflicts and station ambiguity) instead of flattening it.
                label = cell.get("label") or (
                    value + " · dado histórico" if category == "historical"
                    else "~" + value + " · referência indicativa"
                )
            else:
                if minutes is not None:
                    raise ValueError("Categoria sem tempo não pode ter minutos.")
                label = ("Acesso local a verificar" if category == "local"
                         else cell.get("label", "Sem tempo pesquisado"))
            row[names[base]] = label
        table.append(row)
    return {
        "base_ids": list(base_ids), "names": names, "destinations": destinations,
        "cells": cells, "counts": counts, "must_visit_without_time": missing_must,
        "raw_rows": {(r["base_id"],r["destination_id"]): r for r in raw["rows"]},
        "common_timed_destination_ids": common, "table": table,
        "official_plan_modified": False, "ranking_available": False,
    }


def priority_evidence_groups(projection: dict) -> tuple[int, list[dict]]:
    """Group identical documentary states, not cities with merely equal totals.

    A reference is not a qualified operational journey. Keep missing, local
    and non-comparable references separate even when counts happen to match.
    """
    must = [d for d in projection["destinations"] if d["priority"] == "must_visit"]
    groups = {}
    for base in projection["base_ids"]:
        documented, missing, local, review, other = [], [], [], [], []
        signature = []
        for dest in must:
            cell = projection["cells"][(base, dest["id"])]
            kind = cell["category"]
            selected = cell.get("selected_duration") or {}
            if kind in TIMED:
                documented.append(dest["name"])
                needs_review = not comparison_time_eligible(cell)
                if needs_review:
                    review.append(dest["name"])
                state = "rail_review" if needs_review else "rail"
            elif kind == "local":
                local.append(dest["name"])
                state = "local"
            elif selected.get("reference_type") == "integral":
                other.append(dest["name"])
                state = "other"
            else:
                missing.append(dest["name"])
                state = "missing"
            signature.append((dest["id"], state))
        signature = tuple(signature)
        if signature not in groups:
            groups[signature] = {
                "bases": [], "documented": documented, "missing": missing,
                "local": local, "review": review, "other": other,
            }
        groups[signature]["bases"].append(base)
    return len(must), list(groups.values()) if must else []


def documentary_card_facts(projection: dict, base: str) -> dict:
    """Rail references only, from the existing confirmed destination scope."""
    destinations = projection["destinations"]
    cells = projection["cells"]
    eligible = {
        d["id"]: cells[(base, d["id"])]["display_min"]
        for d in destinations
        if comparison_time_eligible(cells[(base, d["id"])])
    }
    return {
        "within_60": sum(minutes <= 60 for minutes in eligible.values()),
        "within_90": sum(minutes <= 90 for minutes in eligible.values()),
        "eligible": len(eligible),
        "total": len(destinations),
        "paris": eligible.get("paris"),
    }


def _render_documentary_city_cards(projection: dict, research: dict, candidates,
                                   *, official=None) -> None:
    """Read-only overview for mixed selections; never mount financial scenarios."""
    from ux100_base_card_photos import render_base_card_photo
    from ux_shared_ui_presentation import country_flag

    cities = {row["id"]: row for row in research["cities"]}
    bases = projection["base_ids"]
    has_paris = any(d["id"] == "paris" for d in projection["destinations"])
    st.markdown("#### Cidades em comparação")
    st.caption("Proximidade ferroviária de ida · contagens descritivas, cobertura desigual "
               "não implica vantagem. Custos e rotina: consulte as abas específicas.")
    with st.container(key="ux156_documentary_cards"):
        for column, base in zip(st.columns(len(bases), gap="small"), bases):
            with column:
                with st.container(border=True, key="ux156_city_" + base):
                    name = projection["names"][base]
                    render_base_card_photo(base, name)
                    country = cities.get(base, {}).get("country", "")
                    flag = country_flag(country)
                    st.markdown("**" + (flag + " " if flag else "") + name + "**")
                    status = ("Em pesquisa · sem adoção oficial" if base in candidates
                              else "Base oficial" if base == official else "Alternativa")
                    st.caption(" · ".join(filter(None, (country, status))))
                    facts = documentary_card_facts(projection, base)
                    st.markdown(f'**{facts["within_60"]}** até 1h · '
                                f'**{facts["within_90"]}** até 1h30')
                    st.caption(f'{facts["eligible"]}/{facts["total"]} destinos '
                               "com ida ferroviária elegível para comparação de mínimos")
                    if has_paris:
                        st.caption("Paris · " + (format_minutes(facts["paris"]) + " de ida"
                                   if facts["paris"] is not None else "referência pendente"))


def _render_choice_context(projection: dict) -> None:
    """Compact priority coverage; detailed times stay in the existing matrix."""
    total, groups = priority_evidence_groups(projection)
    if not total:
        st.caption("Nenhum destino foi marcado como imperdível neste escopo.")
        return
    if total:
        with st.container(border=True, key="ux156_priority_summary"):
            st.markdown("**Destinos imperdíveis · referências de ida**")
            for group in groups:
                label = ("Todas as cidades" if len(group["bases"]) == len(projection["base_ids"])
                         else " · ".join(projection["names"][base] for base in group["bases"]))
                st.markdown(f'**{label}: {len(group["documented"])}/{total}** '
                            "com referência ferroviária de ida pesquisada.")
                for key, prefix in (("missing", "Sem referência ferroviária selecionada"),
                                    ("local", "Acesso local a confirmar"),
                                    ("other", "Referência integral não ferroviária · consulte a matriz"),
                                    ("review", "Comparabilidade a revisar")):
                    if group[key]:
                        st.caption(prefix + ": " + ", ".join(group[key]) + ".")
            st.caption("Retorno e última milha permanecem pendentes. Consulte os destinos "
                       "marcados com ★ na matriz; referência de ida não comprova bate-volta.")
    common = projection["common_timed_destination_ids"]
    st.caption(f'{len(common)} de {len(projection["destinations"])} destinos possuem tempos '
               "de ida pesquisados em todas as bases. Compare apenas trajetos equivalentes "
               "e verifique as fontes.")


# Documentary corridor fares from the regional research report, 14/12/2026.
# Never selected as quotes or passed to the ledger.
def _regional_fare_references(destination_id, base_ids):
    rows = []
    if destination_id in ("eguisheim", "kaysersberg"):
        rows.extend([
            ("Fluo Haut-Rhin · €16/casal em quatro bilhetes",
             "Trecho regular Haut-Rhin, duas direções separadas por mais de 4h; acesso desde outras bases pode custar mais. Não duplicar trecho coberto por TER; não inclui TRACE ou Kut’zig.",
             "https://www.fluo.grandest.fr/tarifs/?_sft_frequences=occasionnel&_sft_profils=grand-public&_sft_reseaux=68-haut-rhin"),
            ("Kut’zig · €64/casal/dia",
             "Passe compartilhado no circuito de Colmar, incluindo Eguisheim, Kaysersberg e Riquewihr; temporada observada 03/04–11/10/2026. Não cobrar por vila; acesso ao circuito desde outras bases não incluído; 2027 não confirmado.",
             "https://kutzig.fr/en/produit/ticket/"),
        ])
    if destination_id == "gengenbach" and "strasbourg" in base_ids:
        rows.append(("Europass Family 24h · €16,60/casal desde Strasbourg",
                     "TGO e Strasbourg Eurométropole; confirmar cobertura de todas as pernas. Não inclui ICE/FlixTrain nem acesso desde outras bases.",
                     "https://www.ortenaulinie.de/startseite/fahrkarten/europass.html"))
    if destination_id in ("triberg", "titisee", "heidelberg"):
        rows.append(("Baden-Württemberg-Ticket · €37/casal",
                     "Referência para trecho regional alemão; exclui ICE/TGV/FlixTrain e não confirma acesso desde a França.",
                     "https://www.bahn.de/angebot/regio/laender-tickets/baden-wuerttemberg-ticket"))
    if destination_id in ("thun", "rhine_falls", "grindelwald"):
        rows.append(("SBB Saver Day Pass · desde CHF104/casal",
                     "Oferta mínima sujeita a cotas, sem Half Fare. Confirmar rede GA; não inclui trecho francês ou First por inferência.",
                     "https://www.sbb.ch/en/offers/saver-day-pass"))
    return rows


def _select_multimodal_samples(by_base):
    """Maximize same-date coverage; retain a dated alternative for every base."""
    counts = Counter(day for samples in by_base.values()
                     for day in {obs["service_date"] for obs in samples})
    if not counts:
        return {}, None
    chosen = max(counts, key=lambda day: (counts[day], day))
    selected = {}
    for base, samples in by_base.items():
        if not samples:
            continue
        day = chosen if any(o["service_date"] == chosen for o in samples) else max(
            o["service_date"] for o in samples)
        selected[base] = min(
            (o for o in samples if o["service_date"] == day),
            key=lambda o: (o["selection"] != "first_same_day", o["selection"]))
    return selected, chosen


def _render_multimodal_comparison(projection):
    """Exploratory samples only; never modify REC10 cells or coverage."""
    from trip01_supplemental_discovery import journey_observation_metrics
    from datetime import date
    rows = projection["raw_rows"]
    destinations = [d for d in projection["destinations"] if any(
        rows[(base, d["id"])].get("journey_observations")
        for base in projection["base_ids"])]
    if not destinations:
        return
    st.markdown("#### Ida e volta · amostras multimodais")
    st.caption("Pesquisa exploratória fora do ranking. Janela bruta entre chegada e partida; "
               "operação, tarifa e última milha no outono de 2027 não confirmadas.")
    for destination in destinations:
        by_base = {base: rows[(base, destination["id"])].get("journey_observations", [])
                   for base in projection["base_ids"]}
        selected, chosen = _select_multimodal_samples(by_base)
        with st.container(border=True):
            st.markdown("**" + destination["name"] + "**")
            st.caption("Data de referência: " + date.fromisoformat(chosen).strftime("%d/%m/%Y"))
            if any(obs["service_date"] != chosen for obs in selected.values()):
                st.caption("Datas diferentes: comparação apenas exploratória, não equivalente.")
            metrics = {base: journey_observation_metrics(obs) for base, obs in selected.items()}
            scale = max((m["travel_minutes"] + m["visit_window_minutes"]
                         for m in metrics.values()), default=1)
            for base in projection["base_ids"]:
                st.markdown("**" + projection["names"][base] + "**")
                if base not in selected:
                    st.caption("Sem amostra pareada pesquisada; não significa inviabilidade.")
                    continue
                obs, m = selected[base], metrics[base]
                method = ("Primeira opção no dia" if obs["selection"] == "first_same_day"
                          else "Menor duração retornada no dia")
                alternative = " · data alternativa" if obs["service_date"] != chosen else ""
                st.caption(date.fromisoformat(obs["service_date"]).strftime("%d/%m/%Y")
                           + alternative + " · " + method)
                st.caption(f'Ida: {format_minutes(obs["outbound"]["duration_min"])} · '
                           f'Volta: {format_minutes(obs["inbound"]["duration_min"])} · '
                           f'{m["transfers"]} trocas')
                travel = 100 * m["travel_minutes"] / scale
                visit = 100 * m["visit_window_minutes"] / scale
                st.markdown(
                    f'<div aria-hidden="true" style="display:flex;height:9px;gap:2px">'
                    f'<span style="width:{travel:.3f}%;background:#89939f;border-radius:5px"></span>'
                    f'<span style="width:{visit:.3f}%;background:#438b70;border-radius:5px"></span></div>',
                    unsafe_allow_html=True)
                st.caption(f'{format_minutes(m["travel_minutes"])} em transporte · '
                           f'{format_minutes(m["visit_window_minutes"])} no destino (janela bruta)')
                st.caption(obs["notes"])
            st.caption("Barras na mesma escala dentro deste destino; não equivalem a ranking. Outras amostras e fontes nos detalhes.")
    fares = {}
    for destination in destinations:
        for label, conditions, url in _regional_fare_references(destination["id"], projection["base_ids"]):
            entry = fares.setdefault((label, conditions, url), [])
            entry.append(destination["name"])
    if fares:
        st.markdown("#### Referências tarifárias dos corredores")
        st.caption("Referências tarifárias de 14/12/2026 · não são cotação integral nem valores garantidos de 2027.")
        for (label, conditions, url), names in fares.items():
            st.markdown(f"[{label}]({url})")
            st.caption("Destinos relacionados: " + ", ".join(names) + ". " + conditions)



def render_inline_comparison(interests, scope, selected, *, discovery, research,recommendation=None):
    """Compact interpretation followed by an optional matrix, never another form."""
    if not 2 <= len(selected) <= 5:
        return
    try:
        from rec06_base_research_model import load_rec06
        rec06_overlay = load_rec06()
        from base04b_research_comparison_model import CANDIDATES
        candidate_selection = bool(set(selected) & set(CANDIDATES))
        if candidate_selection:
            from base04d_evaluation_model import evaluation_projection_options
            rec06_overlay = evaluation_projection_options({"rec06_overlay": rec06_overlay})["rec06_overlay"]
        projection = project_inline_comparison(
            interests, scope, selected, discovery=discovery, research=research, rec06_overlay=rec06_overlay)
    except (ValueError, KeyError, TypeError, ImportError, OSError):
        _LOG.exception("UX87 comparison projection failed")
        st.warning("Não foi possível comparar essas cidades com os dados atuais. "
                   "Revise o escopo ou tente novamente.")
        return
    st.caption(f'{len(projection["destinations"])} destinos · {sum(d["priority"]=="must_visit" for d in projection["destinations"])} imperdíveis · mesma seleção em todas as áreas')
    from ux_widget_state import navigation_widget_state
    from ux113_comparison_panorama_ui import render_comparison_panorama
    areas=("Resumo","Logística","Custos","Rotina")
    area=st.segmented_control("Comparação por assunto",list(areas),
        **navigation_widget_state("ux135_area",areas)) or st.session_state["ux135_area_shadow"]
    # Validate the DATA47E context even when no financial widgets are mounted.
    # A changed selection/window must not be able to resurrect old premises.
    plan=st.session_state.get("advisor_plan")
    try:
        from rec08_economic_comparison_model import comparison_basket
        from rec08_economic_comparison_ui import reconcile_scenario_context
        basket=comparison_basket([d["id"] for d in projection["destinations"]],plan)
        reconcile_scenario_context({"basket":basket,"base_ids":projection["base_ids"]},plan,st.session_state)
    except (KeyError,ValueError,TypeError,AttributeError,ImportError,OSError):
        _LOG.exception("UX135 scenario context unavailable")
    if candidate_selection:
        # The comparison itself is shared. Financial scenario producers are
        # deliberately not called for a mixed research selection.
        from base04b_research_comparison_ui import render_candidate_research, render_candidate_housing_references
        from ux97_comparison_visual_ui import selected_matrix_html
        st.caption("Seleção inclui candidatas em pesquisa; custos integrais, rotina e adoção não estão qualificados.")
        if area == "Custos":
            # Keep existing bases' historical references visible without
            # running a mixed financial scenario or equating unlike prices.
            from base_research_expanded_model import observed_housing
            cities = {r["id"]: r for r in research["cities"]}
            if any(base not in CANDIDATES for base in selected):
                st.markdown("**Moradia nas bases tradicionais · anúncios históricos**")
                st.caption("Referências documentais, não cotações para a mesma estadia. "
                           "Não compare diretamente com os valores mensais datados das candidatas.")
                from data26a_housing_evidence_model import project_housing_evidence
                try:
                    monthly = project_housing_evidence(research=research)["monthly_offers"]["by_base"]
                except (OSError, ValueError, TypeError, KeyError):
                    _LOG.exception("BASE04D monthly documentary evidence unavailable")
                    monthly = {}
                    st.info("Anúncios mensais qualificados indisponíveis nesta consulta.")
                for base in selected:
                    if base in CANDIDATES:
                        continue
                    h = observed_housing(cities[base])
                    if h["count"]:
                        st.caption(f'{projection["names"][base]} · {h["count"]} anúncios · '
                                   f'€ {h["minimum_eur_month"]:,.2f}–{h["maximum_eur_month"]:,.2f}/mês')
                    groups = monthly.get(base, [])
                    if groups:
                        st.markdown("**" + projection["names"][base] + " · anúncios mensais qualificados**")
                        st.caption("Faixas amostrais por grupo documental; não asseguram duração "
                                   "mínima compatível, encargos completos, disponibilidade ou contrato.")
                        for group in groups:
                            stats = group["stats"]
                            unit = ("média/30 dias" if group["price_basis"] == "advertised_average_per_30_days"
                                    else "mês civil" if group["price_basis"] == "advertised_calendar_month_with_listed_charges"
                                    else "mês anunciado")
                            utilities = ", ".join(label + ": " + ("incluída" if value is True else
                                "à parte" if value is False else "a confirmar")
                                for key, label in (("water", "água"), ("electricity", "luz"),
                                                   ("heating", "aquecimento"), ("internet", "internet"))
                                for value in (group["utilities"].get(key),))
                            st.caption(f'{group["platform"]} · {group["count"]} imóvel(is) · '
                                       f'{group["currency"]} {stats["min"]:,.2f}–{stats["max"]:,.2f} / {unit} · '
                                       + utilities + (" · adicionais sazonais publicados" if group["seasonal_surcharges"] else ""))
                        with st.expander("Fontes mensais · " + projection["names"][base]):
                            for group in groups:
                                for record in group["records"]:
                                    st.markdown(f'[{record["name"]}]({record["source_url"]}) · '
                                                f'{record["currency"]} {record["advertised_monthly"]:,.2f} · '
                                                f'consulta {record["checked_at"]}')
                    elif not h["count"]:
                        st.caption(projection["names"][base] + " · sem faixa mensal qualificada ou histórica nesta consulta")
            render_candidate_housing_references(research, selected, projection["names"])
            st.info("Custo total comparável ainda não demonstrado para as candidatas. "
                    "Nenhuma cotação ou cenário financeiro é gerado nesta seleção.")
        elif area == "Rotina":
            st.info("Acesso cotidiano, internet, condições de moradia e rotina de trabalho ainda precisam ser confirmados.")
            render_candidate_housing_references(research, selected, projection["names"])
        else:
            if area == "Resumo":
                _render_documentary_city_cards(projection, research, CANDIDATES,
                                               official=plan.get("base_city") if isinstance(plan, dict) else None)
            _render_choice_context(projection)
            if area == "Resumo":
                with st.expander("Tempos de ida por destino · comparação detalhada", expanded=False):
                    st.markdown(selected_matrix_html(projection), unsafe_allow_html=True)
            else:
                st.markdown(selected_matrix_html(projection), unsafe_allow_html=True)
            if area == "Logística":
                baseline = {**research, "cities": [
                    row for row in research["cities"] if row["id"] not in CANDIDATES]}
                render_candidate_research(interests, scope, discovery=discovery,
                                          research=baseline, selected=selected,
                                          fixed_selection=True)
            else:
                render_candidate_housing_references(research, selected, projection["names"])
        return st.container() if area == "Resumo" else st.expander("Revisar cidade-base no roteiro", expanded=False)
    # Keep the financial source scope exactly as it was for an all-traditional
    # selection. Evaluation-only housing candidates must not enter REC08.
    if any(row.get("base04b_research_only") for row in research["cities"]):
        research = {**research, "cities": [
            row for row in research["cities"] if not row.get("base04b_research_only")]}
    # The owner of UX114 fills this outlet exactly once. In detail areas
    # it stays near navigation, not after a potentially long report.
    if area=="Resumo":
        practical=None
        if recommendation is not None:
            try:
                from practical_trip_comparison_model import project_selected_logistics
                practical=project_selected_logistics(recommendation,scope,selected,
                    projection["destinations"],rec06_overlay=rec06_overlay)
            except Exception:
                _LOG.exception("UX136BC summary logistics unavailable")
                st.info("Indicadores DATA51C3 indisponíveis; a comparação econômica permanece independente.")
        render_comparison_panorama(projection,research,recommendation=recommendation,area=area,
                                   practical=practical)
        return st.container()
    review_slot=st.expander("Revisar cidade-base no roteiro",expanded=False)
    if area!="Logística":
        render_comparison_panorama(projection,research,recommendation=recommendation,area=area)
        return review_slot
    from ux97_comparison_visual_ui import selected_matrix_html
    practical_rendered = False
    if recommendation is not None:
        # Clear partial output on failure; the old comparison stays available.
        practical_slot = st.empty()
        try:
            from practical_trip_comparison_model import project_selected_logistics
            from practical_trip_comparison_ui import render_practical_logistics
            practical = project_selected_logistics(recommendation,scope,selected,
                projection["destinations"],rec06_overlay=rec06_overlay)
            with practical_slot.container():
                render_practical_logistics(practical,projection["names"],include_sources=False)
            practical_rendered = True
        except Exception:
            _LOG.exception("DATA51C3 practical comparison unavailable")
            practical_slot.empty()
            st.info("Comparação de esforço indisponível; referências documentais de ida preservadas.")
    _render_multimodal_comparison(projection)
    if not practical_rendered:
        _render_choice_context(projection)
        st.markdown(selected_matrix_html(projection),unsafe_allow_html=True)
    render_comparison_panorama(projection,research,recommendation=recommendation,area=area)
    with st.expander("Fontes e qualidade das informações",expanded=False):
        if practical_rendered:
            source_slot=st.empty()
            try:
                from practical_trip_comparison_ui import render_practical_sources
                with source_slot.container():
                    render_practical_sources(practical,projection["names"])
            except Exception:
                _LOG.exception("DATA51C3 source presentation unavailable")
                source_slot.empty()
                st.info("Detalhes de ida e retorno indisponíveis; fontes documentais preservadas abaixo.")
            _render_choice_context(projection)
            st.markdown(selected_matrix_html(projection),unsafe_allow_html=True)
        _render_logistics_details(projection,selected,grouped=True)
    return review_slot


def _render_logistics_details(projection,selected,*,grouped=False):
    from ux97_comparison_visual_ui import summary_panel_html
    with (st.container() if grouped else st.expander("Cobertura da pesquisa · métricas documentais",expanded=False)):
        st.markdown(summary_panel_html(projection),unsafe_allow_html=True)

    # Keep historical explanatory information, without making the main
    # decision screen a long chain of paragraphs and counters.
    with (st.container() if grouped else st.expander("O que sabemos e o que falta · detalhes",expanded=False)):
        total = len(projection["destinations"])
        # Compare the same dimension across all selected bases before showing
        # per-city details. Text wraps naturally for 2–5 cities and small screens.
        st.markdown("**O que está documentado em cada cidade**")
        st.caption("Cobertura da pesquisa, não qualidade da logística nem indicação de vencedora.")
        dimensions = (
            ("historical", "Trajetos com dados históricos"),
            ("reference_only", "Referências indicativas"),
            ("local", "Acessos locais ainda não verificados"),
            ("no_time", "Destinos sem tempo pesquisado"),
        )
        for category, title in dimensions:
            comparison = " · ".join(
                f'{projection["names"][base]}: {projection["counts"][base].get(category, 0)}'
                for base in selected
            )
            st.write(f"**{title}:** {comparison}")
    
        st.markdown("**Destinos imperdíveis: o que sabemos e o que falta**")
        must_visit = [d for d in projection["destinations"]
                      if d["priority"] == "must_visit"]
        if not must_visit:
            st.caption("Nenhum destino está marcado como imperdível neste escopo.")
        else:
            for base in selected:
                documented = [
                    d["name"] for d in must_visit
                    if projection["cells"][(base, d["id"])]["category"] in TIMED
                ]
                local = [
                    d["name"] for d in must_visit
                    if projection["cells"][(base, d["id"])]["category"] == "local"
                ]
                missing = projection["must_visit_without_time"][base]
                st.write("**" + projection["names"][base] + "**")
                st.caption("Referências de ida: " + (", ".join(documented) or "nenhuma")
                           + " · Sem tempo pesquisado: " + (", ".join(missing) or "nenhum")
                           + " · Acesso local pendente: " + (", ".join(local) or "nenhum"))
    
        shared = len(projection["common_timed_destination_ids"])
        if shared == 0:
            st.warning("Ainda não temos dados suficientes para comparar essas cidades "
                       "de forma conclusiva. Nenhum destino tem tempo pesquisado em "
                       "todas as cidades selecionadas.")
        elif shared < total:
            comparable = [d["name"] for d in projection["destinations"]
                          if d["id"] in projection["common_timed_destination_ids"]]
            st.info(f"Há referências de ida para os mesmos {shared} de {total} destinos: "
                    + ", ".join(comparable)
                    + ". Os demais ainda não permitem comparação direta de tempos.")
        else:
            st.info(f"Os {total} destinos possuem referências de ida em todas as cidades, "
                    "mas isso não comprova qual tem melhor logística.")
        st.caption("Ausência de tempo pesquisado não significa rota inviável. "
                   "Retorno ferroviário, frequência, última milha, hospedagem e "
                   "preços de 2027 ainda precisam de confirmação. "
                   "Mínimos de ida não são duração total da viagem.")
    
    st.caption("ⓘ nas referências documentais indica ressalva. Consulte as fontes se necessário.")
    # Sources no longer depend on first opening the technical matrix.
    if st.checkbox("Consultar fontes e ressalvas dos trajetos",
                   key="rec03a_inline_sources"):
        by_id={d["id"]:d for d in projection["destinations"]}
        if st.session_state.get("ux128_source_destination") not in by_id:
            st.session_state.pop("ux128_source_destination",None)
        detail=st.selectbox("Destino para examinar",list(by_id),
                            format_func=lambda x:by_id[x]["name"],
                            key="ux128_source_destination")
        for base in selected:
            cell=projection["cells"][(base,detail)]
            route=projection["raw_rows"][(base,detail)]
            with st.container(border=True):
                st.markdown("**"+projection["names"][base]+"**")
                st.caption(cell["label"])
                st.caption(cell["typical_label"])
                selected_duration = cell.get("selected_duration")
                if selected_duration:
                    mode_label = {"rail": "Ferroviária", "bus": "Ônibus",
                                  "rail_bus": "Trem e ônibus", "multimodal": "Multimodal",
                                  "unknown": "Modalidade não determinada"}[selected_duration["mode"]]
                    modality = ("Integral · " + mode_label
                                if selected_duration["reference_type"] == "integral" else mode_label)
                    st.caption("Referência selecionada de ida: " + modality + " · "
                               + format_minutes(selected_duration["minutes"]))
                    st.caption("Consulta da referência selecionada: "
                               + str(selected_duration["checked_at"] or "Não informada"))
                    endpoints = [selected_duration.get("origin_station"),
                                 selected_duration.get("destination_station")]
                    if all(endpoints):
                        st.caption("Estações da referência selecionada: " + " → ".join(endpoints))
                    if not selected_duration["qualified"]:
                        st.caption("Referência exibida para revisão; não qualificada pelo REC10.")
                extra = cell.get("rec06_reference")
                if "selected_duration" in cell and selected_duration is None and (
                        extra or (cell.get("village_connection") or {}).get("full_journey_review")):
                    st.caption("Referências documentais abaixo não selecionadas pelo REC10.")
                if extra:
                    from ux105_base_city_context import render_rec06_route_detail
                    render_rec06_route_detail(extra)
                village = cell.get("village_connection")
                if village:
                    from destination_village_research_ui import render_connection_detail
                    render_connection_detail(village)
                for field,prefix in (("station_caveat","Estações"),("evidence_notes","Observação"),
                                     ("confidence","Confiança"),("gap_checked_at","Fonte consultada em")):
                    if cell.get(field):
                        st.caption(prefix+": "+str(cell[field]))
                if "journey_observations" in route:
                    from trip01_supplemental_discovery import journey_observation_metrics
                    st.markdown("**Amostras multimodais de ida e volta**")
                    st.caption("Observações de pesquisa, não selecionadas para ranking, "
                               "sem confirmação de operação no outono de 2027 ou tarifa.")
                    for obs in route["journey_observations"]:
                        metrics = journey_observation_metrics(obs)
                        outbound, inbound = obs["outbound"], obs["inbound"]
                        st.markdown(f'{obs["service_date"]} · '
                                    f'[Ida: {format_minutes(outbound["duration_min"])}]({outbound["source_url"]}) · '
                                    f'[Volta: {format_minutes(inbound["duration_min"])}]({inbound["source_url"]})')
                        st.caption(f'Transporte total: {format_minutes(metrics["travel_minutes"])} · '
                                   f'Janela bruta: {format_minutes(metrics["visit_window_minutes"])} · '
                                   f'{metrics["transfers"]} trocas. {obs["notes"]}')
                    if not route["journey_observations"]:
                        st.caption("Ainda não há amostra pareada para esta base; não significa inviabilidade.")
                transfers=route.get("transfers")
                st.caption("Transferências: "+(str(transfers) if transfers is not None else "Não pesquisadas"))
                st.caption("Data histórica: "+str(route.get("source_date") or "Não informada"))
                if cell.get("legacy_divergent_sources"):
                    st.warning("Há tempos publicados divergentes; não demonstram contradição entre serviços equivalentes.")
                if cell.get("reference_differs_from_legacy"):
                    st.caption("A referência publicada difere do histórico.")
                if cell.get("fastest_provenance")=="snapshot_only_unreproduced":
                    st.warning("Referência original não reproduzida nesta consulta.")
                seen=set()
                sources=[("Fonte da duração selecionada",
                          (selected_duration or {}).get("source_url")),
                         ("Fonte histórica",cell.get("historical_source_url")),
                         ("Fonte da referência",cell.get("reference_source_url")),
                         ("Fonte",cell.get("source_url"))]
                sources.extend(("Observação histórica alternativa",o.get("source_url")) for o in route.get("observations",[]))
                for label,url in sources:
                    if url and url not in seen:
                        seen.add(url)
                        st.link_button(label+" · "+projection["names"][base],url)
                if not seen:
                    st.caption("Fonte ainda não disponível.")
                from ux506_decision_readiness_projection import journey_readiness_detail
                readiness=journey_readiness_detail(route)
                temporal={"not_checked":"Não verificado","invalid":"Evidências inválidas",
                          "documented_legs_only":"Trechos documentados",
                          "historical_schedule_coherent_only":"Coerência histórica"}
                status=readiness["temporal_status"]
                st.caption("Estado temporal: "+temporal.get(status,str(status)))
                if readiness["missing_components"]:
                    st.caption("Faltam: "+", ".join(readiness["missing_components"])+".")
                reasons=readiness["association_reasons"]
                if reasons:
                    labels={"missing_component":"Componentes necessários ausentes",
                            "incomplete_train_identity":"Identidade ferroviária incompleta",
                            "source_missing":"Fonte ausente",
                            "duration_missing":"Duração ausente",
                            "direction_mismatch":"Sentidos incompatíveis",
                            "station_mismatch":"Estações incompatíveis",
                            "attraction_destination_mismatch":"Identidade da atração/destino incompatível",
                            "access_direction_mismatch":"Sentido da última milha incompatível",
                            "access_duration_or_source_missing":"Duração ou fonte da última milha ausente",
                            "reverse_last_mile_unknown":"Última milha de retorno desconhecida",
                            "incomplete_access_identity":"Identidade do acesso incompleta",
                            "temporal_contract_not_integrated":"Validação temporal indisponível",
                            "invalid_temporal_or_service_evidence":"Evidências temporais inválidas",
                            "calendar_or_schedule_incompatible":"Calendário ou horários incompatíveis",
                            "missing_full_portal_to_portal_evidence":"Percurso completo ainda não documentado"}
                    st.caption("Ressalvas da associação: "+"; ".join(labels.get(x,x) for x in reasons)+".")
                st.caption("Retorno e última milha não confirmados para 2027.")
