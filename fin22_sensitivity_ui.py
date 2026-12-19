"""Compact read-only FIN22 panel in the existing comparison page."""
import streamlit as st

from fin22_sensitivity_model import housing_sensitivity, routine_sensitivity, fare_sensitivity, connectivity_sensitivity, destination_coverage, documentary_frontier


def render_sensitivity(destination_ids, research, plan, *, recommendation=None, projection_options=None):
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
                                  key=f"fin22_vacation_{nights}")
        try:
            evidence = project_housing_evidence(research=research)
            report = housing_sensitivity(destination_ids, month=month, nights=nights,
                research=research, evidence=evidence, rec06=load_rec06(),
                eur_fx=REFERENCE_EUR_BRL, chf_fx=REFERENCE_CHF_BRL)
            report = routine_sensitivity(report, vacation_days=int(vacation), eur_fx=REFERENCE_EUR_BRL)
        except (OSError, ValueError, KeyError, TypeError):
            st.warning("Projeção indisponível; custos não devem ser considerados zero.")
            return
        from housing_finance_model import housing_finance_options
        from rec08_economic_comparison_model import load_economic_sources
        try:
            rows = housing_finance_options(report["basket"], research, evidence, load_rec06())
            tradeoff = fare_sensitivity(report, rows=rows, evidence=evidence,
                sources=load_economic_sources(research), eur_fx=REFERENCE_EUR_BRL,
                chf_fx=REFERENCE_CHF_BRL)
        except (OSError, ValueError, KeyError, TypeError):
            tradeoff = None
            st.warning("Tarifas intermunicipais indisponíveis; moradia e rotina preservadas.")
        names = {row["id"]: row["name"] for row in research["cities"]}
        def money(value):
            return "A pesquisar" if value is None else f"R$ {float(value):,.0f}"
        paris = None
        if recommendation is not None:
            try:
                paris = connectivity_sensitivity(recommendation, projection_options=projection_options)
            except (OSError, ValueError, KeyError, TypeError):
                st.caption("Referências de Paris indisponíveis para este escopo.")
        coverage = None
        if recommendation is not None:
            try:
                coverage = destination_coverage(recommendation, projection_options=projection_options)
            except (OSError, ValueError, KeyError, TypeError):
                st.caption("Cobertura de tempos indisponível.")
        table = []
        for base, row in report["cities"].items():
            h = row["housing"] or {}
            table.append({"Base": names.get(base, base), "Moradia indicativa": money(h.get("expense_brl")),
                "Caução": money(h.get("deposit_brl")),
                "Supermercado": money(row["groceries"].get("amount_brl")),
                "Restaurantes": money(row["dining"].get("amount_brl")),
                "Transporte urbano": money(row["urban_transport"].get("amount_brl")),
                "Cobertura moradia": h.get("comparison_scope", "A pesquisar")})
            if paris is not None:
                table[-1]["Paris ≤ 3h por trecho"] = {"met": "Dentro do limite",
                    "not_met": "Acima do limite", "indeterminate": "Evidência insuficiente"}[paris[base]["status"]]
            if coverage is not None:
                cov = coverage[base]
                table[-1]["Destinos até 3h/trecho"] = cov["within"]
                table[-1]["Destinos acima de 3h"] = cov["above"]
                table[-1]["Destinos locais"] = cov["local"]
                table[-1]["Tempo indeterminado"] = cov["unknown"]
        st.caption(f'{report["basket"]["checkin"]} a {report["basket"]["checkout"]} · casal · câmbio de referência. '
                   "Valores indicativos; deslocamentos intermunicipais e pernoites não incluídos. Não altera o roteiro.")
        order = st.selectbox("Ordenar por", ("Ordem da pesquisa", "Moradia indicativa", "Conectividade documentada"),
                             key="fin22_order")
        ids = list(report["cities"])
        if order == "Moradia indicativa":
            def rent_key(base):
                value = (report["cities"][base]["housing"] or {}).get("expense_brl")
                scope = (report["cities"][base]["housing"] or {}).get("comparison_scope")
                return (value is None, scope not in ("documented", "provisioned"),
                        float(value) if value is not None else 0)
            ids.sort(key=rent_key)
        elif order == "Conectividade documentada" and coverage is not None:
            ids.sort(key=lambda base: (-coverage[base]["within"]-coverage[base]["local"],
                                       coverage[base]["unknown"]))
        indexed = dict(zip(report["cities"], table))
        st.dataframe([indexed[base] for base in ids], hide_index=True, width="stretch")
        st.caption("Ordenação exploratória: moradia documentada/provisionada antes de valores parciais; não é ranking de custo total.")
        if coverage is not None:
            frontier = documentary_frontier(report, coverage)
            if frontier["insufficient"]:
                st.caption("Equilíbrio moradia/conectividade: evidência comparável insuficiente.")
            else:
                st.caption("Alternativas não dominadas em moradia documentada e destinos até 3h: " +
                           ", ".join(names.get(base, base) for base in frontier["frontier"]) +
                           f" · {len(frontier['eligible'])}/15 bases comparáveis. Não inclui custo dos passeios.")

        st.caption("G2P: cobertura de planejamento indicada na tabela. G2C (confirmação comercial) "
                   "e G3 (adequação ao trabalho remoto) não são inferidos de preços publicados.")
        with st.expander("Fontes e limites da moradia"):
            for base, row in report["cities"].items():
                h = row["housing"]
                st.markdown("**" + names.get(base, base) + "**")
                if h is None:
                    st.caption("Sem projeção financeira compatível com a janela.")
                    continue
                st.caption(h["basis"] + " · " + str(h["count"]) + " referência(s).")
                if h.get("band_brl"):
                    band = h["band_brl"]
                    st.caption("Faixa de planejamento: " + money(band["economy"]) +
                               " a " + money(band["conservative"]))
                st.caption(h["limitations"])
                st.caption("G2C e G3: não avaliados por esta projeção documental.")
                for url in h["sources"]:
                    st.write(url)
        if tradeoff is not None:
            active = plan["base_city"]
            st.markdown("**Moradia versus deslocamentos · referência histórica**")
            pairs = []
            for pair in tradeoff["pairs"]:
                if active not in pair["base_ids"]:
                    continue
                other = next(b for b in pair["base_ids"] if b != active)
                lower = pair["lower_rent_base"]
                pairs.append({"Alternativa": names.get(other, other),
                    "Moradia indicativa menor": names.get(lower, lower) if lower else "Indeterminado",
                    "Limite de gasto extra": money(pair["break_even_extra_transport_brl"]),
                    "Destinos comuns": len(pair["shared_destination_ids"]),
                    "Destinos pendentes": len(pair["omitted_destination_ids"])})
            if pairs:
                st.dataframe(pairs, hide_index=True, width="stretch")
            else:
                st.caption("Base ativa fora do conjunto FIN21; comparação direta indisponível.")
            st.caption("Limite teórico, não economia líquida. Tarifas históricas não confirmadas para 2027; pernoites e última milha pendentes.")
