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


def render_base_fit(decision,destinations,*,preview=None):
    st.markdown("#### O que pesa na decisão")
    st.caption("Compare as vantagens no recorte escolhido, sem ranking global.")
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
            economy=eur(e["hypothetical_full_basket_eur"],missing="Pendente")+" · hipótese adotada"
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
                   ". Não são valores adotados no orçamento.")
        if preview.get("excluded_non_equivalent"):
            st.caption("Aluguel/contas com inclusões diferentes ou desconhecidas não entram no subtotal até complementar as despesas.")
        for base,row in preview["rows"].items():
            missing=row["missing_categories"]
            if missing:
                st.caption(names[base]+" — completar: "+", ".join(LABELS[k] for k in missing))
    # Keep pair-by-pair detail accessible, but avoid ten repetitive lines
    # in the initial view when five cities are selected.
    for pair in (decision["pairs"] if len(decision["pairs"])==1 else []):
        p=pair["logistics"]
        if not p:
            continue
        a,b=pair["base_ids"]
        n=len(p["destination_ids"])
        delta=abs(p["difference_min"])
        if delta<=5:
            st.caption(f"{names[a]} × {names[b]}: diferença pequena ({delta:.1f} min) na média ponderada de {n} idas comparadas. "
                       "Limiar editorial de 5 min; retorno e trajetos omitidos podem mudar a avaliação.")
        else:
            st.caption(_pair_text(pair,names,destinations))
    st.caption("Para trabalhar remotamente: confirme internet estável, dois espaços de trabalho e acesso no horário necessário. "
               "Coworking pesquisado não garante adequação.")
    if decision.get("partial_conclusion_available"):
        st.caption("Há vantagens por dimensão, condicionadas ao recorte comparado; não são uma recomendação global.")
    tradeoffs=preview_tradeoffs(decision,preview)
    if tradeoffs:
        st.markdown("**Trade-offs da prévia atual**")
        for item in tradeoffs:
            p,finance=item["logistics"],item["financial"]
            st.caption(f'{names[item["faster"]]}: mínimo ponderado {abs(p["difference_min"]):.1f} min menor em '
                f'{len(p["destination_ids"])} idas comparadas; {names[item["cheaper"]]}: '
                +eur(abs(finance["difference_eur"]),missing="Pendente")+" a menos nas rubricas do par ("+
                ", ".join(LABELS[k] for k in finance["shared_categories"])+"). "+
                ("Custos omitidos podem inverter a diferença. " if finance["unmodeled_difference_can_reverse"] else
                 "Cesta hipotética completa do par, não cotação. ")+"Retorno e trajetos omitidos podem mudar a avaliação.")
    for pair in decision["pairs"]:
        if pair["tradeoff"]:
            a,b=pair["base_ids"]
            faster=a if pair["logistics"]["outcome"]=="win" else b
            cheaper=b if faster==a else a
            basis="cesta hipotética completa adotada (separada da prévia)" if pair["tradeoff_basis"]=="hypothetical" else "cesta documental comparável"
            st.caption(f'{names[faster]} tem mínimo ponderado {abs(pair["logistics"]["difference_min"]):.1f} min menor em {len(pair["logistics"]["destination_ids"])} trajetos de ida; '
                       f'{names[cheaper]} tem menor custo na {basis}. ' + (eur(abs(pair["hypothetical_difference_eur"]), missing="Não calculável")+" de diferença. " if pair["hypothetical_difference_eur"] is not None else "")+"Não é vantagem global.")
    st.info("Dados insuficientes para recomendar uma base definitiva. "
            "Compare as diferenças e confirme as condições do imóvel e das viagens.")
    with st.expander("Detalhes da decisão e próximas pesquisas",expanded=False):
        def names_for(ids):
            return ", ".join(destinations.get(d,d) for d in ids) or "nenhum"
        for pair in decision["pairs"]:
            a,b=pair["base_ids"]
            st.markdown("**"+names[a]+" × "+names[b]+"**")
            st.caption(_pair_text(pair,names,destinations))
            p=pair["logistics"]
            if p:
                st.caption("Comparados: "+names_for(p["destination_ids"])+
                           " · Omitidos: "+names_for(p["omitted_destination_ids"])+
                           " · Imperdíveis omitidos: "+names_for(p["must_visit_omitted"])+
                           " · Locais "+names[a]+": "+names_for(p["local_ids"])+
                           " · Locais "+names[b]+": "+names_for(p["peer_local_ids"]))
            if pair["hypothetical_difference_eur"] is not None:
                st.caption(f'Diferença de cesta hipotética adotada, não da prévia ({names[a]} menos {names[b]}): '
                           +eur(pair["hypothetical_difference_eur"], missing="Não calculável")+".")
            if pair["hypothetical_shared_categories"] and pair["hypothetical_difference_eur"] is None:
                st.caption("Hipóteses adotadas parciais, separadas da prévia (não custo total):")
                st.dataframe([{"Rubrica":LABELS[x["category"]],names[a]+" (€)":x["a_eur"],
                               names[b]+" (€)":x["b_eur"]}
                              for x in pair["hypothetical_shared_categories"]],hide_index=True,width="stretch")
            if pair["economic"] and pair["economic"]["shared_components"]:
                ep=pair["economic"]
                st.caption("Rubricas documentais equivalentes: "+", ".join(ep["shared_components"])+
                           ". Valores e condições na aba Moradia e alimentação.")
                # REC08 pair differences keep their original directed order.
                st.caption("Diferenças documentais (R$, "+names[ep["base_ids"][0]]+" menos "+
                           names[ep["base_ids"][1]]+"): "+ "; ".join(
                               k+": "+f'{v[0]:,.2f} a {v[1]:,.2f}'
                               for k,v in ep["component_differences_brl"].items())+".")
        for b,row in decision["cities"].items():
            stay=row["stay"]
            st.markdown("**"+row["name"]+" · trabalho remoto**")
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
        if decision["research_tasks"]:
            st.markdown("**Pesquisas prioritárias**")
            st.dataframe([{"Base":names[x["base_id"]],
                           "Destino":destinations.get(x["destination_id"],x["destination_id"]) or "Moradia",
                           "Pendência":x["reason"],"Fonte a consultar":x["expected_source"]}
                          for x in decision["research_tasks"]],hide_index=True,width="stretch")
            st.caption(f'Amostra da fila de {decision["research_task_count"]} pendências, não uma ordem de qualidade.')
        st.caption("Acesso, disponibilidade, ruído, ergonomia, contratos e condições legais exigem confirmação individual. "
                   "Ausência de informação não significa inadequação.")
