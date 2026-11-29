"""Shared REC08 view within comparison and the existing REC04 handoff."""
import streamlit as st

def _amount(value):
    return "Não documentado" if value is None else f"{value:,.2f}"

def _range(value):
    if value is None:
        return "Não calculável"
    return "R$ "+_amount(value[0])+("–"+_amount(value[1]) if value[0]!=value[1] else "")

def render_economic_comparison(result,names=None):
    from rec08_economic_comparison_model import COMPONENTS
    labels=dict(zip(COMPONENTS,("Moradia","Interurbano","Urbano","Supermercado","Restaurantes","Última milha")))
    names=names or {}; b=result["basket"]
    st.markdown("**Custo da estadia e deslocamentos · casal**")
    st.caption(f'{b["checkin"]} a {b["checkout"]} · {b["nights"]} noites · 2 adultos. '
               'Checkout assumido no último dia. Uma visita hipotética por destino sem data; '
               'agrupamentos e retornos a confirmar. Não altera o orçamento oficial.')
    st.dataframe([{"Base":row["name"],"Subtotal documentado (mesmo período)":_range(row["documented_subtotal_range_brl"]),
                   "Custo completo":_range(row["complete_cost_range_brl"]),
                   "Componentes pendentes":", ".join(labels[k] for k in row["missing_components"])}
                  for row in result["cities"].values()],hide_index=True,width="stretch")
    st.caption("Subtotais com componentes diferentes não são comparáveis. Margem do orçamento não calculável. "
               "Câmbio de referência UX127: R$6,30/€ e R$7,10/CHF, não cotação atual.")
    with st.expander("Premissas, valores e fontes da comparação econômica",expanded=False):
        for base,row in result["cities"].items():
            st.markdown("**"+row["name"]+"**")
            h=row["housing"]
            for x in h["same_window_observations"]:
                st.write(f'{x["listing_id"]}: {x["currency"]} {_amount(x["expense"])} · caução {_amount(x["deposit"])} · caixa {_amount(x["cash_brl"])} BRL')
                st.markdown("[Cotação documental — não verificada ao vivo]("+x["source_url"]+")")
            for x in h["rec06_listings"]:
                adjusted=x["short_stay_monthly_reference_eur"]
                st.write(f'{x["name"]}: €{_amount(x["monthly_eur_incl_charges"])}/mês anunciado'
                         + (f' · €{_amount(adjusted)}/mês com acréscimo de curta estadia' if adjusted is not None else "")
                         + f' · caução €{_amount(x["deposit_eur"])} · limpeza €{_amount(x["cleaning_eur"])}')
                st.caption("Contas excluídas: "+(", ".join(x["utilities_excluded"]) or "nenhuma listada")
                           +"; demais taxas e 2027 não confirmados.")
                st.markdown("[Anúncio histórico]("+x["source_url"]+")")
            if row["urban"]:
                u=row["urban"]
                st.write(f'{u["product"]}: €{_amount(u["amount_eur"])} por adulto/mês ou teto de uso, conforme produto.')
                st.caption(u.get("notes") or u.get("note") or "")
                if u["hypothetical_couple_eur"] is not None:
                    st.caption(f'Exemplo condicional: €{_amount(u["hypothetical_couple_eur"])} '
                               f'por {u["hypothetical_periods"]} meses civis para dois adultos; elegibilidade e validade pendentes.')
                st.markdown("[Tarifa urbana de referência]("+u["source_url"]+")")
            g=row["groceries_hypothesis"]
            st.caption(f'Supermercado: €{_amount(g["amount_eur"])} como hipótese comum proporcional às noites, '
                       'não preço local nem valor adicional ao orçamento.')
            st.markdown("[Fonte da cesta comum]("+g["source_url"]+")")
            for v in row["intercity"]["visits"]:
                d=names.get(v["destination_id"],v["destination_id"])
                if v["local"]:
                    st.caption(d+": sem trecho interurbano; acesso urbano ainda pendente.")
                    continue
                st.write(d+": ida e volta do casal não confirmadas.")
                for direction,k in (("Ida","outbound_references"),("Volta","inbound_references")):
                    for x in v[k]:
                        st.caption(f'{direction}: {x["currency"]} {x["amount_minor"]/100:g} '
                                   f'por {x["passengers"]} pessoa(s), {x["travel_date"]} · {x["kind"]}; sem confirmação de 2027.')
                        st.markdown("[Fonte tarifária]("+x["source_url"]+")")
                for x in v["roundtrip_observations"]:
                    st.caption(f'Oferta documental do casal: {x["currency"]} {x["total_minor"]/100:g}; condições e elegibilidade pendentes.')
                    st.markdown("[Fonte da oferta]("+x["source_url"]+")")
        for p in result["pairs"]:
            if p["shared_components"]:
                a,c=p["base_ids"]
                st.caption(result["cities"][a]["name"]+" vs "+result["cities"][c]["name"]+
                           ": diferenças parciais apenas nos componentes equivalentes; não indicam vencedor geral.")
                for k,v in p["component_differences_brl"].items():
                    st.caption(labels[k]+f': R$ {v[0]:,.2f} a {v[1]:,.2f}')

def render_from_comparison(projection,research,plan):
    from rec08_economic_comparison_model import project_economics
    ids=[d["id"] for d in projection["destinations"]]
    local={b:[d for d in ids if projection["cells"][b,d]["category"]=="local"] for b in projection["base_ids"]}
    result=project_economics(projection["base_ids"],ids,research=research,plan=plan,local_by_base=local)
    render_economic_comparison(result,{d["id"]:d["name"] for d in projection["destinations"]})

def render_from_simulation(plan,scope,base):
    from base_research_expanded_model import load_research
    from rec08_economic_comparison_model import project_economics
    from trip01_supplemental_discovery import build_exploration_discovery
    from comparison_destinations_model import from_state
    from recommendation_scope_model import reconcile_scope
    discovery=build_exploration_discovery()
    checked=reconcile_scope(from_state(st.session_state,discovery),scope,discovery)
    if checked["state"]!="ready" or checked["scope"]!=scope:
        return
    research=load_research(include_candidates=True)
    from base_recommendation_evidence_model import build_recommendation_matrix
    from rec06_base_research_model import current_projection_options
    matrix=build_recommendation_matrix(from_state(st.session_state,discovery),scope["destination_ids"],
        discovery=discovery,research=research,projection_options=current_projection_options())
    cells=matrix["evidence"]["cells"]
    local={base:[d for d in scope["destination_ids"] if cells[base,d]["category"]=="local"]}
    result=project_economics([base],scope["destination_ids"],research=research,plan=plan,local_by_base=local)
    render_economic_comparison(result,{d["id"]:d["name"] for d in discovery["destinations"]})
