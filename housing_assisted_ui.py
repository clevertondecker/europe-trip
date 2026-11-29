"""HOUSING01: private session research, explicit owner-only storage, no scraping."""
from datetime import date
from hashlib import sha256
import streamlit as st

from housing_assisted_model import (
    REQUIRED, LABELS, compatibility, search_url, window, upsert, record_key,
    encode, decode, market_projection,
)
from rec08_economic_comparison_model import housing_window
from base_research_expanded_model import load_research
from private_continuity_store import StorageConflict, StorageUnavailable

PREFIX="housing01_"
OPTION_LABELS={"kitchen":"Cozinha","heating":"Aquecimento","laundry":"Lavanderia",
               "separate_workspace":"Espaço separado (opcional)",
               "internet_verified":"Internet verificada independentemente",
               "workspace_verified":"Espaço verificado independentemente",
               "available_on_dates":"Disponibilidade anunciada nas datas"}
TRI={None:"Desconhecido",True:"Sim",False:"Não"}
STATUS={"compatible":"Compatível declarado","pending":"Pendente","incompatible":"Incompatível"}


def reset_context(state,plan):
    ident=state.get("rec03a_identity")
    plan_id=(plan or {}).get("plan_id")
    context=(ident,plan_id)
    if state.get(PREFIX+"context")!=context:
        for k in list(state):
            if isinstance(k,str) and k.startswith(PREFIX):
                state.pop(k,None)
        state[PREFIX+"context"]=context
    return context


def market_inputs(plan):
    state=st.session_state
    reset_context(state,plan)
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


def _invalidate_adopted(state):
    # References are explicit snapshots. Require reconfirmation after a source change.
    saved=dict(state.get("rec08_hypotheses",{}))
    changed=False
    for base,row in list(saved.items()):
        row=dict(row)
        for field in ("housing","fees","utilities_internet"):
            v=row.get(field)
            if isinstance(v,dict) and str(v.get("assumption","")).startswith("Airbnb:"):
                row.pop(field,None)
                context=state.get("rec08_hypotheses_context")
                if context:
                    state.pop("rec08_"+context+"_"+base+"_"+field,None)
                changed=True
        saved[base]=row
    if changed:
        state["rec08_hypotheses"]=saved
        state[PREFIX+"notice"]="Referências Airbnb adotadas anteriormente foram removidas; confirme novamente no comparador."


def _set_records(records):
    state=st.session_state
    if records!=state.get(PREFIX+"records",[]):
        _invalidate_adopted(state)
        state[PREFIX+"records"]=records
        state[PREFIX+"dirty"]=True


def _persistence(context,base_ids):
    state=st.session_state
    with st.expander("Salvar ou recuperar pesquisa privada"):
        st.caption("Registros ficam nesta sessão até salvar na nuvem privada ou baixar o arquivo. Não são publicados no GitHub.")
        store=_store(context)
        if store is None:
            st.info("Armazenamento privado indisponível para esta conta/plano. Baixe uma cópia antes de sair.")
        else:
            if st.button("Carregar da nuvem privada",key=PREFIX+"load",
                         disabled=bool(state.get(PREFIX+"dirty"))):
                try:
                    loaded=store.load()
                    records,generation=(decode(loaded[0],base_ids),loaded[1]) if loaded else ([],None)
                    _set_records(records)
                    state[PREFIX+"generation"]=generation
                    state[PREFIX+"loaded"]=True
                    state[PREFIX+"dirty"]=False
                    st.rerun()
                except (StorageConflict,StorageUnavailable,ValueError,KeyError,TypeError):
                    st.error("Não foi possível carregar a pesquisa privada. A sessão foi preservada.")
            if not state.get(PREFIX+"loaded"):
                st.caption("Carregue primeiro para obter a versão atual antes de salvar. Se já editou, exporte e descarte a sessão para reconciliar.")
            if st.button("Salvar pesquisa na nuvem privada",key=PREFIX+"save",
                         disabled=not state.get(PREFIX+"loaded",False)):
                try:
                    generation=store.save(encode(state.get(PREFIX+"records",[]),base_ids),
                                          state.get(PREFIX+"generation"))
                    state[PREFIX+"generation"]=generation
                    state[PREFIX+"dirty"]=False
                    st.success("Pesquisa privada salva.")
                except (StorageConflict,StorageUnavailable,ValueError):
                    st.error("Gravação não confirmada. Exporte a sessão e reconcilie a versão remota antes de tentar novamente.")
        records=state.get(PREFIX+"records",[])
        st.download_button("Baixar pesquisa privada (JSON)",encode(records,base_ids),
                           file_name="housing-research.json",mime="application/json",key=PREFIX+"export")
        upload=st.file_uploader("Importar pesquisa privada (substituição explícita)",type=["json"],key=PREFIX+"upload")
        if upload is not None and st.button("Confirmar substituição pela cópia",key=PREFIX+"import"):
            try:
                _set_records(decode(upload.getvalue(),base_ids))
                st.rerun()
            except (ValueError,KeyError,TypeError,AttributeError):
                st.error("Arquivo inválido. Pesquisa atual preservada.")
        if st.button("Descartar pesquisa da sessão",key=PREFIX+"discard"):
            _set_records([])
            state[PREFIX+"dirty"]=False
            state[PREFIX+"loaded"]=False
            state.pop(PREFIX+"generation",None)
            st.rerun()


def render_city_housing(city):
    state=st.session_state
    plan=state.get("advisor_plan")
    context=reset_context(state,plan)
    base=city["id"]
    base_ids=_catalog()
    st.markdown("#### Pesquisa assistida de hospedagem")
    st.caption("Referências privadas de mercado para dois adultos. Não são reservas nem cotações confirmadas da viagem.")
    try:
        trip=housing_window(plan)
    except (ValueError,KeyError,TypeError):
        trip=housing_window()
    st.caption(f'Janela da viagem: {trip["checkin"]} a {trip["checkout"]} · {trip["nights"]} noites.')
    old=state.get(PREFIX+"window",(trip["checkin"],trip["checkout"]))
    with st.form(PREFIX+"window_form"):
        a,b=st.columns(2)
        start=a.date_input("Entrada da pesquisa (todas as bases)",date.fromisoformat(old[0]),
                           min_value=date(2026,1,1),max_value=date(2028,12,31))
        end=b.date_input("Saída da pesquisa",date.fromisoformat(old[1]),
                         min_value=date(2026,1,1),max_value=date(2028,12,31))
        apply=st.form_submit_button("Usar janela de pesquisa")
    if apply:
        try:
            window(start.isoformat(),end.isoformat())
            new=(start.isoformat(),end.isoformat())
            if new!=old:
                _invalidate_adopted(state)
            state[PREFIX+"window"]=new
        except ValueError as exc:
            st.error(str(exc))
    if PREFIX+"window" not in state:
        state[PREFIX+"window"]=old
    checkin,checkout=state[PREFIX+"window"]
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
    options=[None,*range(len(current))]
    if state.get(PREFIX+"edit_"+base) not in options:
        state.pop(PREFIX+"edit_"+base,None)
    edit=st.selectbox("Registrar ou editar anúncio",options,
                      format_func=lambda i:"Novo anúncio" if i is None else current[i]["name"]+" · "+current[i]["checkin"],
                      key=PREFIX+"edit_"+base)
    prior=current[edit] if edit is not None else {}
    with st.form(PREFIX+"form_"+base+"_"+str(edit)):
        url=st.text_input("Link individual do anúncio",prior.get("source_url",""))
        name=st.text_input("Nome do imóvel",prior.get("name",""),max_chars=150)
        st.caption("O preço deve corresponder à janela registrada, e não a diária ou mensalidade.")
        c,d=st.columns(2)
        cin=c.date_input("Entrada observada",date.fromisoformat(prior.get("checkin",checkin)))
        cout=d.date_input("Saída observada",date.fromisoformat(prior.get("checkout",checkout)))
        checked=st.date_input("Data da consulta",date.fromisoformat(prior["checked_at"]) if prior else date.today())
        currencies=["EUR","CHF","BRL","GBP","USD"]
        currency=st.selectbox("Moeda original",currencies,index=currencies.index(prior.get("currency","EUR")))
        total=st.text_input("Total da estadia (vazio se desconhecido)",str(prior["total"]) if prior.get("total") is not None else "")
        deposit=st.text_input("Caução reembolsável, separada (opcional)",str(prior["refundable_deposit"]) if prior.get("refundable_deposit") is not None else "")
        values={}
        for field,label in {**LABELS,"mandatory_fees_included":"Total inclui todas as taxas e impostos obrigatórios",**OPTION_LABELS}.items():
            values[field]=st.selectbox(label,list(TRI),index=list(TRI).index(prior.get(field)),format_func=TRI.__getitem__)
        notes=st.text_area("Notas e evidência das condições (sem dados pessoais)",prior.get("notes") or "",max_chars=500)
        submit=st.form_submit_button("Salvar anúncio nesta sessão")
    if submit:
        try:
            r={"source_url":url,"name":name,"base_id":base,"checkin":cin.isoformat(),
               "checkout":cout.isoformat(),"checked_at":checked.isoformat(),"travelers":2,
               "currency":currency,"total":total,"refundable_deposit":deposit,"notes":notes,**values}
            # Editing a key may move to another window; never replace another record.
            others=[x for x in records if not prior or record_key(x)!=record_key(prior)]
            _set_records(upsert(others,r,base_ids))
            st.rerun()
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            st.error(str(exc))
    if prior and st.button("Excluir anúncio selecionado",key=PREFIX+"delete_"+base):
        _set_records([x for x in records if record_key(x)!=record_key(prior)])
        st.rerun()
    result=market_projection(records,base_ids,(checkin,checkout))[base]
    st.caption(f'{result["counts"]["compatible"]} compatíveis · {result["counts"]["pending"]} pendentes · {result["counts"]["incompatible"]} incompatíveis · {result["other_window_count"]} em outras datas.')
    for r in current:
        c=compatibility(r)
        st.write(r["name"]+" · "+STATUS[c["state"]])
        st.caption(f'{r["checkin"]} a {r["checkout"]} · {r["currency"]} {r["total"] if r["total"] is not None else "desconhecido"} · consulta {r["checked_at"]}')
        if c["missing"] or c["negative"]:
            st.caption("A confirmar: "+", ".join(LABELS[k] for k in c["missing"])+" · Não atende: "+", ".join(LABELS[k] for k in c["negative"]))
        st.markdown("[Fonte do anúncio]("+r["source_url"]+")")
    if result["range_brl"]:
        lo,hi=result["range_brl"]
        st.caption(f'Faixa de mercado: R$ {lo:,.2f}–{hi:,.2f} · {len(result["priced"])} amostra(s) comparáveis. Não é custo oficial.')
