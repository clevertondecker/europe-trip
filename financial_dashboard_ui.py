"""FIN06B2 presentation: compact actionable distribution of the existing projection."""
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


def render_financial_priorities(priorities, *, official=False, compact=False, on_priority=None, context="official"):
    """Same priority presentation for the saved plan and simulated alternative."""
    for item in priorities:
        value = item["amount_brl"]
        status = item["status"]
        amount = "Valor considerado: " + money_brl(value) if value is not None else "Valor não quantificado"
        action = item["action"]
        if official and item["key"] in ("italy", "flight"):
            action = "Use a ação ao lado da rubrica para abrir a revisão. " + action
        if compact:
            st.markdown("**" + item["title"] + "** · " + amount)
            st.caption(status + " · " + item["fact"] + (" " + action if on_priority is None else ""))
        else:
            st.markdown("**" + item["title"] + "**")
            st.caption(status + " · " + amount)
            st.caption(item["fact"] + " " + action)
        if on_priority is not None:
            label = {"housing": "Comparar imóveis", "italy": "Revisar Itália",
                     "flight": "Revisar passagens", "outings": "Ver custos dos passeios",
                     "food": "Revisar alimentação"}.get(item["key"])
            if label:
                st.button(label, key="ux145_priority_"+context+"_"+item["key"],
                          on_click=on_priority,args=(item["key"],))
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


def expense_bar(view, group):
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
    return share, ('<div class="ux151-expense-bar" aria-hidden="true" style="position:relative;height:5px;'
                   'background:rgba(120,140,145,.16);border-radius:4px;margin-top:5px;overflow:hidden">'
                   + axis + f'<span style="position:absolute;left:{left:.5f}%;width:{width:.5f}%;height:100%;background:{color}"></span></div>')


# Compatibility for existing consumers of the original helper.
_bar = expense_bar


def _row_description(report, plan, key, group, status):
    states = " · ".join(group["states"])
    if status.get("state") == "review":
        return ("Precisa de revisão · estimativa reavaliada" if report.get("projection_mode")=="grounded" else "Precisa de revisão · provisão mantida"), status["reason"]
    if status.get("state") == "adopted":
        # Keep mixed coverage visible without repeating "hipótese".
        qualifier = ""
        if group["missing"]:
            qualifier = " · parcelas a pesquisar"
        elif any("Provisão" in s for s in group["states"]):
            qualifier = " · inclui provisões"
        elif any("Origem a validar" in s for s in group["states"]):
            qualifier = " · origem de parcelas a validar"
        detail = status["name"]
        if key == "food":
            labels = {"groceries": "Supermercado", "dining": "Restaurantes"}
            descriptions = []
            from financial_dashboard_model import row_state
            for row in group["rows"]:
                if row["key"] in labels:
                    descriptions.append(labels[row["key"]] + ": " +
                                        row_state(row, report["price_state"]).lower())
            if descriptions:
                detail = " · ".join(descriptions)
        return "Hipótese adotada" + qualifier, detail
    if key == "flight":
        return states, "Voos e bagagens a cotar · revisão exploratória"
    if key == "italy":
        if report.get("italy_decision_origin")=="automatic":
            detail=f'{report["italy_days"]} dias no roteiro · estimativa automática'
            if report.get("italy_estimate_blocker"):
                from italy_financial_status import italy_status
                detail=italy_status(report)["short"]
            elif report.get("italy_historical_fallback"):
                detail+=" · provisão histórica mantida"
            elif report.get("italy_estimate_coverage")!="complete":
                detail+=" · despesas a pesquisar"
            if report.get("italy_contingency_brl"):
                detail+=" · Base fundamentada "+money_brl(report["italy_contingency_base_brl"])
                detail+=f' + margem de {report["italy_contingency_pct"]}% ('+money_brl(report["italy_contingency_brl"])+")"
            return states,detail
        if report.get("italy_hypothesis_applied"):
            return states,f'{report["italy_days"]} dias · hipótese aplicada'
        return states, f'{report["italy_days"]} dias no roteiro · provisão de cerca de {report["italy_reference_days"]} dias'
    if key == "food":
        return states, "Supermercado e restaurantes"
    if key == "housing":
        return states, f'{housing_window(plan)["nights"]} noites · taxas e condições a validar'
    if key == "outings":
        n = len(report["destination_ids"])
        state = "Cobertura parcial" if report["price_state"] == "partial" else states
        return state, (f"{n} destinos · despesas sem preço não somadas" if n else "Nenhum destino europeu selecionado")
    return states, ""


def _row_markup(report, plan, view, group, status, reference_view):
    key = group["key"]
    title = ACTIONS.get(key, (group["label"], ""))[0]
    state, detail = _row_description(report, plan, key, group, status)
    share, bar = expense_bar(view, group)
    tone = "review" if status.get("state") == "review" else "adopted" if status.get("state") == "adopted" else "neutral"
    prior = (reference_view or {}).get("by_key", {}).get(key)
    notes = []
    stay_keys={"housing":{"rent","housing_fees","utilities"},"food":{"groceries","dining"},
               "transport":{"transport"}}
    automatic_stay=bool(stay_keys.get(key,set())&set(report.get("stay_automatic_keys",())))
    if prior is not None and (report.get("projection_mode")=="grounded" and key not in ("reserve","reconciliation") or (key=="italy" and report.get("italy_comparable_to_history") is False)
                              or (key=="outings" and report.get("outing_comparable_to_history") is False)
                              or automatic_stay):
        notes.append("Referência histórica: "+_amount(prior)+" · escopos não comparáveis.")
    elif prior is not None and (group["amount_brl"] != prior["amount_brl"] or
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
        '<strong class="ux137f-money" style="font-variant-numeric:tabular-nums">'
        f'{html_safe(_amount(group))}'
        + (f' <small style="font-weight:400">· {html_safe(share)}</small>' if share else "")
        + '</strong></div>'
        f'<small class="fin06b2-meta"><span class="fin06b2-state fin06b2-state--{tone}">{html_safe(state)}</span>'
        + (f' · {html_safe(detail)}' if detail else "") + '</small>'
        + bar + extras + '</div>')


def _render_decision_cards(report, plan, view, reference_view=None):
    from financial_review_handoff import request_review
    from financial_adoption_model import remove_adoption
    from italy_financial_status import italy_status,open_italy_plan
    italian=italy_status(report)
    st.markdown('<div aria-label="Distribuição financeira">' +
                section_heading("RECURSOS DA VIAGEM", "Para onde vai o dinheiro?",
                                "Revise as rubricas diretamente nesta distribuição.", variant="compact") +
                '</div>', unsafe_allow_html=True)
    statuses = report.get("adoption_status", {})
    # Render all projected groups exactly once, including reserve and signed
    # adjustments. Do not invent a catch-all amount or add up a second ledger.
    ordered = view["groups"]  # Existing materiality order; same bar scale.
    with st.container(key="fin06b2_expenses", gap="small"):
        for group in ordered:
            key = group["key"]
            status = statuses.get(key, {})
            with st.container(key="fin06b2_row_"+key, gap="small"):
                # Every bar has the same available width, even on rows
                # without an action or with a secondary removal button.
                content, actions = st.columns([3, 1], gap="small", vertical_alignment="center")
                content.markdown(_row_markup(report, plan, view, group, status, reference_view),
                                 unsafe_allow_html=True)
                if key in ACTIONS:
                    with actions:
                        with st.container(key="fin06b2_actions_"+key,gap="small"):
                            recovery=key=="italy" and italian["can_open_plan"] and not status
                            label=("Definir roteiro italiano" if italian["code"]=="missing_proposal" else "Revisar roteiro italiano") if recovery else ("Revisar hipótese" if status else ACTIONS[key][1])
                            st.button(label,key="fin06b1_card_"+key, icon=ICONS[key],
                                      on_click=open_italy_plan if recovery else request_review,
                                      args=(st.session_state,) if recovery else (st.session_state,plan,key), width="stretch")
                            if status:
                                st.button("Remover", key="fin06b1_remove_"+key,
                                          on_click=remove_adoption, args=(st.session_state,plan,key),
                                          width="stretch", type="tertiary")
    if view["signed_bars"]:
        st.caption("Barras à esquerda do zero são ajustes/deduções, não receitas. Escala comum a todas as parcelas.")
    elif not view["proportional"]:
        st.caption("Valores conhecidos; percentuais omitidos quando há deduções ou lacunas.")
    else:
        st.caption("Percentuais do subtotal considerado; barras na escala da maior parcela.")
    st.caption("Despesas sem preço não foram somadas. Ajustes da fonte não são despesas. Fontes e condições na composição abaixo.")


def _priority_detail(report, item):
    if item["key"] == "italy" and report["italy_days"] != report["italy_reference_days"] and not report.get("italy_hypothesis_applied",report["italy_hypothesis_adopted"]):
        return f'{report["italy_days"]} dias no roteiro, mas provisão de cerca de {report["italy_reference_days"]} dias.'
    return item["fact"].split(". ", 1)[0].rstrip(".") + "."


def _render_primary_priority(report, view):
    if not view["priorities"]:
        return
    item = view["priorities"][0]
    st.markdown('<div class="fin06b2-primary-note"><strong>Principal atenção: '
                + html_safe(item["title"]) + '</strong><small>'
                + html_safe(_priority_detail(report,item)) + '</small></div>',
                unsafe_allow_html=True)


def _render_compact_priorities(report, view):
    st.markdown(section_heading("PRIORIDADES", "O que merece nossa atenção?",
                                variant="compact"), unsafe_allow_html=True)
    # The first priority is already visible immediately below the KPIs.
    items = view["priorities"][1:3]
    if not view["priorities"]:
        st.caption("Nenhuma prioridade específica identificada; consulte a memória de cálculo.")
    elif items:
        for column, item in zip(st.columns(len(items), gap="small"), items):
            detail = _priority_detail(report,item)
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


def _reserve_amount(value):
    return "A pesquisar" if value is None else money_brl(value).replace("R$ ", "R$\u00a0")


def _reserve_rows(rows, *, scenarios=False):
    """Semantic read-only markup; all values come from the existing envelope."""
    css = "ux155-reserve-scenarios" if scenarios else "ux155-reserve-list"
    return '<dl class="'+css+'">'+''.join(
        '<div><dt>'+html_safe(label)+'</dt><dd>'+html_safe(_reserve_amount(value))+'</dd></div>'
        for label,value in rows)+'</dl>'


def render_planning_reserve(report,plan, *, summary_slot=None, cash_slot=None):
    """Same partial envelope across consumers; no writes to plan or rates."""
    if report.get("projection_mode")!="grounded":
        return
    from financial_dashboard_model import planning_reserve_summary
    try:
        envelope=planning_reserve_summary(report,plan)
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError):
        envelope=None
    promoted = summary_slot is not None
    if envelope is None:
        if promoted:
            with summary_slot:
                st.caption("Quanto reservar: recomendação indisponível; revise a composição.")
            with cash_slot:
                deposit = report.get("deposit_brl")
                st.markdown("**Caução reembolsável da referência do roteiro:** "+("A pesquisar" if deposit is None else money_brl(deposit)))
                st.caption("Caixa de planejamento indisponível.")
        else:
            st.caption("Envelope financeiro indisponível; revise a composição.")
        return
    if promoted:
        with summary_slot:
            st.metric("Quanto reservar (indicativo, sem caução)",money_brl(envelope["recommended_brl"]))
            st.caption("Envelope parcial; não é garantia de suficiência.")
        with cash_slot:
            # A nonbreaking currency space preserves the monetary token on
            # narrow screens; the label can still wrap independently.
            for label,key in (("Caução reembolsável para planejamento","deposit_brl"),
                              ("Caixa com caução conhecida","cash_with_known_deposit_brl")):
                value=envelope[key]
                amount="A pesquisar" if value is None else money_brl(value).replace("R$ ", "R$\u00a0")
                st.markdown("**"+label+":** "+amount)
    with st.expander("Entender a recomendação" if promoted else "Quanto reservar para a viagem?",expanded=False):
        if not promoted:
            st.markdown("**Caixa recomendado indicativo (sem caução): "+money_brl(envelope["recommended_brl"])+"**")
        else:
            st.markdown("**Subtotal sem reserva geral:** "+money_brl(envelope["ledger_total_brl"]-envelope["general_reserve_brl"]))
            st.caption("Pode incluir a margem italiana; não equivale às despesas antes das margens.")
            st.markdown("**Reserva de emergência:** "+money_brl(envelope["general_reserve_brl"])+" · já incluída no subtotal.")
            if report.get("deposit_brl") != envelope["deposit_brl"]:
                value=report.get("deposit_brl")
                st.caption("Caução da referência do roteiro: "+("A pesquisar" if value is None else money_brl(value))+"; distinta da caução de planejamento do envelope.")
        st.caption("Envelope parcial de planejamento, não custo final, teto ou garantia de suficiência. "
                   "Cenários econômico, provável e conservador são hipóteses de faixa, não probabilidades.")
        st.markdown(_reserve_rows([
            ("Custo econômico indicativo",envelope["economy_brl"]),
            ("Custo provável indicativo",envelope["likely_brl"]),
            ("Custo conservador parcial",envelope["conservative_brl"]),
        ],scenarios=True),unsafe_allow_html=True)
        totals=[("Subtotal canônico com reservas",envelope["ledger_total_brl"])]
        if not promoted:
            totals.extend((("Caução reembolsável separada",envelope["deposit_brl"]),
                           ("Caixa com caução conhecida",envelope["cash_with_known_deposit_brl"])))
        st.markdown(_reserve_rows(totals),unsafe_allow_html=True)
        with st.expander("Memória do envelope",expanded=False):
            st.markdown(_reserve_rows([(label,envelope[key]) for label,key in (
                ("Despesas consideradas sem margens","expenses_before_margins_brl"),
                ("Complemento provisório de passeios","pending_outings_provision_brl"),
                ("Alta da faixa de moradia","housing_upside_brl"),
                ("Alta da faixa italiana","italy_upside_brl"),
                ("Alta da faixa de pernoites externos","outing_hotel_upside_brl"),
                ("Risco de alocação de taxas","tax_allocation_risk_brl"),
                ("Reserva geral reincluída uma vez","general_reserve_brl"),
                ("Margem italiana residual","italy_margin_remaining_brl"),
            )]),unsafe_allow_html=True)
            st.caption("Margem italiana original no ledger: "+money_brl(envelope["italy_margin_in_ledger_brl"])+
                       "; absorve a alta italiana antes de reincluir o saldo.")
            if envelope["italy"]:
                italy=envelope["italy"]
                st.caption("Hospedagem italiana (com tributos conhecidos): "+
                           " / ".join(money_brl(italy[k]) for k in ("economy_brl","likely_brl","conservative_brl"))+
                           " · "+italy["limitations"])
        alternative=envelope["explicit_outing_alternative"]
        if alternative:
            st.markdown("**Alternativa com faixa FIN04A**")
            st.write("Caixa indicativo sem caução: "+" – ".join(money_brl(x) for x in alternative["recommended_brl"]))
            st.caption("Hipótese alternativa, não altera a recomendação principal. Substitui o complemento provisório, não acumula ambos.")
            if alternative["below_historical_provision"]:
                st.warning("O adicional informado começa abaixo da provisão histórica restante. "
                           "Não interprete a diferença como economia nem como cobertura das despesas pendentes.")
            if alternative["cash_with_known_deposit_brl"] is not None:
                st.caption("Caixa com caução conhecida: "+" – ".join(money_brl(x) for x in alternative["cash_with_known_deposit_brl"]))
        with st.expander("Sensibilidade cambial parcial (não somada ao caixa)",expanded=False):
            stress=envelope["currency_sensitivity"]
            if any(stress["native_exposure"].values()):
                st.caption("Exposição automática reconciliada: "+
                           " · ".join(f"{cur} {value:,.2f}" for cur,value in stress["native_exposure"].items() if value)+
                           " · equivalente considerado: "+money_brl(stress["exposed_brl"]))
                for case in stress["cases"]:
                    st.write(f'+{case["percent"]}% EUR/CHF: '+money_brl(case["delta_brl"])+" de diferença nas parcelas expostas")
                    st.caption("Câmbio hipotético: "+" · ".join(f'{cur} R$ {rate:.3f}' for cur,rate in case["rates"].items())+
                               " · "+ " / ".join(f'{cur}: {money_brl(value)}' for cur,value in case["delta_by_currency_brl"].items()))
            else:
                st.caption("Sem exposição automática reconciliada; risco cambial não quantificado.")
            st.caption("Parcelas consideradas fora do stress: "+money_brl(stress["unassessed_brl"])+
                       " (origem/decisão não reprecificada); BRL fixo documentado: "+money_brl(stress["fixed_brl"])+
                       f'. {len(stress["unknown_keys"])} rubrica(s) sem valor. Reservas e ajustes não fazem parte desta decomposição.')
        if envelope["issues"]:
            st.caption("Há condições e despesas ainda a verificar; as faixas são parciais.")
            with st.expander("Limitações e condições ("+str(len(envelope["issues"]))+")",expanded=False):
                for issue in envelope["issues"]:
                    st.caption(issue)


def render_financial_dashboard(report, plan, view, *, reference_view=None, durability=None, show_reserve=True, show_kpis=True, stage_details=None):
    """Presentation only; caller owns the subtotal, range and widgets."""
    cards = kpi_cards([
        {"name": "Despesas sem reserva", "value": money_brl(view["expenses_brl"]),
         "hint": "Parcelas consideradas", "icon": "▤"},
        {"name": "Reserva de emergência", "value": money_brl(view["reserve_brl"]),
         "hint": "Já incluída no subtotal", "icon": "◈"},
        {"name": "Caução reembolsável",
         "value": "A pesquisar" if report["deposit_brl"] is None else money_brl(report["deposit_brl"]),
         "hint": "Separada das despesas", "icon": "◎"},
    ])
    if show_kpis:
        with st.container(key="fin06b2_kpis"):
            for col, markup in zip(st.columns(3, gap="small"), cards):
                col.markdown(markup, unsafe_allow_html=True)
    if durability:
        st.caption("Salvamento do conjunto de decisões: "+durability["label"]+" · "+durability["hint"])
    if not report.get("italy_hypothesis_applied",report["italy_hypothesis_adopted"]) and report["italy_days"] != report["italy_reference_days"]:
        st.warning(f'Itália: provisão de cerca de {report["italy_reference_days"]} dias para um roteiro de '
                   f'{report["italy_days"]} dias. O valor não foi recalculado para a duração atual.')
    if base_country(plan["base_city"]) != "França":
        st.warning("Base fora da França: provisões herdadas não são preços locais confirmados.")
    _render_primary_priority(report,view)
    if report.get("projection_mode")=="grounded":
        st.caption("Parcelas automáticas, adoções e provisões coexistem apenas quando não se sobrepõem. Valores sem evidência ficam a pesquisar; um subtotal menor não comprova economia.")
    if show_reserve:
        render_planning_reserve(report,plan)
    _render_decision_cards(report,plan,view,reference_view)
    _render_compact_priorities(report,view)
    with (stage_details if stage_details is not None else st).expander("As duas etapas da viagem"):
        city = hypothetical_city_name(plan["base_city"], base_options(include_candidates=True))
        st.markdown(f'**Lua de mel na Itália · {report["italy_days"]} dias** · {_amount(view["by_key"].get("italy"))}')
        st.markdown(f'**Temporada em {city} · {report["base_days"]} dias / {housing_window(plan)["nights"]} noites**')
        st.caption(f'Moradia: {_amount(view["by_key"].get("housing"))} · '
                   f'{len(report["destination_ids"])} destinos · passeios: {_amount(view["by_key"].get("outings"))}')
        st.caption("Passagens, seguro, taxas gerais e reserva não foram atribuídos arbitrariamente a uma etapa.")
