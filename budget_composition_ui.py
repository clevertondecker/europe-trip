"""FIN03A read-only presentation, inside existing budget simulation."""
import streamlit as st
from data_model import money_brl
from budget_composition_model import compose_budget


def render_budget_composition(scenario,budget,result,**context):
    report=compose_budget(scenario,budget,result,**context)
    st.markdown("#### Composição do valor necessário")
    st.caption("Dois adultos · "+report["source"]+" · estimativa condicional, não preço contratado.")
    if report["window"]:
        w=report["window"]
        st.caption(f'{report["days"]} dias de consumo · {w["nights"]} noites na base · {w["checkin"]} a {w["checkout"]}.')
    st.markdown("Despesas estimadas sem reserva: **"+money_brl(report["expense_brl"])+"** · reserva: **"+
                money_brl(report["reserve_brl"])+"** · valor necessário estimado: **"+money_brl(report["total_brl"])+"**.")
    if report["deposit_brl"] is None:
        st.caption("Caução: desconhecida. Recursos totais com caução ainda não calculáveis.")
    else:
        st.caption("Caução fora da despesa: "+money_brl(report["deposit_brl"])+
                   " · recursos de referência incluindo reserva e caução conhecida: "+
                   money_brl(report["resources_with_known_deposit_brl"])+". Não é cronograma de pagamento.")
    st.info("Composição reconciliada com o cálculo existente; premissas e preços de 2027 ainda incompletos. "
            "Despesas desconhecidas podem elevar o valor necessário.")
    st.dataframe([{"Categoria":r["label"],"Verba original (R$)":money_brl(r["original_brl"]),
                   "Simulado (R$)":money_brl(r["amount_brl"]),"Variação (R$)":money_brl(r["delta_brl"]),
                   "Origem":r["origin"],"Escopo e limitações":r["detail"]} for r in report["rows"]],
                 hide_index=True,width="stretch")
    st.markdown("**Pendências que podem mudar o orçamento**")
    for item in report["pending"]:
        st.caption("• "+item)
    return report
