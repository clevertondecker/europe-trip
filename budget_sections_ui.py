"""Short, non-mutating budget summary and details for UX 3.1 tabs."""
from __future__ import annotations
import streamlit as st
from data_model import calculate_scenario, get_scenario, money_brl
from unified_budget import resolve_french_budget
from official_budget_model import official_budget_for_plan
from quote_research_ui import render_quotes_details
from ux_shared_ui_presentation import page_header, next_action, section_heading
from ux64_navigation_model import select_public_task
from financial_quote_handoff import open_financial_quotes


def render_budget_summary(data:dict,plan:dict,finance_live:bool)->None:
    with st.container(key="ux137f_finance_header",gap="small"):
        st.markdown("## Visão financeira")
        st.caption("Estimativa do roteiro · despesas e pendências.")
    official=official_budget_for_plan(data,finance_live,plan)
    from route_budget_ui import render_route_budget
    dashboard_slot = st.container(key="fin05a_dashboard")
    actions_slot = st.container()
    details_slot = st.container()
    # All groups are mounted on every rerun; no conditional tabs or widget
    # unmounting. Headers are populated only when their contents are available.
    groups, headings = {}, {}
    with details_slot:
        for key in ("costs","evidence","history"):
            group = st.container(key="ux151_fin_details_"+key,gap="small")
            groups[key] = group
            with group:
                headings[key] = st.container(gap="xxsmall")
    with dashboard_slot:
        report = render_route_budget(data, finance_live, plan, context="dashboard",
                                     details_container=details_slot,detail_groups=groups,grounded=True)
    with actions_slot:
        if report is None or not report["available"]:
            st.markdown(next_action(
                "Revisar premissas da viagem",
                "Consulte as referências ou abra a simulação para revisar as hipóteses.",
                variant="compact",
            ),unsafe_allow_html=True)
            st.button("Abrir simulações",key="ux84_go_simulations",type="primary",
                      on_click=select_public_task,args=(st.session_state,"Orçamento","Simulações"))
            st.button("Consultar cotações",key="fin05d_open_quotes",on_click=open_financial_quotes,
                      args=(st.session_state,"official"))
    if report is not None and report["available"]:
        with headings["costs"]:
            st.markdown("#### Custos e hipóteses")
            st.caption("Etapas, passeios e decisões consideradas no orçamento.")
        with headings["evidence"]:
            st.markdown("#### Evidências e condições")
            st.caption("Composição, fontes e parcelas a pesquisar.")
    with headings["history"]:
        st.markdown("#### Histórico e conciliação")
        st.caption("Referências anteriores e ajustes; não somar ao orçamento atual.")
    with groups["history"].expander("Consultar histórico e conciliação"):
        _render_historical_summary(official, finance_live)

def _render_historical_summary(official, finance_live):
    if not official["outings_available"]:
        st.warning("Referência da planilha, sem recálculo dos passeios do roteiro. A verba original de passeios permanece incluída; revise a seleção antiga.")
    scenario=official["scenario"]
    with st.container(key="ux84_finance_metrics"):
        st.markdown("**Referência histórica de orçamento:** "+money_brl(official["total"])+
                    " · **Meta original da planilha:** "+money_brl(scenario["cap_brl"])+
                    " · **Diferença para a meta histórica:** "+money_brl(official["margin"]))
        st.caption("Referência da planilha"+(" + excedente conhecido de passeios." if official["outings_available"]
                   else " · sem recálculo de passeios.")+" Não é a estimativa do roteiro atual.")
    st.caption("Dois viajantes · Itália e "+official["base_country"]+" · valores de referência, "
               "não reservas nem preços finais de setembro–novembro de 2027.")
    if official["country_budget_notice"]:
        st.warning(official["country_budget_notice"])
    if official["margin"] < 0:
        st.warning("A referência histórica supera a meta original.")
    if official["has_unknown_outing_costs"]:
        st.caption("Há componentes de passeio com preço pendente; a margem não é dinheiro livre.")
    if official["planned_days"] != official["reference_days"]:
        st.caption(f'Verba de referência para {official["reference_days"]} dias; roteiro atual de {official["planned_days"]} dias.')
    if not finance_live:
        st.info("Dados financeiros em snapshot histórico. Confirme no Drive antes de reservar.")
    st.markdown(section_heading(
        "DISTRIBUIÇÃO","Principais despesas previstas",
        "Valores de referência por categoria, sem cotação definitiva.",
        variant="compact",
    ),unsafe_allow_html=True)
    rows=[{"Categoria":row["name"],"Valor (R$)":money_brl(row["amount"])}
          for row in scenario["components"]]
    if official["known_excursions_overage_brl"]:
        rows.append({"Categoria":"Excedente conhecido de passeios",
                     "Valor (R$)":money_brl(official["known_excursions_overage_brl"])})
    st.dataframe(rows,hide_index=True,width="stretch",height=265)



def render_budget_details(data:dict,plan:dict,finance_live:bool)->None:
    scenario=get_scenario(data,plan["budget_scenario"])
    baseline=calculate_scenario(scenario)
    french=resolve_french_budget(scenario,finance_live)
    st.markdown(page_header(
        "Detalhamento financeiro", "NOSSA EUROPA 2027 · ORÇAMENTO",
        "Consulte categorias, fontes e lacunas das estimativas cadastradas.",
        variant="compact",
    ),unsafe_allow_html=True)
    from route_budget_ui import render_route_budget
    render_route_budget(data, finance_live, plan, context="details",grounded=True)
    official = official_budget_for_plan(data, finance_live, plan)
    with st.expander("Consultar categorias e fontes da referência histórica"):
        st.markdown("#### Reconciliação da referência histórica")
        st.caption("As categorias abaixo são os valores originais da planilha. "
                   "A estimativa fundamentada acima substitui parcelas compatíveis e mantém lacunas explícitas. "
                   "Não some as duas projeções.")
        labels={"rent":"Moradia","groceries":"Supermercado","dining":"Restaurantes e bares",
                "transport":"Transporte local","excursions":"Passeios"}
        from base_scenario_model import base_country
        from official_budget_model import country_budget_notice
        notice=country_budget_notice(base_country(plan["base_city"]))
        if notice:
            st.warning(notice)
        st.dataframe([{"Categoria":labels[k],"Verba francesa (R$)":money_brl(french["amounts"][k])}
                      for k in ("rent","groceries","dining","transport","excursions")],
                     hide_index=True,width="stretch",height=240)
        st.markdown(section_heading(
            "CUSTOS POR CATEGORIA","Categorias da viagem completa",
            variant="compact",
        ),unsafe_allow_html=True)
        st.bar_chart([{"Categoria":r["name"],"Valor (R$)":r["amount"]}
                      for r in scenario["components"]],
                     x="Categoria",y="Valor (R$)",horizontal=True,height=325)
        st.caption("Total de referência: "+money_brl(baseline["total"])+
                   " · teto: "+money_brl(scenario["cap_brl"])+
                   " · margem: "+money_brl(baseline["balance"]))
        st.caption("Excedente conhecido de passeios: "+money_brl(official["known_excursions_overage_brl"])+
                   " · projeção histórica ajustada: "+money_brl(official["total"])+
                   " · margem nominal ajustada: "+money_brl(official["margin"]))
        if not official["outings_available"] or official["has_unknown_costs"]:
            st.warning("Referência histórica ajustada incompleta; margem nominal não é valor disponível.")
        if abs(baseline["rounding_difference"])>.1:
            st.warning("Há diferença de arredondamento no orçamento. Validar planilha.")
        st.warning("Valores não incluem cotações verificadas de hospedagem mobiliada para "
                   "60 noites nem todas as viagens de trem. Não classifique informação "
                   "desconhecida como €0.")
    render_quotes_details(plan)
    st.link_button("Consultar planilha financeira oficial",
                   data["sources"]["spreadsheet"],width="stretch")
