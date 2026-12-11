"""FIN03A read-only presentation, inside existing budget simulation."""
import streamlit as st
from data_model import money_brl
from formatting import brl
from budget_composition_model import compose_budget


def render_budget_composition(scenario,budget,result,**context):
    report=compose_budget(scenario,budget,result,**context)
    st.markdown("#### Composição do valor necessário")
    st.caption("Dois adultos · "+report["source"]+" · estimativa condicional, não preço contratado.")
    st.caption(f'Variações em relação à referência selecionada {report["reference_label"]} · '
               f'{report["reference_days"]} dias de viagem / {report["reference_base_days"]} dias na base · '
               f'total original {money_brl(report["reference_total_brl"])}. '
               "Não é necessariamente a referência oficial do plano.")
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
    if report["composition_reconciled"]:
        st.info("Composição reconciliada com o cálculo existente; premissas e preços de 2027 ainda incompletos. "
                "Despesas desconhecidas podem elevar o valor necessário.")
    else:
        st.error("Composição inconsistente: não utilizar a tabela como orçamento reconciliado. "
                 "O total do cálculo existente foi preservado, mas requer revisão.")
        st.caption("Diferença não alocada: "+money_brl(report["unexplained_brl"])+
                   " · diferença da fonte: "+money_brl(report["source_gap_brl"])+
                   " · diferença de agregados: "+money_brl(report["split_gap_brl"])+".")
        for issue in report["issues"]:
            st.caption(issue)
    st.dataframe([{"Categoria":r["label"],"Verba original (R$)":brl(r["original_brl"],missing="Sem parcela equivalente"),
                   "Simulado (R$)":brl(r["amount_brl"],missing="Não aplicável" if r.get("coverage")=="not_applicable" else "A pesquisar"),
                   "Variação (R$)":brl(r["delta_brl"],missing="Não comparável"),
                   "Origem":r["origin"],"Escopo e limitações":r["detail"]} for r in report["rows"]],
                 hide_index=True,width="stretch")
    st.markdown("**Pendências que podem mudar o orçamento**")
    for item in report["pending"]:
        st.text("• "+item)
    return report


def render_composition_margin_notice(result,report):
    """Only interpret the optional target when the displayed ledger reconciles."""
    if not report["composition_reconciled"]:
        st.warning("Margem apenas aritmética: revise a composição inconsistente antes de avaliar a meta.")
    elif result["status"]=="cobertura_parcial":
        st.warning("Cobertura incompleta: não há margem comparável à meta.")
    elif result["status"]=="acima_do_teto":
        st.info("O valor estimado supera a meta opcional; isso não invalida a viagem.")
    elif result["status"]=="apertado":
        st.warning("Orçamento apertado: menos de 5% de margem adicional ao valor já reservado "
                   "para emergências. Os preços de 2027 ainda são incertos.")
    elif result["status"]=="margem_condicional":
        st.info("Há pelo menos 5% de margem adicional à reserva contabilizada, "
                "mas isso ainda depende de cotações reais e das despesas pendentes.")
