"""Sourced destination detail without changing the plan or budget."""
import streamlit as st
from formatting import minutes
from destination_village_research_model import DESTINATION_IDS, load_village_research

NAMES = {"mulhouse":"Mulhouse","strasbourg":"Strasbourg","metz":"Metz","nancy":"Nancy","lille":"Lille"}

def render_village_research(destination_id):
    if destination_id not in DESTINATION_IDS:
        return
    data = load_village_research()
    st.markdown("**Conexões das cinco cidades-base**")
    for row in data["connections"]:
        if row["destination_id"] != destination_id:
            continue
        if row["minimum_oneway_min"] is not None:
            duration = minutes(row["minimum_oneway_min"], always_hours=True) + " mínimo publicado; média " + minutes(row["typical_oneway_min"], always_hours=True)
        else:
            duration = minutes(row["segment_sum_min"], always_hours=True) + " soma indicativa sem espera; não é itinerário"
        st.markdown(f"**{NAMES[row['base_id']]}** · {duration} · {row['scenario']}")
        _render_review(row)
        for segment in row["segments"]:
            st.markdown(f"- [{segment['from']} → {segment['to']}]({segment['source_url']}) · {minutes(segment['minimum_min'], always_hours=True)}")
    st.caption(next(r["route_note"] for r in data["connections"] if r["destination_id"] == destination_id))
    seasonal = data.get("seasonal_evidence", {}).get(destination_id)
    if seasonal:
        if destination_id == "wengen":
            st.markdown("[Calendário oficial 2027](" + seasonal["source_url"] + "): 15/05–24/10; última descida 17h10 de 13/09 a 24/10, sujeito ao clima.")
        else:
            st.markdown("[Horário e acessibilidade do castelo](" + seasonal["source_url"] + "): " + seasonal["opening_hours"] + " (amostra de 2026); 300 m desde o estacionamento.")
    st.markdown("**Custos locais publicados em 2026 · casal**")
    for cost in data["local_costs"][destination_id]:
        st.markdown(f"- [{cost['label']}]({cost['source_url']}) — {cost['currency']} {cost['amount']}. {cost['conditions']}")
    st.markdown("**Cenários a avaliar**")
    for scenario in data["scenarios"][destination_id]:
        st.markdown("- " + scenario)
    st.caption("Ainda sem cotação integral: " + "; ".join(data["missing"]) + ".")


def render_connection_detail(row):
    """Show each separately sourced leg without promoting sums to rail totals."""
    if row["segment_sum_min"] is not None:
        st.caption("Soma indicativa sem espera: " + minutes(row["segment_sum_min"], always_hours=True) + " · conexão não confirmada")
    for segment in row["segments"]:
        st.markdown(f"- [{segment['from']} → {segment['to']}]({segment['source_url']}) · {minutes(segment['minimum_min'], always_hours=True)}")
    _render_review(row)
    st.caption(row["route_note"])
    st.caption("Custo integral do casal e retorno de fim de semana ainda não confirmados.")


def _render_review(row):
    review = row.get("full_journey_review")
    if not review:
        return
    if not review["accepted_for_display"]:
        st.caption("Referência integral inconclusiva: " + review["notes"])
        st.markdown("[Consultar fonte secundária](" + review["source_url"] + ")")
        return
    qualifier = "mínimo publicado" if review["duration_kind"] == "minimum" else "duração da opção publicada"
    st.markdown("[Referência secundária integral](" + review["source_url"] + ") · " + minutes(review["duration_min"], always_hours=True) + " · " + qualifier + ".")
    if review.get("average_min") is not None:
        st.caption("Média publicada: " + minutes(review["average_min"], always_hours=True))
    st.caption(review["notes"] + " Sem serviço datado ou retorno confirmado.")
    price = review.get("estimated_price_range")
    if price:
        st.caption(f"Faixa indicativa da fonte: {price['currency']} {price['minimum']}–{price['maximum']} (ida; unidade e condições não validadas para o casal, fora do orçamento).")
