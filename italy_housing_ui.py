"""ITA03 research and explicit input preparation inside the existing FIN03B editor."""
from datetime import timedelta
import streamlit as st
from evidence_validation import parse_iso_date
from formatting import eur
from italy_housing_model import load_italy_housing, stay_reference, prepare_fin03b_inputs, FOOD_FIELDS

LABELS={"published_2027_season":"Temporada 2027 publicada","historical_september":"Histórico setembro 2026",
        "seasonal_undated":"Sazonal sem ano","generic_undated":"Genérico sem datas",
        "old_historical":"Histórico antigo — contexto","candidate_only":"Sem preço"}
FOOD_LABELS=dict(zip(FOOD_FIELDS,("Café da manhã","Almoço","Jantar","Cafés, lanches e bebidas")))


def render_housing_inputs(plan,distribution,key,fields):
    """Copy manually confirmed assumptions into FIN03B before its widgets render."""
    with st.expander("ITA03 · Pesquisar hospedagem e preparar valores"):
        try:
            data=load_italy_housing()
        except (ValueError,KeyError,OSError,TypeError) as exc:
            st.warning("Pesquisa de hospedagem indisponível: "+str(exc))
            return
        st.caption("Preços anunciados, não disponibilidade ou reserva. Taxas de 2026 devem ser reconfirmadas. "
                   "Compare conforto e condições; valores desconhecidos ficam vazios.")
        props=data["properties"]
        coast=distribution["coast_base_proposed"]
        city=st.selectbox("Pesquisar hospedagens",["rome","maiori","minori","amalfi","salerno","positano","naples"],
                          index=["rome","maiori","minori","amalfi","salerno","positano","naples"].index(coast),
                          format_func=lambda x:{"rome":"Roma","naples":"Nápoles"}.get(x,x.title()),key=key+"ita03_city")
        nights=distribution["rome_nights"] if city=="rome" else max(1,distribution["naples_nights"]) if city=="naples" else distribution["coast_nights"]
        candidates=[(p,o) for p in props if p["city"]==city for o in p["offers"]]
        lookup={o["id"]:(p,o) for p,o in candidates}
        options=st.multiselect("Comparar até quatro categorias",list(lookup),max_selections=4,placeholder="Escolha até quatro categorias",
            format_func=lambda x:lookup[x][0]["name"]+" · "+lookup[x][1]["room"],key=key+"ita03_compare_"+city)
        rows=[]
        for ident in options:
            p,o=lookup[ident]
            ref=stay_reference(p,o,nights)
            rows.append({"Hospedagem":p["name"],"Quarto":o["room"],"Período":LABELS[o["status"]],
                         "Noites":nights,"Diária mínima":eur(o["nightly_eur_min"],missing="Desconhecido"),
                         "Diária máxima":eur(o["nightly_eur_max"],missing="Desconhecido"),
                         "Quarto na estadia (mín.)":eur(ref["room_reference_range_eur"][0],missing="Desconhecido"),
                         "Taxa turística de referência":eur(ref["tax_reference_eur"],missing="Desconhecida"),
                         "Banheiro privativo":{True:"Informado",False:"Não",None:"Verificar"}[p["private_bath"]],
                         "Café":o["breakfast"]})
            st.markdown("**"+p["name"]+" — "+o["room"]+"** · [Fonte]("+p["source_url"]+")")
            st.caption(p["region"]+" · "+o["period"]+" · "+", ".join(p["features"])+" · "+o["conditions"])
            if o["tax"]:
                st.markdown("[Fonte da taxa]("+o["tax"]["source_url"]+") · "+o["tax"]["status"])
            st.caption("Consulta "+p["checked_at"]+" · Cancelamento: "+(o["cancellation"] or "não verificado"))
            st.caption("Suplementos obrigatórios documentados: "+", ".join(k+" "+eur(v,missing="desconhecido") for k,v in o["mandatory_fees"].items()))
            st.caption(p["notes"])
        if rows:
            st.dataframe(rows,hide_index=True,width="stretch")
        st.markdown("**Preparar hipótese para a distribuição atual**")
        st.caption("Informe a diária escolhida e o total de taxas obrigatórias da estadia. "
                   "Nenhuma tarifa ou taxa será copiada automaticamente.")
        stays={}
        checkin=parse_iso_date(plan["departure_date"])
        for slot,loc in (("rome","rome"),("coast",coast),("naples","naples")):
            n=distribution[slot+"_nights"]
            if not n:
                continue
            st.write({"rome":"Roma","coast":coast.title(),"naples":"Nápoles"}[slot]+f" · {n} noites")
            choices={o["id"]:(p,o) for p in props if p["city"]==loc for o in p["offers"]}
            chosen=st.selectbox("Referência ou hotel manual",["manual",*choices],
                format_func=lambda x:"Outra hospedagem / manual" if x=="manual" else choices[x][0]["name"]+" · "+choices[x][1]["room"],
                key=key+"ita03_offer_"+slot)
            sub=key+"ita03_"+slot+"_"+chosen
            if chosen!="manual":
                p,o=choices[chosen]
                ref=stay_reference(p,o,n,checkin=checkin.isoformat())
                st.caption(LABELS[o["status"]]+" · "+o["period"]+" · diária "+
                           eur(o["nightly_eur_min"],missing="Desconhecida")+" a "+
                           eur(o["nightly_eur_max"],missing="Desconhecida")+" · taxa "+
                           eur(ref["tax_reference_eur"],missing="Desconhecida"))
                st.markdown("[Condições e fonte]("+p["source_url"]+")")
                if not ref["eligible_reference"]:
                    st.warning("Referência apenas contextual ou requisito não verificado; não é preço elegível para estas datas.")
            room=st.number_input("Diária do casal (€)",min_value=0.,max_value=10000.,value=None,step=5.,key=sub+"_room")
            fees=st.number_input("Total de taxas e suplementos da estadia (€)",min_value=0.,max_value=10000.,value=None,step=5.,key=sub+"_fees")
            included=st.checkbox("Confirmei café da manhã incluído nesta hipótese",key=sub+"_breakfast")
            count=st.number_input("Cafés do casal já incluídos",min_value=0,max_value=n,value=0,step=1,key=sub+"_count",disabled=not included) if included else 0
            stays[slot]={"city":loc,"nightly_eur":room,"mandatory_fees_eur":fees,
                         "breakfast_included":included,"breakfasts_covered":count}
            checkin+=timedelta(days=n)
        profiles={p["id"]:p for p in data["food_profiles"]}
        profile=st.selectbox("Perfil alimentar editorial",list(profiles),index=1,
                             format_func=lambda x:profiles[x]["label"],key=key+"ita03_food_profile")
        food={f:st.number_input(FOOD_LABELS[f]+" (€ casal/dia)",min_value=0.,max_value=1000.,
                  value=float(profiles[profile][f]),step=1.,key=key+"ita03_"+profile+"_"+f) for f in FOOD_FIELDS}
        for transfer in data.get("transfer_references",[]):
            if coast in transfer["base_ids"]:
                st.markdown("**Transfer de referência:** "+transfer["name"]+" · "+eur(transfer["eur_per_vehicle"])+" ([fonte]("+transfer["source_url"]+"))")
                st.caption(transfer["conditions"]+" Não incluído automaticamente; evitar duplicação com bilhetes ou Passagens.")
        try:
            values=prepare_fin03b_inputs(distribution,stays,food,breakfasts_covered=sum(s["breakfasts_covered"] for s in stays.values()))
        except ValueError as exc:
            st.warning(str(exc))
            return
        if st.button("Copiar hospedagem e alimentação para FIN03B",key=key+"ita03_copy"):
            for field in fields:
                if field in values and field not in {"extra_local_transport","additional_admissions"}:
                    st.session_state[key+field]=values[field]
            for name in list(st.session_state.keys()):
                if isinstance(name,str) and name.startswith("fin03b_apply_"):
                    st.session_state.pop(name,None)
            st.success("Hipótese copiada. Revise transporte, taxas, provisão e confirme separadamente no FIN03B.")
