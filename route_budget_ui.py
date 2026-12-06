"""FIN04A read-only itinerary estimate; no mutation of plan or historical budget."""
import hashlib
import json

import streamlit as st
from data_model import money_brl
from route_budget_model import itinerary_cost_basis, route_budget_projection


def render_route_budget(data, source_live, plan, *, context="summary", result=None,
                        eur_fx=6.3, chf_fx=7.1, target=None):
    st.markdown("#### Estimativa baseada no roteiro")
    st.caption("Dois adultos · cálculo independente da meta financeira · não é cotação fechada.")
    try:
        basis = itinerary_cost_basis(data, source_live, plan) if result is None else result
        report = route_budget_projection(plan, basis, eur_fx=eur_fx, chf_fx=chf_fx, target=target)
    except ValueError as exc:
        st.warning("Estimativa do roteiro indisponível: " + str(exc))
        return None
    if not report["available"]:
        st.warning("Não foi possível validar os destinos escolhidos. A verba histórica permanece separada; não há total do roteiro.")
        return report
    st.caption(f'{report["base_id"].capitalize()} · {report["base_days"]} dias na base · '
               f'{report["italy_days"]} dias na Itália · {len(report["destination_ids"])} destinos europeus selecionados.')
    if report["destination_ids"]:
        st.caption("Destinos: " + ", ".join(report["destination_ids"]))
    st.markdown("Provisões das demais despesas, incluindo reserva: **" +
                money_brl(report["other_provisions_with_reserve_brl"]) + "**")
    st.markdown("Passeios selecionados — referências monetárias disponíveis: **" +
                money_brl(report["known_outings_brl"]) + "**")
    st.caption("Verba de passeios do cálculo de partida retirada: " +
               money_brl(report["historical_outing_provision_brl"]) +
               ". Não é somada novamente nem usada como piso.")
    st.metric("Subtotal parcial da viagem (inclui reserva)", money_brl(report["partial_total_brl"]))
    st.warning("Subtotal parcial, não valor final necessário nem economia confirmada. "
               "Preços pendentes e provisões históricas ainda podem alterar o total.")
    st.caption(f'Câmbio dos passeios: R$ {eur_fx:g}/€ e R$ {chf_fx:g}/CHF. '
               "Uma ida e volta ilustrativa para o casal por destino, não por atração. "
               "Não confirma bilhete de retorno, roteiro agrupado, nem preço de 2027.")
    if not report["italy_hypothesis_adopted"]:
        st.caption("Itália: mantém a provisão histórica; alterações de duração exigem hipótese italiana própria nas Simulações.")
    st.caption("Moradia, alimentação, voos e demais despesas ainda usam as hipóteses de partida ou as substituições adotadas nesta simulação. Caução não incluída.")
    if report["breakdown"]:
        st.dataframe([{"Item": r["item"], "Moeda": r["currency"],
                       "Valor de referência": r["known_eur"], "Condição": r["condition"]}
                      for r in report["breakdown"]], hide_index=True, width="stretch")
    if report["pending"] or report["conditional"]:
        with st.expander("Custos pendentes e condições", expanded=True):
            for item in (*report["pending"], *report["conditional"]):
                st.text("• " + item)
    # Scope hypotheses to the actual itinerary and cost inputs; changed routes
    # or plan revisions must not silently reuse an unrelated private range.
    scope = hashlib.sha256(json.dumps({
        "context": context, "plan": plan["plan_id"], "revision": plan.get("revision"),
        "base": plan["base_city"], "departure": plan["departure_date"],
        "days": plan["total_days"], "italy": plan["italy_days"],
        "packages": plan.get("packages", {}), "visits": plan.get("flexible_visits", []),
        "assignments": plan.get("assignments", {}),
        "known": report["known_by_currency"], "pending": report["pending"],
        "conditional": report["conditional"], "fx": [eur_fx, chf_fx],
    }, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]
    if report["destination_ids"] and report["pending"]:
        with st.expander("Simular custos adicionais dos passeios (opcional)"):
            st.caption("Informe uma faixa para despesas ainda não incluídas acima, sem repetir "
                       "bilhetes conhecidos, alimentação diária ou moradia principal. "
                       "Esta faixa é uma hipótese sua, não uma cotação pesquisada.")
            enabled = st.checkbox("Incluir faixa hipotética", key="fin04a_range_" + scope)
            if enabled:
                c1, c2 = st.columns(2)
                low = c1.number_input("Adicional mínimo (R$)", min_value=0., max_value=10000000.,
                                      value=None, step=100., key="fin04a_low_" + scope)
                high = c2.number_input("Adicional máximo (R$)", min_value=0., max_value=10000000.,
                                       value=None, step=100., key="fin04a_high_" + scope)
                if low is None or high is None:
                    st.caption("Informe os dois valores; campos vazios não significam zero.")
                else:
                    try:
                        report = route_budget_projection(plan, basis, eur_fx=eur_fx, chf_fx=chf_fx,
                                                         pending_range=(low, high), target=target)
                    except ValueError as exc:
                        st.warning(str(exc))
                    else:
                        a, b = report["conditional_range_brl"]
                        st.markdown("Faixa de valor da viagem com a hipótese: **" + money_brl(a) +
                                    " – " + money_brl(b) + "**.")
                        st.caption("Faixa condicional; demais provisões e preços de 2027 continuam a validar.")
    if report["target_brl"] is not None:
        diff = report["partial_difference_to_target_brl"]
        st.caption("Diferença aritmética do subtotal para a meta: " + money_brl(diff) +
                   ". Não é margem disponível.")
        if report["range_difference_to_target_brl"] is not None:
            a, b = report["range_difference_to_target_brl"]
            st.caption("Diferença da faixa hipotética para a meta: " + money_brl(a) + " a " + money_brl(b) + ".")
    return report
