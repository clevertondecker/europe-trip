"""Source-backed *context*, distinct from REC02/ROUTES7 route evidence.

These notes document attractions and transport networks without changing the
route matrix, historical-time counters, viability, prices or official plan.
"""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path

import streamlit as st

DATA_PATH = Path(__file__).resolve().parent / "data" / "ux105_base_city_context_2026_11.json"
VALID_KINDS = {"urban_access", "service_reference", "operator_caveat"}


@lru_cache(maxsize=1)
def load_city_context() -> dict:
    data=json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Contexto UX105 com versão desconhecida")
    rows=data.get("cities")
    if not isinstance(rows,list):
        raise ValueError("Contexto UX105 incompleto")
    by_id={}
    for row in rows:
        city=row["id"]
        if not isinstance(city,str) or city in by_id:
            raise ValueError("Cidade duplicada/inválida no contexto UX105")
        for key in ("mobility","attractions"):
            for item in row[key]:
                if not (item.get("source_url","").startswith("https://") and
                        item.get("detail") and (item.get("name") or item.get("label"))):
                    raise ValueError(f"Referência documental inválida: {city}")
                if key=="mobility" and item.get("kind") not in VALID_KINDS:
                    raise ValueError(f"Categoria de mobilidade inválida: {city}")
        by_id[city]=row
    return by_id


def context_for_base(base_id: str) -> dict | None:
    """Return only exact city-ID documentation; never infer from neighbours."""
    return load_city_context().get(base_id)


def render_base_context_summary(base_id: str) -> None:
    data=context_for_base(base_id)
    if data:
        st.caption(
            f"Pesquisa local: {len(data['mobility'])} referências de mobilidade "
            f"e {len(data['attractions'])} atrações documentadas. "
            "Não aumentam a cobertura dos tempos ferroviários."
        )


def render_base_context_details(base_id: str) -> None:
    data=context_for_base(base_id)
    if not data:
        return
    st.markdown("**Transportes e logística local pesquisados**")
    for index,item in enumerate(data["mobility"]):
        st.write(item["label"]+" — "+item["detail"])
        st.link_button("Fonte de transporte "+str(index+1),
                       item["source_url"])
    if base_id in ("angers","annecy"):
        # DATA23 is an existing validated 2026 source, not REC02's current
        # user-scope time matrix. Never promote these minima to 2027 schedules.
        from data23_france_candidates_model import base_routes
        routes=base_routes(base_id)
        if routes:
            labels={"saumur":"Saumur","nantes":"Nantes","tours":"Tours",
                    "aix_les_bains":"Aix-les-Bains","geneva":"Genebra",
                    "chamonix":"Chamonix"}
            st.markdown("**Conexões ferroviárias regionais (mínimos publicados em 2026)**")
            for index,route in enumerate(routes):
                destination=labels.get(route["destination_id"],route["destination_id"])
                st.write(destination+" — mínimo de ida publicado: "+
                         str(route["minimum_oneway_min"])+" min")
                st.link_button("Fonte ferroviária "+str(index+1),
                               route["source_url"])
            st.caption("DATA23: mínimos de ida consultados em 2026, não tempos típicos "
                       "porta a porta. Retorno, tarifa e validade em 2027 não confirmados.")
    st.markdown("**Atrações para investigar**")
    for index,item in enumerate(data["attractions"]):
        st.write(item["name"]+" — "+item["detail"])
        st.link_button("Fonte da atração "+str(index+1),
                       item["source_url"])
    st.markdown("**Ainda falta validar para 2027**")
    for item in data["gaps"]:
        st.caption("• "+item)
    st.caption("Essas referências não são tempos novos na matriz comparativa, "
               "nem confirmam retorno, tarifa, horários ou disponibilidade em 2027.")


def render_rec06_route_detail(row):
    from rec06_base_research_model import rec06_duration_label, composed_rail_detail
    from rail_reference_projection_model import format_minutes
    st.caption(format_minutes(row["duration_min"]) + " · " + rec06_duration_label(row)
               + " · " + row["origin_station"] + " → " + row["destination_station"])
    if row["average_min"] is not None:
        st.caption("Média publicada no resumo: " + format_minutes(row["average_min"]))
    composition = composed_rail_detail(row)
    if row.get("service_sample"):
        sample = row["service_sample"]
        st.caption(("Amostra composta: " if composition else "Serviço de exemplo: ") + (sample["date"] or "data não informada") + " · "
                   + sample["departure_local"] + "–" + sample["arrival_local"] + " · "
                   + format_minutes(sample["duration_min"]))
    if composition:
        for leg in composition["legs"]:
            st.caption(f'{leg["service"]} · {leg["from"]} {leg["departure"]} → {leg["to"]} {leg["arrival"]}')
            st.markdown("[Fonte do trecho](" + leg["source_url"] + ")")
            if leg["access_method"]=="indexed_dated_table":
                st.caption("Tabela datada indexada; abertura direta retornou "+leg["opened_table_date"]+".")
            elif leg["access_method"]=="official_annual_timetable":
                st.caption("Tabela anual oficial · calendário revisado para a data da amostra; operação não confirmada.")
                for section in leg["annual_sections"]:
                    st.markdown("[Tabela do trecho, p. "+str(section["page"])+"]("
                                +section["source_url"]+"#page="+str(section["page"])+")")
                for page in leg["annual_calendar_pages"]:
                    st.markdown("[Calendário/legenda, p. "+str(page["page"])+"]("
                                +page["source_url"]+"#page="+str(page["page"])+")")
                st.caption(leg["operation_context"])
                if leg.get("operation_notice_url"):
                    st.markdown("[Aviso oficial de obras]("+leg["operation_notice_url"]+")")
        for link in composition["connections"]:
            st.caption(f'{link["station"]}: {link["wait_min"]} min de espera nominal; conexão não garantida.')
    connection = row.get("connection_review") or {}
    if connection.get("status") == "published_short_connection":
        alternative = connection["alternative"]
        st.warning(f'Conexão de {connection["minimum_wait_min"]} min no mínimo publicado; não é garantia de embarque.')
        st.caption("Alternativa publicada com maior margem: "
                   + format_minutes(alternative["duration_min"]) + " · "
                   + alternative["departure_local"] + "–" + alternative["arrival_local"]
                   + f' · menor intervalo {alternative["minimum_wait_min"]} min ({alternative["date"]}).')
    elif connection.get("status") == "estimated_interstation_transfer":
        st.caption("Transferência urbana aproximada; margem editorial, sem horário urbano ou conexão garantidos.")
    elif connection.get("status") == "coach_duration_only":
        st.caption("Duração rodoviária indicativa; relógios locais conferidos após conversão do GTFS UTC."
                   if connection.get("local_clock_verified") else
                   "Duração rodoviária indicativa; relógios locais ainda não corroborados.")
    st.caption(row["notes"] + " · Retorno e validade em 2027 não confirmados.")
    st.markdown("[Fonte complementar REC06](" + row["source_url"] + ")")
    if row.get("legacy_reconciliation"):
        for observation in row["source_crosscheck"]["observations"][1:]:
            st.markdown("[Conferência do serviço](" + observation["source_url"] + ")")


def render_rec06_living_details(base_id):
    from rec06_base_research_model import living_for_base
    living = living_for_base(base_id)
    if not any(living.values()):
        return
    st.markdown("**Moradia e transporte urbano — referências adicionais de 2026**")
    for listing in living["housing"]:
        st.write(f'{listing["name"]} · {listing["size_m2"]} m² · €{listing["monthly_eur_incl_charges"]:g}/mês anunciados')
        terms = [f'Mínimo: {listing["minimum_months"]} mês(es)']
        if listing["short_stay_surcharge_eur_month"] is not None:
            terms.append(f'Acréscimo €{listing["short_stay_surcharge_eur_month"]:g}/mês para menos de {listing["short_stay_threshold_months"]} meses')
        for key,label in (("deposit_eur","Caução"),("cleaning_eur","Limpeza")):
            terms.append(label + ": " + (f'€{listing[key]:g}' if listing[key] is not None else "não informada"))
        st.caption(" · ".join(terms))
        labels = {"water":"água","internet":"internet","electricity":"eletricidade",
                  "heating":"aquecimento","individual_gas":"gás individual","parking":"estacionamento"}
        st.caption("Incluídos anunciados: " + ", ".join(labels[x] for x in listing["utilities_included"])
                   + " · Excluídos anunciados: " + (", ".join(labels[x] for x in listing["utilities_excluded"]) or "nenhum listado"))
        st.caption(listing["remote_work_note"] + " Internet não medida; adequação e disponibilidade de 2027 não confirmadas.")
        st.markdown("[Fonte do anúncio](" + listing["source_url"] + ")")
    for urban in living["urban"]:
        st.write(f'{urban["product"]} · €{urban["amount_eur"]:g}')
        st.caption(urban["notes"] + " Elegibilidade e validade de 2027 pendentes.")
        st.markdown("[Fonte da tarifa](" + urban["source_url"] + ")")
        for url in urban.get("additional_source_urls", []):
            st.markdown("[Condições adicionais](" + url + ")")
