"""REC12C optional research preview; no session or TripPlan writes."""
import streamlit as st
from formatting import minutes
from evidence_validation import is_https_url
from rec12c_grouped_outings_model import group_hypotheses, project_grouped_outings


MODES = {"rail":"Trem","bus":"Ônibus","rail_bus":"Trem + ônibus","multimodal":"Multimodal"}
DURATIONS = {"dated_service":"serviço datado","historical_minimum":"mínimo histórico",
             "published_average":"média publicada","operator_advertised_minimum":"mínimo anunciado",
             "published_approximation":"aproximação publicada"}


def _leg_reference_label(leg):
    if leg["status"] == "local":
        return "Local · acesso a verificar"
    if leg["minutes"] is None:
        return "Evidência localizada, não utilizável" if leg["status"] == "unusable_reference" else "Sem referência nesta análise"
    suffix = " · contexto do corredor" if leg["status"] == "corridor_context" else " · indicativo"
    if leg["status"] == "recovered_reference":
        suffix = " · referência recuperada (fora da REC11)"
    mode = MODES.get(leg.get("mode"))
    kind = DURATIONS.get(leg.get("duration_kind"))
    return " · ".join(x for x in (mode, minutes(leg["minutes"]), kind) if x) + suffix


def _compact_reference(ref):
    if ref is None:
        return "Sem referência nesta análise"
    parts = [_leg_reference_label(ref)]
    if ref.get("origin_station") or ref.get("destination_station"):
        parts.append((ref.get("origin_station") or "a confirmar")+" → "+
                     (ref.get("destination_station") or "a confirmar"))
    date = ref.get("service_date") or ref.get("checked_at")
    if date:
        parts.append(str(date))
    if is_https_url(ref.get("source_url")):
        parts.append("[Fonte]("+ref["source_url"]+")")
    if ref.get("status") == "corridor_context":
        parts.append("não qualificado")
    return " · ".join(parts)


def render_grouped_outing_preview(result, names, selected, *, lookup=None):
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
        groups = {g["id"]:g["title"] for g in preview["groups"]}
        group_id = st.selectbox("Qual viagem agrupada quer comparar?", list(groups),
                                format_func=groups.__getitem__, key="rec03a_rec12c_group")
        projected = project_grouped_outings(result,bases,recover=True,group_id=group_id,lookup=lookup)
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
                if leg.get("checked_at") or leg.get("duration_kind"):
                    st.caption(" · ".join(str(x) for x in (leg.get("duration_kind"),leg.get("checked_at")) if x))
                if leg.get("service_date"):
                    schedule = (f' · {leg["departure_local"]} → {leg["arrival_local"]}'
                                if leg.get("departure_local") and leg.get("arrival_local") else "")
                    service = f' · {leg["service_label"]}' if leg.get("service_label") else ""
                    st.caption(f'Amostra {leg["service_date"]}{schedule}{service}; não confirma 2027.')
                if leg.get("notes"):
                    st.caption(leg["notes"])
                context = leg.get("corridor_context")
                if context:
                    st.caption("Contexto independente, não qualificado: "+_leg_reference_label(context)
                               +" · "+context["origin_station"]+" → "+context["destination_station"])
                    if context.get("service_date"):
                        st.caption(f'Amostra {context["service_date"]}: {context["departure_local"]} → '
                                   f'{context["arrival_local"]} · {context["service_label"]}')
                    st.link_button("Consultar contexto", context["source_url"],
                                   key=f'rec03a_rec12c_context_{row["base_id"]}_{row["group_id"]}_{index}')
                if leg.get("diagnostic_flags"):
                    st.caption("Limitações: "+", ".join(leg["diagnostic_flags"]))
                if leg["source_url"]:
                    st.link_button("Consultar referência", leg["source_url"],
                                   key=f'rec03a_rec12c_link_{row["base_id"]}_{row["group_id"]}_{index}')
            st.caption("Idas individuais (alternativa de pesquisa): "+ "; ".join(
                f'{names.get(x["destination_id"],x["destination_id"])}: '+
                _compact_reference(x["reference"])
                for x in row["independent_outbound_references"]))
            st.caption("Retornos individuais · referências direcionais: "+ "; ".join(
                f'{names.get(x["destination_id"],x["destination_id"])}: '+_compact_reference(x["reference"])
                for x in row["independent_return_references"]))
        st.caption("Referência disponível não implica comparabilidade entre trechos. Sem soma de mínimos, economias ou noites inferidas. "
                   "Conexões, estações, visitas, retorno e horários de 2027 precisam de validação. "
                   "O agrupamento não altera a classificação nem o roteiro; organize viagens reais em Organizar.")
