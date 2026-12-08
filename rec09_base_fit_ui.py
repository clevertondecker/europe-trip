"""Compact decision synthesis in the existing comparison screen."""
import streamlit as st
from ux44_finance_comparison_model import LABELS
from formatting import eur


def _pair_text(pair,names,destinations):
    a,b=pair["base_ids"]
    p=pair["logistics"]
    if not p:
        return "Sem trajetos em comum suficientes para "+names[a]+" e "+names[b]+"."
    relation={"win":"menor","loss":"maior","tie":"igual"}[p["outcome"]]
    return (f'{names[a]}: mínimo ponderado {relation} que {names[b]} em '
            f'{len(p["destination_ids"])} trajetos de ida; diferença de {abs(p["difference_min"]):.1f} min na média ponderada; '
            f'{p["wins"]} menores, {p["ties"]} iguais, {p["losses"]} maiores. '
            + ("Grupo completo equivalente." if p["kind"]=="complete" else "Somente recorte parcial."))


def preview_tradeoffs(decision, preview):
    """Opposing directions within the same pair and explicit scopes; no ranking."""
    if not preview:
        return []
    by_pair={frozenset(p["base_ids"]):p for p in preview["pairs"]}
    result=[]
    for pair in decision["pairs"]:
        logistics=pair["logistics"]
        financial=by_pair.get(frozenset(pair["base_ids"]))
        if not logistics or not financial or not financial["difference_eur"]:
            continue
        a,b=pair["base_ids"]
        outcome=logistics["outcome"]
        if outcome not in ("win","loss"):
            continue
        faster=a if outcome=="win" else b
        first,second=financial["base_ids"]
        cheaper=first if financial["difference_eur"]<0 else second
        if faster!=cheaper:
            result.append({"faster":faster,"cheaper":cheaper,
                           "logistics":logistics,"financial":financial})
    return result


def equivalent_cost_rows(base_ids,names,preview):
    """Project only the common-category subtotals supplied by DATA47E."""
    from math import isfinite
    if not preview or not preview.get("shared_categories") or set(preview.get("rows",{}))!=set(base_ids):
        return []
    rows=[]
    for base in base_ids:
        amount=preview["rows"][base].get("shared_eur")
        if type(amount) not in (int,float) or not isfinite(amount) or amount<0:
            return []
        rows.append({"Cidade":names[base],"Subtotal equivalente (€)":amount})
    return rows


def render_equivalent_cost_comparison(base_ids,names,preview):
    """Render the group subtotal, never the full amount of an individual city."""
    rows=equivalent_cost_rows(base_ids,names,preview)
    if rows:
        amounts=[r["Subtotal equivalente (€)"] for r in rows]
        spread=round(max(amounts)-min(amounts),2)
        st.markdown("**Diferença nas despesas equivalentes do grupo**")
        if spread:
            st.bar_chart(rows,x="Cidade",y="Subtotal equivalente (€)",horizontal=True)
            st.caption("Diferença entre menor e maior subtotal: "+eur(spread,missing="Pendente")+".")
        else:
            st.caption("Mesmo subtotal para todas as cidades nestas rubricas. Isso não demonstra igualdade do custo de vida.")
        from ux44_finance_comparison_model import CATEGORIES
        omitted=[LABELS[k] for k in CATEGORIES if k not in preview["shared_categories"]]
        st.caption(("Fora do subtotal: "+", ".join(omitted)+". Podem inverter a diferença. " if omitted else "Cesta hipotética completa nas premissas atuais. ")+"Não é cotação nem custo total da viagem.")
    else:
        st.caption("Sem subtotal equivalente para todo o grupo; consulte os pares.")


def _render_tradeoff_overview(decision,preview,names):
    """Expose every relevant pair without rendering ten detailed narratives."""
    tradeoffs=preview_tradeoffs(decision,preview)
    current={frozenset(item["financial"]["base_ids"]) for item in tradeoffs
             if abs(item["logistics"]["difference_min"])>5}
    adopted={frozenset(pair["base_ids"]) for pair in decision["pairs"]
             if pair["tradeoff"] and pair["logistics"] and abs(pair["logistics"]["difference_min"])>5}
    def labels(selected):
        return "; ".join(" × ".join(names[b] for b in p["base_ids"])
                         for p in decision["pairs"] if frozenset(p["base_ids"]) in selected)
    if current:
        st.caption(f"Prévia atual: {len(current)} de {len(decision['pairs'])} pares com trade-off entre custos equivalentes e mínimo ponderado de ida: "+labels(current)+".")
    if adopted:
        st.caption("Hipóteses exploratórias REC08 ou referências documentais (separadas da prévia): "+labels(adopted)+".")
    if current or adopted:
        st.caption("Cada par pode ter rubricas e destinos diferentes. Selecione-o abaixo para conferir o recorte, valores e ressalvas. Não é ranking.")


def _pending_area(kind):
    return {"housing_quote":"Custos · moradia","housing_internet":"Rotina",
            "fare_2027":"Logística · tarifas"}.get(kind,"Logística")


def _render_pair_difference(pair,preview,names,destinations):
    a,b=pair["base_ids"]
    route=pair["logistics"]
    if route and abs(route["difference_min"])<=5:
        st.caption(f"{names[a]} × {names[b]}: diferença pequena ({abs(route['difference_min']):.1f} min) na média ponderada de {len(route['destination_ids'])} idas comparadas. Limiar editorial de 5 min; retorno e trajetos omitidos podem mudar a avaliação.")
    else:
        st.caption(_pair_text(pair,names,destinations))
    financial=next((f for f in (preview or {}).get("pairs",[]) if set(f["base_ids"])=={a,b}),None)
    if financial:
        delta=financial["difference_eur"]
        first,second=financial["base_ids"]
        if delta==0:
            st.caption("Mesmo subtotal nas rubricas do par; não significa mesmo custo de vida.")
        else:
            low,high=(first,second) if delta<0 else (second,first)
            st.markdown("**"+names[low]+" · "+eur(abs(delta),missing="Pendente")+" a menos** nas rubricas equivalentes do par, em relação a "+names[high]+".")
        st.caption("Rubricas do par: "+", ".join(LABELS[k] for k in financial["shared_categories"])+
                   " · Fora do subtotal: "+(", ".join(LABELS[k] for k in financial["omitted_categories"]) or "nenhuma")+
                   (". Despesas omitidas podem inverter a diferença." if financial["unmodeled_difference_can_reverse"] else ". Cesta hipotética, não cotação."))
    else:
        st.caption("Prévia sem subtotal equivalente para este par.")
    if route and abs(route["difference_min"])>5:
        for item in preview_tradeoffs({"pairs":[pair]},preview):
            st.markdown("**Trade-off da prévia atual:** "+names[item["faster"]]+" tem menor mínimo ponderado de ida no recorte comparado; "+names[item["cheaper"]]+" tem menor subtotal equivalente no par.")
    if route:
        st.caption("Retorno, última milha e trajetos omitidos podem mudar a avaliação.")
    if pair["tradeoff"] and route and abs(route["difference_min"])>5:
        faster=a if route["outcome"]=="win" else b
        cheaper=b if faster==a else a
        basis="cesta hipotética completa REC08 (separada da prévia DATA47E)" if pair["tradeoff_basis"]=="hypothetical" else "cesta documental comparável"
        st.caption(names[faster]+" tem menor mínimo ponderado de ida; "+names[cheaper]+" tem menor custo na "+basis+". Não é vantagem global.")


def render_base_fit(decision,destinations,*,preview=None,include_work_details=True):
    st.markdown("#### O que pesa na decisão")
    basket=decision["basket"]
    period=(f' · {basket["checkin"]} a {basket["checkout"]}' if basket.get("checkin") and basket.get("checkout") else "")
    st.caption(f'{len(decision["destination_ids"])} destinos · {basket["nights"]} noites · {basket["travelers"]} adultos'+period+
               ". Compare no recorte escolhido, sem ranking global.")
    names={b:r["name"] for b,r in decision["cities"].items()}
    compact=[]
    for base,row in decision["cities"].items():
        v,e,stay=row["logistics"],row["economics"],row["stay"]
        bands=v["bands"]
        hyp=(preview or {}).get("rows",{}).get(base,{})
        sample=(preview or {}).get("housing_sensitivity",{}).get(base,{})
        bounds=sample.get("stay_range_eur")
        if hyp.get("housing_eur") is not None:
            housing=eur(hyp["housing_eur"],missing="Pendente")+" · hipótese selecionada"
        elif bounds:
            housing=" – ".join(eur(n,missing="Pendente") for n in bounds)+" · amostras de aluguel"
        else:
            housing="Pendente"
        shared=hyp.get("shared_eur")
        if shared is not None:
            economy=eur(shared,missing="Pendente")+" · subtotal equivalente"
        elif preview is None and e["hypothetical_full_basket_eur"] is not None:
            economy=eur(e["hypothetical_full_basket_eur"],missing="Pendente")+" · hipótese exploratória REC08"
        else:
            economy="Sem subtotal equivalente"
        coworking=stay.get("coworking")
        gaps=v["must_visit_pending"]
        compact.append({"Base":row["name"],
            "Destinos até 1h (ida)":str(len(bands["up_to_60"])),
            "Locais":str(len(bands["local"])),
            "Moradia no período":housing,
            "Custo de planejamento":economy,
            "Transporte urbano no período":eur(hyp.get("urban_eur"),missing="Pendente"),
            "Coworking":coworking["name"] if coworking else "Pesquisa pendente",
            "Imperdíveis sem referência":", ".join(destinations.get(d,d) for d in gaps) or "Nenhum"})
    # Transpose for direct reading across two to five bases; no new score.
    st.dataframe([{"Critério":key,**{row["Base"]:row[key] for row in compact}}
                  for key in compact[0] if key!="Base"],hide_index=True,width="stretch")
    if preview:
        st.caption("Prévia "+preview["label"]+" · rubricas comuns: "+
                   (", ".join(LABELS[k] for k in preview["shared_categories"]) or "nenhuma")+
                   f' · {preview["dinners"]} jantares do casal. Não são valores adotados no orçamento.')
        if preview.get("excluded_non_equivalent"):
            st.caption("Aluguel/contas com inclusões diferentes ou desconhecidas não entram no subtotal até complementar as despesas.")
        render_equivalent_cost_comparison(decision["base_ids"],names,preview)
    st.markdown("#### Diferenças relevantes")
    _render_tradeoff_overview(decision,preview,names)
    from ux_widget_state import select_comparison_pair
    pair=select_comparison_pair(decision["pairs"],names,"ux135_summary_pair")
    if pair is not None:
        _render_pair_difference(pair,preview,names,destinations)
    st.markdown("#### O que ainda pode mudar a decisão")
    st.caption("Logística: retorno, última milha e horários de 2027. Custos: confirmar despesas e moradia. Rotina: internet estável, dois espaços de trabalho e acesso no horário necessário. Coworking pesquisado não garante adequação.")
    if preview:
        missing=[{"Cidade":names[base],"Rubricas pendentes":", ".join(LABELS[k] for k in row["missing_categories"])}
                 for base,row in preview["rows"].items() if row["missing_categories"]]
        if missing:
            with st.expander("Custos · despesas pendentes por cidade",expanded=False):
                st.dataframe(missing,hide_index=True,width="stretch")
    if decision["research_tasks"]:
        st.markdown("**Exemplos das próximas pesquisas**")
        seen=set()
        for task in decision["research_tasks"]:
            area=_pending_area(task["evidence_type"])
            if area in seen:
                continue
            seen.add(area)
            target=destinations.get(task["destination_id"],task["destination_id"])
            subject=names[task["base_id"]]+(" → "+target if target else "")
            st.caption(area+" · "+subject+": "+task["reason"])
        st.caption("Amostra das pendências já priorizadas; consulte outras pendências priorizadas nos detalhes.")
    if decision.get("partial_conclusion_available"):
        st.caption("Há vantagens por dimensão, condicionadas ao recorte comparado; não são uma recomendação global.")
    st.info("Dados insuficientes para recomendar uma base definitiva. "
            "Compare as diferenças e confirme as condições do imóvel e das viagens.")
    _render_legacy_details(decision,destinations,names,pair,include_work_details=include_work_details)


def _render_legacy_details(decision,destinations,names,pair,*,include_work_details=False,preview=None,show_pair=False):
    with st.expander("Detalhes do par e próximas pesquisas",expanded=False):
        if show_pair:
            st.caption("REC09 legado · mínimos ponderados de ida; não é a comparação DATA51C3.")
            _render_tradeoff_overview(decision,preview,names)
            if pair is not None:
                _render_pair_difference(pair,preview,names,destinations)
        def names_for(ids):
            return ", ".join(destinations.get(d,d) for d in ids) or "nenhum"
        for pair in ([pair] if pair is not None else []):
            a,b=pair["base_ids"]
            st.markdown("**"+names[a]+" × "+names[b]+"**")
            p=pair["logistics"]
            if p:
                st.caption("Comparados: "+names_for(p["destination_ids"])+
                           " · Omitidos: "+names_for(p["omitted_destination_ids"])+
                           " · Imperdíveis omitidos: "+names_for(p["must_visit_omitted"])+
                           " · Locais "+names[a]+": "+names_for(p["local_ids"])+
                           " · Locais "+names[b]+": "+names_for(p["peer_local_ids"]))
            if pair["hypothetical_difference_eur"] is not None:
                st.caption(f'Diferença de cesta hipotética exploratória REC08, não da prévia DATA47E ({names[a]} menos {names[b]}): '
                           +eur(pair["hypothetical_difference_eur"], missing="Não calculável")+".")
            if pair["hypothetical_shared_categories"] and pair["hypothetical_difference_eur"] is None:
                st.caption("Hipóteses exploratórias REC08 parciais, separadas da prévia DATA47E (não custo total):")
                st.dataframe([{"Rubrica":LABELS[x["category"]],names[a]+" (€)":x["a_eur"],
                               names[b]+" (€)":x["b_eur"]}
                              for x in pair["hypothetical_shared_categories"]],hide_index=True,width="stretch")
            if pair["economic"] and pair["economic"]["shared_components"]:
                ep=pair["economic"]
                st.caption("Rubricas documentais equivalentes: "+", ".join(ep["shared_components"])+
                           ". Valores e condições na área Custos.")
                # REC08 pair differences keep their original directed order.
                st.caption("Diferenças documentais (R$, "+names[ep["base_ids"][0]]+" menos "+
                           names[ep["base_ids"][1]]+"): "+ "; ".join(
                               k+": "+f'{v[0]:,.2f} a {v[1]:,.2f}'
                               for k,v in ep["component_differences_brl"].items())+".")
        if include_work_details:
            for row in decision["cities"].values():
                render_work_details(row["name"],row["stay"])
        if decision["research_tasks"]:
            st.markdown("**Pesquisas prioritárias**")
            st.dataframe([{"Área":_pending_area(x["evidence_type"]),"Base":names[x["base_id"]],
                           "Destino":destinations.get(x["destination_id"],x["destination_id"]) or "Moradia",
                           "Pendência":x["reason"],"Fonte a consultar":x["expected_source"]}
                          for x in decision["research_tasks"]],hide_index=True,width="stretch")
            st.caption(f'Amostra da fila de {decision["research_task_count"]} pendências, não uma ordem de qualidade.')
        st.caption("Acesso, disponibilidade, ruído, ergonomia, contratos e condições legais exigem confirmação individual. "
                   "Ausência de informação não significa inadequação.")


def summary_highlights(claims,limited):
    """At most two material groups, with a neutral example only in unused space."""
    from practical_trip_comparison_ui import JUNGFRAU
    groups={}
    for d in claims:
        key=(d["favored"],d["peer"],d["role"],d["semantics"],abs(d["delta_minutes"]),
             "jungfrau" if d["destination_id"] in JUNGFRAU else d["destination_id"])
        groups.setdefault(key,[]).append(d)
    ranked=sorted(groups.values(),key=lambda g:(not any(d["mandatory"] for d in g),
                                                -abs(g[0]["delta_minutes"])))
    chosen=[]
    for mandatory in (True,False):
        candidates=[g for g in ranked if any(d["mandatory"] for d in g)==mandatory]
        for g in candidates:
            if len(chosen)<2 and g[0]["favored"] not in {x[0]["favored"] for x in chosen}:
                chosen.append(g)
        for g in candidates:
            if len(chosen)<2 and g not in chosen:
                chosen.append(g)
    return chosen,limited[0] if limited and len(chosen)<2 else None


def _render_summary_highlights(claims,limited,names,dests):
    from practical_trip_comparison_ui import ROLE,SEMANTICS
    from rail_reference_projection_model import format_minutes
    chosen,neutral=summary_highlights(claims,limited)
    if not chosen and neutral is None:
        st.caption("Sem destaque logístico material comparável para este par.")
        return
    # A compact row of at most two cards, not the full logistics matrix.
    columns=st.columns(len(chosen)+int(neutral is not None))
    for col,group in zip(columns,chosen):
        d=group[0]
        with col,st.container(border=True):
            st.markdown("**"+", ".join(("★ " if x["mandatory"] else "")+dests[x["destination_id"]] for x in group)+"**")
            st.markdown("**"+names[d["favored"]]+" · "+format_minutes(abs(d["delta_minutes"]))+" a menos**")
            st.caption(ROLE[d["role"]]+" · "+SEMANTICS[d["semantics"]]+
                       (" · diferença por destino, não somada." if len(group)>1 else "."))
    if neutral is not None:
        d=neutral
        with columns[-1],st.container(border=True):
            st.markdown("**★ "+dests[d["destination_id"]]+" · "+ROLE[d["role"]]+"**")
            for side,kind in (("left","semantics"),("right","right_semantics")):
                st.markdown("**"+names[d[side]]+"** · "+format_minutes(d[side+"_minutes"])+" ("+SEMANTICS[d[kind]]+")")
            st.caption("Comparabilidade limitada · sem diferença quantitativa validada.")


def render_decision_summary(projection,*,practical=None,preview=None,origins=None,decision=None,basket=None,coworking=None,samples=None):
    """UX136BC: independent logistics and financial projections, no new ranking."""
    from itertools import combinations
    from practical_trip_comparison_ui import (distribution, overnight_candidates, mandatory_pending,
        contrast_rows, _indicative_candidates, ROLE, SEMANTICS)
    from rail_reference_projection_model import format_minutes
    from comparison_cost_presentation import equivalent_amounts, scope_label, render_scope, render_housing_value
    from ux_widget_state import select_comparison_pair
    bases=projection["base_ids"]
    names=projection["names"]
    dests={d["id"]:d["name"] for d in projection["destinations"]}
    rows={row["base_id"]:row for row in (practical or {}).get("rows",[])}
    amounts=equivalent_amounts(preview,bases)
    st.markdown("#### O que pesa na decisão")
    if basket:
        st.caption(f'{len(dests)} destinos · {basket["nights"]} noites · {basket["travelers"]} adultos · '
                   f'{basket["checkin"]} a {basket["checkout"]} · sem ranking global.')
    else:
        st.caption(f"{len(dests)} destinos · período financeiro indisponível.")
    with st.container(key="ux136bc_summary_cards"):
        for offset in range(0,len(bases),2):
            group=bases[offset:offset+2]
            for col,base in zip(st.columns(len(group)),group):
                with col,st.container(border=True):
                    st.markdown("**"+names[base]+"**")
                    row=rows.get(base)
                    if row is not None:
                        c=distribution(row)
                        st.markdown(f'**{c["near"]}/{row["coverage"]["nonlocal"]}** destinos não locais até 1h30 de ida')
                        st.caption(f'{c["far"]} mais distantes · {c["local"]} locais · {c["unknown"]} sem referência · {c["divergent"]} divergentes')
                        pending_ida=sum(x["mandatory"] and x["state"]!="local" and x["outbound"]["state"]!="classified"
                                       for x in row["destinations"])
                        inbound=sum(x["state"]!="local" and x["inbound"]["state"]=="classified" for x in row["destinations"])
                        st.caption(f'{inbound}/{row["coverage"]["nonlocal"]} retornos com referência · {len(overnight_candidates(row))} a considerar pernoite')
                        st.caption(f"Imperdíveis pendentes: ida {pending_ida} · retorno {len(mandatory_pending(row))}")
                    else:
                        st.caption("Indicadores DATA51C3 indisponíveis.")
                    st.caption("Moradia pesquisada")
                    render_housing_value(preview,base,origins,samples=samples)
                    st.caption(scope_label(preview,bases))
                    st.markdown("**"+eur(amounts.get(base),missing="Pendente")+"** · subtotal DATA47E")
                    stay=(decision or {}).get("cities",{}).get(base,{}).get("stay",{})
                    work=stay.get("coworking") or (coworking or {}).get(base)
                    from ux113_comparison_panorama_ui import coworking_night_status
                    st.caption("Coworking: "+(work["name"]+" · " if work else "")+coworking_night_status(work))
        render_scope(preview,bases)
        st.caption("Aluguel: amostras qualificadas, não cotação nem faixa representativa do mercado; pró-rata de 30 noites. Não somar à cesta.")
    # Keep the existing pair widget, even when one domain is unavailable.
    pairs=[{"base_ids":[a,b]} for a,b in combinations(bases,2)]
    pair=select_comparison_pair(pairs,names,"ux135_summary_pair")
    st.markdown("#### Diferenças relevantes")
    if pair is not None:
        a,b=pair["base_ids"]
        st.markdown("**"+names[a]+" × "+names[b]+"**")
        key=frozenset((a,b))
        claims=[d for d in contrast_rows(practical) if frozenset((d["left"],d["right"]))==key] if practical else []
        limited=[d for d in _indicative_candidates(practical) if frozenset((d["left"],d["right"]))==key] if practical else []
        _render_summary_highlights(claims,limited,names,dests)
        financial=next((f for f in (preview or {}).get("pairs",[]) if set(f["base_ids"])==key),None)
        if financial:
            delta=financial["difference_eur"]
            first,second=financial["base_ids"]
            low,high=(first,second) if delta<0 else (second,first)
            st.caption((names[low]+" · "+eur(abs(delta),missing="Pendente")+" a menos que "+names[high] if delta else "Mesmo subtotal")
                       +" nas rubricas equivalentes do par. Inclui: "+", ".join(LABELS[k] for k in financial["shared_categories"])
                       +" · Fora: "+(", ".join(LABELS[k] for k in financial["omitted_categories"]) or "nenhuma")
                       +(". Omissões podem inverter a diferença." if financial["unmodeled_difference_can_reverse"] else ". Cesta hipotética."))
        else:
            st.caption("Sem subtotal equivalente para este par.")
        sample_map=samples if samples is not None else (preview or {}).get("housing_sensitivity",{})
        x,y=(sample_map.get(z,{}).get("stay_range_eur") for z in (a,b))
        if x and y and max(x[0],y[0])<=min(x[1],y[1]):
            st.caption("As faixas amostrais de aluguel se sobrepõem; não determinam qual cidade será mais barata.")
    st.markdown("#### O que ainda pode mudar a decisão")
    st.caption("Confirmar retorno, última milha e horários de 2027; moradia e despesas omitidas; internet estável e dois espaços de trabalho. Proximidade não confirma bate-volta.")
    if practical or preview:
        with st.expander("Pendências por cidade",expanded=False):
            for base in bases:
                row=rows.get(base)
                st.markdown("**"+names[base]+"**")
                if row:
                    for role in ("outbound","inbound"):
                        pending=[dests[c["destination_id"]] for c in row["destinations"]
                                 if c["mandatory"] and c["state"]!="local" and c[role]["state"]!="classified"]
                        st.caption(ROLE[role]+" · imperdíveis sem referência: "+(", ".join(pending) or "nenhum"))
                if preview:
                    st.caption("Despesas pendentes: "+(", ".join(LABELS[k] for k in preview["rows"][base]["missing_categories"]) or "nenhuma"))
    if decision:
        legacy=next((p for p in decision["pairs"] if pair and set(p["base_ids"])==set(pair["base_ids"])),None)
        _render_legacy_details(decision,dests,names,legacy,preview=preview,show_pair=True)
    st.caption("Dados insuficientes para recomendar uma base definitiva. Compare as condições nas abas Logística, Custos e Rotina.")


def render_work_details(name,stay):
    st.markdown("**"+name+" · trabalho remoto**")
    for item in stay["listing_references"]:
        st.caption(f'{item["name"]} · {item["size_m2"]} m² · {item["bedrooms"]} quarto(s) · '
                   f'internet anunciada: {item["advertised_internet"]}; '
                   +item["remote_work_note"])
        st.markdown("[Fonte do imóvel]("+item["source_url"]+")")
    for item in stay["documentary_candidates"]:
        st.caption(item["name"]+" · "+item["amenities"]+" · "+item["advertised_internet"]+
                   "; candidato, não cotação.")
        st.markdown("[Fonte do candidato]("+item["source_url"]+")")
    if stay["coworking"]:
        from ux113_comparison_panorama_ui import coworking_night_status
        item=stay["coworking"]
        st.caption(item["name"]+" · "+coworking_night_status(item)+" · "+item["note"])
        st.markdown("[Fonte do coworking]("+item["source_url"]+")")

