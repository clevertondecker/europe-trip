"""UX3.8 compact researched-quote UI. No payments, reservations or ledger."""
from __future__ import annotations
from copy import deepcopy
from datetime import date
from decimal import Decimal
from hashlib import sha256

import streamlit as st
from quote_research_model import (
    CATEGORIES,CURRENCIES,UNITS,empty_collection,new_quote,validate_quote,
    upsert_quote,remove_quote,cloud_load,cloud_save,quote_difference,
    housing_budget_whatif,normalize_input_amount
)
from private_continuity_store import StorageConflict,StorageUnavailable
from rec08_economic_comparison_model import housing_window
from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL

LABELS={"housing":"Hospedagem","flight":"Passagem aérea",
        "intercity_train":"Trem intermunicipal","local_transport":"Transporte local",
        "outing":"Passeio","ticket":"Ingresso"}
UNIT_LABELS={"stay":"Estadia","person_oneway":"Pessoa · só ida",
             "person_roundtrip":"Pessoa · ida e volta",
             "couple_roundtrip":"Casal · ida e volta","person":"Pessoa",
             "couple":"Casal","night":"Noite","month":"Mês","visit":"Visita"}


def _store():
    from continuity_ui import _private_store
    store=_private_store()
    if store is None:return None
    store.key=store.key.removesuffix("current.json")+"ux38_quotes.json"
    return store


def _clear_quote_context(state):
    # No stale form values or delete acknowledgements after account change.
    for key in list(state.keys()):
        if key.startswith("ux38_"):
            state.pop(key,None)


def _quote_context(store):
    state=st.session_state
    identity=(state.get("rec03a_identity"),store.key)
    if state.get("ux38_context")!=identity:
        _clear_quote_context(state)
        state["ux38_context"]=identity


def _reload(store):
    _quote_context(store)
    collection,generation=cloud_load(store)
    st.session_state["ux38_quotes"]=collection
    st.session_state["ux38_generation"]=generation
    st.session_state.pop("ux38_refresh_failed",None)


def _persist(store,proposed):
    _quote_context(store)
    state=st.session_state
    if state.get("ux38_refresh_failed"):
        raise StorageConflict("Atualize suas cotações antes de alterar a coleção.")
    # Prepare revocation before CAS, publish it only after the quote write
    # succeeds. This is not an atomic write to the separate plan archive.
    from financial_adoption_model import decisions, invalidate_private_quote_revisions, _publish
    plan=state.get("advisor_plan")
    records=decisions(state,plan) if plan else {}
    reconciled=(invalidate_private_quote_revisions(records,proposed)
                if records.get("private_quotes") else records)
    generation=cloud_save(store,proposed,state.get("ux38_generation"))
    state["ux38_quotes"]=proposed
    state["ux38_generation"]=generation
    if reconciled!=records:
        _publish(state,plan,reconciled)


def read_current_private_quotes():
    """Fresh authoritative read for a single projection/confirmation.

    Never fall back to a cached collection or recovered plan archive.
    Callers should share this result within one render, not read per item.
    """
    store=_store()
    if store is None or not st.session_state.get("rec03a_identity"):
        return None
    try:
        collection,_=cloud_load(store)
        return collection
    except (ValueError,KeyError,TypeError,StorageConflict,StorageUnavailable):
        return None


def projection_quote_collection(records):
    """Only active saved pointers justify a private read on a financial screen."""
    if not any(not rec.get("invalidated") for rec in (records or {}).get("private_quotes",[])):
        return None
    return read_current_private_quotes()


def private_quote_collection(*,key,auto_load=False):
    """One authenticated session collection, shared by details and FIN02."""
    store=_store()
    state=st.session_state
    if store is None:
        _clear_quote_context(state)
        st.info("Entre com a conta Google do proprietário para guardar cotações na nuvem privada. "
                "Nenhum valor será publicado no GitHub.")
        return None,None
    _quote_context(store)
    if state.get("ux38_refresh_failed"):
        label="Tentar atualizar novamente" if state.get("ux38_quotes") is not None else "Tentar acessar novamente"
    else:
        label="Atualizar cotações" if state.get("ux38_quotes") is not None else "Acessar minhas cotações"
    refresh=st.button(label,key=key)
    if refresh or (auto_load and state.get("ux38_quotes") is None):
        try:
            _reload(store)
            if refresh and not auto_load:
                state["ux38_refresh_notice"]=True
                st.rerun()
            if refresh:
                st.success("Cotações privadas carregadas.")
        except (ValueError,KeyError,TypeError,StorageConflict,StorageUnavailable):
            state["ux38_refresh_failed"]=True
            if auto_load:
                state.pop("ux38_quotes",None)
                state.pop("ux38_generation",None)
                st.warning("Cotações privadas indisponíveis; nenhuma hipótese antiga será reutilizada.")
                return store,None
            if refresh:
                st.rerun()
    if state.pop("ux38_refresh_notice",False):
        st.success("Cotações privadas carregadas.")
    if state.get("ux38_refresh_failed"):
        if state.get("ux38_quotes") is None:
            st.error("Não foi possível acessar as cotações. Tente novamente; nenhum dado foi alterado.")
        else:
            st.warning("Cópia da sessão desatualizada. Consulte os preços, mas atualize antes de salvar, excluir ou adotar.")
    return store,state.get("ux38_quotes")


def _availability():
    return private_quote_collection(key="ux38_load")


def _location_choices(existing=None):
    """User-facing names, canonical IDs; preserve unknown legacy selections."""
    from base_scenario_model import base_options
    from base_change_model import destination_catalog
    choices={"": "Sem cidade específica"}
    for base in base_options(include_candidates=True):
        choices.setdefault(base["id"],base["name"])
    for code,name in destination_catalog().items():
        choices.setdefault(code,name)
    if existing and existing not in choices:
        choices[existing]="Outra referência salva: "+existing
    return choices


def _plan_namespace(plan):
    return sha256(plan["plan_id"].encode("utf-8")).hexdigest()[:20]


def _form_namespace(previous=None, *, plan=None):
    """Different plans and quotes must not share form widget state."""
    name="edit_"+previous["id"].replace("-","") if previous is not None else "new"
    return _plan_namespace(plan)+"_"+name if plan is not None else name


def _valid_selection(key, options):
    """Discard a stale value before constructing a selectbox."""
    state=st.session_state
    if key in state and state[key] not in options:
        state.pop(key,None)


def _select_quote(label, by_id, key):
    _valid_selection(key,by_id)
    ordinals={v:i for i,v in enumerate(by_id,1)}
    chosen=st.selectbox(label,list(by_id),format_func=lambda v:by_id[v]["name"]+
        (" · "+by_id[v]["amount"]+" "+by_id[v]["currency"]+" · "+(by_id[v]["start_date"] or "Sem data")+
         " · Ref. "+str(ordinals[v]) if sum(q["name"]==by_id[v]["name"] for q in by_id.values())>1 else ""),key=key)
    return chosen if chosen in by_id else None


def _edit_form(plan,previous=None,*,read_only=False):
    is_edit=previous is not None
    bound=bool(previous and previous.get("binding"))
    ident=_form_namespace(previous,plan=plan)
    window=housing_window(plan)
    french_start=date.fromisoformat(window["checkin"])
    french_end=date.fromisoformat(window["checkout"])
    with st.form("ux38_form_"+ident):
        name=st.text_input("Descrição",value=previous["name"] if previous else "",
                           key="ux38_"+ident+"_name",max_chars=90)
        category=st.selectbox("Categoria",CATEGORIES,
                              format_func=lambda k:LABELS[k],
                              index=CATEGORIES.index(previous["category"]) if previous else 0,
                              key="ux38_"+ident+"_category")
        current_city=(previous["city_id"] or "") if previous else plan["base_city"]
        choices=_location_choices(current_city)
        city=st.selectbox("Cidade ou destino (opcional)",list(choices),
                          index=list(choices).index(current_city),
                          format_func=lambda code: choices[code],
                          key="ux38_"+ident+"_city")
        a,b,c=st.columns(3)
        money=a.text_input("Valor decimal",value=previous["amount"] if previous else "",
                           key="ux38_"+ident+"_amount",placeholder="2.850,00 ou 2850.00")
        currency=b.selectbox("Moeda",CURRENCIES,
                             index=CURRENCIES.index(previous["currency"]) if previous else 1,
                             key="ux38_"+ident+"_currency")
        unit=c.selectbox("Unidade",UNITS,format_func=lambda v:UNIT_LABELS[v],
                         index=UNITS.index(previous["unit"]) if previous else 0,
                         key="ux38_"+ident+"_unit")
        q,t=st.columns(2)
        quantity=q.number_input("Quantidade de unidades",min_value=1,max_value=120,
                                value=previous["quantity"] if previous else 1,step=1,
                                key="ux38_"+ident+"_qty")
        travelers=t.number_input("Viajantes",min_value=1,max_value=10,
                                 value=previous["travelers"] if previous else 2,step=1,
                                 key="ux38_"+ident+"_trav")
        dated=st.checkbox("Vincular ao período",value=True if previous is None else previous["start_date"] is not None,
                          key="ux38_"+ident+"_dated")
        start=end=None
        if dated:
            x,y=st.columns(2)
            start=x.date_input("Início",value=date.fromisoformat(previous["start_date"]) if previous and previous["start_date"] else french_start,
                               key="ux38_"+ident+"_start")
            end=y.date_input("Data do serviço (mesma data do início)" if bound else "Fim (exclusivo)",value=date.fromisoformat(previous["end_date"]) if previous and previous["end_date"] else french_end,
                             key="ux38_"+ident+"_end")
        link=st.text_input("Fonte HTTPS (opcional)",value=previous["source_url"] or "" if previous else "",
                           key="ux38_"+ident+"_source")
        searched=st.date_input("Pesquisado em",value=date.fromisoformat(previous["researched_at"]) if previous else date.today(),
                                max_value=date.today(),key="ux38_"+ident+"_searched")
        if bound:
            conditions=st.text_area("Condições do serviço",value=previous["binding"]["conditions"],max_chars=700,
                                    key="ux38_"+ident+"_conditions")
        notes=st.text_area("Observações",value=previous["notes"] if previous else "",
                           max_chars=700,key="ux38_"+ident+"_notes")
        fav=st.checkbox("Favorita para comparar (não é reserva)",
                        value=previous["favorite"] if previous else False,key="ux38_"+ident+"_fav")
        done=st.form_submit_button("Atualizar cotação" if is_edit else "Adicionar cotação privada",disabled=read_only)
        draft=st.form_submit_button("Guardar rascunho nesta sessão") if is_edit else False
    if draft:
        st.caption("Rascunho mantido nesta sessão. Nenhuma alteração publicada.")
        return None
    if not done:return None
    data={"name":name,"category":category,"city_id":city or None,
          "amount":normalize_input_amount(money,allow_zero=bool(bound and previous["binding"].get("documented_free"))),"currency":currency,"unit":unit,
          "quantity":int(quantity),"travelers":int(travelers),
          "start_date":start.isoformat() if dated else None,
          "end_date":end.isoformat() if dated else None,
          "source_url":link.strip() or None,"researched_at":searched.isoformat(),
          "notes":notes,"favorite":fav}
    if is_edit:
        old=deepcopy(previous);old.update(data)
        if bound:
            old["binding"]["conditions"]=conditions
        return validate_quote(old)
    return new_quote(plan["plan_id"],**data)


def _rows(quotes):
    choices=_location_choices()
    return [{"Cotação":q["name"],"Categoria":LABELS[q["category"]],
             "Cidade":choices.get(q["city_id"],q["city_id"] or "Não indicada"),
             "Valor":q["amount"]+" "+q["currency"],
             "Unidade":UNIT_LABELS[q["unit"]],"Quantidade":q["quantity"],
             "Pesquisa":q["researched_at"],"Favorita":"Sim" if q["favorite"] else "Não"}
            for q in quotes]


def _bound_service_options(plan,catalog,groups):
    """Only choices from the actual dated independent outing basket."""
    from itinerary_flow_model import selected_rows_for_stage, FRANCE_STAGE
    from quote_research_model import independent_dated_occurrence
    from destination_identity import outing_destination_id
    from ux62_supplemental_outings import supplemental_attractions
    index={a["id"]:a for a in (*catalog["attractions"],*supplemental_attractions())}
    base=outing_destination_id(plan["base_city"])
    options={}
    for row in selected_rows_for_stage(plan,catalog,FRANCE_STAGE):
        dest=row["id"]
        days=row["exact_dates"]
        if len(days)!=1 or not independent_dated_occurrence(plan,dest,days[0],groups):
            continue
        day=days[0]
        for aid in row["attractions"]:
            item=index.get(aid)
            if item and item["ticket"]["status"]!="not_applicable":
                key=("ticket",dest,aid,day)
                options[key]=f'{row["name"]} · {item["name"]} · {day}'
        if dest!=base:
            for direction,label in (("outbound","Ida"),("inbound","Retorno")):
                options[("rail",dest,direction,day)]=f'{row["name"]} · Trem: {label} · {day}'
    return options


def _bound_quote_form(plan,catalog,groups,options,*,read_only=False):
    from destination_identity import outing_destination_id
    from quote_research_model import bound_occurrence
    namespace="ux38_bound_"+_plan_namespace(plan)
    with st.form(namespace):
        slot=st.selectbox("Serviço selecionado no roteiro",list(options),format_func=options.get)
        value=st.text_input("Preço pesquisado")
        currency=st.selectbox("Moeda do serviço",("EUR","CHF"))
        unit=st.radio("Preço para",("Pessoa","Casal"),horizontal=True)
        free=st.checkbox("Gratuidade documentada (somente ingresso)")
        source=st.text_input("Fonte HTTPS")
        checked=st.date_input("Data da pesquisa",value=date.today(),max_value=date.today())
        conditions=st.text_area("Condições do serviço (tarifa normal para dois adultos, restrições e taxas)",max_chars=700)
        submit=st.form_submit_button("Salvar pesquisa vinculada",disabled=read_only)
    if not submit:
        return None
    kind,dest,service,day=slot
    base=outing_destination_id(plan["base_city"])
    if kind=="ticket":
        binding={"destination_id":dest,"attraction_id":service,
                 "documented_free":free,"conditions":conditions}
        category="ticket"
        price_unit="person" if unit=="Pessoa" else "couple"
    else:
        if free:
            raise ValueError("Gratuidade não suportada para este transporte")
        origin,target=(base,dest) if service=="outbound" else (dest,base)
        binding={"origin_id":origin,"destination_id":target,"direction":service,
                 "fare_class":"second","conditions":conditions}
        category="intercity_train"
        price_unit="person_oneway" if unit=="Pessoa" else "couple"
    quote=new_quote(plan["plan_id"],options[slot][:90],category,
        normalize_input_amount(value,allow_zero=free),currency,price_unit,city_id=dest,
        quantity=2 if unit=="Pessoa" else 1,travelers=2,start_date=day,end_date=day,
        source_url=source.strip(),researched_at=checked.isoformat(),binding=binding)
    bound_occurrence(quote,plan,catalog,groups)
    return quote


def quote_incidence(quote, report, authoritative):
    """A cached research row is not evidence of a current ledger entry."""
    if not quote.get("binding_revision"):
        return "Pesquisa · incidência não verificada"
    if not report or not report.get("available"):
        return "Incidência não verificada"
    status=report.get("private_quote_status",{}).get(quote["id"])
    if status is None:
        return "Pesquisa não somada"
    if status.get("state")!="adopted" or not authoritative:
        return "A revisar"
    current=next((q for q in authoritative.get("quotes",[]) if q["id"]==quote["id"]),None)
    if not current or current.get("binding_revision")!=quote["binding_revision"]:
        return "A revisar"
    for row in report.get("breakdown",()):
        ref=row.get("reference") or {}
        if ref.get("quote_id")==quote["id"] and ref.get("binding_revision")==quote["binding_revision"]:
            return "Considerada"
    return "A revisar"


def private_adoption_description(record, authoritative, report=None):
    """Presentation only: a cached or failed read does not prove deletion."""
    if authoritative is None:
        return ("Adoção invalidada; confirme novamente." if record.get("invalidated") else
                "Não foi possível verificar a cotação vinculada.")
    current=next((q for q in authoritative.get("quotes",[]) if q["id"]==record["quote_id"]),None)
    if current is None:
        return "Cotação ausente na coleção consultada."
    if current.get("binding_revision")!=record["binding_revision"]:
        return "Cotação alterada; revisão incompatível com a adoção."
    if record.get("invalidated"):
        return "Adoção invalidada; confirme novamente."
    status=(report or {}).get("private_quote_status",{}).get(record["quote_id"],{})
    if status.get("state")=="adopted":
        return "Adoção ativa e compatível."
    return "Cotação localizada; adoção a revisar."


def _render_bound_adoption(plan,selected,catalog,groups,quote_snapshot,report=None,*,read_only=False):
    from financial_adoption_model import (decisions, resolve_private_quote_adoptions,
        adopt_private_quote, remove_private_quote_adoption)
    from quote_research_model import bound_occurrence
    state=st.session_state
    records=decisions(state,plan)
    record=next((r for r in records.get("private_quotes",[]) if r["quote_id"]==selected["id"]),None)
    if not selected.get("binding") and not record:
        return
    _,statuses=resolve_private_quote_adoptions(plan,records,quote_snapshot,catalog,groups)
    status=statuses.get(selected["id"],{}).get("state")
    with st.expander("Usar cotação no roteiro"):
        if record:
            incidence=quote_incidence(selected,report,quote_snapshot)
            if incidence=="Considerada":
                st.caption("Adoção ativa · considerada no relatório")
            else:
                st.caption(private_adoption_description(record,quote_snapshot,report))
                if selected.get("binding_revision")!=record["binding_revision"]:
                    st.caption("A versão desta lista difere da versão escolhida para o orçamento.")
            if st.button("Remover adoção desta cotação",key="ux38_unadopt_"+selected["id"]):
                remove_private_quote_adoption(state,plan,selected["id"])
                st.rerun()
        try:
            bound_occurrence(selected,plan,catalog,groups)
        except ValueError as exc:
            st.caption(str(exc))
            return
        total=Decimal(selected["amount"])*selected["quantity"]
        st.caption(f'{selected["name"]} · {selected["start_date"]} · {total} {selected["currency"]} / casal.')
        st.caption("Adoção substitui somente o ingresso ou sentido indicado. Não é reserva. Salve o roteiro para preservar a escolha.")
        if st.button("Adotar preço pesquisado",key="ux38_adopt_"+selected["id"],
                     disabled=read_only or (status=="adopted" and record is not None and record["binding_revision"]==selected.get("binding_revision"))):
            try:
                current=read_current_private_quotes()
                adopt_private_quote(state,plan,catalog,current,selected["id"],
                                    selected["binding_revision"],confirmed=True)
            except (ValueError,KeyError,TypeError) as exc:
                st.error("Adoção não confirmada: "+str(exc))
            else:
                st.rerun()


def render_quotes_details(plan:dict, *, collection_context=None, private_quote_snapshot=None, report=None)->None:
    st.markdown("### Minhas cotações")
    st.caption("Guarde os preços que encontrar, compare alternativas e escolha quais considerar no orçamento. "
               "Salvar uma pesquisa não altera o orçamento nem confirma uma reserva.")
    store,data=_availability() if collection_context is None else collection_context
    from financial_adoption_model import decisions, remove_private_quote_adoption
    quotes=[q for q in (data or {}).get("quotes",[]) if q["plan_id"]==plan["plan_id"]]
    present={q["id"] for q in quotes}
    unresolved=[p for p in decisions(st.session_state,plan).get("private_quotes",[]) if p["quote_id"] not in present]
    if unresolved:
        with st.expander("Revisar vínculos com cotações"):
            st.caption("Remover o vínculo retira a escolha do orçamento, sem excluir a pesquisa. A ausência de acesso não comprova exclusão.")
            for p in unresolved:
                st.caption(private_adoption_description(p,private_quote_snapshot,report))
                _,dest,service=p["scope"][3]
                service_label={"outbound":"Ida","inbound":"Retorno"}.get(service,"Ingresso/serviço")
                st.button("Remover adoção · "+_location_choices().get(dest,dest)+" · "+service_label,
                    key="ux146_orphan_quote_"+p["quote_id"],on_click=remove_private_quote_adoption,
                    args=(st.session_state,plan,p["quote_id"]))
    if store is None:
        st.caption("Entre com a conta autorizada para cadastrar e comparar suas pesquisas privadas.")
        return
    read_only=bool(st.session_state.get("ux38_refresh_failed"))
    if data is None:
        st.caption("Tente acessar novamente para continuar." if read_only else
                   "Acesse suas cotações para consultar ou cadastrar preços, sem alterar o orçamento.")
        return
    if quotes:
        rows=_rows(quotes)
        st.dataframe([{"Cotação":r["Cotação"],"Categoria":r["Categoria"],"Valor":r["Valor"],
                       "Unidade":r["Unidade"],"Período":(q["start_date"]+" → "+q["end_date"]) if q["start_date"] and q["end_date"] else "Sem período",
                       "Incidência":quote_incidence(q,report,private_quote_snapshot)}
                      for q,r in zip(quotes,rows)],hide_index=True,width="stretch")
    else:
        st.info("Nenhuma cotação nesta cópia da sessão; atualize para verificar." if read_only else
                "Ainda não há cotações neste planejamento. Cadastre sua primeira pesquisa.")
    detail_slot=st.container(key="ux146_private_quote_detail")
    with st.expander("Nova cotação",expanded=not quotes):
        try:
            fresh=_edit_form(plan,read_only=read_only)
            if fresh is not None:
                _persist(store,upsert_quote(data,fresh))
                st.success("Cotação salva no espaço privado.")
                st.rerun()
        except StorageConflict:
            st.error("Conflito: outra sessão gravou. Atualize a coleção antes de tentar novamente.")
        except ValueError as exc:
            st.error("Cotação não salva: "+str(exc))
        except (TypeError,KeyError,StorageUnavailable):
            st.error("Não foi possível salvar no armazenamento privado; seus dados não foram confirmados.")
    from attractions_model import load_attractions
    catalog=load_attractions()
    groups=st.session_state.get("ux48_weekend_groups")
    options=_bound_service_options(plan,catalog,groups)
    if options:
        with st.expander("Pesquisar ingresso ou trem do roteiro"):
            try:
                linked=_bound_quote_form(plan,catalog,groups,options,read_only=read_only)
                if linked is not None:
                    _persist(store,upsert_quote(data,linked))
                    st.rerun()
            except StorageConflict:
                st.error("Conflito: atualize a coleção antes de salvar.")
            except (ValueError,KeyError,TypeError,StorageUnavailable) as exc:
                st.error("Pesquisa vinculada não salva: "+str(exc))
    with detail_slot:
        if not quotes:return
        by_id={q["id"]:q for q in quotes}
        context=_plan_namespace(plan)
        chosen=_select_quote("Gerenciar cotação",by_id,"ux38_chosen_"+context)
        if chosen is None:
            return
        selected=by_id[chosen]
        st.markdown("**"+selected["name"]+"**")
        st.caption(selected["amount"]+" "+selected["currency"]+" / "+UNIT_LABELS[selected["unit"]]+
                   " · "+str(selected["quantity"])+" unidade(s) · "+quote_incidence(selected,report,private_quote_snapshot))
        with st.expander("Fonte e condições da cotação"):
            st.caption(_location_choices(selected["city_id"]).get(selected["city_id"],"Sem cidade específica")+
                       " · "+str(selected["travelers"])+" viajante(s) · "+("Favorita" if selected["favorite"] else "Pesquisa"))
            st.caption("Pesquisa em "+selected["researched_at"]+" · "+(selected["start_date"] or "Sem período")+
                       " → "+(selected["end_date"] or "Sem período"))
            if selected["source_url"]:
                st.link_button("Consultar fonte",selected["source_url"])
            if selected.get("binding"):
                st.caption(selected["binding"]["conditions"])
            if selected["notes"]:
                st.caption(selected["notes"])
        _render_bound_adoption(plan,selected,catalog,groups,private_quote_snapshot,report,read_only=read_only)
        # A confirmation belongs only to the currently selected quote, and must
        # be repeated after switching away or when the collection changes.
        delete_context=(context,chosen,data["revision"],st.session_state.get("ux38_generation"),selected.get("binding_revision"))
        if st.session_state.get("ux38_delete_context")!=delete_context:
            st.session_state.pop("ux38_delete_ack",None)
            st.session_state["ux38_delete_context"]=delete_context
        # Preserve server-known draft fields between selections. A changed
        # source row must not overwrite a newer revision with stale form values.
        prefix="ux38_"+context+"_edit_"
        fingerprints=st.session_state.setdefault("ux38_edit_fingerprints_"+context,{})
        for q in quotes:
            ident=_form_namespace(q,plan=plan)
            fingerprint=sha256(repr(q).encode()).hexdigest()
            if ident in fingerprints and fingerprints[ident]!=fingerprint:
                for key in list(st.session_state):
                    if key.startswith("ux38_"+ident+"_"):
                        st.session_state.pop(key,None)
            fingerprints[ident]=fingerprint
        for key in list(st.session_state):
            if key.startswith(prefix):
                st.session_state[key]=st.session_state[key]
        with st.expander("Editar cotação"):
            st.caption("Para alternar de cotação sem publicar a edição, guarde o rascunho nesta sessão.")
            try:
                edited=_edit_form(plan,selected,read_only=read_only)
                if edited is not None:
                    _persist(store,upsert_quote(data,edited))
                    st.success("Cotação atualizada na nuvem.")
                    st.rerun()
            except StorageConflict:
                st.error("Conflito de revisão. Atualize e confira as alterações.")
            except ValueError as exc:
                st.error("Edição não salva: "+str(exc))
            except (TypeError,KeyError,StorageUnavailable):
                st.error("Não foi possível salvar a edição no armazenamento privado.")
        with st.expander("Excluir cotação"):
            ack=st.checkbox("Confirmo a exclusão desta pesquisa",key="ux38_delete_ack")
            if st.button("Excluir cotação",disabled=read_only or not ack,key="ux38_delete"):
                try:
                    _persist(store,remove_quote(data,chosen))
                    st.success("Cotação excluída da coleção privada.")
                    st.rerun()
                except StorageConflict:
                    st.error("Conflito: atualize antes de excluir.")
                except (ValueError,TypeError,KeyError,StorageUnavailable):
                    st.error("Exclusão não confirmada.")
        st.markdown("**Comparar alternativas equivalentes**")
        peers=[q for q in quotes if q["id"]!=selected["id"]]
        from quote_research_model import comparable_quotes
        peers=[q for q in peers if comparable_quotes(selected,q)]
        if peers:
            peer_by_id={q["id"]:q for q in peers}
            other=_select_quote("Comparar com",peer_by_id,"ux38_compare_"+context+"_"+chosen)
            if other is None:
                return
            diff=quote_difference(selected,peer_by_id[other])
            scope="mesmo período" if selected["category"]=="housing" else "mesmo serviço, data e condições"
            st.caption("Diferença entre valores pesquisados, com "+scope+", "
                       "moeda, unidade e número de viajantes: "+str(diff)+" "+selected["currency"]+
                       ". Não é economia confirmada.")
        else:
            st.caption("Nenhuma outra cotação com escopo equivalente. "
                       "Não comparar períodos, moedas ou tipos de tarifa diferentes. "
                       "Pesquisas de outros serviços sem vínculo e condições verificáveis permanecem contextuais.")


def render_quotes_summary(data:dict,plan:dict,finance_live:bool)->None:
    st.markdown("#### Minhas cotações pesquisadas")
    store,collection=_availability()
    if store is None:
        return
    if collection is None:
        st.caption("Carregue suas cotações aqui mesmo para conferir o impacto hipotético "
                   "na previsão. Nada é adicionado automaticamente ao orçamento.")
        return
    quotes=[q for q in collection["quotes"] if q["plan_id"]==plan["plan_id"]]
    if not quotes:
        st.caption("Nenhuma cotação registrada. Seu orçamento continua como referência.")
        return
    st.caption(str(len(quotes))+" cotações registradas neste planejamento. "
               "Valores abaixo são hipóteses, não alterações no orçamento oficial.")
    from data_model import get_scenario
    from unified_budget import resolve_french_budget
    try:
        scenario=get_scenario(data,plan["budget_scenario"])
        french=resolve_french_budget(scenario,finance_live)
        housing=Decimal(str(french["amounts"]["rent"]))
    except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError):
        st.warning("A provisão de moradia da referência financeira está indisponível. "
                   "Suas cotações foram preservadas; nenhuma diferença será calculada.")
        return
    st.caption("Provisão histórica de moradia da França: R$ "+str(housing.quantize(Decimal("0.01")))+
               f' · referência de {french["french_days"]} dias · fonte '+french["source"]+
               ". Não é a parcela ajustada do roteiro atual.")
    fx=st.number_input("Câmbio hipotético R$/EUR para comparar hospedagem",
                       min_value=0.1,max_value=20.0,value=REFERENCE_EUR_BRL,step=0.1,
                       key="ux38_fx_simulation")
    chf=st.number_input("Câmbio hipotético R$/CHF",min_value=0.1,max_value=20.0,
                        value=REFERENCE_CHF_BRL,step=0.1,key="ux38_chf_simulation")
    choices=_location_choices()
    for quote in quotes:
        if quote["category"]!="housing":continue
        result=housing_budget_whatif(quote,plan,housing,
                                   fx_brl_per_unit=str(fx if quote["currency"]=="EUR" else chf))
        city=choices.get(quote["city_id"],quote["city_id"] or "Cidade não indicada")
        label=quote["name"]+" · "+city
        if result["estimated_cost_brl"] is not None:
            st.caption(label+": estimativa de R$ "+result["estimated_cost_brl"]+
                       " · "+str(result["nights"])+" noites. "+result["reason"]+".")
        else:
            st.caption(label+": "+result["reason"]+".")
        if result["delta_brl"] is not None:
            if plan["total_days"]-plan["italy_days"] == french["french_days"]:
                st.caption("Diferença hipotética frente à provisão histórica de moradia: R$ "+result["delta_brl"]+
                           ". Não é impacto no subtotal atual; não inclui outros custos da base.")
            else:
                st.caption("Diferença não exibida: a duração na base diverge da provisão histórica. "
                           "Consulte a hipótese de moradia em Simulações para revisar o impacto.")
    st.caption("Para trem, voo e passeios, as provisões podem cobrir outros itens. "
               "Não calculamos diferenças sem escopo e unidade equivalentes.")
