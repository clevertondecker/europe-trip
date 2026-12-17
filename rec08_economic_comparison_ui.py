"""Shared REC08 view within comparison and the existing REC04 handoff."""
import streamlit as st
from housing_finance_model import monthly_group_applicable_count
from data26a_housing_evidence_model import monthly_price_scope_label
from city_research_round2 import dining_aggregate_usable, dining_reference_label, dinner_menu_sample, dinner_menu_evidence_label, dinner_menu_evidence_sources, dinner_menu_range_label, dinner_menu_component_label

def render_grocery_price_examples():
    """Compact, optional read-only evidence; selection happens in the existing editors."""
    from city_market import routine_cost_examples
    st.markdown("**Referências de custo de vida · 2026**")
    st.caption("Amostras unitárias não formam uma cesta semanal sem quantidades; não são preços locais confirmados.")
    try:
        routine = routine_cost_examples()
    except (OSError, ValueError, KeyError, TypeError):
        st.caption("Referências de custo de vida indisponíveis.")
        return
    a, b = st.columns(2)
    a.metric("Consumo semanal · casal", f'€ {routine["consumed_eur"]:.2f}')
    b.metric("Compra inicial sem estoque", f'€ {routine["purchase_eur"]:.2f}')
    st.caption(routine["scope"] + " Não altera automaticamente o orçamento.")
    basket, products, menus, recurring = st.tabs(["Cesta semanal", "Preços e fontes", "Cardápios", "Despesas opcionais"])
    with basket:
        st.dataframe([{"Produto": row["item"], "Embalagens consumidas": row["packages"],
                       "Consumo (€)": row["consumed_eur"], "Compra inicial (€)": row["purchase_eur"]}
                      for row in routine["rows"]], hide_index=True, width="stretch")
    with products:
        statuses = {"historical_observation": "Observação histórica", "independently_rechecked": "Preço reconferido",
                    "recorded_not_independently_rechecked": "Preço registrado; sem reconferência independente"}
        st.dataframe([{"Produto": row["item"], "Embalagem / unidade": row["quantity"],
                       "Preço (€)": row["amount_eur"], "Consulta": row["checked_at"],
                       "Evidência": statuses[row["price_evidence"]["status"]],
                       "Localizador": row["price_evidence"]["locator"],
                       "Fonte": row["source_url"], "Condições": row["notes"]}
                      for row in routine["rows"]], hide_index=True, width="stretch",
                     column_config={"Fonte": st.column_config.LinkColumn("Fonte")})
    with menus:
        st.caption("Refeições distintas, não médias; confira dias e serviço nas condições.")
        st.dataframe([{"Cidade": row["city"].title(), "Local": row["venue"], "Menu": row["menu"],
                       "Dias": ", ".join({"sat": "sábado", "sun": "domingo"}[day] for day in row["days"]),
                       "Preço por pessoa (€)": row["price_per_person"], "Consulta": row["checked_at"],
                       "Condições": row["notes"], "Fonte": row["source_url"]}
                      for row in routine["menus"]], hide_index=True, width="stretch",
                     column_config={"Fonte": st.column_config.LinkColumn("Fonte")})
    with recurring:
        st.caption("Não somar se incluídas na moradia. Tarifas HT não incluem IVA; não são totais mensais.")
        st.dataframe([{"Cidade": "França (geral)" if row["city"] == "franca" else row["city"].title(),
                       "Categoria": row["category"], "Local": row["venue"], "Unidade": row["unit"],
                       "Preço (€)": row["amount_eur"], "Consulta": row["checked_at"],
                       "Condições": row["notes"], "Fonte": row["source_url"]}
                      for row in routine["recurring"]], hide_index=True, width="stretch",
                     column_config={"Fonte": st.column_config.LinkColumn("Fonte")})


def _amount(value):
    return "Não documentado" if value is None else f"{value:,.2f}"

def _range(value):
    if value is None:
        return "Não calculável"
    return "R$ "+_amount(value[0])+("–"+_amount(value[1]) if value[0]!=value[1] else "")

def _dinner_menu_range(reference):
    return dinner_menu_range_label(reference)


def render_economic_comparison(result,names=None):
    from rec08_economic_comparison_model import COMPONENTS
    labels=dict(zip(COMPONENTS,("Moradia","Interurbano","Urbano","Supermercado","Restaurantes","Última milha","Pernoites externos","Atrações")))
    names=names or {}; b=result["basket"]
    st.markdown("**Custo da estadia e deslocamentos · casal (documental)**")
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
    market=[(row["name"],row["housing"].get("assisted_market")) for row in result["cities"].values()]
    if any(x and x["window"] for _,x in market):
        st.markdown("**Pesquisa privada de mercado — moradia**")
        st.caption("Somente imóveis compatíveis declarados, mesma janela de pesquisa e taxas incluídas. Amostra selecionada manualmente, não representativa; não integra o subtotal documental.")
        st.dataframe([{"Base":name,"Janela":(" a ".join(x["window"]) if x["window"] else "—"),
                       "Pesquisados":x["researched"],"Compatíveis":x["counts"]["compatible"],"Pendentes":x["counts"]["pending"],"Incompatíveis":x["counts"]["incompatible"],
                       "Amostras com preço":len(x["priced"]),"Faixa total do casal":_range(x["range_brl"]),
                       "Mediana total (R$)":(x["total_stats_brl"] or {}).get("median"),
                       "€/noite (mediana)":(x["nightly_stats_eur"] or {}).get("median"),
                       "€/30 noites (mediana)":(x["monthly_stats_eur"] or {}).get("median"),
                       "Outras datas":x["other_window_count"]} for name,x in market if x],hide_index=True,width="stretch")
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
                   "Qualidade da alimentação":dining_reference_label(row["dining_reference"]),
                   "Cardápios de jantar (casal, €)":_dinner_menu_range(row["dining_reference"]),
                   "Destinos sem custo interurbano completo":len(row["intercity"]["missing_destination_ids"])}
                  for row in result["cities"].values()],hide_index=True,width="stretch")
    st.caption("Referências unitárias históricas de 2026, inclusive anúncios não aplicáveis à janela; "
               "não são totais comparáveis.")
    monthly_groups = [{"Base": row["name"], "Plataforma": g["platform"],
                       "Moeda": g["currency"], "Modalidade": g["price_basis"],
                       "Imóveis": g["count"], "Limites compatíveis": monthly_group_applicable_count(g, row["housing"]["monthly_references"]), "Unidade": "Média/30 dias" if g["price_basis"] == "advertised_average_per_30_days" else "Mês",
                       "Mínimo": g["stats"]["min"], "Mediana": g["stats"]["median"],
                       "Média amostral": g["stats"]["mean"], "Máximo": g["stats"]["max"],
                       "Contas": ", ".join(f"{k}: {v}" for k,v in g["utilities"].items()),
                       "Adicionais sazonais": str(g["seasonal_surcharges"])}
                      for row in result["cities"].values()
                      for g in row["housing"].get("monthly_reference_groups", [])]
    if monthly_groups:
        st.markdown("**Anúncios mensais qualificados**")
        st.caption("Grupos documentais separados por plataforma, moeda, modalidade e contas. "
                   "Estatísticas do grupo documental integral; limites compatíveis contam somente as durações da janela selecionada. Não comprovam disponibilidade, taxas completas nem trabalho remoto.")
        st.dataframe(monthly_groups, hide_index=True, width="stretch")
    with st.expander("Premissas, valores e fontes da comparação econômica",expanded=False):
        for base,row in result["cities"].items():
            st.markdown("**"+row["name"]+"**")
            for k,x in row["additional_documented_components"].items():
                st.caption(labels[k]+f': {x["currency"]} {_amount(x["amount"])} · {x["checked_at"]} · total documental do casal.')
                st.markdown("[Fonte do componente]("+x["source_url"]+")")
            h=row["housing"]
            for x in h["same_window_observations"]:
                st.write(f'{x["listing_id"]}: {x["currency"]} {_amount(x["expense"])} · caução {_amount(x["deposit"])} · caixa {_amount(x["cash_brl"])} BRL')
                st.caption("Infraestrutura: "+str(x["amenities"])+" · pendências: "+", ".join(x["missing_requirements"]))
                st.markdown("[Cotação documental — não verificada ao vivo]("+x["source_url"]+")")
            for x in h.get("monthly_references", []):
                status = ("Histórico — já alugado" if x.get("historical_rented_since") else
                          "Qualificado" if x["evidence_state"] == "qualified" else "Preliminar")
                unit = "média/30 dias" if x["price_basis"] == "advertised_average_per_30_days" else "mês"
                st.write(f'{x["name"]}: {x["currency"]} {_amount(x["advertised_monthly"])} · {unit} · {status}')
                minimum = (f'{x["min_stay_days"]} dias' if x.get("min_stay_days") is not None
                           else "desconhecida" if x["min_stay_months"] is None else f'{x["min_stay_months"]} mês(es)')
                maximum = x["max_stay_months"]
                st.caption(f'Estadia mínima: {minimum} · máxima: {maximum if maximum is not None else "desconhecida"} mês(es) · '
                           + ("limites documentais compatíveis" if x["stay_terms"]["applicable"]
                              else "compatibilidade não estabelecida")
                           + f' · caução {_amount(x["refundable_deposit"])} · limpeza {_amount(x["cleaning_fee"])}')
                st.caption("Contas: " + ", ".join(
                    f'{k}: ' + ("incluída" if v is True else "excluída" if v is False else "desconhecida")
                    for k,v in x["utilities"].items()))
                st.caption(monthly_price_scope_label(x))
                if x.get("price_source_caveat"):
                    st.caption(x["price_source_caveat"])
                st.caption(x["notes"] + " · Internet e dois postos de trabalho não verificados. "
                           "Não é cotação datada nem custo integral.")
                if x["evidence_issues"]:
                    st.caption("Ressalvas: " + ", ".join(x["evidence_issues"]))
                st.markdown("[Fonte do anúncio mensal]("+x["source_url"]+")")
            work = row.get("coworking_reference")
            if work and work.get("price_basis") == "per_person_month_excluding_vat":
                st.write(f'{work["name"]}: €{_amount(work["price_eur"])}/pessoa/mês, sem IVA · {work["schedule"]}')
                st.caption(work["note"] + " Alternativa documental; não comprova internet da moradia.")
                st.markdown("[Fonte do coworking]("+work["source_url"]+")")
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
                maximum=x.get("maximum_months")
                terms=x["housing_monthly_terms"]
                st.caption(f'Estadia mínima: {x["minimum_months"]} mês(es) · '
                           +(f"máxima: {maximum} mês(es)" if maximum is not None else "máxima não documentada")
                           + (" · Não aplicável à janela selecionada." if not terms["applicable"] else "."))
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
                if d["amount_eur_two"] is not None:
                    st.caption(f'Jantar para dois: €{_amount(d["amount_eur_two"])} (referência, sem frequência presumida).')
                else:
                    st.caption("Estimativa municipal de jantar não documentada.")
                st.caption(dining_reference_label(d))
                if d.get("basis") == "historical_indicative":
                    st.caption(f'Atualização da fonte: {d["source_updated_at"] or "não informada"} · '
                               f'Colaboradores da cidade: {d["city_contributors"] if d["city_contributors"] is not None else "desconhecido"} '
                               f'(período: {d["contributor_period_months"] or "desconhecido"} meses; não específicos da refeição).')
                    if d["review_reasons"]:
                        st.caption("Limitações: "+"; ".join(d["review_reasons"]))
                    st.caption("Estimativa histórica por refeição de três pratos para dois; "
                               + ("fonte secundária com dados limitados. " if d["source_type"] == "secondary_aggregate"
                                  else "fonte colaborativa, amostra não representativa. ")
                               + f'Consulta: {d["checked_at"]}; captura: {d["cache_age"]}. Não é cotação de 2027.')
                    if d.get("range_eur_two") is not None:
                        lo, hi = d["range_eur_two"]
                        st.caption(f'Faixa publicada: €{lo:g}–€{hi:g}; não é intervalo estatístico.')
                if d["source_url"]:
                    st.markdown("[Fonte de alimentação]("+d["source_url"]+")")
                sample = dinner_menu_sample(d)
                if sample:
                    st.caption(f'{sample["qualified_count"]}/{sample["count"]} cardápios qualificados '
                               f'({sample["explicit_count"]} explícitos, {sample["inferred_count"]} inferidos); '
                               f'faixa elegível: {_dinner_menu_range(d) or "não documentada"} EUR por casal. '
                               'Amostra não aleatória, perfis variados; não é comparação municipal nem preço de 2027.')
                    for menu in d["direct_dinner_menus"]:
                        st.markdown(f'[{menu["name"]}]({menu["source_url"]}) — '
                                    f'€{2 * menu["price_eur_person"]:g} para dois.')
                        st.caption(dinner_menu_evidence_label(menu) + " · " + menu["limitations"])
                        if menu.get("components"):
                            st.caption("Por adulto: " + dinner_menu_component_label(menu))
                        e = menu.get("evidence") or {}
                        st.caption(f'Consulta: {menu["checked_at"]} · Endereço: {e.get("address") or "não transcrito"}')
                        sources = dinner_menu_evidence_sources(menu)
                        if sources:
                            st.markdown(" · ".join(f"[{label}]({url})" for label, url in sources))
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
                elif v["visit"]["kind"]=="dated_span":
                    st.caption("Hipótese de uma viagem no intervalo de datas consecutivas; "
                               "pernoite e agrupamento não confirmados.")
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

def project_comparison_economics(projection,research,plan):
    from rec08_economic_comparison_model import project_economics
    ids=[d["id"] for d in projection["destinations"]]
    local={b:[d for d in ids if projection["cells"][b,d]["category"]=="local"] for b in projection["base_ids"]}
    from housing_assisted_ui import market_inputs
    return project_economics(projection["base_ids"],ids,research=research,plan=plan,local_by_base=local,**market_inputs(plan))


def render_rent_transport_tradeoff(projection,names):
    from fin08_base_tradeoff_model import load_rent_transport_comparison
    from formatting import brl
    if len(projection["base_ids"])<2:
        return
    if not st.checkbox("Comparar economia de aluguel e deslocamentos",value=False,
                       key="fin08_rent_transport_tradeoff"):
        return
    try:
        report=load_rent_transport_comparison(projection)
    except (OSError,ValueError,KeyError,TypeError):
        st.warning("Comparação de aluguel e transporte indisponível; não assumir custo zero.")
        return
    def money(v):
        return brl(v,missing="A pesquisar")
    def interval(v):
        return "A pesquisar" if v is None else " a ".join(brl(x,missing="A pesquisar") for x in v)
    city_names={k:r["name"] for k,r in projection["cities"].items()}
    st.markdown("**Moradia versus deslocamentos · mesma cesta de passeios**")
    st.caption(f'{report["nights"]} noites · casal · câmbio de referência R$ {report["eur_fx"]:.2f}/€. '
               "Moradia provável (aluguel e encargos previstos), sem equivalência de imóveis nem custos confirmados. Tarifas de ida e volta históricas, "
               "sem confirmação de 2027. Não altera a simulação ou o roteiro.")
    st.dataframe([{"Base":city_names[base],"Aluguel de referência":money(r["rent"]["amount_brl"]) if r["rent"] else "A pesquisar",
                   "Moradia de referência":money(r["rent"].get("expense_brl")) if r["rent"] else "A pesquisar",
                   "Econômica":money((r["rent"].get("band_brl") or {}).get("economy")) if r["rent"] else "A pesquisar",
                   "Conservadora":money((r["rent"].get("band_brl") or {}).get("conservative")) if r["rent"] else "A pesquisar",
                   "Caução conservadora":money(r["rent"].get("conservative_deposit_brl")) if r["rent"] else "A pesquisar",
                   "Evidência":r["rent"]["basis"] if r["rent"] else "Sem referência qualificada",
                   "Contas incluídas":r["rent"]["utilities_scope"] if r["rent"] else "A pesquisar",
                   "Destinos com ida e volta":len(r["paired_destinations"]),
                   "Destinos pendentes":", ".join(names.get(d,d) for d in r["pending_destinations"]) or "Nenhum",
                   "Fontes":"; ".join(r["rent"]["sources"]) if r["rent"] else ""}
                  for base,r in report["cities"].items()],hide_index=True,width="stretch")
    for base,r in report["cities"].items():
        alternative=(r["rent"] or {}).get("paid_month_alternative")
        if alternative:
            st.caption(f'{city_names[base]}: alternativa condicional de mês completo pago até '
                       f'{alternative["paid_checkout"]} · moradia {interval((alternative["band_brl"]["economy"], alternative["band_brl"]["conservative"]))}. '
                       "Não substitui a referência parcial nem altera o roteiro.")
    for pair in report["pairs"]:
        a,b=pair["base_ids"]
        with st.container(border=True):
            st.markdown(f'**{city_names[a]} × {city_names[b]}**')
            lower=pair["lower_rent_base"]
            if lower:
                st.caption(f'{city_names[lower]} tem moradia indicativa menor. '
                           f'Diferença: {money(pair["break_even_extra_transport_brl"])}. '
                           "Esse é o limite teórico de gasto extra em transporte antes de anular a diferença de moradia, "
                           "não economia líquida.")
            elif pair.get("housing_comparison_issue")=="incompatible_coverage":
                st.caption("Cobertura de moradia incompatível ou incompleta; ponto de equilíbrio indisponível. "
                           "As referências individuais permanecem visíveis.")
            elif pair["rent_difference_brl"] is not None:
                st.caption("Referências de moradia com mesmo valor; não significa equivalência de conforto.")
            else:
                st.caption("Sem referência de aluguel para uma das bases; ponto de equilíbrio indisponível.")
            st.caption("Destinos comuns com ida e volta: "+
                       (", ".join(names.get(d,d) for d in pair["shared_destination_ids"]) or "Nenhum")+
                       ". Pendentes/excluídos: "+
                       (", ".join(names.get(d,d) for d in pair["omitted_destination_ids"]) or "Nenhum")+".")
            if pair["common_transport_difference_brl"] is not None:
                st.write(f'Diferença indicativa de transporte ({city_names[a]} menos {city_names[b]}): '
                         +interval(pair["common_transport_difference_brl"]))
            if pair.get("housing_difference_range_brl") is not None:
                st.caption("Faixa indicativa de diferença de moradia (A menos B): "+interval(pair["housing_difference_range_brl"])+
                           (". A ordem pode se inverter com a escolha do imóvel." if pair.get("housing_order_can_reverse") else ". Faixas documentais limitadas; não comprovam vantagem."))
            if pair.get("partial_stress_range_brl") is not None:
                st.caption("Sensibilidade moradia + transporte comum: "+interval(pair["partial_stress_range_brl"])+
                           ". Não é intervalo de economia líquida.")
            if pair["partial_difference_brl"] is not None:
                st.caption("Diferença parcial moradia + destinos comuns (A menos B): "+
                           interval(pair["partial_difference_brl"])+
                           ". Não inclui encargos ainda desconhecidos, pernoites, última milha, trajetos pendentes ou diferenças de conforto.")
    st.caption("Não há vencedor nem economia líquida certificada. Confira frequência, horários de retorno e tempo de viagem na comparação logística existente.")


def render_from_comparison(projection,research,plan,*,result=None,include_fares=True):
    result=project_comparison_economics(projection,research,plan) if result is None else result
    preview=render_stay_scenarios(result,plan)
    render_rent_transport_tradeoff(result,{d["id"]:d["name"] for d in projection["destinations"]})
    # Existing renderer owns its details expander; a checkbox avoids
    # nesting expanders and avoids rendering extensive tables by default.
    if st.checkbox("Mostrar pesquisa documental de custos e fontes",value=False,
                   key="data47e_documentary_details"):
        render_economic_comparison(result,{d["id"]:d["name"] for d in projection["destinations"]})
    render_manual_basket(result,include_fares=include_fares)
    return preview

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
    from housing_assisted_ui import market_inputs
    result=project_economics([base],scope["destination_ids"],research=research,plan=plan,local_by_base=local,**market_inputs(plan))
    render_economic_comparison(result,{d["id"]:d["name"] for d in discovery["destinations"]})
    render_manual_basket(result,read_only=True)



def _context(projection):
    from rec08_economic_comparison_model import economic_context
    key=economic_context(projection,st.session_state.get("advisor_plan",{}).get("plan_id"),
                         st.session_state.get("rec03a_identity"),st.session_state.get("rec03a_scope"))
    state=st.session_state
    # One ephemeral context; changing scope, dates, account or plan invalidates
    # earlier assumptions. No persistent document, no TripPlan write.
    if state.get("rec08_hypotheses_context")!=key:
        state["rec08_hypotheses_context"]=key
        state["rec08_hypotheses"]={}
        state["rec08_common_grocery"]=None
    return key


HOUSING_FIELDS=("housing","fees","utilities_internet","deposit")


def _market_origin(row):
    v=row.get("housing") or {}
    return v.get("housing_origin",{}).get("kind")=="market" or (
        v.get("basis")=="planning_estimate" and str(v.get("assumption","")).startswith("Airbnb:"))


def _reset_housing(row,state,base,key):
    for k in HOUSING_FIELDS:
        row.pop(k,None)
        state[key+"_"+base+"_"+k]=""


def clear_market_adoptions(state,*,observation_ids=None):
    """Invalidate all on recut/context, or only changed/removed observations."""
    saved=dict(state.get("rec08_hypotheses",{}))
    context=state.get("rec08_hypotheses_context")
    changed=False
    for base,old in saved.items():
        if _market_origin(old):
            origin=(old.get("housing") or {}).get("housing_origin") or {}
            ident=origin.get("observation_id")
            if observation_ids is not None and ident and ident not in observation_ids:
                continue
            row=dict(old)
            for field in HOUSING_FIELDS:
                row.pop(field,None)
                if context:
                    state.pop("rec08_"+context+"_"+base+"_"+field,None)
            saved[base]=row
            changed=True
    if changed: state["rec08_hypotheses"]=saved
    return changed


def _save_city(base, fields, deposit, key):
    state=st.session_state
    saved=dict(state.get("rec08_hypotheses",{}))
    row=dict(saved.get(base,{}))
    value=state.get(key+"_"+base+"_housing","").strip()
    old=row.get("housing") or {}
    if value!=str(old.get("amount","")) and old.get("basis")=="planning_estimate":
        # Manual replacement has unknown fees, utilities and deposit. A separate
        # explicit adjustment action retains the reference when desired.
        _reset_housing(row,state,base,key)
        state[key+"_"+base+"_housing"]=value
    for k in fields:
        value=state.get(key+"_"+base+"_"+k,"").strip()
        old=row.get(k)
        if not value:
            row[k]=None
        elif old is None or str(old.get("amount"))!=value:
            row[k]={"amount":value,"basis":"manual_hypothesis"}
    row["deposit"]=state.get(deposit,"").strip() or None
    saved[base]=row
    state["rec08_hypotheses"]=saved


def _adopt(base,field,value,source,assumption,key):
    from rec08_economic_comparison_model import accepted_estimate
    state=st.session_state
    saved=dict(state.get("rec08_hypotheses",{}))
    row=dict(saved.get(base,{}))
    if field=="housing":
        _reset_housing(row,state,base,key)
    row[field]=accepted_estimate(value,source,assumption)
    if field=="housing":
        row[field]["housing_origin"]={"kind":"historical","source_url":source}
    saved[base]=row
    state["rec08_hypotheses"]=saved
    state[key+"_"+base+"_"+field]=str(value)


def _handoff_origin(opt,state):
    plan=state.get("advisor_plan") or {}
    return {"finance_id":opt.get("finance_id"),"finance_window":opt.get("finance_window"),
            "finance_context":[plan.get("plan_id"),state.get("rec03a_identity")],
            "finance_scope":state.get("rec03a_scope"),
            "reference_amount_eur":opt["amount_eur"]}


def _adopt_housing_reference(base,opt,key):
    _adopt(base,"housing",opt["amount_eur"],opt["source_url"],opt["limitations"],key)
    state=st.session_state
    row=state["rec08_hypotheses"][base]
    origin=row["housing"]["housing_origin"]
    origin.update(_handoff_origin(opt,state))
    if opt.get("monthly_data47b"):
        origin.update(kind="monthly_data47b", checked_at=opt["checked_at"],
                      reference_token=opt["reference_token"],
                      utilities_included=opt["utilities_included"],
                      utilities_excluded=opt["utilities_excluded"],
                      utilities_fully_included=opt["utilities_fully_included"])
        if origin["utilities_fully_included"]:
            from rec08_economic_comparison_model import accepted_estimate
            row["utilities_internet"]=accepted_estimate(0,opt["source_url"],
                "Zero adicional: contas e internet já incluídas no preço anunciado; confirmar contrato.")
            state[key+"_"+base+"_utilities_internet"]="0"


def _adopt_market(base,opt,key):
    from rec08_economic_comparison_model import accepted_estimate
    state=st.session_state
    saved=dict(state.get("rec08_hypotheses",{}))
    row=dict(saved.get(base,{}))
    _reset_housing(row,state,base,key)
    origin={"kind":"market","observation_id":opt["observation_id"],
            "source_url":opt["source_url"],"window":opt["market_window"],**_handoff_origin(opt,state)}
    row["housing"]={**accepted_estimate(opt["amount_eur"],opt["source_url"],opt["limitations"]),"housing_origin":origin}
    row["fees"]={**accepted_estimate(0,opt["source_url"],"Taxas obrigatórias incluídas na referência."),"housing_origin":origin}
    if opt.get("deposit_eur") is not None:
        row["deposit"]=opt["deposit_eur"]
    saved[base]=row
    state["rec08_hypotheses"]=saved
    for field in ("housing","fees"):
        state[key+"_"+base+"_"+field]=str(row[field]["amount"])
    state[key+"_"+base+"_deposit"]=str(row["deposit"]) if row.get("deposit") is not None else ""


def _replace_housing(base,key):
    state=st.session_state
    saved=dict(state.get("rec08_hypotheses",{}))
    row=dict(saved.get(base,{}))
    _reset_housing(row,state,base,key)
    saved[base]=row
    state["rec08_hypotheses"]=saved


def _adjust_same_housing(base,key,amount_key):
    state=st.session_state
    saved=dict(state.get("rec08_hypotheses",{}))
    row=dict(saved.get(base,{}))
    old=row.get("housing")
    value=state.get(amount_key,"").strip()
    if not old or not value: return
    from money_units import amount
    try: amount(value)
    except ValueError: return
    row["housing"]={**old,"amount":value}
    saved[base]=row
    state["rec08_hypotheses"]=saved
    state[key+"_"+base+"_housing"]=value


def _render_hypothesis_summary(projection):
    from rec08_economic_comparison_model import compare_explicit_hypotheses,planning_entries
    from ux44_finance_comparison_model import LABELS
    state=st.session_state
    entries=planning_entries(projection,state.get("rec08_hypotheses",{}),
                             state.get("rec08_common_grocery"))
    try:
        out=compare_explicit_hypotheses(projection,entries)
    except (ValueError,TypeError,AttributeError):
        st.warning("Revise os valores monetários; use números não negativos.")
        return
    st.dataframe([{"Base":projection["cities"][base]["name"],
                   "Subtotal de hipóteses (€)":row["known_subtotal_eur"],
                   "Cesta integral hipotética (€)":row["hypothetical_full_basket_eur"],
                   "Custo + caução (R$)":row["hypothetical_cash_brl"],
                   "Rubricas pendentes":len(row["missing_categories"])}
                  for base,row in out["cities"].items()],hide_index=True,width="stretch")
    if out["shared_categories"]:
        st.caption("Diferenças apenas nas mesmas rubricas: "+", ".join(
            LABELS[x["category"]] for x in out["shared_categories"])+".")
        reference=projection["base_ids"][0]
        reference_total=out["shared_subtotals_eur"][reference]
        st.dataframe([{"Base":projection["cities"][b]["name"],"Subtotal equivalente (€)":v,
                       "Diferença vs "+projection["cities"][reference]["name"]+" (€)":round(v-reference_total,2)}
                      for b,v in out["shared_subtotals_eur"].items()],hide_index=True,width="stretch")
    if out["lowest_hypothetical_bases"]:
        st.caption("Menor custo nesta cesta hipotética completa: "+", ".join(
            projection["cities"][b]["name"] for b in out["lowest_hypothetical_bases"])+
            ". Não é cotação, recomendação geral ou margem oficial.")
    st.caption("A cesta não inclui voos, Itália ou reserva; não se soma ao orçamento oficial.")
    for base,row in out["cities"].items():
        estimated=[LABELS[k] for k,v in row["input_provenance"].items() if v["basis"]=="planning_estimate"]
        if estimated:
            st.caption(projection["cities"][base]["name"]+": estimativas exploratórias REC08 — "+", ".join(estimated)+".")


def render_manual_basket(projection, *, read_only=False, include_fares=True):
    """One editor for selected city; common inputs once, details on demand."""
    from ux44_finance_comparison_model import CATEGORIES,LABELS
    from rec08_economic_comparison_model import planning_references,accepted_estimate
    key="rec08_"+_context(projection)
    state=st.session_state
    if include_fares:
        from log01d_fare_planning_ui import render_fare_planning
        render_fare_planning(projection)
    with st.expander("Estimativas exploratórias — REC08 (opcional)",expanded=False):
        st.caption("Referências e hipóteses desta pesquisa REC08; não alteram a prévia DATA47E nem confirmam valores no orçamento oficial FIN06B.")
        if read_only:
            st.caption("Hipóteses da mesma pesquisa, somente leitura. A simulação oficial permanece separada.")
            if state.get("rec08_hypotheses") or state.get("rec08_common_grocery"):
                _render_hypothesis_summary(projection)
            else:
                st.caption("Nenhuma hipótese exploratória REC08 para este escopo.")
            return
        from ux_widget_state import widget_state
        enabled=st.checkbox("Comparar estimativas próprias",**widget_state(key+"_enabled",False,lambda v:type(v) is bool))
        if not enabled:
            return
        st.caption("Valores em euros para o casal e período inteiro. Vazio é desconhecido. "
                   "Zero é explícito. Passeios incluem transporte turístico, atrações, última milha "
                   "e pernoites externos, sem descontar a moradia principal.")
        g=next(iter(projection["cities"].values()))["groceries_hypothesis"]
        common_key=key+"_common"
        common=state.get("rec08_common_grocery")
        if common_key not in state:
            state[common_key]=str(common["amount"]) if common else ""
        def save_common():
            value=state.get(common_key,"").strip()
            old=state.get("rec08_common_grocery")
            if old is None or str(old["amount"])!=value:
                state["rec08_common_grocery"]={"amount":value,"basis":"manual_hypothesis"} if value else None
        def adopt_common():
            state["rec08_common_grocery"]=accepted_estimate(g["amount_eur"],g["source_url"],
                "Cesta histórica comum proporcional às noites; não preço local.")
            state[common_key]=str(g["amount_eur"])
        st.caption(f'Cesta comum de supermercado: €{g["amount_eur"]:,.2f} para o período, se usada na pesquisa REC08.')
        st.button("Usar referência comum de supermercado nesta pesquisa",key=key+"_adopt_common",on_click=adopt_common)
        st.text_input("Supermercado comum (€ total)",key=common_key,on_change=save_common)
        base=st.selectbox("Cidade a editar",projection["base_ids"],
                          format_func=lambda b:projection["cities"][b]["name"],key=key+"_editor")
        row=projection["cities"][base]
        options=planning_references(row,projection["basket"])
        if options:
            from hashlib import sha256
            by_id={o.get("observation_id") or sha256((o["source_url"]+"|"+o["name"]).encode()).hexdigest():o for o in options}
            listing_key=key+"_"+base+"_listing"
            if state.get(listing_key) not in by_id:
                state.pop(listing_key,None)
            pick=st.selectbox("Referência de imóvel (não é cotação)",[None,*by_id],
                format_func=lambda n:"Escolha uma amostra, sem seleção automática" if n is None else
                f'{by_id[n]["name"]} · €{by_id[n]["monthly_eur"]:g}/'+
                ('mês anunciado' if by_id[n].get('price_unit')=='month' else '30 noites'),
                key=listing_key)
            if pick is not None:
                opt=by_id[pick]
                st.caption(f'€{opt["amount_eur"]:,.2f} para o período como aluguel pró-rata. '+opt["limitations"])
                st.markdown("[Fonte da amostra]("+opt["source_url"]+")")
                if opt.get("market_observation"):
                    st.caption("Ao usar nesta pesquisa REC08, taxas obrigatórias ficam incluídas na moradia (zero adicional); contas/internet ficam desconhecidas até confirmação. Informe apenas despesas adicionais não incluídas. A caução observada é referência separada, não uma condição confirmada da viagem.")
                    st.button("Usar referência Airbnb nesta pesquisa",key=key+"_"+base+"_adopt_housing",
                              on_click=_adopt_market,args=(base,opt,key))
                else:
                    if opt.get("requires_confirmation"):
                        st.caption("Capacidade e estadia ainda não confirmadas. Use apenas como hipótese exploratória REC08 se considerar adequada ao casal.")
                    confirmed = (not opt.get("monthly_data47b") or st.checkbox(
                        "Confirmo a hipótese para dois adultos e o período; não é cotação.",
                        key=key+"_"+base+"_monthly_ack_"+opt["reference_token"]))
                    st.button("Usar esta estimativa de moradia nesta pesquisa",key=key+"_"+base+"_adopt_housing",
                              on_click=_adopt_housing_reference,args=(base,opt,key),disabled=not confirmed)
                if opt["cleaning_eur"] is not None:
                    st.caption(f'Limpeza anunciada: €{opt["cleaning_eur"]:g}; demais taxas continuam pendentes.')
                if opt["deposit_eur"] is not None:
                    st.caption(f'Caução anunciada: €{opt["deposit_eur"]:g}; informar separadamente se desejar.')
        urban=row["urban"]
        if urban and urban["hypothetical_couple_eur"] is not None:
            st.caption(f'Exemplo de passes: €{urban["hypothetical_couple_eur"]:g} para dois adultos, '
                       'sem desconto de acompanhante; elegibilidade pendente.')
            st.button("Usar hipótese de passes nesta pesquisa",key=key+"_"+base+"_adopt_urban",on_click=_adopt,
                args=(base,"urban_transport",urban["hypothetical_couple_eur"],urban["source_url"],
                      "Dois passes por período, elegibilidade e 2027 não confirmados.",key))
        if (row["dining_reference"] and row["dining_reference"]["amount_eur_two"] is not None
                and not dining_aggregate_usable(row["dining_reference"])):
            st.caption("Referência de alimentação limitada ou divergente; uso da fonte como hipótese REC08 indisponível. "
                       "Você ainda pode informar uma hipótese manual independente.")
        if dining_aggregate_usable(row["dining_reference"]):
            dining=row["dining_reference"]
            st.caption(f'Restaurante: €{dining["amount_eur_two"]:g} por jantar do casal.')
            count=st.number_input("Jantares do casal no período (hipótese comum)",min_value=0,max_value=300,
                                  step=1,key=key+"_dining_count")
            st.button("Usar hipótese de restaurantes nesta pesquisa",key=key+"_"+base+"_adopt_dining",on_click=_adopt,
                      args=(base,"dining",round(count*dining["amount_eur_two"],2),dining["source_url"],
                            f"{count} jantares de referência para dois, sem preço de 2027.",key))
        sample = dinner_menu_sample(row["dining_reference"])
        if sample and sample["range_eur_two"] is not None:
            st.caption(f'Faixa de opções qualificadas (perfis variados): {_dinner_menu_range(row["dining_reference"])} EUR por casal. '
                       'Escolha um valor manualmente; não presumimos uma média municipal.')
        st.caption(f'{len(row["intercity"]["missing_destination_ids"])} destinos ainda sem custo interurbano integral.')
        if row["intercity"]["documented_subtotal_range_brl"] is not None:
            st.caption("Subtotal interurbano documental parcial: "+_range(row["intercity"]["documented_subtotal_range_brl"])+
                       "; não inclui última milha ou pernoites.")
        saved=state.get("rec08_hypotheses",{}).get(base,{})
        # Grocery is common unless this city's explicit override is requested.
        override=st.checkbox("Supermercado diferente nesta cidade",key=key+"_"+base+"_override",
                             value="groceries" in saved)
        if not override and "groceries" in saved:
            all_rows=dict(state.get("rec08_hypotheses",{}))
            all_rows[base]={k:v for k,v in saved.items() if k!="groceries"}
            state["rec08_hypotheses"]=all_rows
            saved=all_rows[base]
        if any(saved.get(k) is not None for k in HOUSING_FIELDS):
            st.button("Substituir imóvel — limpar moradia, taxas, contas e caução",key=key+"_"+base+"_replace_housing",
                      on_click=_replace_housing,args=(base,key))
        if (saved.get("housing") or {}).get("basis")=="planning_estimate":
            adjust_key=key+"_"+base+"_adjust_same"
            st.caption("Editar o campo Moradia substitui a oferta e limpa taxas, contas e caução. Para ajustar apenas o valor da mesma referência, use abaixo.")
            st.text_input("Ajustar valor da mesma referência (€)",key=adjust_key)
            st.button("Manter referência e ajustar valor",key=adjust_key+"_apply",
                      on_click=_adjust_same_housing,args=(base,key,adjust_key))
        fields=[k for k in CATEGORIES if k!="groceries" or override]
        deposit=key+"_"+base+"_deposit"
        for k in fields:
            field=key+"_"+base+"_"+k
            if field not in state:
                existing=saved.get(k)
                state[field]=str(existing["amount"]) if existing else ""
        if deposit not in state:
            state[deposit]=str(saved["deposit"]) if saved.get("deposit") is not None else ""
        origin=(saved.get("housing") or {}).get("housing_origin") or {}
        included=origin.get("utilities_fully_included") is True
        if included:
            st.caption("Contas e internet já incluídas na referência exploratória REC08; nenhum custo adicional nesta hipótese.")
        elif origin.get("kind")=="monthly_data47b":
            st.caption("Informe somente contas adicionais não incluídas no preço anunciado; confira as condições da fonte.")
        for k in fields:
            st.text_input(LABELS[k]+" (€ total)",key=key+"_"+base+"_"+k,
                          placeholder="Desconhecido",on_change=_save_city,args=(base,fields,deposit,key),
                          disabled=included and k=="utilities_internet")
        st.text_input("Caução (€; fora do custo)",key=deposit,placeholder="Desconhecido",
                      on_change=_save_city,args=(base,fields,deposit,key))
        _render_hypothesis_summary(projection)


def _clear_scenario_housing_supplements(state, widget, *, clear_manual=False):
    """Only the selected property's supplements are invalidated."""
    targets=("fees","utilities_internet")+(("manual","utility_scope") if clear_manual else ())
    for category in targets:
        key=widget+"_"+category
        state.pop(key,None)
        if isinstance(state.get("data47e_inputs"),dict):
            state["data47e_inputs"].pop(key,None)


def _reconcile_scenario_housing(state, widget, by_id):
    """Discard a disappeared or changed offer rather than silently reprice it."""
    from housing_finance_model import evidence_token
    choice=state.get(widget)
    token_key=widget+"_selected_evidence"
    previous=state.get(token_key)
    token=evidence_token(by_id[choice], None, widget) if choice in by_id else None
    if (choice not in (None, "__manual__", *by_id)
            or (previous is not None and previous[0]==choice and previous[1]!=token)):
        state.pop(widget, None)
        _clear_scenario_housing_supplements(state, widget, clear_manual=True)
        choice,token=None,None
    state[token_key]=(choice,token) if token is not None else None


def _clear_scenario_utility(state,widget):
    key=widget+"_utilities_internet"
    state.pop(key,None)
    if isinstance(state.get("data47e_inputs"),dict):
        state["data47e_inputs"].pop(key,None)


def reconcile_scenario_context(projection,plan,state):
    from rec08_economic_comparison_model import economic_context
    context=economic_context(projection,(plan or {}).get("plan_id"),
                             state.get("rec03a_identity"),
                             {"scope":state.get("rec03a_scope"),"bases":projection["base_ids"]})
    if state.get("data47e_context")!=context:
        for stale in list(state.keys()):
            if isinstance(stale,str) and stale.startswith("data47e_") and stale!="data47e_documentary_details":
                state.pop(stale,None)
        state["data47e_context"]=context
    return "data47e_"+context


def _scenario_saved_inputs(projection,plan,state,*,options=None):
    """Raw inputs, never a cached financial result; revalidate offer identity."""
    from rec08_economic_comparison_model import scenario_housing_options
    key=reconcile_scenario_context(projection,plan,state)
    original=dict(state.get("data47e_inputs",{}))
    saved=dict(original)
    options=scenario_housing_options(projection) if options is None else options
    for base,items in options.items():
        widget=key+"_"+base
        _reconcile_scenario_housing(saved,widget,{o["finance_id"]:o for o in items})
    for name in original.keys()-saved.keys():
        if name in state and state[name]==original[name]:
            state.pop(name,None)
    state["data47e_inputs"]=saved
    return key,saved


_SCENARIO_EXTRAS=("fees","utilities_internet","urban_transport","outings")
_SCENARIO_COMMON=("style","local_dining","dinner","grocery","urban")


def _scenario_extra_applicable(category,projection,base,urban,chosen,manual_scope):
    from rec08_economic_comparison_model import scenario_urban_reference
    if category=="urban_transport" and urban and scenario_urban_reference(projection["cities"][base],projection["basket"]):
        return False
    if category=="utilities_internet" and ((chosen and chosen.get("utilities_fully_included")) or manual_scope=="included"):
        return False
    return True


def _calculate_stay_report(projection,key,values,*,options=None):
    """One translation of raw inputs into the existing DATA47E model."""
    from rec08_economic_comparison_model import (scenario_housing_options,_compare_stay_scenarios,
        STAY_SCENARIOS,scenario_dining_references)
    housing_ids={}; housing_monthly={}; scopes={}; extras={}
    options=scenario_housing_options(projection) if options is None else options
    urban=values.get(key+"_urban",True)
    groceries=values.get(key+"_grocery",True)
    for base in projection["base_ids"]:
        widget=key+"_"+base
        choice=values.get(widget)
        chosen=next((o for o in options[base] if o["finance_id"]==choice),None)
        if chosen is not None:
            housing_ids[base]=choice
        elif choice=="__manual__":
            amount=values.get(widget+"_manual","").strip()
            if amount:
                housing_monthly[base]=amount
                scopes[base]=values.get(widget+"_utility_scope","unknown")
        extras[base]={}
        for category in _SCENARIO_EXTRAS:
            if not _scenario_extra_applicable(category,projection,base,urban,chosen,scopes.get(base)):
                continue
            value=values.get(widget+"_"+category,"").strip()
            if value:
                extras[base][category]={"basis":"manual_hypothesis","amount":value}
    local=scenario_dining_references(projection)
    report=_compare_stay_scenarios(projection,options,housing_ids=housing_ids,housing_monthly=housing_monthly,
        dinner_eur=values.get(key+"_dinner",60.0),use_groceries=groceries,use_urban=urban,
        extra_entries=extras,use_local_dining=bool(values.get(key+"_local_dining",False) and all(local.values())),
        dinner_frequencies={k:values.get(key+"_freq_"+k,n) for k,(_,n) in STAY_SCENARIOS.items()},
        housing_utility_scopes=scopes,groceries_eur=(values.get(key+"_grocery_override","").strip() or None) if groceries and not values.get(key+"_researched_grocery",False) else None,
        researched_groceries=bool(groceries and values.get(key+"_researched_grocery",False)))
    return report,values.get(key+"_style","balanced")


def preview_stay_scenarios(projection,plan=None,*,with_origins=False,options=None):
    """Recompute without mounting financial widgets; invalid input has no preview."""
    from rec08_economic_comparison_model import stay_scenario_summary,scenario_housing_options
    # The local options belong only to this projection/rerun, never session state.
    reconcile_scenario_context(projection,plan,st.session_state)
    options=scenario_housing_options(projection) if options is None else options
    key,values=_scenario_saved_inputs(projection,plan,st.session_state,options=options)
    report,style=_calculate_stay_report(projection,key,values,options=options)
    summary=stay_scenario_summary(report,style)
    if with_origins:
        origins={base:(city["input_provenance"].get("housing") or {}).get("basis")
                 for base,city in report["scenarios"][style]["comparison"]["cities"].items()}
        return summary,origins
    return summary


def render_stay_scenarios(projection,plan=None):
    """Read-only preview before the detailed REC08 evidence/editor."""
    from rec08_economic_comparison_model import (scenario_housing_options,
        stay_scenario_summary, STAY_SCENARIOS,
        scenario_dining_references, MANUAL_UTILITY_SCOPES)
    from ux44_finance_comparison_model import LABELS
    from official_budget_model import REFERENCE_EUR_BRL
    from formatting import eur,brl
    b=projection["basket"]
    state=st.session_state
    reconcile_scenario_context(projection,plan,state)
    options=scenario_housing_options(projection)
    key,saved=_scenario_saved_inputs(projection,plan,state,options=options)
    # Restore only absent widget values. Callbacks remove incompatible shadow
    # supplements too, so a cleared fee cannot return on the next rerun.
    for name,value in saved.items():
        if name not in state:
            state[name]=value
    active_keys=set()
    st.markdown("#### Comparar o custo da estadia")
    st.caption(f'{b["nights"]} noites · {b["travelers"]} adultos · {b["checkin"]} a {b["checkout"]}. '
               "Prévia de planejamento, não cotação de 2027 nem alteração do orçamento.")
    result_slot=st.container()
    assumptions_slot=st.container()
    selections={}
    manual_scopes={}
    st.markdown("**Personalizar estimativas DATA47E**")
    with st.expander("Configurar hospedagem",expanded=False):
        st.caption("Escolha um anúncio ou informe uma hipótese mensal por cidade. "
                   "A faixa das amostras já ajuda a avaliar a moradia, sem selecionar um imóvel automaticamente.")
        # One or two columns per row, not five squeezed selectors.
        for offset in range(0,len(projection["base_ids"]),2):
            group=projection["base_ids"][offset:offset+2]
            for col,base in zip(st.columns(len(group)),group):
                with col:
                    st.markdown("**"+projection["cities"][base]["name"]+"**")
                    by_id={o["finance_id"]:o for o in options[base]}
                    if not by_id:
                        st.caption("Sem anúncio mensal qualificado aplicável. Informe uma hipótese se desejar.")
                    else:
                        prices=[o["monthly_eur"] for o in by_id.values()]
                        st.caption(f"{len(prices)} anúncio(s) · €{min(prices):g}–{max(prices):g} por mês/30 noites. "
                                   "Amostra não representativa; imóveis podem diferir.")
                    widget=key+"_"+base
                    active_keys.update((widget,widget+"_selected_evidence"))
                    _reconcile_scenario_housing(state, widget, by_id)
                    choice=st.selectbox("Imóvel de referência",[None,"__manual__",*by_id],
                        format_func=lambda k:"Sem hipótese de moradia" if k is None else
                        "Informar aluguel mensal manual" if k=="__manual__" else
                        f'{by_id[k]["name"]} · €{by_id[k]["monthly_eur"]:g}',
                        key=widget,on_change=_clear_scenario_housing_supplements,
                        args=(state,widget),kwargs={"clear_manual":True})
                    # Record the selected evidence on the first render as well.
                    _reconcile_scenario_housing(state, widget, by_id)
                    if choice=="__manual__":
                        active_keys.update((widget+"_manual",widget+"_utility_scope"))
                        amount=st.text_input("Aluguel do casal por 30 noites (€)",key=widget+"_manual",
                                             on_change=_clear_scenario_housing_supplements,args=(state,widget))
                        scope=st.selectbox("Contas e internet no aluguel",list(MANUAL_UTILITY_SCOPES),
                            format_func=MANUAL_UTILITY_SCOPES.get,key=widget+"_utility_scope",
                            on_change=_clear_scenario_utility,args=(state,widget))
                        if amount.strip():
                            manual_scopes[base]=scope
                    elif choice is not None:
                        o=by_id[choice]
                        selections[base]=choice
                        st.caption(eur(o["amount_eur"],missing="Pendente")+" para o período · pró-rata de 30 noites")
                        st.markdown("[Fonte do anúncio]("+o["source_url"]+")")
                        if o.get("scenario_price_basis")=="rec06_precedence":
                            st.caption("Referência detalhada da mesma unidade; considera a sobretaxa de curta duração quando aplicável.")
                            st.markdown("[Anúncio correspondente da unidade]("+o["identity_source_url"]+")")
                        if o.get("cleaning_eur") is not None:
                            st.caption("Limpeza anunciada: "+eur(o["cleaning_eur"],missing="Pendente")+
                                       ". Confirme se é adicional antes de incluí-la nas taxas.")
                        if o.get("deposit_eur") is not None:
                            st.caption("Caução anunciada: "+eur(o["deposit_eur"],missing="Pendente")+" (fora do custo).")
                        st.caption("Disponibilidade, espaço para trabalhar, taxas e contrato a confirmar.")
                        if o.get("monthly_data47b") or o.get("rec06_caveats"):
                            st.caption(o["limitations"])
    with st.expander("Configurar alimentação",expanded=False):
        active_keys.update(key+"_"+suffix for suffix in _SCENARIO_COMMON)
        active_keys.update(key+"_freq_"+k for k in STAY_SCENARIOS)
        a,c=st.columns(2)
        with a:
            style=st.radio("Perfil de alimentação fora",list(STAY_SCENARIOS),
                           format_func=lambda k:STAY_SCENARIOS[k][0],index=1,horizontal=True,key=key+"_style")
            st.caption("Os perfis variam pela frequência de restaurantes; demais premissas são mantidas.")
        local=scenario_dining_references(projection)
        all_local=all(local.values())
        with c:
            use_local=st.checkbox("Usar referências locais revisadas de jantar",value=False,
                                  disabled=not all_local,key=key+"_local_dining")
            if not all_local:
                st.caption("Preço comum para manter equivalência: falta referência revisada em "+
                           ", ".join(projection["cities"][base]["name"] for base,ref in local.items() if ref is None)+".")
            st.number_input("Hipótese comum por jantar do casal (€)",
                                   min_value=0.0,max_value=1000.0,value=60.0,step=5.0,key=key+"_dinner",
                                   disabled=bool(use_local and all_local),
                                   help="Valor ilustrativo editável, não pesquisa de preço municipal.")
        with st.container():
            st.caption("Frequência dos três perfis")
            {k:st.number_input(label+" · jantares por 30 noites",min_value=0,max_value=30,
                                   value=n,step=1,key=key+"_freq_"+k)
                  for k,(label,n) in STAY_SCENARIOS.items()}
        active_keys.add(key+"_grocery_examples")
        if st.checkbox("Consultar referências de custo de vida",key=key+"_grocery_examples"):
            render_grocery_price_examples()
        g=st.checkbox("Usar hipótese comum de supermercado",value=True,key=key+"_grocery")
        if g:
            active_keys.update((key+"_grocery_override",key+"_researched_grocery"))
            reference=next(iter(projection["cities"].values()))["groceries_hypothesis"]["amount_eur"]
            researched=st.checkbox("Usar cesta ilustrativa FIN06C1 nesta comparação",key=key+"_researched_grocery")
            if researched:
                from city_market import routine_grocery_period_amount
                try:
                    st.caption(f"€{routine_grocery_period_amount(b['nights']):.2f} para {b['nights']} noites e dois adultos; não muda o orçamento.")
                except (OSError, ValueError, KeyError, TypeError):
                    st.warning("Cesta pesquisada indisponível. Desmarque para manter a premissa histórica.")
            st.text_input("Supermercado comum (€ total do casal; opcional)",
                key=key+"_grocery_override",placeholder=f"Referência histórica: €{reference:.2f}",disabled=researched,
                help="Vazio usa a cesta histórica; zero é explícito. Restaurantes são adicionais e não reduzem automaticamente a cesta.")
    with st.expander("Configurar transporte e demais despesas",expanded=False):
        urban=st.checkbox("Usar passes urbanos com períodos documentados",value=True,key=key+"_urban")
        with st.container():
            st.caption("Complementar despesas ainda não pesquisadas")
            st.caption("Totais manuais em euros para o casal e período inteiro. Vazio = desconhecido. "
                       "Passeios incluem ida, retorno, atrações, última milha e pernoites externos.")
            for base in projection["base_ids"]:
                st.markdown("**"+projection["cities"][base]["name"]+"**")
                chosen=next((o for o in options[base] if o["finance_id"]==selections.get(base)),None)
                if chosen and chosen.get("utilities_included"):
                    st.caption("Já anunciado na moradia: "+", ".join(chosen["utilities_included"])+
                               ". Informe somente contas adicionais, não as já incluídas.")
                for category in _SCENARIO_EXTRAS:
                    if not _scenario_extra_applicable(category,projection,base,urban,chosen,manual_scopes.get(base)):
                        st.caption("Passes urbanos já incluídos como hipótese." if category=="urban_transport"
                                   else "Contas incluídas na hipótese de moradia.")
                        continue
                    active_keys.add(key+"_"+base+"_"+category)
                    st.text_input(LABELS[category]+" (€)",key=key+"_"+base+"_"+category)
    # Only mounted inputs are captured; hidden conditional fields are not
    # retained. Invalid edits are kept so the user can fix them, not masked.
    values={name:state[name] for name in active_keys if name in state}
    state["data47e_inputs"]=values
    try:
        report,style=_calculate_stay_report(projection,key,values,options=options)
    except (ValueError,TypeError,AttributeError,OSError,KeyError) as exc:
        from rec08_economic_comparison_model import housing_sample_sensitivity
        from comparison_cost_presentation import render_housing_ranges
        with result_slot:
            st.warning("Resultado indisponível. Revise as hipóteses: "+str(exc))
            render_housing_ranges(housing_sample_sensitivity(options),
                {base:projection["cities"][base]["name"] for base in projection["base_ids"]},
                projection["base_ids"],b["nights"])
        assumptions_slot.caption("Premissas inválidas: corrija os campos abaixo. Nenhum resultado anterior foi reaproveitado.")
        return
    current=report["scenarios"][style]
    comparison=current["comparison"]
    summary=stay_scenario_summary(report,style)
    from comparison_cost_presentation import equivalent_amounts,scope_label,render_scope,render_housing_ranges
    bases=projection["base_ids"]
    names={base:projection["cities"][base]["name"] for base in bases}
    amounts=equivalent_amounts(summary,bases)
    with result_slot:
        st.markdown("**Resultado comparável · "+current["label"]+"**")
        with st.container(key="ux136bc_cost_cards"):
            for offset in range(0,len(bases),3):
                group=bases[offset:offset+3]
                for col,base in zip(st.columns(len(group)),group):
                    with col,st.container(border=True):
                        st.markdown("**"+names[base]+"**")
                        st.caption(scope_label(summary,bases)+f' · {b["nights"]} noites · {b["travelers"]} adultos')
                        st.markdown("### "+eur(amounts.get(base),missing="Pendente"))
                        if base in amounts:
                            st.caption(brl(amounts[base]*REFERENCE_EUR_BRL,missing="Pendente")+" · total do período")
                            if b["nights"]>0:
                                daily=amounts[base]/b["nights"]
                                st.caption("Equiv. 30 noites: "+eur(daily*30,missing="Pendente"))
                                st.caption("Média por noite do grupo: "+eur(daily,missing="Pendente"))
                        row=summary["rows"][base]
                        st.caption("Caução separada: "+eur(row["deposit_eur"],missing="Pendente")
                                   +f' · {len(row["missing_categories"])} rubricas pendentes')
            st.caption("Equivalentes proporcionais ao subtotal do período; não são novas cotações nem incluem rubricas ausentes. Valores em reais usam câmbio de planejamento.")
            # Presentation grouping only: keep the original scope messages and
            # their order, with the partial-cost caveat continuously visible.
            with st.container(key="ux138a_cost_scope"):
                render_scope(summary,bases)
            if amounts and len(amounts)>1:
                spread=round(max(amounts.values())-min(amounts.values()),2)
                st.caption("Diferença entre menor e maior subtotal equivalente: "+eur(spread,missing="Pendente")+".")
        render_housing_ranges(summary["housing_sensitivity"],names,bases,b["nights"])
        for base in bases:
            city=comparison["cities"][base]
            value=summary["rows"][base]["housing_eur"]
            if value is not None:
                origin=city["input_provenance"].get("housing") or {}
                label="manual" if origin.get("basis")=="manual_hypothesis" else "anúncio selecionado"
                st.caption(names[base]+" · hipótese DATA47E "+label+": "+eur(value,missing="Pendente")
                           +" · "+(origin.get("assumption") or "condições da referência nos detalhes"))
        st.markdown("**Composição das despesas**")
        rows=[]
        for category,label in LABELS.items():
            row={"Componente":label,"Comparabilidade":"Equivalente no grupo" if category in summary["shared_categories"] else "Fora do subtotal"}
            for base,city in comparison["cities"].items():
                item=city["categories"][category]
                value=eur(item["amount_eur"],missing="Pendente") if item is not None else "Pendente"
                origin=city["input_provenance"].get("housing") or {}
                if category=="utilities_internet" and item is not None and item["amount_eur"]==0 and (origin.get("housing_origin") or {}).get("utilities_fully_included"):
                    value+=" · incluídas no aluguel"
                row[names[base]]=value
            rows.append(row)
        st.dataframe(rows,hide_index=True,width="stretch")
        st.caption("Rubricas fora do subtotal podem ter valores individuais, sem equivalência entre todas as cidades. "
                   "Zero informado ou incluído não significa valor desconhecido. Moradia permanece durante viagens.")
    with assumptions_slot:
        st.markdown("**Premissas ativas · DATA47E**")
        st.caption(f'{current["label"]} · {current["dinners"]} jantares no período · '
                   +("referências locais revisadas" if report["dining_mode"]=="local_reviewed"
                     else "preço comum hipotético de "+eur(values.get(key+"_dinner"),missing="Pendente")+" por jantar")
                   +" · "+("supermercado comum" if g else "supermercado não incluído")
                   +" · "+("passes urbanos documentados quando disponíveis" if urban else "sem passes urbanos automáticos"))
        for base in bases:
            row=summary["rows"][base]
            prov=comparison["cities"][base]["input_provenance"]
            housing="sem hipótese de moradia" if row["housing_eur"] is None else (
                "moradia "+eur(row["housing_eur"],missing="Pendente")+" ("+
                ("manual" if (prov.get("housing") or {}).get("basis")=="manual_hypothesis" else "anúncio selecionado")+")")
            supplements=[LABELS[k]+" "+eur(comparison["cities"][base]["categories"][k]["amount_eur"],missing="Pendente")
                         for k in _SCENARIO_EXTRAS if (prov.get(k) or {}).get("basis")=="manual_hypothesis"
                         and comparison["cities"][base]["categories"][k] is not None]
            # Fully included utilities are model-generated zero, not a manual supplement.
            if (prov.get("housing") or {}).get("housing_origin",{}).get("utilities_fully_included"):
                supplements=[v for v in supplements if not v.startswith(LABELS["utilities_internet"]+" ")]
            st.caption(names[base]+" · "+housing+" · complementos manuais: "+(", ".join(supplements) or "nenhum"))
    with st.expander("Fontes das hipóteses de alimentação e transporte",expanded=False):
        for base,city in comparison["cities"].items():
            sources={k:v for k,v in city["input_provenance"].items()
                     if k in ("groceries","dining","urban_transport") and v.get("source_url")}
            if not sources:
                continue
            st.markdown("**"+projection["cities"][base]["name"]+"**")
            for category,entry in sources.items():
                st.markdown("["+LABELS[category]+"]("+entry["source_url"]+")")
                st.caption(entry.get("assumption") or "Referência de planejamento")
    with st.expander("Comparações financeiras por pares",expanded=False):
        st.caption("Cada par usa suas próprias rubricas equivalentes. Os subtotais entre pares diferentes não formam um ranking.")
        if not summary["pairs"]:
            st.caption("Nenhum par com rubricas equivalentes preenchidas.")
        from ux_widget_state import select_comparison_pair
        names={base:projection["cities"][base]["name"] for base in projection["base_ids"]}
        selected_pair=select_comparison_pair(summary["pairs"],names,"ux135_cost_pair")
        for pair in ([selected_pair] if selected_pair is not None else []):
            first,second=pair["base_ids"]
            a,bname=projection["cities"][first]["name"],projection["cities"][second]["name"]
            delta=pair["difference_eur"]
            st.markdown("**"+a+" × "+bname+"**")
            st.caption("Rubricas: "+", ".join(LABELS[k] for k in pair["shared_categories"])+
                       " · Fora do subtotal: "+(", ".join(LABELS[k] for k in pair["omitted_categories"]) or "nenhuma"))
            if delta==0:
                st.caption("Mesmo subtotal nas rubricas compartilhadas; isso não demonstra igualdade do custo de vida.")
            else:
                lower,higher=(a,bname) if delta<0 else (bname,a)
                st.caption(lower+" tem subtotal equivalente "+eur(abs(delta),missing="Pendente")+
                           " ("+brl(abs(pair["difference_brl"]),missing="Pendente")+") menor que "+higher+
                           ("; despesas ausentes podem inverter a diferença." if pair["unmodeled_difference_can_reverse"] else
                            "; apenas nesta cesta hipotética."))
    with st.expander("Perfis, sensibilidade e câmbio",expanded=False):
        # Uniform basis across every column: never mix full and partial totals.
        profile_summaries=[summary if k==style else stay_scenario_summary(report,k) for k in STAY_SCENARIOS]
        st.dataframe([{"Perfil":item["label"],"Jantares":item["dinners"],
                       **{projection["cities"][base]["name"]:eur(row["shared_eur"],missing="Pendente")
                          for base,row in item["rows"].items()}}
                      for item in profile_summaries],hide_index=True,width="stretch")
        st.caption("Tabela de perfis: somente subtotal equivalente em cada linha, não custo completo de uma cidade isolada.")
        from housing_finance_model import monthly_stay_amount
        increase=monthly_stay_amount(100,b["nights"])
        st.caption("Sensibilidade: €100 adicionais por 30 noites de aluguel representam "+
                   eur(increase,missing="Pendente")+" ("+brl(increase*REFERENCE_EUR_BRL,missing="Pendente")+
                   ") a mais no período, mantidas as demais premissas.")
        st.caption(f"Câmbio de planejamento R$ {REFERENCE_EUR_BRL:.2f}/€; caução não é despesa. "
                   "Voos, Itália e reserva de emergência não fazem parte desta cesta.")
    return summary
