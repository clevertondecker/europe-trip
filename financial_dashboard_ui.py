"""FIN05A presentation: compact dashboard, using the existing route projection."""
import streamlit as st
from base_scenario_model import base_options, hypothetical_city_name, base_country
from data_model import money_brl
from formatting import html_safe
from rec08_economic_comparison_model import housing_window
from ux_shared_ui_presentation import kpi_cards, section_heading
from ux64_navigation_model import select_public_task
from financial_quote_handoff import open_financial_quotes


def _amount(group):
    if group is None or (group["missing"] and not group["amount_brl"]):
        return "A pesquisar"
    if group["no_selection"]:
        return "Não selecionado"
    return money_brl(group["amount_brl"]) + (" + pendências" if group["missing"] else "")


def render_financial_priorities(priorities, *, official=False):
    """Same priority presentation for the saved plan and simulated alternative."""
    for item in priorities:
        st.markdown("**" + item["title"] + "**")
        value = item["amount_brl"]
        status = item["status"]
        if value is not None:
            status += " · Valor considerado: " + money_brl(value)
        else:
            status += " · Valor não quantificado"
        st.caption(status)
        action = item["action"]
        if official and item["key"] in ("italy", "flight"):
            action = "Use o cartão correspondente acima para abrir a revisão. " + action
        st.caption(item["fact"] + " " + action)
    if not priorities:
        st.caption("Nenhuma prioridade específica identificada; consulte as limitações na memória de cálculo.")


# Presentation only. The projection remains the single source of amounts,
# states, proportionality and priority order.
ACTIONS = {
    "flight": ("Passagens", "Revisar estimativa"),
    "italy": ("Lua de mel", "Revisar custos italianos"),
    "food": ("Alimentação", "Personalizar consumo"),
    "housing": ("Moradia", "Consultar imóveis"),
    "outings": ("Passeios", "Consultar custos por destino"),
}
ICONS = {"flight": ":material/flight:", "italy": ":material/favorite:",
         "food": ":material/restaurant:", "housing": ":material/home:",
         "outings": ":material/train:"}


def _bar(view, group):
    """Retain FIN05A common scale, signed zero and missing-price semantics."""
    known = not group["no_selection"] and (not group["missing"] or group["amount_brl"])
    share = ""
    if known and view["proportional"]:
        ratio = float(group["amount_brl"] / view["total_brl"] * 100)
        share = f"{ratio:.1f}%".replace(".", ",")
    if not known or not view["bar_scale_brl"]:
        return share, ""
    signed = view["signed_bars"]
    width = float(abs(group["amount_brl"]) / view["bar_scale_brl"] * (50 if signed else 100))
    left = 50-width if group["amount_brl"] < 0 else 50 if signed else 0
    color = "#b77937" if group["amount_brl"] < 0 else "#397c88"
    axis = ('<span style="position:absolute;left:50%;height:100%;width:1px;background:currentColor;opacity:.4"></span>'
            if signed else "")
    return share, ('<div aria-hidden="true" style="position:relative;height:5px;'
                   'background:rgba(120,140,145,.16);border-radius:4px;margin-top:5px;overflow:hidden">'
                   + axis + f'<span style="position:absolute;left:{left:.5f}%;width:{width:.5f}%;height:100%;background:{color}"></span></div>')


def _row_description(report, plan, key, group, status):
    states = " · ".join(group["states"])
    if status.get("state") == "review":
        return "Precisa de revisão · provisão mantida", status["reason"]
    if status.get("state") == "adopted":
        return "Hipótese adotada · " + states, status["name"]
    if key == "flight":
        return states, "Voos e bagagens a cotar · revisão exploratória"
    if key == "italy":
        return states, f'{report["italy_days"]} dias no roteiro · provisão de cerca de {report["italy_reference_days"]} dias'
    if key == "food":
        return states, "Supermercado e restaurantes"
    if key == "housing":
        return states, f'{housing_window(plan)["nights"]} noites · taxas e condições a validar'
    if key == "outings":
        n = len(report["destination_ids"])
        return states, (f"{n} destinos · despesas sem preço não somadas" if n else "Nenhum destino europeu selecionado")
    return states, ""


def _row_markup(report, plan, view, group, status, reference_view):
    key = group["key"]
    title = ACTIONS.get(key, (group["label"], ""))[0]
    state, detail = _row_description(report, plan, key, group, status)
    share, bar = _bar(view, group)
    metadata = " · ".join(x for x in (state, detail) if x)
    prior = (reference_view or {}).get("by_key", {}).get(key)
    notes = []
    if prior is not None and (group["amount_brl"] != prior["amount_brl"] or
                              (key == "housing" and status.get("state") == "adopted")):
        delta = group["amount_brl"] - prior["amount_brl"]
        notes.append("Referência sem adoções: " + _amount(prior) +
                     " · diferença das parcelas consideradas: " + money_brl(delta))
        if key == "housing":
            from money_units import money_delta
            deduction = sum((money_delta(r["amount_brl"]) for r in report["rows"]
                             if r["key"] == "covered_fees" and r["amount_brl"] is not None), money_delta(0))
            notes.append("Ajuste de taxas já provisionadas: " + money_brl(deduction) +
                         " · impacto líquido da moradia: " + money_brl(delta+deduction) +
                         " · caução fora das despesas")
    if group["negative_brl"] < 0:
        notes.append("Inclui deduções/ajustes: " + money_brl(group["negative_brl"]))
    extras = "".join(f'<small style="display:block;line-height:1.35;margin-top:3px">{html_safe(note)}</small>'
                     for note in notes)
    return (
        f'<div class="fin06b2-expense" aria-label="{html_safe(title)}: {html_safe(_amount(group))}" '
        'style="min-width:0;padding:2px 0 4px">'
        '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:4px 12px;flex-wrap:wrap">'
        f'<strong>{html_safe(title)}</strong>'
        '<strong style="font-variant-numeric:tabular-nums">'
        f'{html_safe(_amount(group))}'
        + (f' <small style="font-weight:400">· {html_safe(share)}</small>' if share else "")
        + '</strong></div>'
        f'<small style="display:block;line-height:1.35;margin-top:2px">{html_safe(metadata)}</small>'
        + bar + extras + '</div>')


def _render_decision_cards(report, plan, view, reference_view=None):
    from financial_review_handoff import request_review
    from financial_adoption_model import remove_adoption
    st.markdown('<div aria-label="Distribuição financeira">' +
                section_heading("RECURSOS DA VIAGEM", "Para onde vai o dinheiro?",
                                "Revise as rubricas diretamente nesta distribuição.", variant="compact") +
                '</div>', unsafe_allow_html=True)
    statuses = report.get("adoption_status", {})
    # Render all projected groups exactly once, including reserve and signed
    # adjustments. Do not invent a catch-all amount or add up a second ledger.
    ordered = [view["by_key"][k] for k in ACTIONS if k in view["by_key"]]
    ordered += [g for g in view["groups"] if g["key"] not in ACTIONS]
    with st.container(key="fin06b2_expenses", gap="small"):
        for group in ordered:
            key = group["key"]
            status = statuses.get(key, {})
            with st.container(key="fin06b2_row_"+key, gap="small"):
                # Every bar has the same available width, even on rows
                # without an action or with a secondary removal button.
                content, actions = st.columns([5, 3], gap="small", vertical_alignment="center")
                content.markdown(_row_markup(report, plan, view, group, status, reference_view),
                                 unsafe_allow_html=True)
                if key in ACTIONS:
                    with actions:
                        if status:
                            action, remove = st.columns([3, 2], gap="small")
                        else:
                            action = actions
                        action.button("Revisar hipótese" if status else ACTIONS[key][1],
                                      key="fin06b1_card_"+key, icon=ICONS[key],
                                      on_click=request_review, args=(st.session_state,plan,key), width="stretch")
                        if status:
                            remove.button("Remover", key="fin06b1_remove_"+key,
                                          on_click=remove_adoption, args=(st.session_state,plan,key), width="stretch")
                elif key == "reserve":
                    actions.caption("Já incluída no subtotal")
                elif key == "reconciliation":
                    actions.caption("Ajuste, não despesa")
                else:
                    actions.caption("Detalhes na composição abaixo")
    if view["signed_bars"]:
        st.caption("Barras à esquerda do zero são ajustes/deduções, não receitas. Escala comum a todas as parcelas.")
    elif not view["proportional"]:
        st.caption("Valores conhecidos; percentuais omitidos quando há deduções ou lacunas.")
    else:
        st.caption("Percentuais do subtotal considerado; barras na escala da maior parcela.")
    st.caption("Despesas sem preço não foram somadas. Ajustes da fonte não são despesas.")


def _render_compact_priorities(report, view):
    st.markdown(section_heading("PRIORIDADES", "O que merece nossa atenção?",
                                variant="compact"), unsafe_allow_html=True)
    items = view["priorities"][:3]
    if not items:
        st.caption("Nenhuma prioridade específica identificada; consulte a memória de cálculo.")
    else:
        for column, item in zip(st.columns(len(items), gap="small"), items):
            key = item["key"]
            # Keep the essential fact, especially duration mismatches. The
            # full facts/actions remain in the detailed priority disclosure.
            if key == "italy" and report["italy_days"] != report["italy_reference_days"] and not report["italy_hypothesis_adopted"]:
                detail = f'{report["italy_days"]} dias no roteiro, mas provisão de cerca de {report["italy_reference_days"]} dias.'
            else:
                detail = item["fact"].split(". ", 1)[0].rstrip(".") + "."
            with column:
                st.markdown(
                    '<div class="fin06b2-priority" style="padding:3px 0">'
                    f'<strong>{html_safe(item["title"])}</strong>'
                    f'<small style="display:block;line-height:1.4;margin-top:3px">{html_safe(detail)}</small></div>',
                    unsafe_allow_html=True)
        st.caption("Use as ações ao lado das rubricas para revisar essas pendências.")
    # Secondary actions retain their original keys and navigation callbacks.
    sim, quotes = st.columns(2, gap="small")
    sim.button("Abrir simulações", key="ux84_go_simulations", type="primary",
               on_click=select_public_task, args=(st.session_state,"Orçamento","Simulações"), width="stretch")
    quotes.button("Consultar cotações",key="fin05d_open_quotes",on_click=open_financial_quotes,
                  args=(st.session_state,"official"), width="stretch")
    with st.expander("Todas as prioridades e orientações"):
        render_financial_priorities(view["priorities"], official=True)


def render_financial_dashboard(report, plan, view, *, reference_view=None, durability=None):
    """Presentation only; caller owns the subtotal, range and widgets."""
    # Only the dashboard's keyed containers receive these visual refinements.
    st.markdown("""<style>
    .st-key-fin06b2_total [data-testid="stMetricValue"] {font-size:clamp(2rem,4vw,3rem);font-weight:700;line-height:1.15}
    .st-key-fin06b2_expenses .fin06b2-expense {border-bottom:1px solid rgba(120,140,145,.18)}
    .st-key-fin06b2_expenses button {font-size:.875rem;white-space:normal}
    </style>""", unsafe_allow_html=True)
    cards = kpi_cards([
        {"name": "Despesas sem reserva", "value": money_brl(view["expenses_brl"]),
         "hint": "Parcelas consideradas", "icon": "▤"},
        {"name": "Reserva de emergência", "value": money_brl(view["reserve_brl"]),
         "hint": "Já incluída no subtotal", "icon": "◈"},
        {"name": "Caução reembolsável",
         "value": "A pesquisar" if report["deposit_brl"] is None else money_brl(report["deposit_brl"]),
         "hint": "Separada das despesas", "icon": "◎"},
    ])
    with st.container(key="fin06b2_kpis"):
        for col, markup in zip(st.columns(3, gap="small"), cards):
            col.markdown(markup, unsafe_allow_html=True)
    if durability:
        st.caption("Salvamento do conjunto de decisões: "+durability["label"]+" · "+durability["hint"])
    if not report["italy_hypothesis_adopted"] and report["italy_days"] != report["italy_reference_days"]:
        st.warning(f'Itália: provisão de cerca de {report["italy_reference_days"]} dias para um roteiro de '
                   f'{report["italy_days"]} dias. O valor não foi recalculado para a duração atual.')
    if base_country(plan["base_city"]) != "França":
        st.warning("Base fora da França: provisões herdadas não são preços locais confirmados.")
    _render_decision_cards(report,plan,view,reference_view)
    _render_compact_priorities(report,view)
    with st.expander("As duas etapas da viagem"):
        city = hypothetical_city_name(plan["base_city"], base_options(include_candidates=True))
        st.markdown(f'**Lua de mel na Itália · {report["italy_days"]} dias** · {_amount(view["by_key"].get("italy"))}')
        st.markdown(f'**Temporada em {city} · {report["base_days"]} dias / {housing_window(plan)["nights"]} noites**')
        st.caption(f'Moradia: {_amount(view["by_key"].get("housing"))} · '
                   f'{len(report["destination_ids"])} destinos · passeios: {_amount(view["by_key"].get("outings"))}')
        st.caption("Passagens, seguro, taxas gerais e reserva não foram atribuídos arbitrariamente a uma etapa.")
