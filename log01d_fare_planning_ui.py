"""Read-only indicative fare view, kept separate from full outing hypotheses."""
import streamlit as st
from log01d_fare_planning_model import project_fare_planning


def _range(value):
    if value is None:
        return "Pendente"
    return ("€ "+f"{value[0]:.2f}" if value[0]==value[1] else
            "€ "+f"{value[0]:.2f}–{value[1]:.2f}")


def render_fare_planning(projection):
    result=project_fare_planning(projection)
    names={b:projection["cities"][b]["name"] for b in result["cities"]}
    st.markdown("**Deslocamentos interurbanos · referências para planejar**")
    st.caption("Casal, uma viagem por destino quando agrupamento permite. Preços desde anunciados em 2026: "
               "faixas aritméticas de referências, não cotações, limites de mercado ou horários compatíveis de 2027. "
               "Não inclui atrações, última milha, urbano, pernoites ou taxas não documentadas.")
    st.dataframe([{"Base":names[b],"Trechos com preço (subtotal)":_range(row["observed_legs_eur"]),
                   "Ida + volta com referências nos dois sentidos / local":_range(row["two_direction_subtotal_eur"]),
                   "Destinos sem ida e volta":len(row["pending_destination_ids"])}
                  for b,row in result["cities"].items()],hide_index=True,width="stretch")
    with st.expander("Comparar deslocamentos por destino e consultar fontes",expanded=False):
        for pair in result["pairs"]:
            a,b=pair["base_ids"]
            st.markdown("**"+names[a]+" × "+names[b]+"**")
            if not pair["destination_ids"]:
                st.caption("Nenhum destino com ambos os sentidos comparáveis ou visita local.")
            else:
                st.caption("Mesmos destinos: "+", ".join(pair["destination_ids"])+
                           " · "+names[a]+": "+_range(pair["subtotals_eur"][a])+
                           " · "+names[b]+": "+_range(pair["subtotals_eur"][b]))
            if pair["omitted_destination_ids"]:
                st.caption("Omitidos: "+", ".join(pair["omitted_destination_ids"])+". Podem mudar a comparação.")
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
                        st.caption(f'{r["basis"]} · consulta {r["checked_at"]} · viagem {r["observed_date"] or "não datada"}')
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
