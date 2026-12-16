"""FIN05C comparison of the current plan and the single existing simulation."""
import streamlit as st
from html import escape
from data_model import money_brl
from formatting import brl
from base_scenario_model import base_options, hypothetical_city_name
from financial_comparison_model import compare_route_estimates
from financial_dashboard_model import dashboard_projection
from stage_expense_distribution_ui import (stage_amount as _stage_amount,
    render_stage_distribution, deposit_label, STAY_KEYS, SHARED_KEYS)
from financial_quote_handoff import open_financial_quotes
from financial_dashboard_ui import render_financial_priorities
from route_budget_ui import outing_amount_label


def _delta(value):
    if value is None:
        return "Não comparável"
    return ("+" if value > 0 else "−" if value < 0 else "") + money_brl(abs(value))


def open_alternative_quotes(state):
    """One-shot navigation intent; the destination validates the actual draft."""
    open_financial_quotes(state, "alternative")


def _render_outing_context(report):
    st.caption(f'{len(report["destination_ids"])} destinos europeus selecionados.')
    st.caption("Passeios: " + outing_amount_label(report))
    st.caption(f'Câmbio dos passeios: R$ {report["fx_eur"]:g}/€ · R$ {report["fx_chf"]:g}/CHF')


def _render_alternative_range_and_target(report):
    if report["conditional_range_brl"] is not None:
        low, high = report["conditional_range_brl"]
        st.markdown("Com adicionais hipotéticos: **" + money_brl(low) + " – " + money_brl(high) + "**.")
        st.caption("Total parcial mais a faixa informada de despesas adicionais dos passeios; não entra no subtotal comparado. "
                   "Não é previsão probabilística; outras despesas ainda podem variar.")
    if report["target_brl"] is not None:
        st.caption("Meta de comparação: " + money_brl(report["target_brl"]) +
                   " · diferença aritmética da alternativa (não é margem disponível): " +
                   _delta(report["partial_difference_to_target_brl"]))
        if report["range_difference_to_target_brl"] is not None:
            low, high = report["range_difference_to_target_brl"]
            st.caption("Diferença da faixa hipotética para a meta: " + _delta(low) + " a " + _delta(high) + ".")


def _comparison_resources(projection, report):
    """Keep each resource separate, without deriving a new subtotal."""
    rows = (("Despesas sem reserva geral", money_brl(projection["expenses_brl"])),
            ("Reserva incluída", money_brl(projection["reserve_brl"])),
            ("Caução fora do subtotal", brl(report["deposit_brl"], missing="A pesquisar")))
    return '<dl class="ux155-comparison-resources">'+''.join(
        '<div><dt>'+escape(label)+'</dt><dd>'+escape(value.replace("R$ ", "R$\u00a0"))+'</dd></div>'
        for label,value in rows)+'</dl>'


def render_financial_comparison(current, alternative, *, primary_summary=False, details_container=None,
                                audit_container=None, priority_action=None):
    st.markdown("### Roteiro atual × alternativa")
    if not primary_summary:
        st.caption("Dois adultos · o roteiro salvo não é alterado pela simulação.")
    try:
        view = compare_route_estimates(current, alternative)
    except ValueError:
        view = None
    if view is None:
        st.warning("Comparação indisponível: uma das estimativas não está reconciliada ou disponível.")
        try:
            alternative_view = dashboard_projection(alternative) if alternative is not None else None
        except ValueError:
            alternative_view = None
        if alternative_view is not None:
            if primary_summary:
                st.markdown("**Alternativa simulada · sem comparação**")
                city = hypothetical_city_name(alternative["base_id"], base_options(include_candidates=True))
                st.caption(f'{city} · {alternative["italy_days"]} dias Itália · '
                           f'{alternative["base_days"]} dias base.')
                st.caption(str(alternative["reference_source"]) + " · " + str(alternative["reference_label"]))
                if not alternative.get("italy_hypothesis_applied",alternative["italy_hypothesis_adopted"]) and alternative["italy_days"] != alternative["italy_reference_days"]:
                    st.warning(f'Itália: provisão de {alternative["italy_reference_days"]} dias não recalculada.')
                st.metric("Subtotal das despesas consideradas", money_brl(alternative_view["total_brl"]))
                st.caption("Inclui reserva de " + money_brl(alternative_view["reserve_brl"]) +
                           " · caução fora: " + brl(alternative["deposit_brl"], missing="A pesquisar") +
                           ". Não é custo final.")
                _render_outing_context(alternative)
                _render_alternative_range_and_target(alternative)
        from contextlib import nullcontext
        with details_container if details_container is not None else nullcontext():
            if alternative_view is not None:
                st.markdown("#### Prioridades da alternativa simulada")
                st.caption("Somente a alternativa está disponível para esta análise; não há delta comparativo.")
                render_financial_priorities(alternative_view["priorities"], compact=primary_summary,
                                            on_priority=priority_action,context="alternative")
            st.button("Consultar cotações", key="fin05c_open_quotes",
                      on_click=open_alternative_quotes, args=(st.session_state,))
        return
    options = base_options(include_candidates=True)
    incomplete = any(
        (not report.get("italy_hypothesis_applied",report["italy_hypothesis_adopted"]) and report["italy_days"] != report["italy_reference_days"])
        or report.get("italy_estimate_coverage") in ("partial","unknown")
        or report.get("stay_estimate_coverage") in ("partial","unknown")
        or report["price_state"] in ("unknown", "partial")
        for report in (current, alternative))
    if view["coverage_differs"] or incomplete:
        st.warning("Escopo ou cobertura diferente; despesas podem estar incompletas. Não escolha pelo menor subtotal.")
    for column, label, report, projection in zip(
            st.columns(2, gap="small"), ("Roteiro atual", "Alternativa simulada"),
            (current, alternative), (view["current"], view["alternative"])):
        with column:
            with st.container(key="ux137f_compare_"+("current" if label=="Roteiro atual" else "alternative"),border=True,gap="small"):
                st.markdown("**" + label + "**")
                city=hypothetical_city_name(report["base_id"], options)
                duration=(f'{report["italy_days"] + report["base_days"]} dias · '
                          f'Itália {report["italy_days"]} · base {report["base_days"]}')
                if primary_summary:
                    st.caption(city+" · "+duration)
                else:
                    st.markdown(city)
                    st.caption(duration)
                metric_label = ("Subtotal das despesas consideradas" if primary_summary and label == "Alternativa simulada"
                                else "Subtotal parcial · " + label.lower())
                st.metric(metric_label, money_brl(projection["total_brl"]))
                st.markdown(_comparison_resources(projection,report),unsafe_allow_html=True)
                # Source, currency and selected outings remain available below;
                # avoid repeating secondary data inside the two primary cards.
                source_label="Projeção fundamentada" if report.get("projection_mode")=="grounded" else "Referência histórica"
                outings_label="Passeios: " + outing_amount_label(report)
                if primary_summary:
                    st.caption(source_label+" · "+outings_label)
                else:
                    st.caption(source_label)
                    st.caption(outings_label)
                if not report.get("italy_hypothesis_applied",report["italy_hypothesis_adopted"]) and report["italy_days"] != report["italy_reference_days"]:
                    st.warning(f'Itália: provisão de {report["italy_reference_days"]} dias não recalculada.')
    with st.container(key="ux137f_delta",border=True,gap="small"):
        st.markdown("**Diferença aritmética dos subtotais parciais: " + _delta(view["partial_delta_brl"]) + "**")
        if view["partial_delta_brl"] is None:
            st.caption("Escopo ou cobertura não certificados para comparação dos subtotais. "
                       "Os valores permanecem disponíveis separadamente; não há diferença total calculada.")
        st.markdown('<dl class="ux155-comparison-deltas">'+''.join(
            '<div><dt>'+escape(label)+'</dt><dd>'+escape(_delta(value).replace("R$ ", "R$\u00a0"))+'</dd></div>'
            for label,value in (("Despesas sem reserva",view["expense_delta_brl"]),
                                ("Reserva",view["reserve_delta_brl"])))+'</dl>',unsafe_allow_html=True)
        st.caption("Alternativa menos roteiro atual. Não é economia confirmada, margem disponível ou comparação de preços finais. "
                   "Os subtotais incluem provisões e excluem despesas ainda não precificadas.")
        if view["reserve_delta_brl"]:
            st.caption("Alterar a reserva muda os recursos protegidos, não o custo das despesas.")
    if view["assumptions_differ"]:
        st.info("Premissas financeiras diferentes: confira as parcelas consideradas.")
    _render_alternative_range_and_target(alternative)
    from contextlib import nullcontext
    with details_container if details_container is not None else nullcontext():
        st.markdown("#### Prioridades da alternativa simulada")
        render_financial_priorities(view["alternative"]["priorities"], compact=primary_summary,
                                    on_priority=priority_action,context="alternative")
        st.button("Consultar cotações", key="fin05c_open_quotes",
                  on_click=open_alternative_quotes, args=(st.session_state,))
    audit = audit_container if audit_container is not None else st.expander("Detalhes da comparação financeira")
    with audit:
        st.markdown("#### Escopo, câmbio e fontes dos dois roteiros")
        for label, report in (("Roteiro atual",current),("Alternativa simulada",alternative)):
            st.markdown("**"+label+" · "+hypothetical_city_name(report["base_id"],options)+"**")
            st.caption(f'{len(report["destination_ids"])} destinos europeus selecionados.')
            st.caption(f'Câmbio dos passeios: R$ {report["fx_eur"]:g}/€ · R$ {report["fx_chf"]:g}/CHF')
            st.caption(str(report["reference_source"])+" · "+str(report["reference_label"]))
        st.markdown("#### O que explica a diferença nas despesas?")
        changed = sorted((row for row in view["rows"] if row["key"] not in ("reserve", "reconciliation")
                          and row["delta_brl"] is not None and row["delta_brl"] != 0),
                         key=lambda row: (-abs(row["delta_brl"]), row["key"]))
        scale = max((abs(row["delta_brl"]) for row in changed), default=0)
        if not changed:
            st.caption("Nenhuma diferença de despesa quantificada por categoria. Isso não comprova equivalência de custos.")
        elif len(changed) > 3:
            st.caption("Três maiores diferenças aritméticas de despesas; todas as categorias estão na memória abaixo.")
        reconciliation = next((row for row in view["rows"] if row["key"] == "reconciliation"), None)
        if reconciliation and reconciliation["delta_brl"]:
            st.caption("Ajustes de conciliação (não são despesas): " + _delta(reconciliation["delta_brl"]))
        if any(row["delta_brl"] is None for row in view["rows"]):
            st.caption("Há categorias sem diferença comparável; consulte as limitações na memória de cálculo.")
        for row in changed[:3]:
            delta = row["delta_brl"]
            st.markdown("**" + row["label"] + "** · " + _delta(delta))
            st.caption("Atual " + brl(row["current_brl"], missing="A pesquisar") + " → alternativa " + brl(row["alternative_brl"], missing="A pesquisar")
                       + " · " + row["status"])
            if delta is not None and scale and delta:
                width = float(abs(delta) / scale * 50)
                start = 50-width if delta < 0 else 50
                st.markdown(f'<div aria-label="{escape(_delta(delta))}" style="position:relative;height:8px;'
                            'background:rgba(128,128,128,.12);border-radius:4px">'
                            '<span style="position:absolute;left:50%;height:100%;border-left:1px solid currentColor"></span>'
                            f'<span style="position:absolute;left:{start:.3f}%;width:{width:.3f}%;height:100%;'
                            'background:#64748b;border-radius:4px"></span></div>',unsafe_allow_html=True)
        with st.expander("Memória de cálculo comparativa · categorias e origens"):
            st.dataframe([{"Categoria": row["label"], "Atual": brl(row["current_brl"], missing="A pesquisar"),
                           "Alternativa": brl(row["alternative_brl"], missing="A pesquisar"), "Diferença aritmética": _delta(row["delta_brl"]),
                           "Origem atual": row["current_origin"], "Origem alternativa": row["alternative_origin"],
                           "Limitação": row["status"]} for row in view["rows"]], hide_index=True, width="stretch")
        if view["unallocated_delta_brl"]:
            st.caption("Diferença aritmética de parcelas sem delta comparável: "
                       + _delta(view["unallocated_delta_brl"]) + ". Não representa economia.")
        with st.expander("Pendências e condições de cada roteiro"):
            for label, report in (("Roteiro atual", current), ("Alternativa", alternative)):
                st.markdown("**" + label + "**")
                for item in dict.fromkeys((*report["pending"], *report["conditional"], *report["other_pending"])):
                    st.text("• " + item)


# Presentation only: use the canonical groups, never estimate missing rows.
_STAGE_GROUPS = (("italy",), STAY_KEYS, SHARED_KEYS)


def _resource_line(label, values, *, custom):
    def value_markup(value):
        return '<span class="ux137f-money" style="white-space:nowrap">'+escape(value)+'</span>'
    text = "<strong>"+escape(label)+":</strong> "+value_markup(values[0])
    if custom:
        text += (" (salvo e alternativa)" if values[0]==values[1] else
                 " (salvo) · "+value_markup(values[1])+" (alternativa)")
    st.markdown(text,unsafe_allow_html=True)


def render_stage_summaries(slots, current, alternative, *, custom, city_names=None):
    """Summarize the same reconciled ledger; no new prices or stage deltas."""
    def projection(report):
        try:
            return dashboard_projection(report) if report is not None else None
        except ValueError:
            return None
    left, right = projection(current), projection(alternative)
    for slot, keys in zip(slots, _STAGE_GROUPS):
        with slot:
            st.caption("Subtotal parcial das despesas consideradas, não custo final.")
            st.markdown("**Roteiro salvo:** " + _stage_amount(left, keys))
            if custom:
                st.markdown("**Nesta alternativa:** " + _stage_amount(right, keys))
            if keys == ("italy",):
                from italy_expense_distribution_ui import render_italy_distribution
                render_italy_distribution(right if custom else left,
                                          alternative if custom else current,custom=custom)
            projections = [("Roteiro salvo",left,current)]
            if custom:
                projections.append(("Nesta alternativa",right,alternative))
            if keys in (STAY_KEYS, SHARED_KEYS):
                for label, proj, report in projections:
                    if proj is not None and report:
                        city = (city_names or {}).get(report["base_id"], report["base_id"])
                        st.caption(f'{label} · {city} · {report["base_days"]} dias na base')
                render_stage_distribution(right if custom else left,
                                          alternative if custom else current,keys,custom=custom,show_context=False)
            if keys == STAY_KEYS:
                _resource_line("Caução reembolsável fora do subtotal",
                    [deposit_label(proj,report) for _,proj,report in projections],custom=custom)
            if keys == SHARED_KEYS:
                _resource_line("Reserva de emergência (não é consumo)",
                    [_stage_amount(proj,("reserve",)) for _,proj,_ in projections],custom=custom)
                def adjustment_label(proj):
                    if proj is None:
                        return "Indisponível"
                    adjustment=proj["by_key"].get("reconciliation")
                    return money_brl(adjustment["amount_brl"]) if adjustment else "Sem ajuste registrado"
                _resource_line("Ajustes de conciliação (não são despesas)",
                    [adjustment_label(proj) for _,proj,_ in projections],custom=custom)
                if any(proj and proj["by_key"].get("reconciliation")
                       for _,proj,_ in projections):
                    with st.expander("Entender os ajustes de conciliação"):
                        for label, proj, _ in projections:
                            st.markdown("**"+label+"**")
                            adjustment = (proj or {}).get("by_key",{}).get("reconciliation")
                            if not adjustment:
                                st.caption(adjustment_label(proj))
                                continue
                            for row in adjustment["rows"]:
                                st.markdown("**"+row["label"]+":** "+money_brl(row["amount_brl"]))
                                st.caption(row.get("detail") or row["origin"])
                        st.caption("Ajustes de cálculo, não receita ou desconto comercial.")
