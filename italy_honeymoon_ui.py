"""Read-only Italian honeymoon study with evidence-based daily logistics."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256

from formatting import eur, brl, REQUIRED
import json
import logging

import streamlit as st
import pydeck as pdk

from itinerary_flow_model import italy_starter_preview,destinations as itinerary_destinations
from planning_session import active_plan,accept_italy_starter
from attractions_model import load_attractions
from italy_honeymoon_model import (
    load_honeymoon,manual_italy_cost,optional_comparison,preview_nights,
    flexible_proposal_snapshot,
    ticket_sample, load_italy_transfers, related_italy_experiences, capri_base_reference, ITALY_COST_INPUTS as INPUTS,
)


def _eur(value:float)->str:
    return eur(value, decimals=2, missing=REQUIRED)


def _logistics(base=None)->None:
    legs=load_italy_transfers()
    with st.expander("Logística real: malas, alternativas e riscos de retorno"):
        st.caption("Horários, tempos e preços consultados em 2026. Não representam "
                   "um trajeto porta a porta confirmado para os dias de 2027.")
        filters=["all","maiori","minori","amalfi","salerno"]
        chosen=st.selectbox("Filtrar logística por base",filters,
                            index=filters.index(base) if base in filters else 0,
                            format_func=lambda x:"Todas as bases" if x=="all" else x.title(),
                            key="ita02_logistics_base")
        for leg in legs["legs"]:
            if chosen!="all" and chosen not in leg.get("base_ids",filters):
                continue
            with st.container(border=True):
                st.markdown("**"+leg["label"]+"** · "+leg["mode"])
                st.caption("Duração do operador: "+
                           (str(leg["operator_minutes"])+" min" if
                            leg["operator_minutes"] is not None else
                            "não verificada")+
                           " · Custo do casal de trecho observado: "+
                           (_eur(leg["known_couple_sample_eur"]) if
                            leg["known_couple_sample_eur"] is not None
                            else "não cotado"))
                st.caption(leg["fare_note"]+" · Bagagens: "+leg["luggage"])
                st.caption("Risco: "+leg["risks"]+" · Plano B: "+leg["backup"])
                st.markdown("[Operadora / fonte de referência]("+leg["source_url"]+") · consulta "+leg["checked_at"])
                for observation in leg.get("observations",[]):
                    st.caption(observation["period"]+" · "+observation["detail"]+
                               " · consultado "+observation["checked_at"]+
                               (" · grade publicada para 2027, não reserva/ disponibilidade da data"
                                if observation.get("publication_kind")=="published_2027_schedule"
                                else " · referência histórica, não disponibilidade 2027"))
                    st.markdown("[Tabela / aviso do operador]("+observation["source_url"]+")")


def _map_places()->None:
    """Pin map only. Travel time, ferry lines and transfers are not drawn."""
    points=[
        {"name":"Roma","lat":41.9028,"lon":12.4964,"color":[22,90,115]},
        {"name":"Salerno","lat":40.6824,"lon":14.7681,"color":[42,117,108]},
        {"name":"Maiori","lat":40.6485,"lon":14.6401,"color":[42,117,108]},
        {"name":"Minori","lat":40.6490,"lon":14.6271,"color":[42,117,108]},
        {"name":"Amalfi","lat":40.6340,"lon":14.6027,"color":[210,133,56]},
        {"name":"Ravello","lat":40.6483,"lon":14.6128,"color":[210,133,56]},
        {"name":"Positano","lat":40.6281,"lon":14.4843,"color":[210,133,56]},
        {"name":"Capri","lat":40.5507,"lon":14.2426,"color":[210,133,56]},
        {"name":"Pompeia","lat":40.7490,"lon":14.4988,"color":[210,133,56]},
        {"name":"Nápoles","lat":40.8518,"lon":14.2681,"color":[22,90,115]},
    ]
    layer=pdk.Layer("ScatterplotLayer",data=points,
                    get_position="[lon,lat]",get_fill_color="color",
                    get_radius=7500,radius_min_pixels=7,radius_max_pixels=13,
                    pickable=True)
    chart=pdk.Deck(
        map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
        initial_view_state=pdk.ViewState(latitude=41.09,longitude=13.75,zoom=6.3),
        layers=[layer],tooltip={"text":"{name}"})
    st.pydeck_chart(chart,height=345,width="stretch")
    st.caption("Pinos de cidades e atrações, não traçado ferroviário/rodoviário/"
               "marítimo real. Os preços e tempos estão nas referências abaixo.")


def render_italy_honeymoon()->None:
    d=load_honeymoon()
    by_id={s["id"]:s for s in d["scenarios"]}
    plan=active_plan()
    if st.session_state.pop("ita01_reset_extra_after_adoption",False):
        st.session_state.pop("italy_honeymoon_extra_night",None)
    st.markdown("### Configurar lua de mel · Itália")
    st.caption("Escolha um estilo, personalize os dias e revise antes de adotar. Sugestões, não reservas.")
    from ita04_stage_navigation import open_italian_task
    nav = st.container(key="ux137e_italy_shortcuts").columns(4, gap="small")
    nav[0].button("Descobrir destinos", key="ita04_italy_discover",
                  on_click=open_italian_task, args=(st.session_state, "Descobrir"))
    nav[1].button("Minha lista", key="ita04_italy_wishlist",
                  on_click=open_italian_task, args=(st.session_state, "Minha lista"))
    nav[2].button("Meu roteiro", key="ita04_italy_plan",
                  on_click=open_italian_task, args=(st.session_state, "Meus destinos"))
    nav[3].button("Organizar visitas", key="ita05a_italy_organize",
                  on_click=open_italian_task,args=(st.session_state,"Organizar"))
    from itinerary_flow_model import ITALY_STAGE
    from ux502_destination_interests_model import empty_interests, ordered_interests
    from ux61_destination_board_ui import _discovery
    places={item["id"]:item["name"] for item in d["itinerary_places"]}
    try:
        wishes=[row for row in ordered_interests(
            st.session_state.get("ux502_interests",empty_interests()),_discovery())
            if row["destination_id"] in places]
    except (ValueError,KeyError,TypeError):
        wishes=[]
        st.warning("Sua lista precisa de revisão; nenhuma preferência foi alterada.")
    included=[v["destination_id"] for v in plan.get("flexible_visits",[])
              if v["stage"]==ITALY_STAGE]
    active=[row for row in wishes if row["priority"]!="discarded"]
    st.caption(f"Plano atual: {plan['italy_days']} dias · {len(active)} desejos · {len(included)} visitas incluídas"
               + (" · proposta adotada" if plan.get("italy_proposal") else " · nenhuma proposta adotada"))
    roteiro,logistica,custos=st.tabs(["Roteiro","Hospedagem e logística","Custos"])
    with roteiro:
        result=_render_italy_route(d,by_id,plan,places,wishes,included,active)
    base=result["snapshot"]["coast_base_proposed"] if result else None
    with logistica:
        st.markdown("#### Hospedagem e deslocamentos")
        if result:
            snapshot=result["snapshot"]
            with st.container(border=True,key="ux137e_housing_summary"):
                st.markdown("**Distribuição de noites nesta proposta**")
                from italy_timeline_ui import render_stay_strip
                stays=[("Roma",snapshot["rome_nights"]),
                       (places["italy_"+base],snapshot["coast_nights"])]
                if snapshot["naples_nights"]:
                    stays.append(("Nápoles",snapshot["naples_nights"]))
                render_stay_strip(stays)
                st.caption("Hospedagens em 2027 ainda não cotadas. Escolha de base não confirma reserva.")
        with st.expander("Mapa: Roma, Costa Amalfitana e saída por Nápoles"):
            _map_places()
        st.caption("Compare as bases costeiras e consulte evidências; nenhum valor equivale a reserva.")
        st.caption("Comparação qualitativa, sem ranking ou cotação de hospedagem.")
        rows=[]
        for b in d["coast_bases"]:
            capri=capri_base_reference(d,b["id"])
            rows.append({"Base":b["label"],"Praia":b["beach"],"Chegada e malas":b["luggage"],
                         "Capri":_eur(capri["couple_eur"])+"/casal · "+capri["season_label"]+
                         " · "+capri["connection"],"Acessos":b["access"],"Riscos":b["risk"]})
        with st.expander("Comparação detalhada das bases"):
            st.dataframe(rows,hide_index=True,width="stretch")
        st.caption("Capri: ida e volta com taxa sazonal de desembarque; nenhuma cotação da data.")
        from destination_photo_assets import preferred_destination_photo
        from ux501_destination_photo_service import curated_destination_photo
        from ux501_destination_discovery_ui import _render_destination_media
        for start in range(0,len(d["coast_bases"]),2):
            cols=st.columns(2,gap="small")
            for col,b in zip(cols,d["coast_bases"][start:start+2]):
                with col.container(border=True,key="ux137e_coast_"+b["id"]):
                    dest="italy_"+b["id"]
                    photo=preferred_destination_photo({"id":dest,"name":b["label"]},curated_destination_photo(dest))
                    if photo:
                        _render_destination_media({"name":b["label"]},photo)
                    st.markdown("**"+b["label"]+"**"+(" · Base escolhida" if base==b["id"] else ""))
                    st.caption(b["beach"])
                    st.caption("Atenção: "+b["luggage"])
                    capri=capri_base_reference(d,b["id"])
                    st.write("**Capri · referência para o casal:** "+_eur(capri["couple_eur"]))
                    st.caption(capri["season_label"]+" · "+capri["connection"])
                    st.caption("Acessos: "+b["access"])
                    st.caption("Riscos: "+b["risk"])
                    st.caption("Hospedagem em 2027: a cotar.")
        for b in d["coast_bases"]:
            with st.expander(b["label"]+(" · nesta proposta" if
                                        base==b["id"] else "")):
                st.write("**Praia:** "+b["beach"])
                st.write("**Lua de mel:** "+b["romance"])
                st.write("**Acessos:** "+b["access"])
                st.caption("Malas: "+b["luggage"]+" · Riscos: "+b["risk"])
                comparison=b.get("logistics_comparison")
                if comparison:
                    st.caption("Comparação qualitativa: "+comparison["summary"])
                    st.caption("Pesquisa consultada em "+comparison["checked_at"])
                    for url in comparison["source_urls"]:
                        st.markdown("[Referência logística]("+url+")")
                st.warning("Hospedagem para as noites escolhidas em 2027: não cotada.")

        with st.expander("Capri versus Pompeia: escolhas opcionais"):
            st.caption("Referências de ingressos/ferry; não incluem refeições, transporte "
                       "terrestre, transfers, clima, hospedagem e guias.")
            for option in optional_comparison(d):
                st.write("• **"+option["title"]+"** · "+
                         _eur(option["known_ticket_reference_eur"])+
                         " para 2 pessoas · falta: "+option["extra_needed"])
            st.caption("Capri é mais associado a mar e paisagens, mas envolve travessia "
                       "sujeita a cancelamento. Pompeia favorece arqueologia e pode "
                       "ser planejada num dia alternativo; não tentar incluir ambos "
                       "obrigatoriamente em dez dias.")
        render_italy_regional_suggestions(d)
        _logistics(base)
    with custos:
        if result is None:
            st.info("Ajuste a distribuição e revise a proposta na aba Roteiro para calcular os custos. Nenhum valor anterior foi aplicado.")
        else:
            _render_italy_costs(d,plan,**result)


def _duration_impact(plan, days):
    """Presentation of the existing fixed-total, fixed-vacation adoption contract."""
    from datetime import date,timedelta
    delta=days-plan["italy_days"]
    start=date.fromisoformat(plan["departure_date"])
    transition=start+timedelta(days=days)
    return {"delta":delta,"europe_before":plan["total_days"]-plan["italy_days"],
            "europe_after":plan["total_days"]-days,"total":plan["total_days"],
            "transition_before":start+timedelta(days=plan["italy_days"]),
            "transition_after":transition,
            "setup_end":transition+timedelta(days=plan["setup_days"]),
            "remaining_vacation":plan["vacation_days"]-days-plan["setup_days"]}


def _render_italy_route(d,by_id,plan,places,wishes,included,active):
    from ux502_destination_interests_model import LABELS
    st.caption("Roma e costa são as estadias iniciais; Nápoles é opcional. Nada é incluído sem confirmação.")
    labels={"Equilibrado":"balanced","Econômico e logístico":"economy",
            "Lua de mel e experiência":"experience"}
    adopted=plan.get("italy_proposal")
    default=next((label for label,key in labels.items()
                  if adopted and key==adopted["variant"]),"Equilibrado")
    identity=st.session_state.get("rec03a_identity")
    source_scope=sha256(json.dumps([identity,plan["plan_id"],adopted],
                                   sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
    # Retain the active style across navigation; scope it to the same plan and
    # adopted snapshot as the existing ITA01 working copies.
    if st.session_state.get("ita01_draft_scope")!=source_scope:
        st.session_state["ita01_draft_scope"]=source_scope
        st.session_state["ita01_drafts"]={}
        st.session_state["ita01_active_variant"]=default
        st.session_state["italy_honeymoon_variant"]=default
    active_style=st.session_state.get("ita01_active_variant",default)
    if active_style not in labels:
        active_style=default
    if "italy_honeymoon_variant" not in st.session_state:
        st.session_state["italy_honeymoon_variant"]=active_style
    decision=st.container(key="ux137e_decision")
    left,right=decision.columns([3,2],gap="medium")
    controls=left.container(border=True,key="ux137e_trip_controls")
    controls.markdown("#### Preferências da viagem")
    controls.caption("1 · Defina o estilo e a duração")
    choice=controls.segmented_control("Comparar estilos",list(labels),
                                      key="italy_honeymoon_variant")
    choice=choice if choice in labels else active_style
    st.session_state["ita01_active_variant"]=choice
    chosen=labels[choice]
    with controls.expander("Conhecer os três estilos de viagem"):
        styles=st.columns(3,gap="small")
        for col,(label,variant) in zip(styles,labels.items()):
            scenario=by_id[variant]
            with col.container(border=True):
                st.markdown("**"+label+"**"+(" · Selecionado" if label==st.session_state.get("italy_honeymoon_variant") else ""))
                nights=f"Roma {scenario['rome_nights']} · {scenario['coast_base'].title()} {scenario['coast_nights']}"
                if scenario["naples_nights"]:
                    nights+=f" · Nápoles {scenario['naples_nights']}"
                st.caption(nights+" noites (modelo inicial)")
                st.caption(scenario["pros"][0])
                st.caption("Atenção: "+scenario["cons"][0])
    s=by_id[chosen]
    drafts=st.session_state["ita01_drafts"]
    working=drafts.get(chosen)
    initial=working or (adopted if adopted and adopted["variant"]==chosen else s)
    token=source_scope+"_"+chosen
    key="ita01_"+token+"_"
    initial_days=initial["rome_nights"]+initial["coast_nights"]+initial["naples_nights"]+1
    if working is None and not (adopted and adopted["variant"]==chosen):
        prior=drafts.get(labels[active_style])
        previous_duration=st.session_state.get("ita01_"+source_scope+"_"+labels[active_style]+"_days")
        if previous_duration is not None:
            initial_days=previous_duration
        elif prior is not None:
            initial_days=prior["days"]
        elif adopted:
            initial_days=adopted["days"]
    duration=controls.slider("Duração da lua de mel",10,15,initial_days,key=key+"days")
    nights=duration-1
    for suffix,value in (("rome",initial["rome_nights"]),("naples",initial["naples_nights"])):
        if key+suffix not in st.session_state:
            st.session_state[key+suffix]=value
    st.session_state[key+"rome"]=max(1,min(nights-1,st.session_state[key+"rome"]))
    st.session_state[key+"naples"]=max(0,min(nights-st.session_state[key+"rome"]-1,
                                             st.session_state[key+"naples"]))
    bases=[item["id"] for item in d["coast_bases"]]
    initial_base=initial.get("coast_base_proposed",initial.get("coast_base"))
    with controls.expander("Editar distribuição e hospedagem"):
        rome=st.number_input("Noites em Roma",min_value=1,max_value=nights-1,
                            key=key+"rome")
        naples_limit=nights-rome-1
        naples=st.number_input("Noites em Nápoles (opcional)",min_value=0,
                              max_value=max(1,naples_limit),key=key+"naples",disabled=naples_limit==0)
        base=st.selectbox("Base costeira",bases,index=bases.index(initial_base),
                          format_func=lambda x:x.title(),key=key+"base")
        st.caption("As noites restantes ficam na costa. Nenhuma reserva é feita.")
    coast=nights-rome-naples
    from italy_timeline_ui import render_stay_strip
    with controls:
        render_stay_strip([("Roma",rome),(places["italy_"+base],coast)]+
                          ([("Nápoles",naples)] if naples else []))
        st.caption(f"{duration} dias · {nights} noites · chegada e saída dependem dos voos.")
        impact=_duration_impact(plan,duration)
        with st.container(key="ux137e_duration_impact"):
            st.markdown("**Impacto da proposta na viagem**")
            a,b,c=st.columns(3,gap="small")
            a.metric("Itália · proposta",f"{duration} dias",delta=f"{impact['delta']:+d} dias" if impact["delta"] else None,delta_color="off")
            b.metric("Temporada europeia",f"{impact['europe_after']} dias",delta=f"{-impact['delta']:+d} dias" if impact["delta"] else None,delta_color="off")
            c.metric("Duração total",f"{impact['total']} dias")
            st.caption(f"Plano atual: Itália {plan['italy_days']} dias · temporada {impact['europe_before']} dias. "
                       f"Transição proposta: {impact['transition_after']:%d/%m/%Y} · "
                       f"instalação até {impact['setup_end']:%d/%m/%Y} (fim exclusivo).")
            if impact["remaining_vacation"]<=0:
                st.warning("Férias insuficientes para esta duração e instalação. Revise a duração "
                           "ou as férias do plano oficial antes de adotar.")
            else:
                st.caption(f"Férias disponíveis após instalação: {impact['remaining_vacation']} dias.")
            st.caption("Hipótese de duração; sujeita à revisão de conflitos. Nada foi adotado.")
    config=dict(rome_nights=rome,coast_nights=coast,naples_nights=naples,coast_base=base)
    # Use the unsaved edited snapshot as the source of the next layout.
    # The canonical adoption still checks the actual adopted snapshot.
    source=working or (adopted if adopted and adopted["variant"]==chosen else None)
    editorial_config={**config}
    if source is not None:
        editorial_config["previous_snapshot"]=source
    if not 9<=rome+coast+naples<=14:
        st.warning("Ajuste a distribuição para totalizar 9 a 14 noites (10 a 15 dias).")
        return
    from italy_personalization_model import editorial_day_keys, carry_personal_notes, NOTE_LABEL
    # Each style retains its own draft. When opening a new style, inherit
    # compatible manual decisions from the preceding draft (or adopted plan).
    # Remember the source across reruns while a destructive loss is reviewed.
    seed_source_key=key+"editorial_seed_variant"
    if source is None and seed_source_key not in st.session_state:
        preceding=labels[active_style]
        st.session_state[seed_source_key]=preceding if preceding!=chosen and preceding in drafts else None
    editorial_source=source or drafts.get(st.session_state.get(seed_source_key)) or adopted
    if editorial_source:
        target={**editorial_source,"rome_nights":rome,"coast_nights":coast,"naples_nights":naples,
                "coast_base_proposed":base}
        compatible_keys=set(editorial_day_keys(target))
        old_keys=editorial_day_keys(editorial_source)
        previous_overrides=editorial_source.get("day_overrides",{})
        removed={k:v for k,v in previous_overrides.items() if k not in compatible_keys}
        removed_notes={k:row[2].split(NOTE_LABEL,1)[1]
                       for k,row in zip(old_keys,editorial_source["days_detail"])
                       if k not in compatible_keys and NOTE_LABEL in row[2]}
        if removed or removed_notes:
            controls.warning("A nova distribuição não possui todos os dias personalizados. "
                             "As personalizações e observações compatíveis serão mantidas.")
            with controls.expander("Personalizações que perderão o dia"):
                for day in old_keys:
                    if day not in removed and day not in removed_notes:
                        continue
                    fields=removed.get(day,{})
                    description=" · ".join(fields[k] for k in ("kind","mode","title","origin","destination") if k in fields)
                    if day in removed_notes:
                        description+=" · Observação: "+removed_notes[day]
                    st.caption(f"Dia {old_keys.index(day)+1} · "+description)
            loss_scope=sha256(json.dumps([editorial_source,config,chosen],sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
            if not controls.checkbox("Confirmo descartar apenas as personalizações e observações sem dia correspondente",
                                     key=key+"discard_overrides_"+loss_scope):
                return
        legacy_style_changed=False
        if source is None and editorial_source["variant"]!=chosen:
            try:
                previous_baseline=flexible_proposal_snapshot(d,editorial_source["variant"],
                    rome_nights=editorial_source["rome_nights"],coast_nights=editorial_source["coast_nights"],
                    naples_nights=editorial_source["naples_nights"],coast_base=editorial_source["coast_base_proposed"],
                    itinerary_place_ids=editorial_source["itinerary_place_ids"])
                legacy_style_changed=any(
                    old[:2]!=new[:2] or old[2].split(NOTE_LABEL,1)[0]!=new[2].split(NOTE_LABEL,1)[0]
                    for old,new in zip(editorial_source["days_detail"],previous_baseline["days_detail"])
                ) or len(editorial_source["days_detail"])!=len(previous_baseline["days_detail"])
            except ValueError:
                legacy_style_changed=True
        if legacy_style_changed:
            # Legacy rows have no reliable provenance. Review the entire
            # previous program before replacing it with another style.
            with controls.expander("Programa editorial do estilo anterior"):
                for row in editorial_source["days_detail"]:
                    st.caption(row[0]+" · "+row[1]+" — "+row[2])
            style_scope=sha256(json.dumps([editorial_source,config,chosen],sort_keys=True,
                                          ensure_ascii=False).encode()).hexdigest()[:16]
            if not controls.checkbox("Confirmo substituir o programa editorial ao mudar de estilo",
                                     key=key+"replace_style_"+style_scope):
                return
        if source is None or removed:
            editorial_config["day_overrides"]={k:v for k,v in previous_overrides.items() if k in compatible_keys}
    try:
        seed=flexible_proposal_snapshot(d,chosen,**editorial_config)
    except ValueError as exc:
        controls.warning(str(exc))
        reset_key=sha256(json.dumps([source,config],sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
        if source:
            with controls.expander("Programa anterior preservado no rascunho"):
                for row in source["days_detail"]:
                    st.caption(row[0]+" · "+row[1]+" — "+row[2])
        if not controls.checkbox("Confirmo reorganizar o programa editorial com dias livres; as edições anteriores podem ser substituídas",
                           key=key+"reset_"+reset_key):
            return
        editorial_config["reset_editorial"]=True
        seed=flexible_proposal_snapshot(d,chosen,**editorial_config)
    lookup={item["id"]:item["name"] for item in d["itinerary_places"]}
    required=["italy_rome","italy_"+base]+(["italy_naples"] if naples else [])
    optional=[x for x in lookup if x not in required]
    selected_initial=seed["itinerary_place_ids"]
    generation=right.container(border=True,key="ux137e_generation")
    generation.markdown("#### 2. Personalize sua proposta")
    generation.caption("Escolhas do rascunho. Visitas oficiais são confirmadas depois.")
    generation.caption(" · ".join(places[w["destination_id"]] for w in active) or
                       "Escolha destinos na Minha lista ou comece com um modelo.")
    selection_key=key+"dest_"+base+"_"+str(bool(naples))
    initial_optional=[x for x in selected_initial if x in optional]
    to_import=[row["destination_id"] for row in wishes
               if row["priority"] in ("must_visit","interested") and row["destination_id"] in optional]
    def import_wishes():
        current=st.session_state.get(selection_key,initial_optional)
        st.session_state[selection_key]=list(dict.fromkeys([*current,*to_import]))
    with generation.expander("Personalizar destinos"):
        st.button("Adicionar imperdíveis e desejos à proposta",key="ita05a_import_wishes",
                  disabled=not any(x not in st.session_state.get(selection_key,initial_optional) for x in to_import),
                  on_click=import_wishes)
        st.caption("Importa escolhas sem alterar o programa diário ou o plano. Destinos ‘Talvez’ são manuais.")
        selection=st.multiselect("Outros destinos da proposta (opcionais)",optional,
                                 default=initial_optional if selection_key not in st.session_state else None,
                                 format_func=lambda x:lookup[x],key=selection_key,
                                 placeholder="Escolha destinos adicionais")
    # A base is not an obligation to do every optional attraction.
    selected_set=set(required+selection)
    ordered=[x for x in selected_initial if x in selected_set]
    ordered.extend(x for x in required+selection if x not in ordered)
    config["itinerary_place_ids"]=ordered
    editorial_config["itinerary_place_ids"]=ordered
    try:
        editorial=flexible_proposal_snapshot(d,chosen,**editorial_config)
    except ValueError as exc:
        generation.warning(str(exc))
        reset_key=sha256(json.dumps([source,config],sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
        if source:
            with generation.expander("Programa anterior preservado no rascunho"):
                for row in source["days_detail"]:
                    st.caption(row[0]+" · "+row[1]+" — "+row[2])
        if not generation.checkbox("Confirmo reorganizar o programa após mudar os destinos; edições anteriores podem ser substituídas",
                           key=key+"reset_dest_"+reset_key):
            return
        editorial_config["reset_editorial"]=True
        editorial=flexible_proposal_snapshot(d,chosen,**editorial_config)
    if editorial_source and (source is None or editorial_config.get("reset_editorial")):
        editorial["days_detail"]=carry_personal_notes(editorial_source,editorial)
    # Layout changes rehydrate from the working draft; typing does not change
    # widget identity. Scope includes identity, plan and adopted snapshot.
    editor_key=sha256(json.dumps([token,rome,coast,naples,base,ordered],
                                 ensure_ascii=False).encode()).hexdigest()[:16]
    from italy_personalization_model import suggest_program,wishlist_coverage,adoption_choices,new_visit_activity_choices,suggestion_layout,carry_suggestion
    # Session-only explicit associations, scoped to account, plan and style.
    applied_key="ita01_personalized_"+sha256(json.dumps(
        [identity,plan["plan_id"],chosen],sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
    applied=st.session_state.get(applied_key)
    if editorial_config.get("reset_editorial"):
        applied=None
        st.session_state.pop(applied_key,None)
    if applied and source and not editorial_config.get("reset_editorial"):
        applied=carry_suggestion(applied,source,editorial)
        st.session_state[applied_key]=applied
    dirty_key=key+"manual_edits"
    suggestion=suggest_program(d,load_italy_transfers(),editorial,wishes,plan)
    missing=[places[w["destination_id"]] for w in wishes
             if w["priority"] in ("must_visit","interested") and w["destination_id"] not in selected_set]
    if missing:
        generation.caption("Ainda fora da proposta: "+", ".join(missing))
    use_wishes=generation.checkbox("Considerar imperdíveis e desejos da Minha lista",value=True,
                                   key=key+"use_wishes")
    # Reserve the native controls here, but bind consent to the final
    # displayed/persisted draft after the timeline's canonical projection.
    # The intermediate editorial rows can change during a duration rerun
    # even without a new user edit, invalidating the checkbox identity.
    generation_controls=generation.container()
    request_key=key+"generate_request"
    def request_suggestion():
        if use_wishes:
            import_wishes()
        st.session_state[request_key]=True
    if st.session_state.pop(request_key,False):
        for widget in list(st.session_state):
            if isinstance(widget,str) and widget.startswith("ita01_editor_"+editor_key+"_"):
                st.session_state.pop(widget,None)
        before_generation=editorial
        editorial={**editorial,"days_detail":deepcopy(suggestion["days_detail"])}
        editorial["days_detail"]=carry_personal_notes(before_generation,editorial)
        applied=deepcopy(suggestion)
        applied["applied"]=True
        st.session_state[applied_key]=applied
        # Regeneration replaces suggestions, not explicit editorial decisions.
        # Keep the draft marked as manually edited while overrides or notes survive.
        st.session_state[dirty_key]=bool(editorial.get("day_overrides") or
                                          any(NOTE_LABEL in row[2] for row in editorial["days_detail"]))
        st.session_state.pop("italy_starter_pending",None)
        generation.caption("Sugestão pronta. Personalize os dias abaixo; seu roteiro salvo não mudou.")
    if applied and applied.get("layout")==suggestion_layout(editorial):
        generation.caption("Sugestão personalizada · você pode editar dias e experiências antes de confirmar.")
    elif applied:
        generation.info("A distribuição ou os destinos mudaram. Gere uma nova sugestão para revisar as experiências; o rascunho anterior está preservado.")
    else:
        generation.caption("Modelo inicial · personalize com os lugares que deseja conhecer.")
    coverage=wishlist_coverage(wishes,editorial,plan.get("flexible_visits",[]),applied,plan["departure_date"])
    with st.expander(f"Minha lista · {sum(row['selected'] for row in coverage if row['priority']!='discarded')}/{len(active)} desejos na proposta",
                     expanded=False):
        from destination_photo_assets import preferred_destination_photo
        from ux501_destination_photo_service import curated_destination_photo
        from ux501_destination_discovery_ui import _render_destination_media
        for start in range(0,len(coverage),4):
            cols=st.columns(min(4,len(coverage)-start),gap="small")
            for col,row in zip(cols,coverage[start:start+4]):
                dest=row["destination_id"]
                with col:
                    photo=preferred_destination_photo({"id":dest,"name":places[dest]},
                                                      curated_destination_photo(dest))
                    if photo:
                        _render_destination_media({"name":places[dest]},photo)
                    st.markdown("**"+places[dest]+"** · "+LABELS[row["priority"]])
                    states=["Na proposta" if row["selected"] else "Ainda não incluído",
                            "No meu roteiro" if row["official"] else "Apenas sugestão"]
                    if row["exact_date"]:
                        states.append("Data oficial "+row["exact_date"])
                    if row["suggested_days"]:
                        states.append("Sugestão: dias "+", ".join(map(str,row["suggested_days"])))
                    else:
                        states.append("Dia a definir")
                    st.caption(" · ".join(states))
        if not coverage:
            st.caption("Sua lista italiana está vazia; os modelos iniciais continuam disponíveis.")
        st.caption("Destinos no meu roteiro: "+(", ".join(places.get(x,x) for x in included) or "Nenhuma"))
    catalog=load_attractions()
    from italy_timeline_ui import render_italy_timeline
    structured=applied
    overrides=deepcopy(editorial.get("day_overrides",{}))
    edited=render_italy_timeline(editorial,plan,catalog,editor_key=editor_key,suggestion=structured,
                                discarded_ids={w["destination_id"] for w in wishes if w["priority"]=="discarded"},
                                show_distribution=False,day_overrides=overrides)
    if edited!=editorial["days_detail"] or overrides!=editorial.get("day_overrides",{}):
        st.session_state[dirty_key]=True
    if structured is not None:
        st.session_state[applied_key]=structured
        applied=structured
    config["days_detail"]=edited
    # Explicit empty map is a reset; None would inherit the adopted override.
    config["day_overrides"]=deepcopy(overrides)
    drafts[chosen]={**editorial,"days_detail":deepcopy(edited)}
    drafts[chosen].pop("day_overrides",None)
    if overrides:
        drafts[chosen]["day_overrides"]=deepcopy(overrides)
    st.session_state["ita01_drafts"]=drafts
    st.session_state.pop(seed_source_key,None)
    if st.session_state.pop("ita05c_day_structure_changed",False):
        st.rerun()
    # Scope consent to the actual working copy, the current official
    # revision, the wishlist and generation preference. A genuine edit
    # still invalidates consent; a projection-only rerun does not.
    # Compare against the canonical generated program for the source layout,
    # not the default duration. Ordinary generated extensions need no consent.
    legacy_changed=False
    if source and not (applied or adopted or st.session_state.get(dirty_key)):
        try:
            baseline=flexible_proposal_snapshot(d,chosen,
                rome_nights=source["rome_nights"],coast_nights=source["coast_nights"],
                naples_nights=source["naples_nights"],coast_base=source["coast_base_proposed"],
                itinerary_place_ids=source["itinerary_place_ids"])
            legacy_changed=source["days_detail"]!=baseline["days_detail"]
        except ValueError:
            legacy_changed=True
    needs_consent=bool(applied or adopted or st.session_state.get(dirty_key) or legacy_changed)
    if needs_consent:
        review_suggestion=sha256(json.dumps([source_scope,drafts[chosen],wishes,plan["revision"],use_wishes],
                                           sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
        accepted=generation_controls.checkbox("Substituir meu rascunho atual por uma nova sugestão",
                             key=key+"personalize_"+review_suggestion)
    else:
        accepted=True
    generation_controls.button("Montar sugestão de roteiro" if not applied else "Gerar nova sugestão",
                      key="ita05c_apply_program",type="primary",width="stretch",disabled=not accepted,
                      on_click=request_suggestion)
    partition=adoption_choices(drafts[chosen],plan.get("flexible_visits",[]),wishes,
                               applied,plan["departure_date"],adopted)
    if partition["pending"]:
        if applied and applied.get("layout")==suggestion_layout(editorial):
            reasons={x["destination_id"]:x["reason"] for x in applied.get("unallocated",[])}
            with st.expander("Por que alguns destinos ainda não têm dia"):
                for dest in partition["pending"]:
                    st.caption(lookup[dest]+": "+reasons.get(dest,"Revise os dias ou escolha as experiências."))
        st.warning("Ainda sem dia sugerido: "+", ".join(lookup[x] for x in partition["pending"])+
                   ". Continuam na proposta, mas só entram nas novas visitas e bilhetes se você escolher abaixo.")
    pending_store=key+"pending_saved"
    pending_key=key+"pending_widget"
    saved=st.session_state.get(pending_store,[])
    valid=[x for x in saved if x in partition["pending"]]
    if pending_key not in st.session_state or st.session_state[pending_key]!=valid:
        st.session_state[pending_key]=valid
    def remember_pending():
        st.session_state[pending_store]=list(st.session_state[pending_key])
    pending=st.multiselect("Incluir também como visitas pendentes, sem data",
                           partition["pending"],format_func=lambda x:lookup[x],
                           key=pending_key,on_change=remember_pending,
                           placeholder="Nenhuma inclusão pendente") if partition["pending"] else []
    st.session_state[pending_store]=list(pending)
    if partition["discarded"]:
        st.info("Descartados não serão acrescentados: "+", ".join(lookup[x] for x in partition["discarded"])+
                ". Altere a prioridade na Minha lista para voltar a incluí-los.")
    new_visits=partition["allocated"]+pending
    new_activities=(new_visit_activity_choices(drafts[chosen],applied,plan.get("flexible_visits",[]),
                         plan["departure_date"],new_visits,
                         discarded_ids={w["destination_id"] for w in wishes if w["priority"]=="discarded"}) if applied else None)
    if new_activities is not None and any(len(ids)>5 for ids in new_activities.values()):
        st.warning("Revise as experiências: cada destino admite até cinco atrações no roteiro.")
        return
    preview=italy_starter_preview(plan,catalog,chosen,configuration=config,new_visit_destinations=new_visits,
                                 new_visit_attractions=new_activities)
    outside=preview["retained_outside"]
    removals=[]
    if outside:
        outside_ids=[v["destination_id"] for v in outside]
        st.warning("Visitas já escolhidas fora desta proposta permanecem no roteiro e no orçamento, "
                   "a menos que você confirme a remoção abaixo.")
        for v in outside:
            st.caption(lookup[v["destination_id"]]+" · "+
                       (v.get("exact_date") or v["period"])+" · "+str(len(v["attractions"]))+" atrações")
        removals=st.multiselect("Remover também do roteiro (inclui datas e atrações)",
                               outside_ids,format_func=lambda x:lookup[x],
                               key=key+"remove_"+sha256(json.dumps(outside_ids).encode()).hexdigest()[:12],
                               placeholder="Nenhuma remoção automática")
        if removals:
            preview=italy_starter_preview(plan,catalog,chosen,configuration=config,
                                          remove_destinations=removals,new_visit_destinations=new_visits,new_visit_attractions=new_activities)
    date_resolutions={}
    if preview["date_conflicts"]:
        suggested_resolutions={row["destination_id"]:row["suggested_date"]
                               for row in preview["date_conflicts"] if row.get("suggested_date")}
        if len(suggested_resolutions)==len(preview["date_conflicts"]):
            suggested_preview=italy_starter_preview(plan,catalog,chosen,configuration=config,
                remove_destinations=removals,new_visit_destinations=new_visits,
                new_visit_attractions=new_activities,visit_date_resolutions=suggested_resolutions)
            if suggested_preview["conflict"]:
                suggested_resolutions={}
        else:
            suggested_resolutions={}
        st.info(f"{len(preview['date_conflicts'])} visitas precisam de ajuste. "
                "Revise as datas propostas; o roteiro oficial só muda após confirmação.")
        conflict_scope=sha256(json.dumps([plan["plan_id"],plan["revision"],preview["snapshot"],removals],
                                           sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
        for conflict in preview["date_conflicts"]:
            dest=conflict["destination_id"]
            suggested=conflict.get("suggested_date")
            options=["keep","pending",*conflict["available_dates"]]
            def date_label(value):
                if value=="keep":return "Manter data (conflito não resolvido)"
                if value=="pending":return "Deixar visita sem data"
                return value[8:10]+"/"+value[5:7]+"/"+value[:4]
            st.caption(f"{lookup.get(dest,dest)} · {date_label(conflict['exact_date'])} · {conflict['reason']}")
            default=suggested_resolutions.get(dest,"keep")
            chosen_date=st.selectbox("Nova data de "+lookup.get(dest,dest),options,
                                     index=options.index(default),
                                     format_func=lambda value, suggestion=suggested:
                                         date_label(value)+(" · sugerida" if value==suggestion else ""),
                                     key=key+"date_conflict_"+conflict_scope+"_"+dest)
            if chosen_date!="keep":
                date_resolutions[dest]=None if chosen_date=="pending" else chosen_date
        st.caption("Sugestões de calendário, sem confirmação de logística ou reserva.")
        if date_resolutions:
            preview=italy_starter_preview(plan,catalog,chosen,configuration=config,
                remove_destinations=removals,new_visit_destinations=new_visits,
                new_visit_attractions=new_activities,visit_date_resolutions=date_resolutions)
    snapshot=preview["snapshot"]
    groups=st.session_state.get("ux48_weekend_groups")
    if not preview["conflict"] and groups is not None and preview["italy_days_delta"]:
        from itinerary_flow_model import adopt_italy_starter
        from ux48_weekend_groups_model import validate_groups
        try:
            candidate=adopt_italy_starter(plan,catalog,chosen,confirmed=True,configuration=config,
                                          remove_destinations=removals,new_visit_destinations=new_visits,new_visit_attractions=new_activities,
                                          visit_date_resolutions=date_resolutions)
            validate_groups(groups,candidate,catalog)
        except ValueError as exc:
            preview["conflict"]="Agrupamentos ou descansos já planejados: "+str(exc)
    nights=preview_nights(snapshot)
    review=st.container(border=True,key="ux137e_review")
    review.markdown("#### 3. Revisar e adotar")
    review.caption("O roteiro oficial só muda após sua confirmação.")
    delta=preview["italy_days_delta"]
    if delta:
        total=plan["total_days"]
        cols=review.columns(2,gap="small")
        cols[0].metric("Itália",f"{snapshot['days']} dias",f"{delta:+d} dias",delta_color="off")
        cols[1].metric("Temporada europeia",f"{total-snapshot['days']} dias",f"{-delta:+d} dias",delta_color="off")
    stays=[("Roma",rome),(lookup["italy_"+base],coast)]
    if naples:
        stays.append(("Nápoles",naples))
    review.markdown("**Hospedagens:** "+" → ".join(f"{name} · {count} noites" for name,count in stays))
    review.caption("Destinos da proposta: "+", ".join(lookup[x] for x in snapshot["itinerary_place_ids"]))
    counts=[f"{len(preview['unchanged'])} visitas mantidas"]
    for n,label in ((len(preview["to_add"]),"novas"),(len(preview["retained_outside"]),"mantidas fora da proposta"),
                    (len(preview["removed"]),"remoções escolhidas"),(len(date_resolutions),"datas a ajustar")):
        if n:
            counts.append(f"{n} {label}")
    review.caption(" · ".join(counts))
    discarded=[places[row["destination_id"]] for row in wishes
               if row["priority"]=="discarded" and row["destination_id"] in snapshot["itinerary_place_ids"]]
    if discarded:
        st.warning("A proposta contém destinos marcados para descartar: "+", ".join(discarded)+
                   ". Revise a seleção ou hospedagem; nada será removido automaticamente.")
    from planning_workflow_model import preference_review
    from destination_identity import outing_destination_id
    preference_names={outing_destination_id(key): name for key,name in places.items()}
    proposed_ids=list(snapshot["itinerary_place_ids"])+[
        v["destination_id"] for v in preview["candidate_visits"] if v["stage"]=="Itália"]
    preferences=preference_review(plan,proposed_ids,scope_ids=places)
    if preferences["avoided_included"]:
        st.warning("Preferências do planejamento: destinos a evitar presentes na proposta ou nas visitas: "
                   +", ".join(preference_names[key] for key in preferences["avoided_included"])
                   +". Revise antes de adotar; não removemos visitas automaticamente.")
    if preferences["priorities_missing"]:
        st.info("Preferências do planejamento: prioridades ainda fora da proposta e das visitas: "
                +", ".join(preference_names[key] for key in preferences["priorities_missing"])+".")
    st.caption("Após adotar, salve o planejamento para preservar as mudanças. Nenhuma reserva é confirmada.")
    review_visits=[v for v in preview["candidate_visits"] if v["stage"]=="Itália"]
    review_sample=ticket_sample(d,chosen,snapshot=snapshot,visits=review_visits)
    st.caption("Bilhetes das novas visitas escolhidas e das visitas oficiais mantidas, mais traslados de referência: "+_eur(review_sample["known_sample_subtotal_eur"])+
               " · subtotal parcial; veja Custos.")
    if delta:
        impact=_duration_impact(plan,snapshot["days"])
        review.caption(f"Transição: {impact['transition_before']:%d/%m/%Y} → {impact['transition_after']:%d/%m/%Y}. "
                       f"Instalação até {impact['setup_end']:%d/%m/%Y} (fim exclusivo); "
                       f"{impact['remaining_vacation']} dias de férias após instalação. "
                       "Total e férias inalterados.")
    if preview["conflict"]:
        message=preview["conflict"]
        for dest,name in lookup.items():
            if dest.startswith("italy_"):
                message=message.replace(dest,name)
        st.error(message)
    review_token=sha256(json.dumps([st.session_state.get("rec03a_identity"),plan["plan_id"],plan["revision"],snapshot,removals,new_visits,new_activities,date_resolutions],
                                  sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    from itinerary_financial_review_ui import start_review,render_existing_review,commit_pending,discard_review
    if not preview["conflict"]:
        st.caption("Revise roteiro e impacto financeiro antes de confirmar. "
                   "A cotação oficial continua vinculada ao plano atual até a adoção.")
    else:
        st.caption("Resolva os conflitos acima para calcular a prévia financeira da proposta.")
    if st.button("Revisar roteiro",
                 key="italy_starter_open",type="primary",width="stretch",disabled=bool(preview["conflict"])):
        try:
            from itinerary_flow_model import adopt_italy_starter
            start_review(key="italy_starter_confirm",signature=review_token,
                prepare=lambda: (adopt_italy_starter(active_plan(),catalog,chosen,confirmed=True,
                    configuration=config,remove_destinations=removals,new_visit_destinations=new_visits,
                    new_visit_attractions=new_activities,visit_date_resolutions=date_resolutions),None,None))
            st.session_state["italy_starter_pending"]=review_token
        except (ValueError,KeyError,TypeError,OSError) as exc:
            st.session_state.pop("italy_starter_pending",None)
            st.error("Não foi possível preparar a revisão: "+str(exc))
    if st.session_state.get("italy_starter_pending")==review_token:
        with st.container(border=True):
            st.markdown("**Revisar a proposta antes de incluir**")
            st.caption(f"{snapshot['days']} dias · Roma {rome} · Costa {coast} ({base.title()}) · Nápoles {naples} noites.")
            st.caption("O programa editorial está na timeline acima. Somente as alterações de datas de visitas explicitamente escolhidas serão aplicadas ao confirmar.")
            st.markdown("**Lugares que serão acrescentados**")
            from itinerary_flow_model import get_choice
            for dest_id,ids,period in preview["to_add"]:
                st.caption("• "+lookup[dest_id]+" · "+("pendente, sem data · " if dest_id in pending else "")+period)
                names={a["id"]:a["name"] for a in get_choice(catalog,dest_id)["attractions"]}
                st.caption(("Experiências: "+", ".join(names[x] for x in ids)) if ids else
                           "Experiências a escolher; nenhuma atração foi adicionada automaticamente.")
            if new_activities is None:
                st.caption("Modelo inicial: novas visitas usam as atrações padrão do catálogo; personalize para escolher experiências.")
            if partition["pending"] or partition["discarded"]:
                excluded=[x for x in partition["pending"]+partition["discarded"] if x not in new_visits]
                if excluded:
                    st.caption("Apenas na proposta, sem nova visita nem bilhete de passeio: "+", ".join(lookup[x] for x in excluded))
            if date_resolutions:
                st.markdown("**Datas de visitas a alterar na confirmação**")
                for dest,chosen_date in date_resolutions.items():
                    st.caption(lookup.get(dest,dest)+": "+(date_label(chosen_date) if chosen_date else "sem data"))
            if preview["unchanged"]:
                st.caption("Já escolhidos e mantidos: "+", ".join(lookup[x] for x in preview["unchanged"]))
            if preview["retained_outside"]:
                st.caption("Fora da proposta, mas mantidos no roteiro e orçamento: "+
                           ", ".join(lookup[v["destination_id"]] for v in preview["retained_outside"]))
            if preview["removed"]:
                st.warning("Serão removidas somente as visitas explicitamente escolhidas: "+
                           ", ".join(lookup[v["destination_id"]]+
                                     (" ("+v["exact_date"]+")" if v.get("exact_date") else "")
                                     for v in preview["removed"]))
                prior_visits=[v for v in plan.get("flexible_visits",[]) if v["stage"]=="Itália"]
                prior_visits.extend({"destination_id":dest_id,"attractions":ids}
                                    for dest_id,ids,_ in preview["to_add"])
                after=[v for v in preview["candidate_visits"] if v["stage"]=="Itália"]
                before_sample=ticket_sample(d,chosen,snapshot=snapshot,visits=prior_visits)
                after_sample=ticket_sample(d,chosen,snapshot=snapshot,visits=after)
                st.caption("Referências de bilhetes conhecidas: "+_eur(before_sample["known_sample_subtotal_eur"])+
                           " → "+_eur(after_sample["known_sample_subtotal_eur"])+
                           ". Outros custos permanecem a revisar.")
            st.markdown("**Impacto financeiro · plano atual × proposta**")
            a,b=st.columns(2)
            a.caption(f"Itália: {plan['italy_days']} → {snapshot['days']} dias")
            b.caption(f"Temporada europeia: {plan['total_days']-plan['italy_days']} → "
                      f"{plan['total_days']-snapshot['days']} dias")
            st.caption("Prévia do roteiro completo, sem alterar o orçamento oficial. "
                       "Cotações incompatíveis com as novas datas devem ser revalidadas.")
            ready=render_existing_review("italy_starter_confirm",review_token,
                                         disabled=bool(preview["conflict"]))
            a,b=st.columns(2)
            with a:
                if st.button("Confirmar roteiro",key="italy_starter_confirm",type="primary",
                             disabled=bool(preview["conflict"]) or not ready):
                    try:
                        commit_pending("italy_starter_confirm",review_token)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        st.session_state.pop("italy_starter_pending",None)
                        st.session_state["ita01_reset_extra_after_adoption"]=True
                        st.session_state["flow_notice"]="Proposta "+snapshot["label"]+" incluída."
                        st.rerun()
            with b:
                if st.button("Cancelar",key="italy_starter_cancel"):
                    discard_review("italy_starter_confirm")
                    st.session_state.pop("italy_starter_pending",None)
                    st.rerun()

    with st.expander("Por que esta proposta funciona (e quais os custos de esforço)",
                     expanded=False):
        st.markdown("**Vantagens**")
        for x in s["pros"]:st.caption("• "+x)
        st.markdown("**Desvantagens e riscos**")
        for x in s["cons"]:st.caption("• "+x)
    return {"snapshot":snapshot,"preview":preview,"chosen":chosen,"identity":identity,
            "rome":rome,"coast":coast,"naples":naples,"base":base}


def _render_italy_costs(d,plan,*,snapshot,preview,chosen,identity,rome,coast,naples,base):
    st.markdown("#### Custos da proposta")
    visits=[v for v in preview["candidate_visits"] if v["stage"]=="Itália"]
    sample=ticket_sample(d,chosen,snapshot=snapshot,visits=visits)
    summary=st.container(border=True,key="ux137e_cost_summary")
    st.caption("Bilhetes de referência do casal: "+_eur(sample["known_sample_subtotal_eur"]))
    st.caption("Inclui referências dos traslados e das visitas a acrescentar ou manter (inclusive pendentes explicitamente incluídas). Destinos apenas na composição não geram bilhetes de passeio. Não é cotação para 2027.")
    with st.expander("Bilhetes pesquisados — apenas parte dos gastos"):
        for row in sample["items"]:
            st.markdown("• "+row["name"]+" — **"+_eur(row["couple_sample_eur"])+
                        " / casal** ([fonte]("+row["url"]+"))")
            if row.get("published_period"):
                st.caption("Temporada publicada: "+row["published_period"]["start"]+" a "+
                           row["published_period"]["end"]+" · não é disponibilidade confirmada.")
        st.warning("Não é custo total do casal. Tarifas 'desde' e horários publicados "
                   "dependem de disponibilidade. Não adicionamos essa soma ao orçamento "
                   "global porque a Itália e os voos já possuem verbas agregadas.")
    
    with st.expander("Quanto custaria? Simulação manual separada do orçamento"):
        st.caption("Preencha preços totais do casal em €. Sem valores preenchidos, "
                   "não tratamos referências publicadas como cotações da data. "
                   "Zero digitado significa custo zero declarado; campo vazio "
                   "é **desconhecido**.")
        cost_scope=sha256(json.dumps([identity,plan["plan_id"],plan["revision"],chosen,
                            rome,coast,naples,base,visits],sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
        vals={}
        for key,label in INPUTS.items():
            if key=="naples_hotel_night" and snapshot["naples_nights"]==0:continue
            raw=st.text_input(label,value="",key="italy_budget_"+cost_scope+"_"+key)
            if not raw.strip():
                vals[key]=None
            else:
                try:vals[key]=float(raw.replace(",","."))
                except ValueError:
                    st.error("Informe um número válido para "+label)
                    return
        fx=st.number_input("Câmbio hipotético R$/€",min_value=0.01,
                           value=6.3,step=0.1,key="italy_budget_"+cost_scope+"_fx")
        try:
            preview=manual_italy_cost(d,chosen,vals,fx,snapshot=snapshot,visits=visits)
        except ValueError as e:
            st.error(str(e))
            return
    with summary:
        components=preview["components_eur"]
        st.markdown("**Resumo para o casal**")
        categories=[("Hospedagem",["rome_hotel_night","coast_hotel_night"]+
                     (["naples_hotel_night"] if snapshot["naples_nights"] else [])),
                    ("Alimentação",["food_couple_per_day"]),
                    ("Transporte adicional",["extra_local_transport"]),
                    ("Experiências adicionais",["additional_admissions"]),
                    ("Bilhetes pesquisados (transporte e ingressos)",["known_tickets"])]
        for index,(label,fields) in enumerate(categories):
            known=[components.get(k) for k in fields if components.get(k) is not None]
            value=_eur(sum(known)) if known else "A definir"
            if known and len(known)!=len(fields):
                value+=" · parcial"
            # Keep unknown and declared zero distinct; each line uses existing components.
            with st.container(key=f"ux137e_cost_line_{index}"):
                st.write("**"+label+":** "+value)
        st.metric("Subtotal conhecido — não é o custo total",
                  _eur(preview["manual_plus_known_reference_eur"]))
        if preview["missing_manual_inputs"]:
            st.info("Ainda faltam "+", ".join(INPUTS[k] for k in
                    preview["missing_manual_inputs"])+
                    ". Subtotal conhecido não é total da Itália.")
        else:
            st.metric("Estimativa manual da etapa Itália (€)",
                      _eur(preview["illustrative_italy_total_eur"]))
            st.metric("Estimativa manual da etapa Itália (R$)",
                      brl(preview["illustrative_italy_total_brl"], decimals=2, missing=REQUIRED, decimal_comma=False))
    try:
        from italy_budget_ui import offer_support_draft
    except ImportError:
        logging.getLogger(__name__).exception("FIN03B Italy support export import failed")
        st.warning("Transferência para Simulações temporariamente indisponível. "
                   "A pesquisa e os valores desta tela continuam disponíveis.")
    else:
        offer_support_draft(active_plan(),chosen,vals,preview)
    st.caption("Referências originais de orçamento do casal: Itália R$12.545 "
               "(teto global 60k) / R$14.636 (teto global 70k). "
               "Voos e seguro já possuem verba própria; não foram somados. "
               "Esta simulação não altera os números originais. A cópia opcional de valores "
               "para a tela financeira fica apenas nesta sessão e exige nova confirmação.")
    st.warning("Saída Itália → França e voos internacionais seguem fora "
               "deste simulador, pois dependem do aeroporto da próxima base. "
               "Preços introduzidos manualmente não são cotações.")


EFFORT_LABELS={"low":"Leve","medium":"Moderado","high":"Intenso"}


def render_italy_activity_details(activities,prices):
    """Shared compact detail view; never adds selections or prices to a plan."""
    refs={r["id"]:r for r in prices}
    for activity in activities:
        info=activity.get("details")
        if not info:
            continue
        low,high=info["visit_minutes_range"]
        published=info.get("published_minutes_range")
        st.markdown("**"+activity["name"]+"** · "+info["category"])
        if published:
            lo,hi=published
            duration=f"{lo}–{hi}" if lo!=hi else f"cerca de {lo}"
            st.caption(duration+" min (duração publicada pelo operador) · "+EFFORT_LABELS[info["effort"]])
        else:
            st.caption(f"{low}–{high} min de visita (estimativa editorial, sem deslocamento) · "
                       +EFFORT_LABELS[info["effort"]])
        st.write(info["description"])
        st.caption("Orientação editorial: "+info["planning"])
        if info.get("published"):
            st.caption("Informação publicada: "+info["published"])
        if info.get("price_ref") in refs:
            ref=refs[info["price_ref"]]
            st.caption("Ingresso de referência: "+_eur(ref["eur_per_person"])+
                       " por pessoa · "+ref["status"]+" · não confirmado para 2027.")
        if info.get("advertised_eur"):
            q=info["advertised_eur"]
            unit={"person":"pessoa","couple":"casal","boat":"barco"}[q["unit"]]
            st.caption("Preço anunciado: "+("desde " if q["from"] else "")+
                       _eur(q["amount"])+" / "+unit+
                       " · confirmar data, condições e inclusões; não entra automaticamente no orçamento.")
            if q.get("conditions"):
                st.caption(q["conditions"])
        for offer in info.get("alternative_offers",[]):
            st.caption("Alternativa: "+offer["label"]+" · "+_eur(offer["amount"])+" / "+
                       {"person":"pessoa","couple":"casal","boat":"barco"}[offer["unit"]]+
                       " · "+offer["conditions"]+" Não somada automaticamente.")
        if info.get("boarding_places"):
            st.caption("Embarques anunciados: "+", ".join(info["boarding_places"])+
                       ". Confirme também o desembarque.")
        if not info.get("advertised_eur") and info.get("price_ref") not in refs:
            st.caption({"free_public_space":"Espaço público sem ingresso previsto; extras/serviços à parte.",
                        "variable_consumption":"Consumo ou serviço variável, não cotado.",
                        "unknown":"Sem preço verificado; confirmar eventual ingresso ou consumo."}.get(
                            info.get("cost_kind"),"Sem preço verificado."))
        st.markdown("[Fonte]("+info["source_url"]+") · consulta "+info["checked_at"]+
                    " · "+{"operator":"Operador","official_tourism":"Turismo oficial",
                          "local_guide":"Guia local / referência secundária"}[info["source_kind"]])


def render_italy_experiences(data):
    st.markdown("#### Experiências opcionais e dias tranquilos")
    st.caption("Explore sem adicionar ao roteiro. Esforço é editorial; duração publicada é identificada, "
               "as demais são estimativas. Não incluem deslocamentos externos, espera ou refeições avulsas.")
    lookup={p["id"]:p for p in data["itinerary_places"]}
    with st.expander("O que fazer em cada destino"):
        place=st.selectbox("Destino para pesquisar experiências",list(lookup),
                          format_func=lambda x:lookup[x]["name"],key="ita02_research_place")
        render_italy_activity_details(lookup[place]["attractions"],data["prices"])
        render_related_experiences(data,place)
    render_italy_regional_suggestions(data)


def render_italy_regional_suggestions(data):
    with st.expander("Sugestões de passeios combinados"):
        for group in data.get("optional_groups",[]):
            low,high=group["visit_minutes_range"]
            st.markdown("**"+group["name"]+"**")
            st.caption(f"{low}–{high} min de visita · "+EFFORT_LABELS[group["effort"]])
            names={a["id"]:a["name"] for p in data["itinerary_places"] for a in p["attractions"]}
            st.caption("Inclui: "+" · ".join(names[x] for x in group["activity_ids"]))
            st.write(group["note"])
    with st.expander("Vilarejos complementares avaliados"):
        for row in data.get("complementary_destinations",[]):
            st.markdown("**"+row["name"]+"** · "+
                        ("Extensão opcional" if row["decision"]=="extension" else "Considerar se houver interesse"))
            st.write(row["reason"])
            st.caption(row["access"]+" · "+row["cost_note"])
            st.markdown("[Fonte]("+row["source_url"]+") · consulta "+row["checked_at"])


def render_related_experiences(data,place_id):
    related=related_italy_experiences(data,place_id)
    if related:
        st.markdown("**Experiência com embarque anunciado nesta cidade**")
        st.caption("Experiência selecionável nesta cidade em Meu roteiro. "
                   "Confirme o porto de saída e retorno com o operador; não implica visita a Salerno.")
        render_italy_activity_details(related,data["prices"])
