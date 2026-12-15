"""ITA03 research and explicit input preparation inside the existing FIN03B editor."""
from datetime import timedelta
from hashlib import sha256
import json
import streamlit as st
from evidence_validation import parse_iso_date
from formatting import eur, brl
from italy_housing_model import (load_italy_housing, stay_reference, prepare_fin03b_inputs,
                                compare_fin03b_hypotheses, global_duration_rows, exit_comparison, FOOD_FIELDS,
                                evidence_coverage, comparison_calendar_conflicts, dated_stay_references)

LABELS={"published_2027_season":"Temporada 2027 publicada","historical_september":"Histórico setembro 2026",
        "seasonal_undated":"Sazonal sem ano","generic_undated":"Genérico sem datas",
        "old_historical":"Histórico antigo — contexto","candidate_only":"Sem preço"}
FOOD_LABELS=dict(zip(FOOD_FIELDS,("Café da manhã","Almoço","Jantar","Cafés, lanches e bebidas")))


BREAKFAST_LABELS = {"included": "Incluído", "extra": "Pago à parte", "unknown": "Não confirmado"}


def comparison_stay_window(plan, distribution, city):
    """Same sequential nights as the editor; alternative cities have no dates."""
    start = parse_iso_date(plan["departure_date"])
    for slot, loc in (("rome", "rome"), ("coast", distribution["coast_base_proposed"]), ("naples", "naples")):
        nights = distribution[slot + "_nights"]
        if nights and city == loc:
            return nights, start.isoformat()
        start += timedelta(days=nights)
    return (max(1, distribution["naples_nights"]) if city == "naples"
            else distribution["coast_nights"]), None


def reference_context(prop, offer, ref, checkin):
    """Translate existing producer flags; no new eligibility policy."""
    labels = []
    if offer["nightly_eur_min"] is None and offer["nightly_eur_max"] is None:
        labels.append("Sem preço")
    if ref["extrapolated"]:
        labels.append("Extrapolada — apenas contexto")
    elif ref["date_match"] is False:
        labels.append("Datas incompatíveis")
    elif ref["eligible_reference"] and ref["date_match"] is True:
        labels.append("Compatível com período e noites")
    elif not ref["eligible_reference"]:
        labels.append("Contextual — requisitos não demonstrados")
    elif not checkin:
        labels.append("Sem datas definidas")
    else:
        labels.append("Compatibilidade temporal não confirmada")
    if offer["status"] in ("historical_september", "old_historical"):
        labels.append("Histórica")
    if prop["private_bath"] is not True:
        labels.append("Banheiro privativo: " + ("não" if prop["private_bath"] is False else "a confirmar"))
    if offer["min_nights"] is not None and ref["nights"] < offer["min_nights"]:
        labels.append("Mínimo de noites não atendido")
    if ref["observed_nights"] is not None:
        labels.append(f"{ref['observed_nights']} noites observadas")
    return " · ".join(labels)


def reference_price_label(low, high):
    if low is None and high is None:
        return "Sem preço"
    if low is None:
        return "Até " + eur(high, missing="—")
    if high is None:
        return "A partir de " + eur(low, missing="—")
    if low == high:
        return eur(low, missing="—")
    return eur(low, missing="—") + " a " + eur(high, missing="—")


def render_housing_inputs(plan,distribution,key,fields,*,simulation_only=False):
    """Copy manually confirmed assumptions into FIN03B before its widgets render."""
    # Research selections are drafts; only an explicitly copied draft can affect FIN03B.
    copied_key=key+"ita03_copied_scope"
    draft_key=key+"ita03_housing_draft"
    saved=st.session_state.get(draft_key,{})
    rendered={}
    def tracked(widget,*args,**kwargs):
        name=kwargs["key"]
        if name not in st.session_state and name in saved:
            st.session_state[name]=saved[name]
        result=widget(*args,**kwargs)
        rendered[name]=result
        st.session_state[draft_key]=dict(rendered)
        return result

    def tracked_choice(label, labels, name, default):
        """Use displayed strings as widget values, canonical IDs in the draft.

        Programmatic prefills and ordinary selections must share the same
        serialization contract. Migrate legacy ID-valued widget state before
        mounting; never substitute a stale hotel from another city.
        """
        # Disambiguate identical display labels without changing their IDs.
        counts={}
        for caption in labels.values():
            counts[caption]=counts.get(caption,0)+1
        display={ident:(caption if counts[caption]==1 else f"{caption} · {ident}")
                 for ident,caption in labels.items()}
        inverse={caption:ident for ident,caption in display.items()}
        current=st.session_state.get(name)
        if current in display:
            # Explicit preparation or an old ID-valued widget.
            st.session_state[name]=display[current]
        elif current not in inverse:
            previous=saved.get(name,default)
            if previous in inverse:
                previous=inverse[previous]
            st.session_state[name]=display[previous if previous in display else default]
        result=st.selectbox(label,list(display.values()),key=name)
        ident=inverse[result]
        rendered[name]=ident
        st.session_state[draft_key]=dict(rendered)
        return ident

    with st.expander("Comparar hospedagens e personalizar custos"):
        try:
            data=load_italy_housing()
        except (ValueError,KeyError,OSError,TypeError) as exc:
            st.warning("Pesquisa de hospedagem indisponível: "+str(exc))
            # Manual FIN03B remains usable; a previously copied draft must be explicitly released.
            if st.session_state.get(copied_key):
                for name in list(st.session_state.keys()):
                    if isinstance(name,str) and name.startswith("fin03b_apply_"):
                        st.session_state.pop(name,None)
                st.session_state["fin03b_revoke_core_approval"]=True
                if not st.button("Manter valores manuais anteriores",key=key+"ita03_release_unavailable"):
                    return True
                st.session_state.pop(copied_key,None)
            return False
        st.caption("Referências de preço, não reservas. Confirme tarifas e taxas para 2027. "
                   "Compare conforto, inclusões e condições.")
        props=data["properties"]
        coast=distribution["coast_base_proposed"]
        # Prefill the existing ITA03 draft, never the official budget. Only the
        # compatible Rome/Maiori example has a researched transfer and room pair.
        if coast=="maiori" and not distribution["naples_nights"]:
            st.caption("Exemplo de valores para Roma e Maiori. Não altera o orçamento; taxas e café ainda precisam de confirmação.")
            if st.button("Preencher exemplo Roma + Maiori",key=key+"fin06c3_prepare_rooms"):
                offers={o["id"]:o for p in props for o in p["offers"]}
                for slot,ident,price_field in (("rome","optimus_bb_double","nightly_eur_max"),("coast","pensione_reale_double","nightly_eur_min")):
                    st.session_state[key+"ita03_offer_"+slot]=ident
                    sub=key+"ita03_"+slot+"_"+ident
                    st.session_state[sub+"_room"]=float(offers[ident][price_field])
                    st.session_state[sub+"_fees"]=None
                    st.session_state[sub+"_breakfast"]=False
                    st.session_state[sub+"_count"]=0
                st.session_state[key+"ita03_food_profile"]="balanced"
                selected_profile=next(p for p in data["food_profiles"] if p["id"]=="balanced")
                for field in FOOD_FIELDS:
                    st.session_state[key+"ita03_balanced_"+field]=float(selected_profile[field])
                from financial_quote_handoff import revoke_italy_approval
                revoke_italy_approval(st.session_state)
                st.info("Exemplo preenchido. Confirme taxas e cafés antes de enviar os valores para revisão do orçamento.")
        active_cities=[loc for slot,loc in (("rome","rome"),("coast",coast),("naples","naples"))
                       if distribution[slot+"_nights"]]
        city_options=list(dict.fromkeys(active_cities+["rome","maiori","minori","amalfi","salerno","positano","naples"]))
        def city_label(loc):
            name={"rome":"Roma","naples":"Nápoles"}.get(loc,loc.title())
            return name+(" · no roteiro" if loc in active_cities else " · alternativa")
        st.caption("Cidades do roteiro: "+", ".join(city_label(loc).split(" · ")[0] for loc in active_cities)+".")
        city=st.selectbox("Cidade para comparar hospedagens",city_options,
                          index=city_options.index(coast),
                          format_func=city_label,key=key+"ita03_city")
        nights, comparison_checkin = comparison_stay_window(plan, distribution, city)
        if comparison_checkin:
            checkout = parse_iso_date(comparison_checkin) + timedelta(days=nights)
            st.caption("Estadia planejada: "+parse_iso_date(comparison_checkin).strftime("%d/%m/%Y")+" a "+checkout.strftime("%d/%m/%Y")+".")
        else:
            st.caption("Cidade alternativa, sem datas definidas. Duração hipotética apenas para comparação.")
        with st.expander("Qualidade e cobertura das referências"):
            st.dataframe(evidence_coverage(data,nights),hide_index=True,width="stretch")
            st.caption("Propriedades independentes, por duração pesquisada; categorias do mesmo imóvel não aumentam a cobertura. Não é ranking nem cotação.")
        dated = dated_stay_references(data,city,comparison_checkin,nights)
        if dated:
            st.markdown("**Totais publicados para estas datas · casal**")
            st.caption("Referências de busca Booking; encargos agregados publicados incluídos. "
                       "Café, condições de reserva e preço final pendentes. Não são diárias, "
                       "não entram na hipótese automática e não devem ser somadas às referências abaixo.")
            st.dataframe([{"Hospedagem":r["name"],"Categoria":r["category"],"Quarto":r["room"],
                           "Hospedagem (EUR)":eur(r["lodging"],missing="A confirmar"),
                           "Encargos publicados (EUR)":eur(r["published_taxes_and_fees"],missing="A confirmar"),
                           "Total publicado (EUR)":eur(r["amount"],missing="A confirmar"),
                           "Banheiro privativo":"Anunciado" if r["private_bath"] is True else "A confirmar",
                           "Localização":r["region"],"Fonte":r["source_url"]} for r in dated],
                         hide_index=True,width="stretch",column_config={"Fonte":st.column_config.LinkColumn("Fonte")})
        candidates=[(p,o) for p in props if p["city"]==city for o in p["offers"]
                    if o["status"]!="dated_stay_context"]
        lookup={o["id"]:(p,o) for p,o in candidates}
        st.markdown("**Referências disponíveis · "+str(nights)+" noite(s)**")
        overview=[]
        references={}
        for p,o in candidates:
            reference=stay_reference(p,o,nights,checkin=comparison_checkin)
            references[o["id"]]=reference
            low,high=reference["room_reference_range_eur"]
            context=reference_context(p,o,reference,comparison_checkin)
            overview.append({"Hospedagem":p["name"]+" · "+o["room"],
                             "Diária do casal":reference_price_label(o["nightly_eur_min"],o["nightly_eur_max"]),
                             "Estadia indicativa (sem taxas)":reference_price_label(low,high),
                             "Contexto":context,
                             "Café":BREAKFAST_LABELS[o["breakfast"]],
                             "Localização":p["region"],
                             "Taxa turística (referência)":eur(reference["tax_reference_eur"],missing="A confirmar"),
                             "Período":LABELS[o["status"]]})
        if overview:
            st.dataframe(overview,hide_index=True,width="stretch")
            st.caption("Estadia = diária × noites, sem taxas. Valores históricos, contextuais ou extrapolados não equivalem a uma cotação da estadia.")
        else:
            st.caption("Ainda não há referências para esta cidade.")
        options=st.multiselect("Selecionar hospedagens para ver condições (até 4)",list(lookup),max_selections=4,placeholder="Escolha hospedagens",
            format_func=lambda x:lookup[x][0]["name"]+" · "+lookup[x][1]["room"],key=key+"ita03_compare_"+city)
        for ident in options:
            p,o=lookup[ident]
            ref=references[ident]
            with st.expander(p["name"]+" · "+o["room"]+" — condições"):
                st.caption(reference_context(p,o,ref,comparison_checkin))
                st.markdown("[Consultar fonte]("+o.get("source_url",p["source_url"])+")")
                st.caption(p["region"]+" · "+o["period"]+" · "+", ".join(p["features"])+" · "+o["conditions"])
                st.caption("Banheiro privativo: "+{True:"Informado",False:"Não",None:"A confirmar"}[p["private_bath"]]
                           +" · Café: "+BREAKFAST_LABELS[o["breakfast"]])
                if o["tax"]:
                    st.markdown("[Fonte da taxa]("+o["tax"]["source_url"]+") · "+o["tax"]["status"])
                st.caption("Taxa turística de referência: "+eur(ref["tax_reference_eur"],missing="A confirmar"))
                st.caption("Consulta "+p["checked_at"]+" · Cancelamento: "+(o["cancellation"] or "não verificado"))
                st.caption("Suplementos obrigatórios documentados: "+(", ".join(k+" "+eur(v,missing="desconhecido") for k,v in ref["mandatory_fees"].items()) or "Não documentados"))
                st.caption(p["notes"])
        if len(options)==2:
            a,b=[lookup[i][1] for i in options]
            if all(o["nightly_eur_min"] is not None and o["nightly_eur_min"]==o["nightly_eur_max"] for o in (a,b)):
                st.caption("Diferença aritmética da diária × noites (segunda menos primeira): "+eur((b["nightly_eur_min"]-a["nightly_eur_min"])*nights,missing="Desconhecido")+". Sem taxas; não equivale a cotação comparável se os períodos diferirem.")
        st.markdown("**Personalizar os custos do roteiro**")
        st.caption("Informe a diária do casal e as taxas da estadia. "
                   "Os valores só serão enviados para revisão quando você confirmar abaixo.")
        stays={}
        selected_offers={}
        checkin=parse_iso_date(plan["departure_date"])
        for slot,loc in (("rome","rome"),("coast",coast),("naples","naples")):
            n=distribution[slot+"_nights"]
            if not n:
                continue
            st.write({"rome":"Roma","coast":coast.title(),"naples":"Nápoles"}[slot]+f" · {n} noites")
            choices={o["id"]:(p,o) for p in props if p["city"]==loc for o in p["offers"]
                     if o["status"]!="dated_stay_context"}
            labels={"manual":"Outra hospedagem / manual",**{
                ident:p["name"]+" · "+o["room"] for ident,(p,o) in choices.items()}}
            chosen=tracked_choice("Referência ou hotel manual",labels,key+"ita03_offer_"+slot,"manual")
            selected_offers[slot]=chosen
            sub=key+"ita03_"+slot+"_"+chosen
            if chosen!="manual":
                p,o=choices[chosen]
                ref=stay_reference(p,o,n,checkin=checkin.isoformat())
                st.caption(reference_context(p,o,ref,checkin.isoformat())+" · "+LABELS[o["status"]]+" · "+o["period"]+" · diária "+
                           eur(o["nightly_eur_min"],missing="Desconhecida")+" a "+
                           eur(o["nightly_eur_max"],missing="Desconhecida")+" · taxa "+
                           eur(ref["tax_reference_eur"],missing="Desconhecida"))
                st.markdown("[Condições e fonte]("+o.get("source_url",p["source_url"])+")")
                if ref["extrapolated"]:
                    st.warning("Extrapolação fora das noites observadas; não usar como evidência equivalente.")
                if not ref["eligible_reference"]:
                    st.warning("Referência apenas contextual ou requisito não verificado; não é preço elegível para estas datas.")
            if chosen!="manual" and o["nightly_eur_max"] is not None and o["status"] not in {"old_historical","candidate_only"}:
                if st.button("Preencher diária anunciada como hipótese",key=sub+"_reference_room"):
                    st.session_state[sub+"_room"]=float(o["nightly_eur_max"])
                    st.session_state[sub+"_fees"]=None
                    st.session_state[sub+"_breakfast"]=False
                    st.session_state[sub+"_count"]=0
                    from financial_quote_handoff import revoke_italy_approval
                    revoke_italy_approval(st.session_state)
            room=tracked(st.number_input,"Diária do casal (€)",min_value=0.,max_value=10000.,value=None,step=5.,key=sub+"_room")
            fees=tracked(st.number_input,"Total de taxas e suplementos da estadia (€)",min_value=0.,max_value=10000.,value=None,step=5.,key=sub+"_fees")
            included=tracked(st.checkbox,"Confirmei café da manhã incluído nesta hipótese",key=sub+"_breakfast")
            count=tracked(st.number_input,"Cafés do casal já incluídos",min_value=0,max_value=n,value=0,step=1,key=sub+"_count",disabled=not included) if included else 0
            stays[slot]={"city":loc,"nightly_eur":room,"mandatory_fees_eur":fees,
                         "breakfast_included":included,"breakfasts_covered":count}
            checkin+=timedelta(days=n)
        profiles={p["id"]:p for p in data["food_profiles"]}
        profile=tracked_choice("Perfil de alimentação",{ident:p["label"] for ident,p in profiles.items()},
                               key+"ita03_food_profile","balanced")
        food={f:tracked(st.number_input,FOOD_LABELS[f]+" (€ casal/dia)",min_value=0.,max_value=1000.,
                  value=float(profiles[profile][f]),step=1.,key=key+"ita03_"+profile+"_"+f) for f in FOOD_FIELDS}
        with st.expander("Referências de gastronomia e lazer"):
            for item in data["food_evidence"]:
                st.markdown("**"+item["name"]+"** · "+item["city"].title()+" · [fonte]("+item["source_url"]+")")
                units={"person_dish":"por prato/pessoa","person_drink":"por bebida/pessoa","person_meal":"por menu/pessoa","person_cover":"por pessoa (coperto)","shared_bottle":"por garrafa"}
                st.caption(" · ".join(x["name"]+" "+eur(x["eur"],missing="Desconhecido")+" "+units[x["unit"]] for x in item["items"])+". "+item["note"])
            for item in data.get("leisure_evidence",[]):
                st.markdown("**"+item["name"]+"** · "+eur(item["eur"],missing="Desconhecido")+" · "+item["unit"]+" · [fonte]("+item["source_url"]+")")
                st.caption(item["period"]+" · "+item["note"])
            st.caption("Jantar especial substitui a refeição já provisionada; contabilize apenas a diferença. Praia e barco são opcionais.")
        for transport in data.get("local_transport_evidence",[]):
            st.markdown("**"+transport["name"]+"** · "+eur(transport["amount_eur"],missing="Desconhecido")+" por pessoa · [fonte]("+transport["source_url"]+")")
            st.caption(transport["period"]+" · "+transport["conditions"])
        for transfer in data.get("transfer_references",[]):
            if coast in transfer["base_ids"]:
                st.markdown("**Transfer de referência:** "+transfer["name"]+" · "+eur(transfer["eur_per_vehicle"],missing="Desconhecido")+" ([fonte]("+transfer["source_url"]+"))")
                st.caption(transfer["conditions"]+" Não incluído automaticamente; evitar duplicação com bilhetes ou Passagens.")
        selected_evidence=[p for p in props if any(o["id"] in selected_offers.values() for o in p["offers"])]
        fingerprint=sha256(json.dumps([distribution,selected_offers,selected_evidence,stays,food],sort_keys=True,
                                      ensure_ascii=False).encode()).hexdigest()
        dirty=bool(st.session_state.get(copied_key) and st.session_state[copied_key]!=fingerprint)
        if dirty:
            st.warning("As referências ou valores mudaram. Envie novamente para revisão ou mantenha os valores manuais anteriores. A confirmação anterior não vale para os novos valores.")
            for name in list(st.session_state.keys()):
                if isinstance(name,str) and name.startswith("fin03b_apply_"):
                    st.session_state.pop(name,None)
            st.session_state["fin03b_revoke_core_approval"]=True
            if st.button("Manter valores manuais anteriores",key=key+"ita03_keep_manual"):
                st.session_state.pop(copied_key,None)
                dirty=False
        if coast=="maiori" and not distribution["naples_nights"] and "extra_local_transport" in fields:
            bit=next((p for p in data.get("local_transport_evidence",[]) if p["id"]=="rome_bit"),None)
            transfer=next((p for p in data.get("transfer_references",[]) if p["name"].startswith("DT Service — Maiori")),None)
            if bit and transfer:
                local=4*distribution["rome_nights"]*bit["amount_eur"]+transfer["eur_per_vehicle"]
                st.caption("Hipótese: 2 BIT por pessoa/noite de Roma + transfer Maiori–NAP uma vez, "+eur(local,missing="—")+". Não inclui bilhetes já selecionados, outros deslocamentos ou malas adicionais.")
                if st.button("Preparar transporte complementar na Itália (não em Passagens)",key=key+"fin06c3_copy_transport"):
                    st.session_state[key+"extra_local_transport"]=float(local)
                    st.session_state[key+"remaining_allowance"]=None
                    from financial_quote_handoff import revoke_italy_approval
                    revoke_italy_approval(st.session_state)
                    st.info("Transporte preenchido para revisão. Confira os demais trechos e não inclua este transfer em Passagens.")
        try:
            values=prepare_fin03b_inputs(distribution,stays,food,
                breakfasts_covered=sum(s["breakfasts_covered"] for s in stays.values()),
                simulation_only=simulation_only)
        except ValueError as exc:
            st.warning(str(exc))
            return dirty
        if st.button("Revisar estes custos no orçamento",key=key+"ita03_copy"):
            for field in fields:
                if field in values and field not in {"extra_local_transport","additional_admissions"}:
                    st.session_state[key+field]=values[field]
            for name in list(st.session_state.keys()):
                if isinstance(name,str) and name.startswith("fin03b_apply_"):
                    st.session_state.pop(name,None)
            st.session_state["fin03b_revoke_core_approval"]=True
            st.session_state[copied_key]=fingerprint
            dirty=False
            st.success("Valores enviados para revisão. Confira transporte, taxas e despesas restantes antes de aplicar à simulação.")
        return dirty


def render_comparison_airports(payload,allocations,key):
    """One attribution per documented airport leg for both comparison panels."""
    from italy_honeymoon_model import AIRPORT_TICKET_IDS
    shared=dict(allocations)
    if not any(st.session_state.get(key+suffix) for suffix in ("ita03_compare_bases","ita03_duration")):
        return shared
    st.caption("Traslados de aeroporto: a mesma atribuição vale para todas as alternativas em que o trecho aparece. "
               "A verba de Passagens permanece fixa.")
    duration_open=st.session_state.get(key+"ita03_duration",False)
    for ref in payload["prices"]:
        aid=ref["id"]
        if aid not in AIRPORT_TICKET_IDS:
            continue
        if aid in allocations:
            if allocations[aid] is None:
                st.caption("Defina a atribuição de "+ref["name"]+" na seção de custos acima.")
            continue
        if aid=="naples_alibus" and not duration_open:
            # A base comparison never introduces a new Naples overnight.
            continue
        shared[aid]=st.radio(ref["name"]+" · atribuição comum às comparações",("italy","airfare"),
            index=None,format_func=lambda x:"Itália" if x=="italy" else "Passagens",
            key=key+"ita03_shared_airport_"+aid)
    return shared


def render_base_comparison(payload,variant,distribution,values,remaining,allocations,visits,fx,key):
    """Same duration and activities; every alternative declares its own local costs.

    Never transfer alternative estimates to the current plan or adopt them here.
    The main FIN03B editor remains the only adoption path.
    """
    if not st.checkbox("Comparar as quatro bases com a mesma duração e visitas",key=key+"ita03_compare_bases"):
        return
    from italy_honeymoon_model import flexible_proposal_snapshot, ticket_sample, AIRPORT_TICKET_IDS
    st.caption("Roma e Nápoles são comuns. Reconcilie os ingressos adicionais uma vez para a mesma cesta de visitas, "
               "e informe transporte complementar e provisão de cada base, inclusive a atual. "
               "Mantenha o mesmo perfil de consumo e ajuste apenas cafés incluídos; não compare experiências diferentes. "
               "Bilhetes documentados podem ter coberturas diferentes; nenhum preço ausente vale zero.")
    names={p["id"]:p["name"] for p in payload["itinerary_places"]}
    st.caption("Visitas mantidas: "+(", ".join(names.get(v["destination_id"],v["destination_id"])
                    for v in visits) or "Nenhuma visita selecionada no roteiro")+
               ". Não são acrescentados passeios automaticamente.")
    common_admissions=st.number_input("Ingressos adicionais comuns à cesta recalculada (€ casal)",
        min_value=0.,max_value=100000.,value=None,step=10.,placeholder="Desconhecido",key=key+"ita03_base_admissions")
    reuse=st.checkbox("Reutilizar hospedagem e alimentação da hipótese atual, se equivalentes",
                      key=key+"ita03_base_reuse")
    variants=[]
    for base in payload["coast_bases"]:
        ident=base["id"]
        snapshot=flexible_proposal_snapshot(payload,variant,rome_nights=distribution["rome_nights"],
            coast_nights=distribution["coast_nights"],naples_nights=distribution["naples_nights"],coast_base=ident,reset_editorial=True)
        sample=ticket_sample(payload,variant,snapshot=snapshot,visits=visits)
        airport_ids={row["id"] for row in sample["items"]}&AIRPORT_TICKET_IDS
        scope={k:allocations.get(k) for k in airport_ids}
        current=ident==distribution["coast_base_proposed"]
        inputs={k:values.get(k) for k in ("rome_hotel_night","naples_hotel_night")}
        inputs["additional_admissions"]=common_admissions
        st.markdown("**"+base["label"]+(" (atual)" if current else "")+"**")
        st.caption("Bilhetes recalculados: "+", ".join(row["name"]+" "+eur(row["couple_sample_eur"],missing="Desconhecido")
                   for row in sample["items"])+". Informe somente despesas fora desta cesta.")
        sub=key+"ita03_alt_"+ident
        for field,label in (("coast_hotel_night","Diária média da costa com taxas (€ casal)"),
                            ("extra_local_transport","Transportes não cobertos pelos bilhetes (€ casal)"),
                            ("food_couple_per_day","Alimentação líquida de cafés incluídos (€ casal/dia)")):
            if reuse and current and field in {"coast_hotel_night","food_couple_per_day"}:
                inputs[field]=values.get(field)
                st.caption(label+": "+eur(inputs[field],missing="Desconhecido")+" · reutilizado explicitamente")
            else:
                inputs[field]=st.number_input(label,min_value=0.,max_value=100000.,value=None,
                    step=10.,placeholder="Desconhecido",key=sub+"_"+field)
        provision=st.number_input("Provisão complementar própria (€ casal)",min_value=0.,
            max_value=100000.,value=None,step=10.,placeholder="Desconhecido",key=sub+"_remaining")
        variants.append({"label":base["label"]+(" (atual)" if current else ""),
                         "snapshot":snapshot,"values":inputs,
                         "remaining_allowance_eur":provision,"airport_allocations":scope})
    compared=compare_fin03b_hypotheses(payload,variants,visits,fx)
    rows=[]
    for row in compared:
        p=row["preview"]
        c=p["components_eur"]
        rows.append({"Base":row["label"],"Hospedagem costa":eur(c["coast_hotel_night"],missing="Desconhecida"),
                     "Bilhetes atribuídos":eur(c["known_tickets"],missing="Desconhecido"),
                     "Transporte complementar":eur(c["extra_local_transport"],missing="Desconhecido"),
                     "Subtotal parcial":eur(p["manual_plus_known_reference_eur"],missing="Desconhecido"),
                     "Hipótese total Itália":eur(p["illustrative_italy_total_eur"],missing="Desconhecido") if p["eligible"] else "Incompleta",
                     "Hipótese em R$":brl(p["replacement_brl"],missing="Incompleta"),
                     "Campos pendentes":len(p["missing_inputs"])})
    st.dataframe(rows,hide_index=True,width="stretch")
    st.caption("Comparação exploratória recalculada com o mesmo conjunto de visitas. "
               "A proposta histórica sem snapshot pode ter bilhetes diferentes da hipótese atual desta tabela. "
               "Sem classificação por subtotal parcial, sem escolha automática, sem alteração do orçamento.")


def render_duration_comparison(payload,variant,distribution,values,remaining,allocations,
                               visits,fx,key,plan,scenario,french,*,projection_data=None,
                               projection_live=False,projection_eur_fx=None,projection_chf_fx=None):
    if not st.checkbox("Comparar durações da Itália e impacto na França",key=key+"ita03_duration"):
        return
    from italy_honeymoon_model import flexible_proposal_snapshot, ticket_sample, AIRPORT_TICKET_IDS
    if projection_data is not None:
        from italy_housing_model import current_duration_rows
        from financial_adoption_model import decisions
        from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
        st.markdown("**Comparação fundamentada — mesma seleção e duração italiana**")
        st.caption("Subtotais parciais do roteiro, com as decisões adotadas compatíveis. "
                   "Não incorpora hipóteses manuais ainda não adotadas deste editor. "
                   "Datas e grupos incompatíveis bloqueiam o subtotal comparativo, sem excluir passeios.")
        try:
            from quote_research_ui import projection_quote_collection
            records=decisions(st.session_state,plan)
            private_quote_snapshot=projection_quote_collection(records)
            current=current_duration_rows(projection_data,projection_live,plan,
                projection_eur_fx if projection_eur_fx is not None else REFERENCE_EUR_BRL,
                projection_chf_fx if projection_chf_fx is not None else REFERENCE_CHF_BRL,
                adoptions=records,groups=st.session_state.get("ux48_weekend_groups"),
                private_quote_collection=private_quote_snapshot)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            st.warning("Comparação fundamentada indisponível: "+str(exc))
        else:
            st.dataframe([{"Total dias":r["total_days"],"Itália":r["italy_days"],"Temporada":r["france_days"],
                "Noites temporada":r["nights"],"Férias temporada":r["food_periods"]["vacation"],
                "Remoto úteis":r["food_periods"]["remote_weekdays"],"Remoto fim de semana":r["food_periods"]["remote_weekends"],
                "Subtotal parcial":brl((r["report"] or {}).get("partial_total_brl"),missing="Pendente"),
                "Caução (separada)":brl((r["report"] or {}).get("deposit_brl"),missing="Pendente"),
                "Calendário":"; ".join(r["conflicts"]) if r["conflicts"] else "Sem novos conflitos"}
                for r in current],hide_index=True,width="stretch")
            available=[r["total_days"] for r in current if r["report"] is not None and r["report"].get("available")]
            if available and st.checkbox("Consultar envelope de uma duração",key=key+"fin09d_duration"):
                # Compute only the chosen envelope, not a new ranking or seven
                # additional housing projections on every comparison rerun.
                total=st.selectbox("Duração para planejamento de caixa",available,
                    index=available.index(plan["total_days"]) if plan["total_days"] in available else 0,
                    key=key+"fin09d_duration_days",format_func=lambda n:f"{n} dias")
                from financial_dashboard_ui import render_planning_reserve
                selected=next(r["report"] for r in current if r["total_days"]==total)
                render_planning_reserve(selected,{**plan,"total_days":total})
        st.divider()
    if st.checkbox("Consultar exemplo pesquisado Roma + Maiori (não aplicar)",key=key+"fin06c3_reference_duration"):
        from italy_housing_model import researched_duration_examples
        try:
            examples=researched_duration_examples(payload,load_italy_housing(),fx)
        except (OSError, ValueError, KeyError, TypeError):
            st.warning("Exemplo documental indisponível; continue com as hipóteses manuais.")
        else:
            example=examples[0]
            st.caption("Exemplo fixo, não sua seleção. Cafés incluídos; perfil "+example["food_profile"]["label"]+", três atrações de Roma, Amalfi e Positano, dois BIT por pessoa/noite de Roma e transfer terrestre até NAP. Sem voos.")
            for name,rate,period,url in zip(example["room_names"],example["room_daily_eur"],example["room_periods"],example["room_sources"]):
                st.markdown(f"**{name}** · {eur(rate,missing='—')}/noite · {period} · [fonte]({url})")
            st.markdown(f"Taxa Roma anunciada {eur(example['rome_tax_rate_couple'],missing='—')}/casal/noite · [fonte]({example['rome_tax_source']}); costa: provisão editorial não cotada.")
            st.markdown(f"[BIT]({example['local_source']}) {eur(example['local_ticket_eur'],missing='—')}/pessoa · [transfer]({example['transfer_source']}) {eur(example['transfer_eur'],missing='—')}/veículo.")
            st.dataframe([{"Cenário":r["label"],"Itália":r["days"],"Europa":r["europe_days"],
                "Noites Roma/Costa":f'{r["rome_nights"]}/{r["coast_nights"]}',
                "Quartos":eur(r["room_eur"],missing="—"),"Taxa Roma (anúncio)":eur(r["fee_allowance_eur"]-r["coast_fee_allowance_eur"],missing="—"),
                "Costa (provisão editorial)":eur(r["coast_fee_allowance_eur"],missing="—"),
                "Alimentação":eur(r["preview"]["components_eur"]["food_couple_per_day"],missing="—"),
                "Bilhetes":eur(r["preview"]["known_tickets_eur"],missing="—"),
                "Transporte complementar":eur(r["preview"]["components_eur"]["extra_local_transport"],missing="—"),
                "Subtotal parcial":eur(r["preview"]["manual_plus_known_reference_eur"],missing="—"),
                "Subtotal em R$":brl(r["preview"]["manual_plus_known_reference_eur"]*fx,missing="—"),
                "Total adotável":"Não — pendências"} for r in examples],hide_index=True,width="stretch")
            if french is not None:
                from italy_housing_model import researched_global_examples
                sensitivity=researched_global_examples(examples,scenario,french,plan,fx)
                st.caption("Sensibilidade global: troca aritmética da provisão italiana pelo subtotal parcial; demais parcelas históricas mantidas e temporada ajustada. Não é o total do roteiro ou valor adotável.")
                st.dataframe([{"Cenário":r["label"],"Itália/Europa":f'{r["italy_days"]}/{r["europe_days"]}',"Total dias":r["total_days"],
                    "Temporada (rubricas históricas)":brl(r["europe_components_brl"],missing="—"),
                    "Referência histórica ajustada":brl(r["historical_comparison_brl"],missing="—"),
                    "Sensibilidade parcial":brl(r["partial_sensitivity_brl"],missing="—"),
                    "Calendário":"Compatível" if r["calendar_compatible"] else "Revisar férias",
                    "Total completo":"Desconhecido"} for r in sensitivity],hide_index=True,width="stretch")
            st.caption("Pendências: "+ "; ".join(examples[0]["missing"])+". Não representa economia ou diferença de escopo equivalente à provisão histórica. "
                       "Ajuste os valores nas hipóteses existentes abaixo; nenhuma aplicação automática.")
    st.caption("Cesta de visitas fixa. Hipóteses de diária e alimentação são recalculadas por noite/dia; "
               "bilhetes e ingressos não são multiplicados. Confirme taxas por estadia, cafés e "
               "transportes de cada alternativa. Nenhum resultado é adotado aqui.")
    common_admissions=st.number_input("Ingressos e experiências adicionais comuns aos três cenários (€ casal)",
        min_value=0.,max_value=100000.,value=None,step=10.,placeholder="Desconhecido",key=key+"ita03_duration_admissions")
    variants=[]
    for days,default_rome in ((10,4),(12,4),(15,5)):
        sub=key+"ita03_duration_"+str(days)
        st.markdown("**"+str(days)+" dias na Itália**")
        rome=st.number_input("Noites Roma",min_value=1,max_value=days-2,value=default_rome,step=1,key=sub+"_rome")
        naples_key=sub+"_naples"
        max_naples=days-2-rome
        if st.session_state.get(naples_key,0)>max_naples:
            st.session_state[naples_key]=max_naples
        naples=st.number_input("Noites Nápoles",min_value=0,max_value=max_naples,value=min(1,max_naples),step=1,key=naples_key)
        coast=days-1-rome-naples
        # Costs belong to the exact distribution, not simply to its total days.
        cost_scope=(rome,coast,naples)
        scope_key=sub+"_cost_scope"
        previous=st.session_state.get(scope_key)
        if previous is not None and previous!=cost_scope:
            for field in ("rome_hotel_night","coast_hotel_night","naples_hotel_night",
                          "food_couple_per_day","extra_local_transport"):
                st.session_state.pop(sub+"_"+field+"_amount",None)
            st.session_state.pop(sub+"_provision",None)
            st.session_state.pop(sub+"_reuse",None)
            st.info("Distribuição alterada: revise diárias, alimentação, transporte e provisão desta alternativa.")
        st.session_state[scope_key]=cost_scope
        reuse=st.checkbox("Reutilizar diárias e alimentação atuais, se taxas e cafés forem equivalentes",
                          key=sub+"_reuse")
        st.caption(f"{rome} Roma · {coast} {distribution['coast_base_proposed'].title()} · {naples} Nápoles")
        snapshot=flexible_proposal_snapshot(payload,variant,rome_nights=rome,coast_nights=coast,
            naples_nights=naples,coast_base=distribution["coast_base_proposed"],reset_editorial=True)
        sample=ticket_sample(payload,variant,snapshot=snapshot,visits=visits)
        scope={r["id"]:allocations.get(r["id"]) for r in sample["items"] if r["id"] in AIRPORT_TICKET_IDS}
        inputs={"additional_admissions":common_admissions}
        conflicts=comparison_calendar_conflicts(snapshot,visits,plan["departure_date"])
        if conflicts:
            st.warning("Conflitos de calendário: "+"; ".join(conflicts))
        else:
            st.caption("Sem conflito explícito detectado; não valida capacidade diária ou logística.")
        for field,label in (("rome_hotel_night","Roma: diária média com taxas"),
                            ("coast_hotel_night","Costa: diária média com taxas"),
                            ("naples_hotel_night","Nápoles: diária média com taxas"),
                            ("food_couple_per_day","Alimentação líquida por dia"),
                            ("extra_local_transport","Transporte complementar total")):
            if field=="naples_hotel_night" and not naples:
                continue
            if reuse and field!="extra_local_transport" and values.get(field) is not None:
                inputs[field]=values[field]
                st.caption(label+": "+eur(inputs[field],missing="Desconhecido")+" · reutilizado explicitamente")
            else:
                inputs[field]=st.number_input(label+" (€ casal)",min_value=0.,max_value=100000.,
                    value=None,step=10.,placeholder="Desconhecido",key=sub+"_"+field+"_amount")
        provision=st.number_input("Provisão própria (€ casal)",min_value=0.,max_value=100000.,value=None,
            step=10.,placeholder="Desconhecido",key=sub+"_provision")
        variants.append({"label":str(days)+" dias","snapshot":snapshot,"values":inputs,
                         "remaining_allowance_eur":provision,"airport_allocations":scope,
                         "calendar_conflicts":conflicts})
    compared=compare_fin03b_hypotheses(payload,variants,visits,fx)
    baseline=compared[0]["preview"]["replacement_brl"]
    st.dataframe([{"Duração":r["label"],"Hospedagem":eur(sum(r["preview"]["components_eur"].get(k) or 0
                      for k in ("rome_hotel_night","coast_hotel_night","naples_hotel_night")),missing="Desconhecida")
                      if all(r["preview"]["components_eur"].get(k) is not None for k in ("rome_hotel_night","coast_hotel_night"))
                      and ("naples_hotel_night" not in r["preview"]["components_eur"] or r["preview"]["components_eur"]["naples_hotel_night"] is not None) else "Incompleta",
                    "Alimentação":eur(r["preview"]["components_eur"]["food_couple_per_day"],missing="Desconhecida"),
                    "Bilhetes":eur(r["preview"]["known_tickets_eur"],missing="Desconhecido"),
                    "Subtotal parcial":eur(r["preview"]["manual_plus_known_reference_eur"],missing="Desconhecido"),
                    "Total Itália":brl(r["preview"]["replacement_brl"],missing="Incompleto"),
                    "Diferença vs 10 dias":brl(r["preview"]["replacement_brl"]-baseline,missing="Desconhecido")
                      if baseline is not None and r["preview"]["replacement_brl"] is not None else "Incompleta"}
                  for r in compared],hide_index=True,width="stretch")
    if french is None:
        st.caption("Referência francesa indisponível; não calcular total global.")
        return
    st.caption("Meta histórica de comparação: "+brl(scenario["cap_brl"],missing="Desconhecida")+". Impacto global: referência francesa da simulação selecionada, com moradia, alimentação, transporte, passeios, "
               "passagens e reserva preservados pelo motor existente. Não replica outros ajustes personalizados da aba principal.")
    rent=st.number_input("Hipótese alternativa de aluguel mensal francês (€)",min_value=0.,max_value=100000.,
        value=None,step=50.,placeholder="Manter referência existente",key=key+"ita03_global_rent")
    rows=global_duration_rows(compared,scenario,french,plan,fx,rent_month=rent)
    st.dataframe([{"Itália":r["italy_days"],"França":r["france_days"],"Total dias":r["total_days"],
                    "Calendário":"Compatível com limites de duração/férias" if r["compatible"] else "Fora dos limites atuais",
                    "França — provisões históricas":brl(r["france_brl"],missing="—"),
                    "Disponível para França":brl(r["available_for_france_brl"],missing="—"),
                    "Sensibilidade histórica/manual":brl(r["total_brl"],missing="—"),
                    "Margem aritmética histórica":brl(r["margin_brl"],missing="—")} for r in rows],hide_index=True,width="stretch")


def render_exit_comparison(distribution,key):
    if not st.checkbox("Comparar última noite e saída para o aeroporto",key=key+"ita03_exit"):
        return
    st.caption("Mesmo total de noites, redistribuindo apenas a última. Inclua diária com taxas, deslocamento até a "
               "última hospedagem, ida ao aeroporto e outras diferenças (alimentação, bagagem etc.). "
               "Não some este subtotal novamente ao orçamento: substitua os trechos e diárias correspondentes manualmente. "
               "A opção Salerno é uma sensibilidade de uma noite, não altera a base canônica. Confirme horário do voo.")
    try:
        research=load_italy_housing()
    except (ValueError,KeyError,OSError,TypeError):
        research={}
    options=[]
    for ident,label in (("naples","Última noite em Nápoles"),("coast","Última noite na costa"),("salerno","Última noite em Salerno")):
        if ident=="salerno" and distribution["coast_base_proposed"]=="salerno":
            continue
        st.markdown("**"+label+"**")
        for transfer in research.get("transfer_references",[]):
            origin=distribution["coast_base_proposed"] if ident!="salerno" else "salerno"
            if origin in transfer["base_ids"]:
                st.caption(transfer["name"]+" · "+eur(transfer["eur_per_vehicle"],missing="Desconhecido")+" · "+transfer["conditions"])
                st.markdown("[Fonte do transporte]("+transfer["source_url"]+")")
        sub=key+"ita03_exit_"+ident
        row={"label":label}
        for field,caption in (("last_night_eur","Última diária com taxas"),("to_last_hotel_eur","Deslocamento até última hospedagem"),
                              ("to_airport_eur","Deslocamento até aeroporto"),("other_delta_eur","Outras despesas próprias da estratégia")):
            row[field]=st.number_input(caption+" (€ casal)",min_value=0.,max_value=100000.,value=None,step=10.,
                placeholder="Desconhecido",key=sub+"_"+field)
        options.append(row)
    st.dataframe([{"Estratégia":r["label"],"Subtotal conhecido":eur(r["known_subtotal_eur"],missing="Desconhecido"),
                   "Custo comparável":eur(r["total_eur"],missing="Incompleto"),
                   "Pendências":len(r["missing"])} for r in exit_comparison(options)],hide_index=True,width="stretch")
    st.caption("Nápoles reduz o risco de um deslocamento longo no dia do voo, mas exige outra instalação. "
               "Costa preserva o descanso, mas depende de transfer terrestre e trânsito. Salerno facilita conexão ferroviária. "
               "Sem horário de voo não há estratégia automaticamente superior.")
