"""FIN05C comparison of the current plan and the single existing simulation."""
import streamlit as st
from data_model import money_brl
from base_scenario_model import base_options, hypothetical_city_name
from financial_comparison_model import compare_route_estimates
from ux64_navigation_model import select_public_task


def _money(value):
    return "A pesquisar" if value is None else money_brl(value)


def _delta(value):
    if value is None:
        return "Não comparável"
    return ("+" if value > 0 else "−" if value < 0 else "") + money_brl(abs(value))


def render_financial_comparison(current, alternative):
    st.markdown("### Roteiro atual × alternativa")
    st.caption("Dois adultos · o roteiro salvo não é alterado pela simulação.")
    try:
        view = compare_route_estimates(current, alternative)
    except ValueError:
        view = None
    if view is None:
        st.warning("Comparação indisponível: uma das estimativas não está reconciliada ou disponível.")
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
                st.caption("Caução fora do subtotal: " + _money(report["deposit_brl"]))
                st.caption(str(report["reference_source"]) + " · " + str(report["reference_label"]))
                st.caption(f'Passeios: R$ {report["fx_eur"]:g}/€ · R$ {report["fx_chf"]:g}/CHF')
                if not report["italy_hypothesis_adopted"] and report["italy_days"] != report["italy_reference_days"]:
                    st.warning(f'Itália: provisão de {report["italy_reference_days"]} dias não recalculada.')
    st.markdown("**Diferença aritmética dos subtotais parciais: " + _delta(view["partial_delta_brl"]) + "**")
    st.caption("Alternativa menos roteiro atual. Não é economia confirmada, margem disponível ou comparação de preços finais. "
               "Os subtotais incluem provisões e excluem despesas ainda não precificadas.")
    if view["coverage_differs"]:
        st.info("Premissas ou cobertura diferentes: compare as parcelas e suas origens, não escolha pelo menor subtotal.")
    st.dataframe([{"Categoria": row["label"], "Atual": _money(row["current_brl"]),
                   "Alternativa": _money(row["alternative_brl"]), "Diferença aritmética": _delta(row["delta_brl"]),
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
    st.button("Consultar cotações", key="fin05c_open_quotes",
              on_click=select_public_task, args=(st.session_state, "Orçamento", "Cotações"))
