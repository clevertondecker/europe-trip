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


def render_base_fit(decision,destinations):
    st.markdown("#### O que pesa na decisão")
    st.caption("Logística, economia e estadia no mesmo escopo. Nenhuma nota ou ranking global.")
    names={b:r["name"] for b,r in decision["cities"].items()}
    rows=[]
    for b,row in decision["cities"].items():
        v=row["logistics"]; e=row["economics"]; stay=row["stay"]
        bands=v["bands"]
        close=len(bands["up_to_60"])
        local=len(bands["local"])
        logistics=f"{close} até 1h · {local} local(is)"
        if v["examples"]:
            p=v["examples"][0]
            logistics+=" · "+_pair_text({"base_ids":[b,p["peer_id"]],"logistics":p},names,destinations)
        if e["hypothetical_full_basket_eur"] is not None:
            economy=eur(e["hypothetical_full_basket_eur"], missing="Não calculável")+" · cesta hipotética"
        elif e["hypothetical_subtotal_eur"] is not None:
            economy=eur(e["hypothetical_subtotal_eur"], missing="Não calculável")+" · subtotal hipotético"
        else:
            if e["documented_total_brl"] is not None:
                economy="Cesta documental disponível nos detalhes"
            elif e["housing_references"]:
                prices=[x["monthly_eur"] for x in e["housing_references"]]
                sample=(f'€{min(prices):g}–{max(prices):g}/mês' if min(prices)!=max(prices)
                        else f'€{prices[0]:g}/mês')
                economy=sample+" · anúncios heterogêneos; total pendente"
            else:
                economy="Custo integral não documentado"
        market=stay.get("assisted_market")
        if market and market["window"]:
            bounds=market["range_brl"]
            sample=(f'R$ {bounds[0]:,.2f}–{bounds[1]:,.2f} (mediana R$ {market["total_stats_brl"]["median"]:,.2f})' if bounds else "preço não comparável")
            economy+=f' · Airbnb: {sample}, {len(market["priced"])} amostra(s), '+ " a ".join(market["window"])+"; não cotação da viagem"
        if market and market["counts"]["compatible"]:
            living=f'{market["counts"]["compatible"]} compatível(is), {market["counts"]["pending"]} pendente(s); internet e disponibilidade a confirmar'
        elif stay["declared_work_ready_listing_ids"]:
            living="Condições declaradas em imóvel; confirmar acesso e conexão"
        elif stay["listing_references"] or stay["documentary_candidates"]:
            living="Imóveis pesquisados; internet/espaço adequado para duas pessoas pendentes"
        elif stay["coworking"]:
            living="Coworking pesquisado; imóvel e turno a confirmar"
        else:
            living="Infraestrutura do imóvel ainda não confirmada"
        gaps=v["must_visit_pending"]
        limit=("Imperdíveis pendentes: "+", ".join(destinations.get(d,d) for d in gaps)) if gaps else (
            "Custo integral e trabalho remoto pendentes" if e["missing_components"] else "Retorno e trabalho remoto pendentes")
        rows.append({"Base":row["name"],"Logística":logistics,"Economia":economy,
                     "Estadia":living,"Limitação":limit})
    for base,item in zip(decision["cities"],rows):
        st.markdown("**"+item["Base"]+"**")
        st.write("Logística: "+item["Logística"])
        st.write("Economia: "+item["Economia"])
        st.write("Estadia: "+item["Estadia"])
        context=decision["cities"][base]["stay"].get("local_context",{})
        if context.get("attractions"):
            st.caption("Vida local: "+", ".join(x["name"] for x in context["attractions"][:3]))
        if context.get("mobility"):
            m=context["mobility"][0]
            st.caption(m["label"]+" — "+m["detail"])
        st.caption("Confirmar: "+item["Limitação"])
    if decision.get("partial_conclusion_available"):
        st.caption("Há vantagens por dimensão, condicionadas ao recorte comparado; não são uma recomendação global.")
    for pair in decision["pairs"]:
        if pair["tradeoff"]:
            a,b=pair["base_ids"]
            faster=a if pair["logistics"]["outcome"]=="win" else b
            cheaper=b if faster==a else a
            basis="cesta hipotética completa" if pair["tradeoff_basis"]=="hypothetical" else "cesta documental comparável"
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
                st.caption(f'Diferença de cesta hipotética ({names[a]} menos {names[b]}): '
                           +eur(pair["hypothetical_difference_eur"], missing="Não calculável")+".")
            if pair["hypothetical_shared_categories"] and pair["hypothetical_difference_eur"] is None:
                st.caption("Hipóteses parciais nas mesmas rubricas (não custo total):")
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
            st.markdown("**Pesquisas prioritárias · REC05**")
            st.dataframe([{"Base":names[x["base_id"]],
                           "Destino":destinations.get(x["destination_id"],x["destination_id"]) or "Moradia",
                           "Pendência":x["reason"],"Fonte a consultar":x["expected_source"]}
                          for x in decision["research_tasks"]],hide_index=True,width="stretch")
            st.caption(f'Amostra da fila de {decision["research_task_count"]} pendências, não uma ordem de qualidade.')
        st.caption("Acesso, disponibilidade, ruído, ergonomia, contratos e condições legais exigem confirmação individual. "
                   "Ausência de informação não significa inadequação.")
