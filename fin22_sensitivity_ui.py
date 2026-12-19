"""Compact read-only FIN22 panel in the existing comparison page."""
import streamlit as st

from fin22_sensitivity_model import housing_sensitivity, routine_sensitivity


def render_sensitivity(destination_ids, research, plan):
    with st.expander("Sensibilidade de custos · 15 cidades", expanded=False):
        if not st.checkbox("Calcular comparação documental", key="fin22_enabled"):
            return
        from data26a_housing_evidence_model import project_housing_evidence
        from rec06_base_research_model import load_rec06
        from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
        a, b, c = st.columns(3)
        month = a.selectbox("Mês de início", (10, 11, 12),
                            format_func=lambda m: {10:"Outubro",11:"Novembro",12:"Dezembro"}[m],
                            key="fin22_month")
        nights = b.selectbox("Noites", (30, 40, 50), key="fin22_nights")
        vacation = c.number_input("Dias de férias na França", min_value=0,
                                  max_value=nights+1, value=min(nights+1,max(0,plan["vacation_days"]-plan["italy_days"])),
                                  key="fin22_vacation")
        try:
            evidence = project_housing_evidence(research=research)
            report = housing_sensitivity(destination_ids, month=month, nights=nights,
                research=research, evidence=evidence, rec06=load_rec06(),
                eur_fx=REFERENCE_EUR_BRL, chf_fx=REFERENCE_CHF_BRL)
            report = routine_sensitivity(report, vacation_days=int(vacation), eur_fx=REFERENCE_EUR_BRL)
        except (OSError, ValueError, KeyError, TypeError):
            st.warning("Projeção indisponível; custos não devem ser considerados zero.")
            return
        names = {row["id"]: row["name"] for row in research["cities"]}
        def money(value):
            return "A pesquisar" if value is None else f"R$ {float(value):,.0f}"
        table = []
        for base, row in report["cities"].items():
            h = row["housing"] or {}
            table.append({"Base": names.get(base, base), "Moradia indicativa": money(h.get("expense_brl")),
                "Caução": money(h.get("deposit_brl")),
                "Supermercado": money(row["groceries"].get("amount_brl")),
                "Restaurantes": money(row["dining"].get("amount_brl")),
                "Transporte urbano": money(row["urban_transport"].get("amount_brl")),
                "Cobertura moradia": h.get("comparison_scope", "A pesquisar")})
        st.caption(f'{report["basket"]["checkin"]} a {report["basket"]["checkout"]} · casal · câmbio de referência. '
                   "Valores indicativos; deslocamentos intermunicipais e pernoites não incluídos. Não altera o roteiro.")
        st.dataframe(table, hide_index=True, width="stretch")
