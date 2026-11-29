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
    labels=dict(zip(COMPONENTS,("Moradia","Interurbano","Urbano","Supermercado","Restaurantes","Última milha","Pernoites externos","Atrações")))
    names=names or {}; b=result["basket"]
    st.markdown("**Custo da estadia e deslocamentos · casal**")
    st.caption(f'{b["checkin"]} a {b["checkout"]} · {b["nights"]} noites · 2 adultos. '
               'Checkout assumido no último dia. Uma visita hipotética por destino sem data; '
               'agrupamentos e retornos a confirmar. A moradia principal permanece durante pernoites. '
               'Não altera o orçamento oficial.')
    if not 56<=b["nights"]<=60:
        st.caption("Janela fora do recorte histórico DATA26A de 56–60 noites; não extrapolar cotações.")
    st.dataframe([{"Base":row["name"],"Subtotal documentado (mesmo período)":_range(row["documented_subtotal_range_brl"]),
                   "Custo completo":_range(row["complete_cost_range_brl"]),
                   "Componentes pendentes":", ".join(labels[k] for k in row["missing_components"])}
                  for row in result["cities"].values()],hide_index=True,width="stretch")
    if any(row["complete_cost_range_brl"] is None for row in result["cities"].values()):
        st.caption("Custo completo: Não calculável onde faltam componentes documentados.")
    st.caption("Subtotais com componentes diferentes não são comparáveis. Margem do orçamento não calculável. "
               "Câmbio de referência UX127: R$6,30/€ e R$7,10/CHF, não cotação atual.")
    # Historical monthly prices are a reference, not a common-window quote.
    def monthly(row):
        h=row["housing"]; values=[x["monthly_eur"] for x in h["historical_offers"]]
        values += [x["short_stay_monthly_reference_eur"] if x["short_stay_monthly_reference_eur"] is not None
                   else x["monthly_eur_incl_charges"] for x in h["rec06_listings"]]
        return (f'€{min(values):g}–€{max(values):g}' if len(values)>1 else
                f'€{values[0]:g}' if values else "Sem anúncio")
    st.dataframe([{"Base":row["name"],"Anúncios mensais históricos":monthly(row),
                   "Urbano adulto/mês (ou teto)":row["urban"]["amount_eur"] if row["urban"] else None,
                   "Jantar para dois (€), referência":row["dining_reference"]["amount_eur_two"] if row["dining_reference"] else None,
                   "Destinos sem custo interurbano completo":len(row["intercity"]["missing_destination_ids"])}
                  for row in result["cities"].values()],hide_index=True,width="stretch")
    st.caption("Referências unitárias de 2026 com condições heterogêneas; não são totais comparáveis.")
    with st.expander("Premissas, valores e fontes da comparação econômica",expanded=False):
        for base,row in result["cities"].items():
            st.markdown("**"+row["name"]+"**")
            h=row["housing"]
            for x in h["same_window_observations"]:
                st.write(f'{x["listing_id"]}: {x["currency"]} {_amount(x["expense"])} · caução {_amount(x["deposit"])} · caixa {_amount(x["cash_brl"])} BRL')
                st.caption("Infraestrutura: "+str(x["amenities"])+" · pendências: "+", ".join(x["missing_requirements"]))
                st.markdown("[Cotação documental — não verificada ao vivo]("+x["source_url"]+")")
            for x in h["documentary_candidates"]:
                st.write(x["name"]+" · candidato DATA26A, não cotação.")
                st.caption(x["amenities"]+" · "+x["advertised_internet"]+"; internet e disponibilidade não verificadas.")
                st.markdown("[Fonte do candidato]("+x["source_url"]+")")
            for x in h["historical_offers"]:
                st.caption(f'{x["observed_title_or_address"]}: €{x["monthly_eur"]:g}/mês · '
                           f'{x.get("size_m2") or "área desconhecida"} m² · {x.get("utilities","contas desconhecidas")}.')
                source=x.get("listing_url") or x.get("catalogue_url")
                if source:
                    st.markdown("[Amostra histórica]("+source+")")
            for x in h["rec06_listings"]:
                adjusted=x["short_stay_monthly_reference_eur"]
                st.write(f'{x["name"]}: €{_amount(x["monthly_eur_incl_charges"])}/mês anunciado'
                         + (f' · €{_amount(adjusted)}/mês com acréscimo de curta estadia' if adjusted is not None else "")
                         + f' · caução €{_amount(x["deposit_eur"])} · limpeza €{_amount(x["cleaning_eur"])}')
                st.caption(f'{x["size_m2"]} m² · {x["bedrooms"]} quarto(s) · internet {x["advertised_internet"]}; '
                           'velocidade não verificada. '+x["remote_work_note"])
                st.caption("Contas incluídas: "+(", ".join(x["utilities_included"]) or "não listadas")+
                           " · excluídas: "+(", ".join(x["utilities_excluded"]) or "nenhuma listada")
                           +"; demais taxas e 2027 não confirmados.")
                st.markdown("[Anúncio histórico]("+x["source_url"]+")")
            if row["urban"]:
                u=row["urban"]
                st.write(f'{u["product"]}: €{_amount(u["amount_eur"])} por adulto/mês ou teto de uso, conforme produto.')
                st.caption(u.get("notes") or u.get("note") or "")
                if u["hypothetical_couple_eur"] is not None:
                    st.caption(f'Exemplo condicional: €{_amount(u["hypothetical_couple_eur"])} '
                               f'por {u["hypothetical_periods"]} períodos mensais para dois adultos; '
                               'elegibilidade, benefício de acompanhante e validade pendentes.')
                st.markdown("[Tarifa urbana de referência]("+u["source_url"]+")")
            if row["dining_reference"]:
                d=row["dining_reference"]
                st.caption(f'Jantar para dois: €{_amount(d["amount_eur_two"])} (referência, sem frequência presumida).')
                st.markdown("[Fonte de alimentação]("+d["source_url"]+")")
            g=row["groceries_hypothesis"]
            st.caption(f'Supermercado: €{_amount(g["amount_eur"])} como hipótese comum proporcional às noites, '
                       'não preço local nem valor adicional ao orçamento.')
            st.markdown("[Fonte da cesta comum]("+g["source_url"]+")")
            for v in row["intercity"]["visits"]:
                d=names.get(v["destination_id"],v["destination_id"])
                if v["local"]:
                    st.caption(d+": sem trecho interurbano; acesso urbano ainda pendente.")
                    continue
                st.write(d+": "+("cotação documental aproveitável no recorte "+_range(v["expense_range_brl"])
                                  if v["status"]=="documented_usable" else
                                  "cotação encontrada, mas não utilizável" if v["roundtrip_observations"] else
                                  "ida e volta do casal sem cotação integral."))
                if v["visit"]["kind"]=="grouping_unresolved":
                    st.caption("Agrupamento ou trechos compartilhados não resolvidos; nenhum valor somado.")
                for direction,k in (("Ida","outbound_references"),("Volta","inbound_references")):
                    for x in v[k]:
                        st.caption(f'{direction}: {x["currency"]} {x["amount_minor"]/100:g} '
                                   f'por {x["passengers"]} pessoa(s), {x["travel_date"]} · {x["kind"]}; sem confirmação de 2027.')
                        st.markdown("[Fonte tarifária]("+x["source_url"]+")")
                for direction,k in (("Ida histórica","legacy_outbound"),("Volta histórica","legacy_inbound")):
                    for x in v[k]:
                        st.caption(f'{direction}: €{x["fare_from_eur_person_oneway"]:g} por pessoa, '
                                   f'{x["evidence_date"]} · {x["fare_conditions"]}; não somado.')
                        st.markdown("[Fonte histórica]("+x["source_url"]+")")
                for x in v["roundtrip_observations"]:
                    price=f'{x["total_minor"]/100:g}' if x["total_minor"] is not None else "desconhecido"
                    st.caption(f'Oferta documental do casal: {x["currency"]} {price}; '
                               + ("compatível com datas e condições, não reserva confirmada."
                                  if x["usable_for_documentary_scenario"] else ", ".join(x["exclusion_reasons"])))
                    st.markdown("[Fonte da oferta]("+x["source_url"]+")")
        if result["regional_products"]:
            st.markdown("**Produtos regionais pesquisados (sem aplicação automática)**")
            for x in result["regional_products"]:
                if not x["potentially_relevant"]:
                    continue
                price=(f'{x["currency"]} {x["amount_minor"]/100:g} ({x["price_kind"]}; {x["price_unit"]})'
                       if x["amount_minor"] is not None else "preço não publicado")
                st.write(x["name"]+" · "+price)
                st.caption(f'Grupo {x["group_min"]}–{x["group_max"]} · {x["couple_use"]} · '
                           +", ".join(x["modes"])+" · "+x["validity"]+" · "+x["geography"]+
                           " · "+(x["reservations"] or "Reserva não especificada")+" · "+x["conditions"]+
                           " · 2027 não confirmado.")
                st.markdown("[Condições]("+x["source_url"]+")")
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
    render_manual_basket(result)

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



def render_manual_basket(projection):
    """Optional use of the existing UX44 input vocabulary, no second authority."""
    from hashlib import sha256
    import json
    from ux44_finance_comparison_model import CATEGORIES,LABELS
    from rec08_economic_comparison_model import compare_explicit_hypotheses
    # Bind inputs to the actual date/basket and plan identity, not a city alone.
    scope={"basket":projection["basket"],"bases":sorted(projection["base_ids"]),
           "plan_id":st.session_state.get("advisor_plan",{}).get("plan_id"),
           "identity":st.session_state.get("rec03a_identity")}
    key="rec08_"+sha256(json.dumps(scope,sort_keys=True).encode()).hexdigest()[:16]
    with st.expander("Simular valores próprios para a mesma estadia (opcional)",expanded=False):
        enabled=st.checkbox("Usar hipóteses próprias de custos do casal",key=key+"_enabled")
        if not enabled:
            return
        st.caption("Informe o valor total de cada rubrica para o mesmo período e conjunto de visitas, "
                   "incluindo todas as despesas de passeios e última milha, sem duplicar transporte urbano. "
                   "Vazio é desconhecido. Zero é uma hipótese explícita. Não são cotações.")
        entries={}
        for base in projection["base_ids"]:
            st.markdown("**"+projection["cities"][base]["name"]+"**")
            entries[base]={}
            for k in CATEGORIES:
                value=st.text_input(LABELS[k]+" (€ total do casal)",key=key+"_"+base+"_"+k,
                                    placeholder="Desconhecido")
                if value.strip():
                    entries[base][k]={"amount":value.strip(),"basis":"manual_hypothesis"}
            deposit=st.text_input("Caução (€; fora do custo)",key=key+"_"+base+"_deposit",placeholder="Desconhecido")
            if deposit.strip():
                entries[base]["deposit"]=deposit.strip()
        try:
            out=compare_explicit_hypotheses(projection,entries)
        except (ValueError,TypeError,AttributeError):
            st.warning("Revise os valores monetários; use números não negativos.")
            return
        st.dataframe([{"Base":projection["cities"][base]["name"],
                       "Subtotal hipotético (€)":row["known_subtotal_eur"],
                       "Cesta integral hipotética (€)":row["hypothetical_full_basket_eur"],
                       "Desembolso com caução (R$)":row["hypothetical_cash_brl"],
                       "Rubricas pendentes":len(row["missing_categories"])}
                      for base,row in out["cities"].items()],hide_index=True,width="stretch")
        if out["lowest_hypothetical_bases"]:
            st.caption("Menor custo nesta cesta hipotética completa: "+", ".join(
                projection["cities"][b]["name"] for b in out["lowest_hypothetical_bases"])+
                ". Não é cotação, recomendação geral ou margem oficial.")
        elif out["shared_categories"]:
            st.caption("Compare apenas as rubricas preenchidas em todas as cidades; não há vencedor global.")
        st.caption("A cesta não inclui voos, Itália ou reserva; não se soma ao orçamento oficial. "
                   "A simulação oficial continua no fluxo REC04.")
