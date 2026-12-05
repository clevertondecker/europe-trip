"""Small REC04 context panel inside existing budget and recommendation screens."""
from __future__ import annotations
import streamlit as st
from rec04_simulation_handoff import ERROR,valid_context,return_to_source,return_to_official
from rec04_candidate_capabilities import capability_for


def render_simulation_context(plan):
    state=st.session_state
    message=state.pop(ERROR,None)
    if message:
        st.warning(message)
    ctx=valid_context(state)
    if ctx is None:
        return
    cap=capability_for(ctx["city_id"])
    with st.container(border=True):
        st.markdown("#### Simulação exploratória · "+cap["name"])
        st.caption("Base oficial continua "+plan["base_city"].title()+
                   ". Nenhuma escolha aqui altera TripPlan, reservas ou dados privados.")
        if not cap["detailed_budget_supported"]:
            st.warning("Orçamento específico da cidade ainda indisponível. "
                       "A simulação abaixo usa provisões gerais, não preço local.")
        else:
            st.info("Planejamento e projeção parcial de passeios disponíveis; moradia e transporte "
                    "em 2027 ainda não estão confirmados.")
        st.caption("Pendências: "+"; ".join(cap["missing"]))
        if ctx.get("scope"):
            from rec08_economic_comparison_ui import render_from_simulation
            try:
                render_from_simulation(plan,ctx["scope"],ctx["city_id"])
            except (KeyError,ValueError,TypeError,OSError):
                st.info("Evidências econômicas indisponíveis para este escopo.")
        left,right=st.columns(2)
        left.button("Voltar à pesquisa anterior",key="rec04_return_to_source",
                    on_click=return_to_source,args=(state,))
        right.button("Ver orçamento oficial",key="rec04_return_to_official",
                     on_click=return_to_official,args=(state,))
        from rec05_priority_research_ui import render_research_from_session
        render_research_from_session(key="rec05_budget",base_ids=[ctx["city_id"]])


def render_optional_housing_commitments(fx,city_id,*,disabled=False,tax_provision_brl=None,suspended=False):
    """Opt-in, city-scoped and hypothetical; None means not provided."""
    from rec04_housing_costs import housing_cashflow
    with st.expander("Caução reembolsável e taxas separadas (opcional)"):
        st.caption("Informe somente valores conhecidos ou hipóteses explícitas para "
                   "o casal. O desconhecido permanece não informado; nenhuma "
                   "caução é considerada despesa.")
        if disabled:
            st.session_state["rec04_housing_terms_"+city_id]=False
        checked=st.checkbox("Simular caução e taxas desta cidade",
                            key="rec04_housing_terms_"+city_id,disabled=disabled or suspended)
        fee=deposit=None
        applied=covered=0.
        if checked and not disabled:
            st.caption("Os dois valores são independentes. Deixe em branco quando desconhecido; "
                       "informe 0 somente quando essa for sua hipótese explícita.")
            fee=st.number_input("Taxas únicas não reembolsáveis (€)",
                                min_value=0.,max_value=10000.,value=None,step=50.,
                                key="rec04_fees_"+city_id,disabled=suspended,
                                placeholder="Desconhecidas")
            deposit=st.number_input("Caução reembolsável (€)",
                                    min_value=0.,max_value=15000.,value=None,step=50.,
                                    key="rec04_deposit_"+city_id,disabled=suspended,
                                    placeholder="Desconhecida")
            mode=st.radio("Tratamento das taxas",("Inclusão ainda não reconciliada","Despesa adicional confirmada","Substituir parcela da provisão existente"),
                          key="fin01_fee_mode_"+city_id,disabled=suspended or fee is None)
            if fee is None:
                st.caption("Taxas desconhecidas: nenhuma adição ou dedução aplicada.")
            elif mode=="Despesa adicional confirmada":
                applied=round(fee*fx,2)
            elif mode=="Substituir parcela da provisão existente":
                if tax_provision_brl is None or tax_provision_brl<=0:
                    st.warning("Provisão de taxas não identificada; confirme antes de substituir.")
                else:
                    covered_key="fin01_fee_covered_"+city_id
                    if st.session_state.get(covered_key,0)>tax_provision_brl:
                        st.session_state[covered_key]=0.
                        st.warning("A provisão mudou; confirme novamente a parcela substituída.")
                    covered=st.number_input("Parcela já contemplada nas taxas diversas (R$)",min_value=0.,
                        max_value=float(tax_provision_brl),value=0.,step=50.,key=covered_key,disabled=suspended)
                    if covered>0:
                        applied=round(fee*fx,2)
                    else:
                        st.caption("Informe a parcela efetivamente substituída; nenhuma alteração até a confirmação.")
            elif fee>0:
                st.warning("Taxas informadas, mas não aplicadas: ainda é preciso verificar se já estão no orçamento.")
            st.caption("Caução é exposição temporária, não despesa nem valor necessariamente exigido na chegada.")
    if suspended:
        fee=deposit=None
        applied=covered=0.
    return {**housing_cashflow(fx_brl_per_eur=fx,fees_eur=fee,
                            refundable_deposit_eur=deposit),
            "applied_fee_brl":applied,"included_fee_brl":covered}


def render_housing_cashflow_note(result, terms):
    from rec04_housing_costs import housing_cashflow
    if terms["refundable_deposit_brl"] is None:
        st.caption("Caução reembolsável não informada; exposição de caixa permanece incompleta. "
                   "Ajuste líquido de taxas aplicado: R$ "+f'{terms["applied_fee_brl"]-terms["included_fee_brl"]:,.2f}' + ".")
        return
    gross=round(result["total"]+terms["refundable_deposit_brl"],2)
    st.caption("Ajuste líquido de taxas: R$ "+
               f'{terms["applied_fee_brl"]-terms["included_fee_brl"]:,.2f}'+
               " · caução reembolsável fora do custo: R$ "+
               f'{terms["refundable_deposit_brl"]:,.2f}')
    st.info("Recursos de referência incluindo reserva e caução: R$ "+
            f'{gross:,.2f}'+
            ". Valor não é cotação final; a caução poderá ser devolvida conforme contrato.")
