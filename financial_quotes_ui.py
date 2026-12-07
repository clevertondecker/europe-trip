"""FIN05D: public housing research and existing private quote management."""
import streamlit as st
from data_model import money_brl
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from rec06_base_research_model import load_rec06
from housing_finance_model import housing_finance_options, housing_finance_hypothesis
from housing_finance_ui import LABELS
from financial_quote_handoff import PUBLIC_KINDS, request_reference, ERROR
from rec08_economic_comparison_model import housing_window
from route_budget_model import current_itinerary_projection
from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from quote_research_ui import render_quotes_details
from ux_shared_ui_presentation import page_header
from ux64_navigation_model import select_public_task
from ux_widget_state import widget_state


def _render_housing(data, plan, finance_live):
    window = housing_window(plan)
    st.caption(f'{window["checkin"]} a {window["checkout"]} · {window["nights"]} noites · dois adultos. '
               "Referências para pesquisa; não comprovam disponibilidade ou preço em 2027.")
    try:
        report = current_itinerary_projection(data, finance_live, plan)
        rent = next((r["amount_brl"] for r in report["rows"] or [] if r["key"] == "rent"), None)
        if report["available"] and rent is not None:
            st.metric("Provisão de moradia do roteiro atual", money_brl(rent))
            st.caption("Parcela vigente para a base e duração do roteiro; não é cotação local.")
        else:
            st.caption("Provisão atual indisponível.")
    except (ValueError, TypeError, KeyError):
        st.caption("Provisão atual indisponível.")
    try:
        research = load_research(include_candidates=True)
        names = {r["id"]: r["name"] for r in research["cities"]}
        rows = housing_finance_options(window, research, project_housing_evidence(research=research),
                                       load_rec06(), plan_id=plan["plan_id"])
    except (ValueError, KeyError, TypeError, OSError):
        st.warning("Referências públicas de moradia indisponíveis.")
        return
    if not names:
        st.info("Nenhuma cidade pesquisada.")
        return
    city = st.selectbox("Cidade pesquisada", list(names), format_func=names.get,
                        **widget_state("fin05d_city", plan["base_city"] if plan["base_city"] in names else next(iter(names)),
                                       lambda v: v in names))
    visible = sorted((r for r in rows if r["base_id"] == city),
                     key=lambda r: (not r["applicable"], r.get("property_key") or r["id"], r["kind"]))
    if not visible:
        st.info("Não há referências documentais para esta cidade; não significa custo zero.")
        return
    table = []
    for row in visible:
        h = None
        if row["applicable"]:
            try:
                h = housing_finance_hypothesis(row, window, eur_fx=REFERENCE_EUR_BRL, chf_fx=REFERENCE_CHF_BRL)
            except ValueError:
                pass
        table.append({"Imóvel":row["name"], "Identidade":row.get("property_key"),
                      "Origem":LABELS[row["kind"]],
                      "Preço original": "A pesquisar" if row["amount"] is None else
                          f'{row["currency"]} {row["amount"]:,.2f} / {row["unit"]}',
                      "Valor conhecido":money_brl(h["known_expense_brl"]) if h else "Não disponível",
                      "Escopo":"Total documentado" if h and h["complete_expense"] else "Parcial / a validar",
                      "Compatibilidade":"A confirmar" if h and row["requires_confirmation"] else
                          "Hipótese aplicável" if h else "Não aplicável / pendente",
                      "Consulta":row["checked_at"], "Fonte":row["source_url"]})
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("Valores mensais usam a hipótese FIN02 de cobrança proporcional quando aplicável. "
               "Câmbio ilustrativo R$ 6,30/€ e R$ 7,10/CHF. Observações do mesmo imóvel não são alternativas independentes; "
               "totais parciais não são comparáveis como preços completos.")
    options = {r["id"]: r for r in visible}
    chosen = st.selectbox("Consultar uma referência", [None, *options],
                          format_func=lambda x:"Selecione um imóvel" if x is None else
                              options[x]["name"] + " · " + LABELS[options[x]["kind"]],
                          **widget_state("fin05d_selected", None, lambda v:v is None or v in options))
    if chosen is None:
        return
    row = options[chosen]
    if row["source_url"]:
        st.link_button("Abrir fonte do imóvel", row["source_url"])
    for note in row["limitations"]:
        st.caption(note)
    if row["contract_terms"]:
        st.caption("Condições: " + row["contract_terms"])
    if row["cancellation_terms"]:
        st.caption("Cancelamento: " + row["cancellation_terms"])
    eligible = row["applicable"] and row["amount"] is not None and row["kind"] in PUBLIC_KINDS
    if eligible:
        st.caption("A simulação usará esta cidade e a duração do roteiro atual. "
                   "O imóvel será selecionado, mas nenhum valor será aplicado sem confirmação.")
        st.button("Revisar imóvel em Simulações", key="fin05d_send_reference", type="primary",
                  on_click=request_reference, args=(st.session_state, plan, row, window))
    else:
        st.info("Referência para pesquisa; ainda não elegível para adoção financeira.")


def render_financial_quotes(data, plan, finance_live):
    st.markdown(page_header("Cotações", "NOSSA EUROPA 2027 · ORÇAMENTO",
                            "Pesquise despesas e revise hipóteses antes de simular.", variant="compact"),
                unsafe_allow_html=True)
    message = st.session_state.pop(ERROR, None)
    if message:
        st.warning(message)
    public, private = st.tabs(["Moradia · referências públicas", "Minhas cotações"])
    with public:
        _render_housing(data, plan, finance_live)
    with private:
        render_quotes_details(plan)
    st.button("Voltar à visão financeira", key="fin05d_back_finance", on_click=select_public_task,
              args=(st.session_state, "Orçamento", "Visão financeira"))
