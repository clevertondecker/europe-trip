"""REC12C optional research preview; no session or TripPlan writes."""
import streamlit as st
from formatting import minutes
from rec12c_grouped_outings_model import group_hypotheses, project_grouped_outings


def _leg_reference_label(leg):
    if leg["status"] == "local":
        return "Local · acesso a verificar"
    if leg["minutes"] is None:
        return "Sem referência nesta análise"
    suffix = " · contexto do corredor" if leg["status"] == "corridor_context" else " · indicativo"
    return minutes(leg["minutes"], missing="Sem referência nesta análise") + suffix


def render_grouped_outing_preview(result, names, selected):
    preview = group_hypotheses(result)
    if not preview["groups"]:
        return
    with st.expander("Viagens que podem compartilhar um fim de semana"):
        st.caption("Hipótese de agrupamento para comparar bases, não calendário confirmado.")
        if not st.checkbox("Analisar destinos em conjunto", key="rec03a_rec12c_preview"):
            return
        st.write(f'{preview["destination_count"]} destinos → '
                 f'{preview["hypothetical_outing_count"]} unidades de passeio em estudo. '
                 "Não representa quantidade comprovada de fins de semana.")
        for group in preview["groups"]:
            st.markdown("**"+group["title"]+"**")
            st.write(" → ".join(names.get(d["id"],d["id"]) for d in group["destinations"]))
        if preview["ungrouped"]:
            st.caption("Sem agrupamento nesta hipótese: "+", ".join(
                names.get(d["id"],d["id"]) for d in preview["ungrouped"]))
        options = {c["base_id"]: c["base_name"] for c in result["candidates"]}
        bases = [b for b in selected if b in options]
        if not 1 <= len(bases) <= 5:
            st.info("Selecione até cinco cidades para comparar a entrada e os trechos de cada grupo.")
            return
        projected = project_grouped_outings(result,bases)
        groups = {g["id"]:g["title"] for g in projected["groups"]}
        group_id = st.selectbox("Qual viagem agrupada quer comparar?", list(groups),
                                format_func=groups.__getitem__, key="rec03a_rec12c_group")
        labels = {**options, **names}
        for row in projected["rows"]:
            if row["group_id"] != group_id:
                continue
            st.markdown("**"+options[row["base_id"]]+" · "+groups[row["group_id"]]+"**")
            for index, leg in enumerate(row["legs"]):
                role = {"entry":"Ida","internal":"Entre destinos","return":"Retorno"}[leg["role"]]
                st.write(f'{role}: {labels.get(leg["origin_id"],leg["origin_id"])} → '
                         f'{labels.get(leg["destination_id"],leg["destination_id"])} · {_leg_reference_label(leg)}')
                if leg.get("origin_station") or leg.get("destination_station"):
                    st.caption("Estações da referência: "+
                               (leg.get("origin_station") or "a confirmar")+" → "+
                               (leg.get("destination_station") or "a confirmar"))
                if leg.get("notes"):
                    st.caption(leg["notes"])
                if leg["source_url"]:
                    st.link_button("Consultar referência", leg["source_url"],
                                   key=f'rec03a_rec12c_link_{row["base_id"]}_{row["group_id"]}_{index}')
            st.caption("Idas individuais (alternativa de pesquisa): "+ "; ".join(
                f'{names.get(x["destination_id"],x["destination_id"])}: '+
                (_leg_reference_label(x["reference"]) if x["reference"] else "sem referência")
                for x in row["independent_outbound_references"]))
        st.caption("Sem soma de mínimos, economias ou noites inferidas. "
                   "Conexões, estações, visitas, retorno e horários de 2027 precisam de validação. "
                   "O agrupamento não altera a classificação nem o roteiro; organize viagens reais em Organizar.")
