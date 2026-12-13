"""User-controlled exploration of new French home bases, separate from TripPlan.

No new base is implicitly approved. Supported bases may be adopted with a
separate explicit confirmation; new bases stay as session-only shortlists.
"""
from __future__ import annotations

from formatting import eur, REQUIRED

import pydeck as pdk
import streamlit as st

from base_explorer_model import (base_opportunities,compare_bases,
                                 load_exploration,route_detail)
from destination_labels import place_label
from base_research_expanded_ui import render_expanded_research
from planning_session import update_fields
from base_scenario_model import base_options, choose_exploratory_base, expanded_rail_routes
from base_research_expanded_model import load_research, find_city, observed_housing
from base_scenario_store import make_scenario, scenario_export, scenario_import
from exploratory_selection import sync_city_widget, set_city_from_widget

from trip_plan_model import BASES as EXISTING_BASES


def _format_eur(value:float)->str:
    return eur(value, decimals=2, missing=REQUIRED)


def _base_name(data:dict,base_id:str)->str:
    b=next(x for x in base_options(data,include_candidates=True) if x["id"]==base_id)
    return place_label(b["name"],b["country"])


def _map_base(data:dict,base_id:str,dest_ids:list[str])->None:
    bases={b["id"]:b for b in data["bases"]}
    destinations={d["id"]:d for d in data["destinations"]}
    origin=bases[base_id]
    pins=[{"name":origin["name"],"lat":origin["lat"],"lon":origin["lon"],
           "type":"Base candidata","color":[42,117,108]}]
    pins += [{"name":destinations[k]["name"],"lat":destinations[k]["lat"],
              "lon":destinations[k]["lon"],"type":"Destino em pesquisa",
              "color":[196,130,61]}
             for k in dest_ids if k in destinations and k!=base_id]
    layer=pdk.Layer("ScatterplotLayer",data=pins,get_position="[lon,lat]",
                    get_fill_color="color",get_radius=10000,
                    radius_min_pixels=7,radius_max_pixels=13,pickable=True)
    deck=pdk.Deck(map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
                  initial_view_state=pdk.ViewState(latitude=origin["lat"],
                                                   longitude=origin["lon"],zoom=5.2),
                  layers=[layer],tooltip={"html":"<b>{name}</b><br/>{type}"})
    st.pydeck_chart(deck,height=360,width="stretch")
    st.caption("Marcadores dos centros urbanos, não rotas ferroviárias nem coordenadas "
               "exatas de atrações. Nenhuma conexão é desenhada ou calculada por linha reta.")


def _nearby(data:dict,base_id:str)->None:
    base=next((b for b in data["bases"] if b["id"]==base_id),None)
    if base is None:
        research=find_city(load_research(include_candidates=True),base_id)
        housing=observed_housing(research)
        st.markdown("### "+place_label(research["name"],research["country"]))
        trains=expanded_rail_routes(base_id)
        st.info(("Planejamento oficial disponível. " if base_id in EXISTING_BASES else "Cidade da pesquisa ampliada. ") +
                "A matriz histórica não possui tarifas e trajetos completos para esta base.")
        if trains:
            st.markdown("#### Trechos pontuais pesquisados")
            for segment in trains:
                with st.container(border=True):
                    st.markdown("**"+segment["destination_name"]+"**")
                    st.caption("Trem mais rápido só ida: "+
                               str(segment["oneway_minutes"])+" min; tarifa publicada por "
                               "pessoa/trecho: "+
                               (_format_eur(segment["fare_eur_person_oneway"])
                                if segment["fare_eur_person_oneway"] is not None
                                else "Não cotada"))
                    st.caption("Data da amostra: "+segment["basis_date"]+
                               " · Volta e horário de 2027 não verificados. "+
                               segment["notes"])
                    st.markdown("[Ver fonte ferroviária]("+segment["source_url"]+")")
        else:
            st.caption("Nenhum trajeto ferroviário catalogado desta cidade. "
                       "Não significa custo zero nem impossibilidade de viagem.")
        st.caption("Corredor: "+research["corridor"]+
                   " · Anúncios históricos observados: "+str(housing["count"])+
                   " · Hospedagem mobiliada para 2027: não cotada.")
        if research.get("screening_notes"):
            st.write(research["screening_notes"])
        for quote in research["housing_offers"]:
            with st.expander(quote["observed_title_or_address"]):
                st.caption("Amostra de 2026; preço de 56–60 noites e disponibilidade "
                           "de 2027 não confirmados.")
                if quote.get("listing_url") or quote.get("catalogue_url"):
                    st.markdown("[Fonte da pesquisa]("+
                                (quote.get("listing_url") or quote["catalogue_url"])+")")
        st.caption("Para consultar a ficha completa, escolha Explorar cidades.")
        return
    st.markdown("### "+_base_name(data,base_id)+" · "+base["corridor"])
    if base["rent_market_eur_m2"] is None:
        st.caption("Aluguel do mercado residencial comum: sem referência comparável.")
    else:
        st.caption("Aluguel residencial comum de 2026: "+
                   _format_eur(base["rent_market_eur_m2"])+"/m²/mês. "
                   "**Não** é preço de apartamento mobiliado por 2 meses.")
        if base["rent_source_url"]:
            st.markdown("[Fonte do aluguel residencial]("+base["rent_source_url"]+")")
    if base_id not in EXISTING_BASES:
        st.info("Cidade em exploração; ainda não habilitada no planejamento oficial.")
    elif not base["official_base"]:
        st.info("Planejamento oficial disponível; preços e rotas de 2027 ainda não confirmados.")
    routes=base_opportunities(data,base_id)
    if not routes:
        st.warning("Nenhum trajeto pesquisado para esta base.")
        return
    a,b,c=st.columns(3)
    a.metric("Destinos em pesquisa",len(routes))
    b.metric("Tempo de trem conhecido",str(sum(x["minutes"] is not None for x in routes))+
             "/"+str(len(routes)))
    c.metric("Tarifa de referência disponível",str(sum(x["fare_from"] is not None for x in routes))+
             "/"+str(len(routes)))
    for route in routes:
        dest=route["destination"]
        with st.container(border=True):
            st.markdown("**"+place_label(dest["name"],dest["country"],show_country=True)+"**")
            left,right=st.columns(2)
            left.caption("Trem mais rápido, só ida")
            left.markdown("**"+(str(route["minutes"])+" min" if route["minutes"] is not None
                              else "Não pesquisado")+"**")
            right.caption("Preço anunciado por pessoa/trecho")
            right.markdown("**"+(_format_eur(route["fare_from"])+ " · desde" if
                                route["fare_from"] is not None else "Não cotado")+"**")
            st.caption(route["classification"]+
                       " · Volta em 2027 não verificada · "+route["notes"])
            if route["source_url"]:
                st.markdown("[Fonte do trajeto]("+route["source_url"]+")")
    if st.checkbox("Mostrar mapa dos destinos próximos",key="base_explore_map"):
        _map_base(data,base_id,[r["destination_id"] for r in routes])


def _comparison(data:dict)->None:
    names={b["id"]:_base_name(data,b["id"]) for b in base_options(data,include_candidates=True)}
    supported={b["id"] for b in data["bases"]}
    places={d["id"]:place_label(d["name"],d["country"]) for d in data["destinations"]}
    bases=st.multiselect("Quais bases comparar?",
                         list(names),default=["lille","strasbourg","metz","dijon"],
                         format_func=lambda x:names[x],key="base_compare_bases", placeholder="Escolha uma ou mais opções")
    dest=st.multiselect("Manter os mesmos destinos nas comparações",
                        list(places),default=["amsterdam","brussels","colmar","basel"],
                        format_func=lambda x:places[x],key="base_compare_destinations", placeholder="Escolha uma ou mais opções")
    if not bases or not dest:
        st.info("Selecione ao menos uma cidade-base e um destino.")
        return
    st.caption("A mesma lista de destinos é avaliada para cada base. Uma combinação "
               "sem pesquisa não é gratuita nem deve ser classificada como mais rápida.")
    outcomes=compare_bases(data,[key for key in bases if key in supported],dest) if any(
        key in supported for key in bases) else []
    for base_id in bases:
        if base_id not in supported:
            outcomes.append({
                "base_id":base_id, "time_coverage":0, "fare_coverage":0,
                "destination_count":len(dest),"known_time_minutes":None,
                "illustrative_fare_if_all_min_eur":None,"fully_priced":False,
                "routes":[{
                    "destination_id":destination_id,"minutes":None,
                    "all_legs_at_from_fare_eur":None,"classification":"Sem pesquisa",
                    "notes":"Trajeto não catalogado para esta cidade-base.",
                    "source_url":None} for destination_id in dest],
            })
    outcomes.sort(key=lambda row:bases.index(row["base_id"]))
    table=[]
    for result in outcomes:
        table.append({
            "Base":names[result["base_id"]],
            "Rotas com tempo":str(result["time_coverage"])+"/"+str(result["destination_count"]),
            "Trem ida+volta conhecido (min)":(result["known_time_minutes"]
                if result["known_time_minutes"] is not None else "Não pesquisado"),
            "Rotas com tarifa":str(result["fare_coverage"])+"/"+str(result["destination_count"]),
            "Somatório condicional 'desde' (€)":(result["illustrative_fare_if_all_min_eur"]
                if result["illustrative_fare_if_all_min_eur"] is not None else "Não cotado"),
            "Todos os trechos com tarifas":("Sim" if result["fully_priced"] else "Não"),
        })
    st.dataframe(table,hide_index=True,width="stretch")
    st.warning("Somas parciais não são comparáveis entre bases com cobertura desigual. "
               "Preços 'desde' consideram hipoteticamente que os quatro bilhetes do casal "
               "custem a tarifa mínima anunciada; não são cotações de ida/volta em 2027. "
               "Tempos são mínimos estação a estação, sem espera nem conexões adicionais.")
    for result in outcomes:
        with st.expander("Detalhes e fontes · "+names[result["base_id"]]):
            for row in result["routes"]:
                st.markdown("**"+places[row["destination_id"]]+"** · "+
                            (str(row["minutes"])+" min só ida" if row["minutes"] is not None
                             else "tempo desconhecido"))
                st.caption(("Se os quatro trechos custassem o mínimo anunciado: "+
                            _format_eur(row["all_legs_at_from_fare_eur"])
                            if row["all_legs_at_from_fare_eur"] is not None
                            else "Preço para o casal não cotado")+
                           " · "+row["classification"]+" · "+row["notes"])
                if row["source_url"]:
                    st.markdown("[Fonte]("+row["source_url"]+")")


def _choose_base(data:dict,plan:dict,base_id:str)->None:
    name=_base_name(data,base_id)
    with st.expander("Guardar preferência / aprovar uma base já suportada"):
        st.caption("Favoritos são salvos **somente nesta sessão**. "
                   "Não alteram o TripPlan nem escrevem no GitHub.")
        if st.button("Guardar "+name+" como base favorita em estudo",
                     key="base_explore_favorite"):
            st.session_state["base_explorer_favorite"]={"base":base_id,
                       "name":name,"status":"research_only",
                       "plan_revision":plan["revision"]}
            st.success("Base favorita registrada nesta sessão, sem alterar o roteiro.")
        favorite=st.session_state.get("base_explorer_favorite")
        if favorite:
            st.info("Em estudo nesta sessão: "+favorite["name"])
        if base_id not in EXISTING_BASES:
            st.warning("Esta cidade ainda não pode ser aplicada ao roteiro oficial "
                       "até que os contratos de planejamento sejam habilitados. "
                       "Você pode guardá-la como favorita para uma futura proposta.")
        elif base_id==plan["base_city"]:
            st.caption("Esta já é a cidade-base do seu roteiro.")
        else:
            approved=st.checkbox("Confirmo que quero trocar a cidade-base "
                                "do meu roteiro oficial para "+name,
                                value=False,key="base_explore_apply_confirmation_"+base_id)
            from itinerary_financial_review_ui import reviewed_action
            from planning_store import change_plan
            ok,_=reviewed_action("Revisar impacto da base oficial",key="base_explore_apply",
                signature=base_id,disabled=not approved,
                prepare=lambda: (change_plan(plan,{"base_city":base_id}),None,None))
            if ok:
                st.success("Base alterada no planejamento desta sessão. "
                           "Revise os transportes e salve explicitamente se desejar.")
                st.rerun()


def _scenario_backups(plan:dict,options:list[dict])->None:
    """Save a portable scenario without writing to public GitHub or TripPlan."""
    with st.expander("Meus cenários exploratórios · salvar e recuperar"):
        st.caption("Cópias JSON permanecem com você. O Streamlit Community Cloud "
                   "não garante armazenamento entre sessões; importar restaura "
                   "somente a cidade e a duração do estudo, nunca o roteiro oficial.")
        names={x["id"]:x["name"] for x in options}
        chosen=st.session_state.get("scenario_base_selected",plan["base_city"])
        if chosen not in names:
            chosen=plan["base_city"]
        label=st.text_input("Nome deste cenário",
                            value="Estudar "+names[chosen],key="scenario_save_name")
        days=st.number_input("Dias nesta base hipotética",min_value=7,
                            max_value=100,
                            value=max(7,min(100,st.session_state.get("ux_days",
                                plan["total_days"]-plan["italy_days"]))),
                            key="scenario_save_days")
        notes=st.text_area("Anotações (opcional)",key="scenario_save_notes",
                           max_chars=2000)
        if st.button("Guardar cenário nesta sessão",key="scenario_store_session"):
            try:
                saved=make_scenario(label,chosen,int(days),notes)
                st.session_state.setdefault("scenario_saved_drafts",{})[saved["name"]]=saved
                st.success("Cenário guardado nesta sessão. Para manter após "
                           "fechar o navegador, baixe o arquivo JSON.")
            except ValueError as exc:
                st.error(str(exc))
        drafts=st.session_state.get("scenario_saved_drafts",{})
        if drafts:
            selected=st.selectbox("Cenários desta sessão",list(drafts),
                                   key="scenario_drafts_choice")
            a,b=st.columns(2)
            with a:
                if st.button("Reabrir cenário",key="scenario_drafts_restore"):
                    restored=drafts[selected]
                    st.session_state["scenario_base_selected"]=restored["city_id"]
                    st.session_state["ux_last_candidate"]=restored["city_id"]
                    st.session_state["ux_pending_mode"]="Simulação"
                    st.session_state["ux_pending_days"]=restored["days"]
                    st.success("Cenário selecionado, sem mudar roteiro oficial.")
                    st.rerun()
            with b:
                st.download_button("Baixar JSON",scenario_export(drafts[selected]),
                                   file_name="nossa_europa_cenario.json",
                                   mime="application/json",key="scenario_export_json")
        st.caption("Arquivo .json exportado por este app")
        upload=st.file_uploader("Importar cenário JSON",type=["json"],
                                key="scenario_import_file", max_upload_size=5)
        if upload is not None and st.button("Validar e importar",key="scenario_import_apply"):
            try:
                restored=scenario_import(upload.getvalue())
                st.session_state.setdefault("scenario_saved_drafts",{})[restored["name"]]=restored
                st.session_state["scenario_base_selected"]=restored["city_id"]
                st.session_state["ux_last_candidate"]=restored["city_id"]
                st.session_state["ux_pending_mode"]="Simulação"
                st.session_state["ux_pending_days"]=restored["days"]
                st.success("Cenário importado e selecionado; roteiro oficial inalterado.")
                st.rerun()
            except (ValueError,UnicodeError,TypeError) as exc:
                st.error("Arquivo recusado: "+str(exc))


def render_base_explorer(plan:dict,trip_data:dict,finance_live:bool,
                         eurfx:float=6.3,focused:bool=False)->None:
    data=load_exploration()
    if focused:
        # UX 4.2: one task selector, while all legacy research tools remain reachable.
        from base_research_expanded_ui import render_expanded_research
        from ux42_city_navigation import ACTIVITIES, normalize_activity
        study_options=base_options(data,include_candidates=True)
        official=plan["base_city"]
        names={item["id"]:_base_name(data,item["id"]) for item in study_options}
        current=normalize_activity(st.session_state.get("ux42_city_activity"))
        st.session_state["ux42_city_activity"]=current
        st.caption("Base oficial: "+names.get(official,official)+
                   " · "+str(len(study_options))+" cidades cadastradas · explorar não muda seu plano.")
        st.segmented_control("O que você deseja fazer?",list(ACTIVITIES),
                             key="ux42_city_activity")
        activity=st.session_state["ux42_city_activity"]
        if activity==ACTIVITIES[0]:
            render_expanded_research(activity_override="Explorar uma cidade",
                                     compact=True)
        elif activity==ACTIVITIES[1]:
            render_expanded_research(activity_override="Comparar cidades",
                                     compact=True)
        else:
            candidate=st.session_state.get("scenario_base_selected",official)
            if candidate not in names:
                candidate=official
            sync_city_widget("base_explorer_city",list(names))
            selected=st.selectbox("Cidade de partida",list(names),
                                  index=list(names).index(candidate),
                                  format_func=lambda key:names[key],
                                  key="base_explorer_city",
                                  on_change=set_city_from_widget,
                                  args=("base_explorer_city",))
            st.session_state["scenario_base_selected"]=choose_exploratory_base(
                selected,study_options)
            _nearby(data,selected)
            st.caption("Os tempos e tarifas são referências históricas; retornos e "
                       "custos completos para 2027 ainda não foram validados.")
            if st.checkbox("Comparar os mesmos passeios entre bases",key="ux42_show_comparison"):
                _comparison(data)
        if st.checkbox("Mostrar ferramentas avançadas e cenários",key="ux42_show_advanced"):
            _scenario_backups(plan,study_options)
            st.caption("As ferramentas históricas continuam disponíveis sem "
                       "alterar a cidade-base oficial.")
            _choose_base(data,plan,st.session_state.get(
                "scenario_base_selected",official))
        return
    st.markdown("## Explorar cidades-base")
    st.caption("Compare corredores de viagem e cidades francesas antes de decidir. "
               "Todas as tarifas/tempos são referências de 2026; nenhuma passagem "
               "ou aluguel mobiliado foi confirmado para setembro–novembro de 2027.")
    options=base_options(data,include_candidates=True)
    names={b["id"]:_base_name(data,b["id"]) for b in options}
    _scenario_backups(plan,options)
    active=plan["base_city"]
    st.caption("**Base oficial atual:** "+names[active]+
               " · **Candidatas no catálogo:** "+str(len(names))+". "
               "A exploração não altera suas escolhas.")
    if st.session_state.get("base_explorer_mode")=="Uma ou duas bases":
        st.session_state["base_explorer_mode"]="Destinos próximos"
    mode=st.segmented_control("Modo de exploração",
            ["Destinos próximos","Comparar mesmas viagens","Pesquisa ampliada"],
            default="Destinos próximos",key="base_explorer_mode")
    if mode=="Destinos próximos" or mode is None:
        candidate=st.session_state.get("scenario_base_selected",active)
        if candidate not in names:
            candidate=active
        sync_city_widget("base_explorer_city",list(names))
        selected=st.selectbox("Cidade-base a explorar",list(names),
                index=list(names).index(candidate),format_func=lambda x:names[x],
                key="base_explorer_city",on_change=set_city_from_widget,
                args=("base_explorer_city",))
        st.session_state["scenario_base_selected"]=choose_exploratory_base(selected,options)
        status=next(row["research_status"] for row in options if row["id"]==selected)
        st.caption("Cenário exploratório · "+status+
                   " · não modifica a cidade-base aprovada.")
        _nearby(data,selected)
        _choose_base(data,plan,selected)
    elif mode=="Comparar mesmas viagens":
        _comparison(data)
    else:
        render_expanded_research()
    st.caption("Dados de origem: pesquisa documentada em 15/11/2026. "
               "Pernoites, horários reais de retorno, tarifas normais e aluguel de "
               "curta duração ainda são pendências. Zero nunca significa preço desconhecido.")
