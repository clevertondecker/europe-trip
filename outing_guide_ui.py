"""Reusable, compact travel guide from the canonical catalog and route matrix."""
from __future__ import annotations

from formatting import brl, REQUIRED, eur as format_eur, chf as format_chf

import streamlit as st
import pydeck as pdk

from destination_labels import place_label
from outing_guide_model import additional_estimate
from attractions_model import consultation_duration_label, consultation_headline, consultation_metric
from research_cost_ui import render_researched_outing
from planning_session import select_package


def _money(value:float)->str:
    return brl(value, decimals=0, missing=REQUIRED)


def _currency(eur:float,chf:float)->str:
    return format_eur(eur, decimals=2, missing=REQUIRED, grouping=False, decimal_comma=False) + " · " + format_chf(chf, decimals=2, missing=REQUIRED, grouping=False, decimal_comma=False)


def _add_optional(destination_id:str,selected_ids:list[str],optional_id:str)->None:
    """Only explicit user action mutates the official itinerary."""
    select_package(destination_id,selected_ids+[optional_id])


def _render_map(guide:dict)->None:
    base=guide["base"]
    destination=guide["destination"]
    points=[{"name":destination["name"],"role":"Cidade do passeio",
             "lat":destination["lat"],"lon":destination["lon"],"color":[198,132,58]}]
    origin_known=base.get("lat") is not None and base.get("lon") is not None
    if not guide["local"] and origin_known:
        points.append({"name":base["name"],"role":"Cidade-base",
                       "lat":base["lat"],"lon":base["lon"],"color":[42,117,108]})
    st.caption("Marcadores aproximados dos centros das cidades. O mapa não desenha "
               "uma rota de trem ou caminho entre atrações; coordenadas das atrações "
               "ainda não foram verificadas.")
    if not origin_known:
        st.caption("Coordenadas da cidade-base não catalogadas; apenas o destino aparece no mapa.")
    center_lat=(base["lat"]+destination["lat"])/2 if origin_known else destination["lat"]
    center_lon=(base["lon"]+destination["lon"])/2 if origin_known else destination["lon"]
    layer=pdk.Layer("ScatterplotLayer",data=points,get_position="[lon,lat]",
                    get_fill_color="color",get_radius=9000,radius_min_pixels=10,
                    radius_max_pixels=14,pickable=True)
    deck=pdk.Deck(map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
                  initial_view_state=pdk.ViewState(latitude=center_lat,
                                                   longitude=center_lon,
                                                   zoom=9 if not guide["local"] else 10),
                  layers=[layer],tooltip={"html":"<b>{name}</b><br>{role}"})
    st.pydeck_chart(deck,height=260,width="stretch")

def render_outing_guide(guide:dict,*,key_prefix:str,
                        eurfx:float=6.3,chffx:float=7.1,
                        allow_add_optional:bool=False)->None:
    """One consistent detail block for confirmed, suggested and draft outings.

    Expense what-if inputs live only in widget state: never alter the official
    total or write a guessed price back into the research catalog.
    """
    mins=guide["train_minutes_one_way"]
    route=guide["route"]
    view=guide["consultation"]
    selected_duration=view["selected_duration"]
    a,b,c=st.columns(3,gap="small")
    metric_label,metric_value=consultation_metric(view)
    a.metric(metric_label,metric_value,help="Referência de consulta; não confirma operação em 2027.")
    b.metric("Visita às atrações",str(guide["visit_minutes_editorial"])+" min")
    c.metric("Custos conhecidos (casal)",
             _money(guide["known_cost"]["EUR"]*eurfx+
                    guide["known_cost"]["CHF"]*chffx))
    st.caption(consultation_headline(view))
    st.caption("Tempo de visita editorial; duração logística de ida conforme o escopo da fonte, "
               "sem confirmação de operação em 2027. O subtotal é histórico e incompleto.")
    with st.expander("Ver guia completo: como chegar, atrações e custos",expanded=False):
        st.markdown("#### Como chegar de "+guide["base_name"])
        st.write("**"+("Visita local" if guide["local"] else "Deslocamento em pesquisa")+"** · "+
                 guide["feasibility"])
        st.caption("Origem: "+(route["departure_point"] or "a verificar")+
                   " · Chegada: "+(route["arrival_point"] or "a verificar"))
        if mins is not None:
            st.write(f"Registro histórico: **{mins} min de ida**; "
                     f"**{guide['roundtrip_train_minutes_station_only']} min** "
                     "como estimativa ilustrativa simétrica, não retorno verificado.")
        if not guide["local"] and view["qualified_duration"] is None:
            st.warning("Sem duração de ida qualificada para planejamento. "
                       "Os registros documentais abaixo não confirmam o deslocamento total.")
        if selected_duration:
            if view["qualified_duration"]:
                st.write(consultation_duration_label(view))
            else:
                st.warning(consultation_duration_label(view))
            st.caption("Consulta: "+str(selected_duration["checked_at"] or "data desconhecida")+
                       " · Tipo: "+str(selected_duration["duration_kind"] or "não informado")+
                       " · Serviço: "+str(selected_duration["service_date"] or "data não informada"))
            st.caption("Origem da referência: "+str(selected_duration["origin_station"] or "a verificar")+
                       " · Chegada: "+str(selected_duration["destination_station"] or "a verificar"))
            if selected_duration["source_url"]:
                st.markdown("[Consultar fonte da referência de ida]("+selected_duration["source_url"]+")")
            st.caption("Retorno, última milha e operação em 2027 não inferidos da referência de ida.")
        fare=guide["fare_eur_person_oneway"]
        if fare is not None:
            st.write(f"Tarifa histórica: **€ {fare:.2f} por pessoa e trecho**.")
            if guide["fare_type"]=="discount_carte_fluo":
                st.warning("Tarifa condicionada à Carte Fluo; elegibilidade e "
                           "valor do cartão não incluídos. Não equivale à tarifa cheia.")
        elif not guide["local"]:
            st.caption("Tarifa da conexão entre a base e o destino ainda não cotada.")
        st.caption("Distância em linha reta (não a rota): "+
                   (str(guide["distance_straight_km"])+" km." if guide["distance_straight_km"] is not None else "não catalogada"))
        st.caption("Distância ferroviária/rodoviária: "+
                   (f"{guide['distance_km_documented']} km documentados" if
                    guide["distance_km_documented"] is not None else "não verificada")+
                   ". Conexões: "+(str(route["transfers"]) if route["transfers"] is not None
                                   else "não verificadas")+
                   ". Tempo estação → atrações: "+
                   (str(route["first_last_mile_minutes"])+" min" if
                    route["first_last_mile_minutes"] is not None else "desconhecido")+".")
        st.caption("Retorno no dia/fim de semana: "+
                   ("documentado" if route["weekend_return_verified"]
                    else "a confirmar em horários oficiais")+
                   " · Pesquisa da rota: "+str(guide["route_checked_at"] or "sem observação comparável"))
        if guide["route_source"]:
            st.markdown("[Consultar fonte histórica]("+guide["route_source"]+")")
        reference=view["reference"]
        if reference and selected_duration is None and reference.get("source"):
            st.markdown("[Consultar fonte documental pendente]("+reference["source"]+")")

        st.markdown("#### Principais pontos do passeio")
        st.caption("Ordem de apresentação do catálogo, não uma rota a pé otimizada. "
                   "As durações são hipóteses editoriais.")
        for i,attraction in enumerate(guide["selected"],start=1):
            st.markdown(f"**{i}. {attraction['name']}** · {attraction['category']}")
            st.write(attraction["summary"])
            st.caption("Tempo sugerido: "+str(attraction["visit_minutes"])+" min"+
                       (" · Horário de visita não verificado" if
                        attraction["opening_hours"] is None else
                        " · Verificar horário oficial"))
            ticket=attraction["ticket"]
            if ticket["status"]=="operator_published":
                st.caption("Ingresso histórico: "+
                           ticket["currency"]+" "+str(ticket["amount"])+
                           " por "+str(ticket["per"])+
                           " · "+str(ticket.get("validity") or "validade a verificar"))
            elif ticket["status"]=="not_applicable":
                st.caption("Visita externa/espaço público: sem bilhete no subtotal; "
                           "atividades internas podem ser pagas.")
            else:
                st.caption("Ingresso: preço não verificado.")
            if attraction.get("source_urls"):
                st.markdown("[Fonte da atração]("+attraction["source_urls"][0]+")")
        st.caption("Somatório das visitas: "+str(guide["visit_minutes_editorial"])+
                   " min, **sem** almoço, deslocamentos entre atrações, filas, "
                   "acesso à estação ou margem de espera.")

        st.markdown("#### Mais atrações para considerar")
        if not guide["optional"]:
            st.caption("Nenhuma atração adicional disponível no catálogo deste destino.")
        for extra in guide["optional"][:3]:
            st.write("**"+extra["name"]+"** · "+extra["summary"])
            if allow_add_optional and len(guide["selected"])<5:
                from itinerary_financial_review_ui import reviewed_action,outing_candidate
                from attractions_model import load_attractions
                selected=[a["id"] for a in guide["selected"]]+[extra["id"]]
                ok,_=reviewed_action("＋ Adicionar "+extra["name"],key=key_prefix+"_add_"+extra["id"],
                    signature=(guide["destination_id"],selected),
                    prepare=lambda: outing_candidate(load_attractions(),guide["destination_id"],selected))
                if ok:
                    st.rerun()
            else:
                st.caption("Sugestão opcional: não incluída automaticamente no seu roteiro.")

        st.markdown("#### Custos para duas pessoas")
        st.write("Transporte intermunicipal conhecido: "+
                 _currency(guide["known_transport"]["EUR"],guide["known_transport"]["CHF"]))
        st.write("Ingressos conhecidos: "+
                 _currency(guide["known_admission"]["EUR"],guide["known_admission"]["CHF"]))
        st.write("**Subtotal documentado:** "+
                 _currency(guide["known_cost"]["EUR"],guide["known_cost"]["CHF"]))
        if guide["conditional"]:
            st.caption("Condições tarifárias: "+"; ".join(guide["conditional"]))
        st.markdown("**Ainda precisa pesquisar**")
        for missing in guide["missing"]:
            st.caption("• "+missing)
        st.caption("Alimentação, traslados urbanos, retorno não verificado, bilhetes "
                   "pendentes e possíveis pernoites NÃO estão incluídos no subtotal.")
        if st.checkbox("Simular meus gastos extras (opcional)",
                       key=key_prefix+"_extra_enabled"):
            food=st.number_input("Alimentação por pessoa (€)",min_value=0.,
                    max_value=300.,step=5.,value=25.,
                    key=key_prefix+"_food")
            local=st.number_input("Transporte local por pessoa (€)",min_value=0.,
                    max_value=200.,step=2.,value=5.,
                    key=key_prefix+"_local")
            extras=st.number_input("Outros gastos para o casal (€)",min_value=0.,
                    max_value=1000.,step=5.,value=0.,
                    key=key_prefix+"_extras")
            simulation=additional_estimate(guide,eur_fx=eurfx,chf_fx=chffx,
                dining_per_person_eur=food,local_transport_per_person_eur=local,
                extra_for_couple_eur=extras)
            st.metric("Cenário pessoal (não incorporado ao orçamento)",
                      _money(simulation["scenario_brl"]))
            st.warning("Os valores acima são apenas as hipóteses que você digitou; "
                       "o custo final ainda pode ter passagens e outras despesas pendentes.")
        if st.checkbox("Ver localização aproximada no mapa",
                       key=key_prefix+"_show_map"):
            _render_map(guide)
        st.caption("Catálogo consultado: "+str(guide["catalog_checked_at"])+
                   ". Consulte horários e condições para a data real de 2027.")
    render_researched_outing(guide,eurfx,chffx,prefix=key_prefix)

