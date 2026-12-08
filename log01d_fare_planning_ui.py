"""Read-only indicative fare view, kept separate from full outing hypotheses."""
import streamlit as st
from log01d_fare_planning_model import project_fare_planning, common_fare_scope


def _range(value):
    if value is None:
        return "Pendente"
    return ("€ "+f"{value[0]:.2f}" if value[0]==value[1] else
            "€ "+f"{value[0]:.2f}–{value[1]:.2f}")


def render_fare_planning(projection,*,compact=False):
    result=project_fare_planning(projection)
    names={b:projection["cities"][b]["name"] for b in result["cities"]}
    with (st.expander("Estimativas de transporte · tarifas e fontes",expanded=False) if compact else st.container()):
        st.markdown("**Deslocamentos interurbanos · referências para planejar**")
        st.caption("Casal, uma viagem por destino quando agrupamento permite. Preços desde anunciados em 2026: "
                   "faixas aritméticas de referências, não cotações, limites de mercado ou horários compatíveis de 2027. "
                   "Elegibilidade comercial e preço para dois adultos não confirmados. "
                   "Não inclui atrações, última milha, urbano, pernoites ou taxas não documentadas.")
        if len(result["cities"])>1 and st.checkbox("Comparar escopo monetário comum a todas as bases",key="fin06c2_common_fares"):
            common=common_fare_scope(result["cities"])
            st.caption("Somente interurbano bilateral indicativo ou visita local. Mesmos destinos: "+(", ".join(common["destination_ids"]) or "nenhum")+". Omitidos: "+(", ".join(common["omitted_destination_ids"]) or "nenhum")+".")
            st.dataframe([{"Base":names[b],"Interurbano comum (casal)":_range(v)} for b,v in common["subtotals_eur"].items()],hide_index=True,width="stretch")
            def cell(value):
                if value["status"]=="local_intercity_only":
                    return "Local (interurbano não aplicável)"
                if value["status"]=="grouping_unresolved":
                    return "Percurso agrupado a revisar"
                if value["range_eur"] is not None:
                    return _range(value["range_eur"])
                if value["observed_legs_eur"] is not None:
                    return _range(value["observed_legs_eur"])+" · um sentido"
                return "Pendente"
            st.dataframe([{"Destino":row["destination_id"],
                **{names[b]:cell(v) for b,v in row["by_base"].items()},
                "Escopo comum":"Incluído" if row["included"] else "Omitido"}
                for row in common["destination_rows"]],hide_index=True,width="stretch")
            if common["differences"]:
                st.dataframe([{"Diferença (primeira − segunda)":names[d["base_ids"][0]]+" × "+names[d["base_ids"][1]],
                               "Intervalo (casal)":_range(d["difference_range_eur"])}
                              for d in common["differences"]],hide_index=True,width="stretch")
            from outing_cost_evidence import planning_references_for_destination
            for row in common["destination_rows"]:
                for ref in planning_references_for_destination(row["destination_id"],include_comparison_only=True):
                    if ref.get("comparison_only"):
                        st.markdown(f'[{row["destination_id"]} · referência urbana]({ref["source_url"]}): {ref["currency"]} {ref["couple_unit_min"]:g}/casal por unidade')
                        st.caption(ref["notes"]+" · Somente comparação, destino ainda não selecionável no roteiro.")
            st.caption("Diferenças calculadas apenas nos destinos incluídos em todas as bases; sinal negativo significa menor subtotal da primeira base neste recorte. Não é custo completo, ranking ou economia confirmada. Atrações, urbano e pernoites ficam separados.")
        if result["pairs"]:
            st.markdown("**Comparação nas mesmas viagens**")
            st.dataframe([{"Bases":names[p["base_ids"][0]]+" × "+names[p["base_ids"][1]],
                           "Destinos comparados":len(p["destination_ids"]),
                           "Primeira base":_range(p["subtotals_eur"][p["base_ids"][0]]),
                           "Segunda base":_range(p["subtotals_eur"][p["base_ids"][1]]),
                           "Destinos omitidos":len(p["omitted_destination_ids"])}
                          for p in result["pairs"]],hide_index=True,width="stretch")
            st.caption("Cada par pode ter destinos diferentes; não é ranking. Destinos omitidos podem inverter diferenças.")
        with (st.container() if compact else st.expander("Cobertura por base e fontes tarifárias",expanded=len(result["cities"])==1)):
            st.caption("Subtotais de escopos diferentes NÃO são comparáveis entre bases.")
            st.dataframe([{"Base":names[b],"Trechos com preço (subtotal)":_range(row["observed_legs_eur"]),
                           "Destinos com algum trecho":len(row["observed_destination_ids"]),
                           "Ida + volta indicativas / local":_range(row["two_direction_subtotal_eur"]),
                           "Destinos incluídos no subtotal":len(row["paired_destination_ids"]),
                           "Destinos pendentes":len(row["pending_destination_ids"])}
                          for b,row in result["cities"].items()],hide_index=True,width="stretch")
            for pair in result["pairs"]:
                a,b=pair["base_ids"]
                st.markdown("**"+names[a]+" × "+names[b]+"**")
                st.caption("Incluídos: "+(", ".join(pair["destination_ids"]) or "nenhum")+
                           " · Omitidos: "+(", ".join(pair["omitted_destination_ids"]) or "nenhum"))
            for base,city in result["cities"].items():
                st.markdown("**"+names[base]+"**")
                for d,v in city["visits"].items():
                    st.write(d+" · "+("visita local: zero apenas interurbano" if v["status"]=="local_intercity_only"
                           else "agrupamento pendente: não somado" if v["status"]=="grouping_unresolved"
                           else "ida + volta indicativas: "+_range(v["two_direction_eur"])))
                    for label,key in (("Ida","outbound"),("Retorno","inbound")):
                        direction=v[key]
                        if direction is None:
                            continue
                        st.caption(label+": "+_range(direction["range_eur"]))
                        for r in direction["references"]:
                            st.markdown(f'[{label} · casal €{r["couple_eur"]:.2f}]({r["source_url"]})')
                            basis="Calendário anunciado" if r["basis"]=="calendar_from" else "Referência histórica desde"
                            st.caption(f'{basis} · consulta {r["checked_at"]} · viagem {r["observed_date"] or "não datada"}')
                            if r.get("source_scope")=="shared_route_source":
                                st.caption("Página compartilhada de rota; não há URL tarifária específica.")
                            if r.get("conditions"):
                                st.caption(r["conditions"])
                        if direction["rejected"]:
                            st.caption(f'{len(direction["rejected"])} referência(s) não admitida(s) no cálculo.')
                            for rejected in direction["rejected"]:
                                if rejected.get("source_url"):
                                    st.markdown("[Fonte descartada]("+rejected["source_url"]+")")
                                st.caption(rejected["reason"]+(" · "+rejected["conditions"] if rejected.get("conditions") else ""))
                    if v["regional_candidates"]:
                        st.caption("Produto de corredor a conferir: "+", ".join(v["regional_candidates"])+
                                   ". Não aplicado ao subtotal; estações e cobertura a confirmar.")
            st.markdown("**Produtos regionais · alternativas não somadas**")
            st.caption("Preço publicado por unidade para dois adultos, sujeito a cobertura, condições, reserva e validade. Não comprova elegibilidade do itinerário.")
            for p in result["regional_products"]:
                if not p.get("potentially_relevant"):
                    continue
                st.markdown(f'[{p["name"]}]({p["source_url"]}) — {p["currency"]} {p["couple_amount"]:.2f} por unidade ({p["price_unit"]}; {p["price_kind"]})')
                st.caption(p["validity"]+" · "+p["geography"]+" · "+p["conditions"]+" · "+(p["reservations"] or "Reserva não especificada"))
        st.caption("Não aplicado às hipóteses de passeios completos nem ao orçamento oficial.")
        return result
