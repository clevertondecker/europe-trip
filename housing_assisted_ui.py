"""HOUSING01: private session research, explicit owner-only storage, no scraping."""
from datetime import date
from hashlib import sha256
import streamlit as st

from housing_assisted_model import (
    REQUIRED, LABELS, compatibility, search_url, window, upsert, record_key,
    encode, decode_archive, market_projection, stable_id, pasted_listing, normalize_window,
)
from rec08_economic_comparison_model import housing_window
from base_research_expanded_model import load_research
from private_continuity_store import StorageConflict, StorageUnavailable

PREFIX="housing01_"
OPTION_LABELS={"kitchen":"Cozinha","heating":"Aquecimento","laundry":"Lavanderia",
               "separate_workspace":"Espaço separado (opcional)",
               "available_on_dates":"Disponibilidade anunciada nas datas"}
TRI={None:"Desconhecido",True:"Sim",False:"Não"}
STATUS={"compatible":"Compatível declarado","pending":"Pendente","incompatible":"Incompatível"}


def reset_context(state,plan):
    ident=state.get("rec03a_identity")
    plan_id=(plan or {}).get("plan_id")
    context=(ident,plan_id)
    if state.get(PREFIX+"context")!=context:
        if PREFIX+"context" in state:
            _invalidate_adopted(state)
        for k in list(state):
            if isinstance(k,str) and k.startswith(PREFIX):
                state.pop(k,None)
        state[PREFIX+"context"]=context
    return context


def _market_context(state,plan):
    return (state.get("rec03a_identity"),(plan or {}).get("plan_id"))


def _owner_context(context):
    identity,plan_id=context
    return (isinstance(identity,str) and identity.startswith("owner:") and identity!="owner:unknown"
            and isinstance(plan_id,str) and 0<len(plan_id)<=200)


def session_market_inputs(state,plan):
    """Read matching session records/status only; no private I/O or mutation."""
    from copy import deepcopy
    context=_market_context(state,plan)
    matching=state.get(PREFIX+"context")==context and context[1] is not None
    records=deepcopy(state.get(PREFIX+"records",[])) if matching else []
    selected=deepcopy(state.get(PREFIX+"window")) if matching else None
    dirty=bool(state.get(PREFIX+"dirty"))
    feedback=state.get(PREFIX+"restore_feedback")
    outcome=feedback[1] if isinstance(feedback,tuple) and len(feedback)==2 and feedback[0]==context else None
    if matching and dirty:
        status="local"
    elif matching and state.get(PREFIX+"loaded"):
        status="loaded" if records else "empty"
    elif not _owner_context(context):
        status="unauthorized"
    elif dirty:
        status="blocked"
    elif outcome in ("unavailable","unauthorized"):
        status=outcome
    elif records:
        status="local"
    elif outcome=="discarded":
        status="not_loaded"
    elif matching and state.get(PREFIX+"restore_attempted"):
        status="unavailable"
    else:
        status="not_loaded"
    return {"market_observations":records,"market_window":selected,"restore_status":status,
            "can_restore":_owner_context(context) and not dirty and status in
                          ("not_loaded","unavailable","unauthorized")}


def recover_session_market(plan):
    """Explicit retry. Validate remote data before changing session/archive context."""
    state=st.session_state
    context=_market_context(state,plan)
    if not session_market_inputs(state,plan)["can_restore"]:
        return
    try:
        store=_store(context)
        if store is None:
            state[PREFIX+"restore_feedback"]=(context,"unauthorized")
            return
        loaded=store.load()
        records,selected=decode_archive(loaded[0],_catalog()) if loaded else ([],None)
        selected=normalize_window(selected)
        generation=loaded[1] if loaded else None
    except (StorageConflict,StorageUnavailable,ValueError,KeyError,TypeError):
        state[PREFIX+"restore_feedback"]=(context,"unavailable")
        return
    # No reset, invalidation or destructive update happens on failed reads.
    # Only a successfully decoded archive may replace the scoped session.
    reset_context(state,plan)
    _set_archive(state,records,selected)
    state[PREFIX+"generation"]=generation
    state[PREFIX+"loaded"]=True
    state[PREFIX+"dirty"]=False
    state[PREFIX+"restore_attempted"]=True
    state.pop(PREFIX+"restore_feedback",None)
    if records and selected is None:
        state[PREFIX+"notice"]="Selecione uma janela para os registros recuperados."


def market_inputs(plan):
    state=st.session_state
    context=reset_context(state,plan)
    _restore_once(context,_catalog())
    return {"market_observations":state.get(PREFIX+"records",[]),
            "market_window":state.get(PREFIX+"window")}


def _catalog():
    return [x["id"] for x in load_research(include_candidates=True)["cities"]]


def _store(context):
    identity,plan_id=context
    if not isinstance(identity,str) or not identity.startswith("owner:") or identity=="owner:unknown":
        return None
    if not isinstance(plan_id,str) or not plan_id or len(plan_id)>200:
        return None
    from continuity_ui import _private_store
    store=_private_store()
    if store is None:
        return None
    # Separate object from the legacy archive, using existing CAS and owner auth.
    store.key=store.key.rsplit("/",1)[0]+"/housing01/"+sha256(plan_id.encode()).hexdigest()+".json"
    return store


def _set_archive(state,records,selected):
    selected=normalize_window(selected)
    previous=state.get(PREFIX+"records",[])
    previous_window=state.get(PREFIX+"window")
    if records!=previous or selected!=previous_window:
        if selected!=previous_window:
            _invalidate_adopted(state)
        else:
            before={stable_id(r):r for r in previous}
            after={stable_id(r):r for r in records}
            changed={ident for ident,row in before.items() if after.get(ident)!=row}
            if changed:
                _invalidate_adopted(state,changed)
        state[PREFIX+"records"]=records
        state[PREFIX+"window"]=selected
        state[PREFIX+"dirty"]=True
        state[PREFIX+"revision"]=state.get(PREFIX+"revision",0)+1


def _restore_once(context,base_ids):
    state=st.session_state
    if state.get(PREFIX+"restore_attempted") or state.get(PREFIX+"dirty"):
        return
    state[PREFIX+"restore_attempted"]=True
    try:
        store=_store(context)
        if store is None:
            state[PREFIX+"restore_feedback"]=(context,"unauthorized")
            return
        loaded=store.load()
        records,selected=decode_archive(loaded[0],base_ids) if loaded else ([],None)
        _set_archive(state,records,selected)
        state[PREFIX+"generation"]=loaded[1] if loaded else None
        state[PREFIX+"loaded"]=True
        state[PREFIX+"dirty"]=False
        state.pop(PREFIX+"restore_feedback",None)
        if records and selected is None:
            state[PREFIX+"notice"]="Selecione uma janela para os registros recuperados."
    except (StorageConflict,StorageUnavailable,ValueError,KeyError,TypeError):
        state[PREFIX+"restore_feedback"]=(context,"unavailable")
        state[PREFIX+"notice"]="Recuperação privada indisponível; tente carregar na seção Moradia."


def _invalidate_adopted(state,observation_ids=None):
    from rec08_economic_comparison_ui import clear_market_adoptions
    if clear_market_adoptions(state,observation_ids=observation_ids):
        state[PREFIX+"notice"]="Referências alteradas; confirme novamente no comparador."


def _set_records(records):
    state=st.session_state
    _set_archive(state,records,state.get(PREFIX+"window"))


def _persistence(context,base_ids):
    state=st.session_state
    ns=PREFIX+sha256(repr(context).encode()).hexdigest()[:16]+"_"
    with st.expander("Salvar ou recuperar pesquisa privada"):
        st.caption("Registros ficam nesta sessão até salvar na nuvem privada ou baixar o arquivo. Não são publicados no GitHub.")
        store=_store(context)
        if store is None:
            st.info("Armazenamento privado indisponível para esta conta/plano. Baixe uma cópia antes de sair.")
        else:
            if st.button("Carregar da nuvem privada",key=ns+"load",
                         disabled=bool(state.get(PREFIX+"dirty"))):
                try:
                    loaded=store.load()
                    records,selected=decode_archive(loaded[0],base_ids) if loaded else ([],None)
                    generation=loaded[1] if loaded else None
                    _set_archive(state,records,selected)
                    state[PREFIX+"generation"]=generation
                    state[PREFIX+"loaded"]=True
                    state[PREFIX+"dirty"]=False
                    state.pop(PREFIX+"restore_feedback",None)
                    st.rerun()
                except (StorageConflict,StorageUnavailable,ValueError,KeyError,TypeError):
                    st.error("Não foi possível carregar a pesquisa privada. A sessão foi preservada.")
            if not state.get(PREFIX+"loaded"):
                st.caption("Carregue primeiro para obter a versão atual antes de salvar. Se já editou, exporte e descarte a sessão para reconciliar.")
            if st.button("Salvar pesquisa na nuvem privada",key=ns+"save",
                         disabled=not state.get(PREFIX+"loaded",False)):
                try:
                    generation=store.save(encode(state.get(PREFIX+"records",[]),base_ids,state.get(PREFIX+"window")),
                                          state.get(PREFIX+"generation"))
                    state[PREFIX+"generation"]=generation
                    state[PREFIX+"dirty"]=False
                    st.success("Pesquisa privada salva.")
                except (StorageConflict,StorageUnavailable,ValueError):
                    st.error("Gravação não confirmada. Exporte a sessão e reconcilie a versão remota antes de tentar novamente.")
        records=state.get(PREFIX+"records",[])
        st.download_button("Baixar pesquisa privada (JSON)",encode(records,base_ids,state.get(PREFIX+"window")),
                           file_name="housing-research.json",mime="application/json",key=ns+"export")
        upload=st.file_uploader("Importar pesquisa privada (substituição explícita)",type=["json"],max_upload_size=1,help="Arquivo .json exportado por este app (até 300 KB).",key=ns+"upload")
        if upload is not None and st.button("Confirmar substituição pela cópia",key=ns+"import"):
            try:
                records,selected=decode_archive(upload.getvalue(),base_ids)
                _set_archive(state,records,selected)
                st.rerun()
            except (ValueError,KeyError,TypeError,AttributeError):
                st.error("Arquivo inválido. Pesquisa atual preservada.")
        if st.button("Descartar pesquisa da sessão",key=ns+"discard"):
            _set_archive(state,[],None)
            state[PREFIX+"dirty"]=False
            state[PREFIX+"loaded"]=False
            state[PREFIX+"restore_feedback"]=(context,"discarded")
            state[PREFIX+"restore_attempted"]=True
            state.pop(PREFIX+"generation",None)
            st.rerun()


def render_city_housing(city):
    state=st.session_state
    plan=state.get("advisor_plan")
    context=reset_context(state,plan)
    base=city["id"]
    base_ids=_catalog()
    _restore_once(context,base_ids)
    ns=PREFIX+sha256(repr(context).encode()).hexdigest()[:16]+"_"
    rev=str(state.get(PREFIX+"revision",0))
    st.markdown("#### Pesquisa assistida de hospedagem")
    st.caption("Referências privadas de mercado para dois adultos. Não são reservas nem cotações confirmadas da viagem.")
    try:
        trip=housing_window(plan)
    except (ValueError,KeyError,TypeError):
        trip=housing_window()
    st.caption(f'Janela da viagem: {trip["checkin"]} a {trip["checkout"]} · {trip["nights"]} noites.')
    old=state.get(PREFIX+"window") or (trip["checkin"],trip["checkout"])
    with st.form(ns+"window_form_"+rev):
        a,b=st.columns(2)
        start=a.date_input("Entrada da pesquisa (todas as bases)",date.fromisoformat(old[0]),
                           min_value=date(2026,1,1),max_value=date(2028,12,31),key=ns+"start_"+rev)
        end=b.date_input("Saída da pesquisa",date.fromisoformat(old[1]),
                         min_value=date(2026,1,1),max_value=date(2028,12,31),key=ns+"end_"+rev)
        apply=st.form_submit_button("Usar janela de pesquisa")
    if apply:
        try:
            window(start.isoformat(),end.isoformat())
            new=(start.isoformat(),end.isoformat())
            _set_archive(state,state.get(PREFIX+"records",[]),new)
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
    if not state.get(PREFIX+"window") and not state.get(PREFIX+"records"):
        state[PREFIX+"window"]=old
    selected_window=state.get(PREFIX+"window")
    checkin,checkout=selected_window or old
    if selected_window is None:
        st.warning("Escolha explicitamente uma janela para comparar os anúncios recuperados.")
    try:
        nights=window(checkin,checkout)
    except ValueError:
        st.warning("Escolha uma janela válida entre 2026 e 2028.")
        return
    st.caption(f"Recorte de mercado: {checkin} a {checkout} · {nights} noites · 2 adultos. Use as mesmas datas em cada cidade.")
    if (checkin,checkout)!=(trip["checkin"],trip["checkout"]):
        st.info("Período alternativo: diferenças de estação, duração e descontos podem afetar o preço.")
    st.link_button("Abrir busca contextual no Airbnb (conferir datas)",search_url(city["name"],city["country"],checkin,checkout))
    st.link_button("Airbnb — busca manual","https://www.airbnb.com/")
    st.caption("Confira cidade, datas e hóspedes no site. Parâmetros não garantidos; aplique os filtros manualmente: imóvel inteiro, banheiro privativo, Wi-Fi e espaço adequado para dois adultos (pode ser uma mesa compartilhada).")
    records=state.get(PREFIX+"records",[])
    current=[r for r in records if r["base_id"]==base]
    _persistence(context,base_ids)
    if state.get(PREFIX+"notice"):
        st.info(state.pop(PREFIX+"notice"))
    by_id={stable_id(r):r for r in current}
    options=[None,*sorted(by_id)]
    selection=ns+"edit_"+base
    if state.get(selection) not in options:
        state.pop(selection,None)
    edit=st.selectbox("Registrar ou editar anúncio",options,
                      format_func=lambda i:"Novo anúncio" if i is None else by_id[i]["name"]+" · "+by_id[i]["checkin"],
                      key=selection)
    prior=by_id.get(edit,{})
    prefix=ns+base+"_"+str(edit)+"_"+rev+"_"
    if edit is None:
        with st.expander("Importar link de texto copiado (opcional)"):
            pasted=st.text_area("Cole um trecho contendo o link do anúncio",key=prefix+"paste",max_chars=10000)
            if st.button("Extrair link para revisão",key=prefix+"extract"):
                try: state[prefix+"url"]=pasted_listing(pasted)
                except ValueError as exc: st.error(str(exc))
    with st.form(prefix+"form"):
        url=st.text_input("Link individual do anúncio",prior.get("source_url",""),key=prefix+"url")
        name=st.text_input("Nome do imóvel",prior.get("name",""),max_chars=150,key=prefix+"name")
        c,d=st.columns(2)
        cin=c.date_input("Entrada observada",date.fromisoformat(prior.get("checkin",checkin)),key=prefix+"cin")
        cout=d.date_input("Saída observada",date.fromisoformat(prior.get("checkout",checkout)),key=prefix+"cout")
        currencies=["EUR","CHF","BRL","GBP","USD"]
        currency=st.selectbox("Moeda original",currencies,index=currencies.index(prior.get("currency","EUR")),key=prefix+"currency")
        def value_text(k,label):
            return st.text_input(label,str(prior[k]) if prior.get(k) is not None else "",key=prefix+k)
        total=value_text("total","Total da estadia (não diária ou mensalidade)")
        values={}
        def tri(field,label):
            values[field]=st.selectbox(label,list(TRI),index=list(TRI).index(prior.get(field)),
                                        format_func=TRI.__getitem__,key=prefix+field)
        for field,label in {**LABELS,"mandatory_fees_included":"Total inclui todas as taxas e impostos obrigatórios"}.items():
            tri(field,label)
        bases={"unknown":"Não documentado","advertised":"Anunciado","host_confirmed":"Confirmado pelo anfitrião","user_observed":"Observado pelo usuário (não verificação independente)"}
        evidence=st.selectbox("Origem das características",list(bases),index=list(bases).index(prior.get("evidence_basis","unknown")),format_func=bases.__getitem__,key=prefix+"evidence")
        with st.expander("Detalhes opcionais e condições comerciais"):
            checked=st.date_input("Data da consulta",date.fromisoformat(prior["checked_at"]) if prior else date.today(),key=prefix+"checked")
            deposit=value_text("refundable_deposit","Caução reembolsável, separada")
            for field,label in OPTION_LABELS.items(): tri(field,label)
            details={k:value_text(k,label) for k,label in (("size_m2","Área (m²)"),("bedrooms","Quartos"),
                     ("rating","Avaliação (0–5)"),("review_count","Quantidade de avaliações"),("internet_speed_mbps","Velocidade anunciada/medida (Mbps)"),
                     ("cancellation_terms","Condições de cancelamento"),("payment_terms","Pagamento"),("commercial_terms","Outras condições comerciais"))}
            notes=st.text_area("Notas de evidência (sem dados pessoais)",prior.get("notes") or "",max_chars=500,key=prefix+"notes")
        submit=st.form_submit_button("Salvar anúncio nesta sessão")
    if submit:
        try:
            r={"source_url":url,"name":name,"base_id":base,"checkin":cin.isoformat(),
               "checkout":cout.isoformat(),"checked_at":checked.isoformat(),"travelers":2,
               "currency":currency,"total":total,"refundable_deposit":deposit,"notes":notes,
               "evidence_basis":evidence,**details,**values}
            others=[x for x in records if not prior or record_key(x)!=record_key(prior)]
            _set_records(upsert(others,r,base_ids))
            st.rerun()
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            st.error(str(exc))
    if prior and st.button("Excluir anúncio selecionado",key=prefix+"delete"):
        _set_records([x for x in records if record_key(x)!=record_key(prior)])
        st.rerun()
    result=market_projection(records,base_ids,selected_window)[base]
    st.caption(f'{result["counts"]["compatible"]} compatíveis · {result["counts"]["pending"]} pendentes · {result["counts"]["incompatible"]} incompatíveis · {result["other_window_count"]} em outras datas.')
    for r in current:
        c=compatibility(r)
        st.write(r["name"]+" · "+STATUS[c["state"]])
        st.caption("Origem: "+{"unknown":"Não documentada","advertised":"Anúncio","host_confirmed":"Confirmação do anfitrião","user_observed":"Observação do usuário (não independente)"}[r.get("evidence_basis","unknown")])
        st.caption(f'{r["checkin"]} a {r["checkout"]} · {r["currency"]} {r["total"] if r["total"] is not None else "desconhecido"} · consulta {r["checked_at"]}')
        if c["missing"] or c["negative"]:
            st.caption("A confirmar: "+", ".join(LABELS[k] for k in c["missing"])+" · Não atende: "+", ".join(LABELS[k] for k in c["negative"]))
        st.markdown("[Fonte do anúncio]("+r["source_url"]+")")
    if result["range_brl"]:
        lo,hi=result["range_brl"]
        stats=result["total_stats_brl"]
        st.caption("Mediana da amostra: R$ "+format(stats["median"],",.2f")+" · seleção manual, não representativa do mercado.")
        for label,k in (("€/noite","nightly_stats_eur"),("€/30 noites","monthly_stats_eur")):
            v=result[k]
            st.caption(f'{label}: {v["min"]:,.2f} / {v["median"]:,.2f} / {v["max"]:,.2f} (mínimo / mediana / máximo)')
        st.caption(f'Faixa de mercado: R$ {lo:,.2f}–{hi:,.2f} · {len(result["priced"])} amostra(s) comparáveis. Não é custo oficial.')
