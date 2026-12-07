"""FIN05C comparison of the current plan and the single existing simulation."""
import streamlit as st
from html import escape
from data_model import money_brl
from formatting import brl
from base_scenario_model import base_options, hypothetical_city_name
from financial_comparison_model import compare_route_estimates
from financial_dashboard_model import dashboard_projection
from financial_quote_handoff import open_financial_quotes
from financial_dashboard_ui import render_financial_priorities


def _delta(value):
    if value is None:
        return "Não comparável"
    return ("+" if value > 0 else "−" if value < 0 else "") + money_brl(abs(value))


def open_alternative_quotes(state):
    """One-shot navigation intent; the destination validates the actual draft."""
    open_financial_quotes(state, "alternative")


def render_financial_comparison(current, alternative):
    st.markdown("### Roteiro atual × alternativa")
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
            st.markdown("#### Prioridades da alternativa simulada")
            st.caption("Somente a alternativa está disponível para esta análise; não há delta comparativo.")
            render_financial_priorities(alternative_view["priorities"])
        st.button("Consultar cotações", key="fin05c_open_quotes",
                  on_click=open_alternative_quotes, args=(st.session_state,))
        return
    options = base_options(include_candidates=True)
    for column, label, report, projection in zip(
            st.columns(2), ("Roteiro atual", "Alternativa simulada"),
            (current, alternative), (view["current"], view["alternative"])):
        with column:
            with st.container(border=True):
                st.markdown("**" + label + "**")
                st.markdown(hypothetical_city_name(report["base_id"], options))
                st.caption(f'{report["italy_days"] + report["base_days"]} dias · '
                           f'Itália {report["italy_days"]} · base {report["base_days"]}')
                st.metric("Subtotal parcial · " + label.lower(), money_brl(projection["total_brl"]))
                st.caption("Reserva incluída: " + money_brl(projection["reserve_brl"]))
                st.caption("Caução fora do subtotal: " + brl(report["deposit_brl"], missing="A pesquisar"))
                st.caption(str(report["reference_source"]) + " · " + str(report["reference_label"]))
                st.caption(f'Passeios: R$ {report["fx_eur"]:g}/€ · R$ {report["fx_chf"]:g}/CHF')
                if not report["italy_hypothesis_adopted"] and report["italy_days"] != report["italy_reference_days"]:
                    st.warning(f'Itália: provisão de {report["italy_reference_days"]} dias não recalculada.')
    st.markdown("**Diferença aritmética dos subtotais parciais: " + _delta(view["partial_delta_brl"]) + "**")
    st.caption("Alternativa menos roteiro atual. Não é economia confirmada, margem disponível ou comparação de preços finais. "
               "Os subtotais incluem provisões e excluem despesas ainda não precificadas.")
    left, right = st.columns(2)
    left.markdown("**Despesas sem reserva:** " + _delta(view["expense_delta_brl"]))
    right.markdown("**Reserva:** " + _delta(view["reserve_delta_brl"]))
    if view["reserve_delta_brl"]:
        st.caption("Alterar a reserva muda os recursos protegidos, não o custo das despesas.")
    if view["assumptions_differ"]:
        st.info("Premissas financeiras diferentes: confira as parcelas consideradas.")
    incomplete = any(
        (not report["italy_hypothesis_adopted"] and report["italy_days"] != report["italy_reference_days"])
        or report["price_state"] in ("unknown", "partial")
        for report in (current, alternative))
    if view["coverage_differs"] or incomplete:
        st.warning("Cobertura ou escopo diferente, ou despesas ainda incompletas: não escolha pelo menor subtotal.")
    st.markdown("#### Prioridades da alternativa simulada")
    render_financial_priorities(view["alternative"]["priorities"])
    st.button("Consultar cotações", key="fin05c_open_quotes",
              on_click=open_alternative_quotes, args=(st.session_state,))
    st.markdown("#### O que explica a diferença?")
    rows = sorted(view["rows"], key=lambda r: (r["delta_brl"] is None,
                  -abs(r["delta_brl"] or 0)))
    scale = max((abs(r["delta_brl"]) for r in rows if r["delta_brl"] is not None), default=0)
    for row in rows:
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
    if alternative["conditional_range_brl"] is not None:
        low, high = alternative["conditional_range_brl"]
        st.caption("Faixa adicional somente da alternativa: " + money_brl(low) + " a " + money_brl(high)
                   + ". Não entra nos subtotais comparados.")
    if alternative["target_brl"] is not None:
        st.caption("Meta opcional: " + money_brl(alternative["target_brl"]) +
                   " · diferença aritmética da alternativa: " + _delta(alternative["partial_difference_to_target_brl"]))
    with st.expander("Pendências e condições de cada roteiro"):
        for label, report in (("Roteiro atual", current), ("Alternativa", alternative)):
            st.markdown("**" + label + "**")
            for item in dict.fromkeys((*report["pending"], *report["conditional"], *report["other_pending"])):
                st.text("• " + item)
