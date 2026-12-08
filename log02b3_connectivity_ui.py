"""LOG02B3 read-only arrival/return decision and budget context.

Same LOG02B1/B2 evidence, directional and explicitly partial. No itinerary,
quote adoption, ranking, new budget formula or persistent/session inputs.
"""
from datetime import date,timedelta
from copy import deepcopy
import streamlit as st

from dq21_travel_model import airport_access_inventory,connectivity_by_base,route_month_context
from formatting import eur,brl,minutes
from hashlib import sha256

UNKNOWN="Não pesquisado"
AIRPORT_DISPLAY={"BSL_MLH_EAP":"BSL / MLH / EAP"}
ORIGIN_DISPLAY={"FCO":"Roma (FCO)","NAP":"Nápoles (NAP)"}
KINDS={"dated_sample":"Amostra datada","service":"Serviço publicado",
       "composed_services":"Serviços sem conexão sincronizada"}
BASES_OF_TIME={"dated_itinerary":"Amostra de 2026","operator_approximation":"Aprox. do operador",
               "operator_advertised_minimum":"Mínimo anunciado",
               "advertised_minimum":"Mínimo anunciado","published_approximation":"Aprox. publicada",
               "legacy_reference":"Referência histórica","published_average":"Média publicada"}
PRICE_BASIS={"advertised_minimum":"Mínimo anunciado (desde)",
             "observed_offer_range":"Faixa de ofertas observadas",
             "historical_typical_range":"Faixa histórica"}
DIRECTION={"from_airport":"Aeroporto → base","to_airport":"Base → aeroporto","both":"Ambos os sentidos"}


def airport_label(code):
    return AIRPORT_DISPLAY.get(code,code)


def period_months(plan):
    if not plan:
        return None,None
    start=date.fromisoformat(plan["departure_date"])
    return (start+timedelta(days=plan["italy_days"])).month,(start+timedelta(days=plan["total_days"]-1)).month


def route_label(row,month):
    kind=row["kind"]
    if kind=="connection":
        label="Com conexão · alternativas: "+", ".join(row["alternative_hubs"])
    elif kind=="announced_direct":
        label="Direto anunciado · início "+row["start_month"]+" (a confirmar)"
    else:
        label="Direto publicado"
    if month is not None and route_month_context(row,month)=="outside_observed_window":
        label+=" · alerta sazonal no mês "+str(month)
    if row["minutes"] is not None:
        label+=" · "+minutes(row["minutes"])+" ("+BASES_OF_TIME[row["minutes_basis"]]+")"
    return label


def _price_text(amounts,currency):
    def fmt(v):
        return eur(v,missing=UNKNOWN) if currency=="EUR" else f"{currency} {v:,.2f}"
    return fmt(amounts[0]) if amounts[0]==amounts[1] else fmt(amounts[0])+" – "+fmt(amounts[1])


def project_access(base_ids, *, access=None, connectivity=None):
    """Join the selected cities only. Fares match exact directed airport pairs.

    City-market and railway fares are not assumed to be airport-pair prices.
    A direct route and a price sample do not establish a direct-flight fare.
    """
    selected=list(base_ids)
    ground=airport_access_inventory(selected) if access is None else access
    result=connectivity_by_base(selected,access=ground) if connectivity is None else connectivity
    by_city={c["base_id"]:c for c in result["cities"]}
    ground_by_city={c["base_id"]:c for c in ground["cities"]}
    cities=[]
    for base in selected:
        ground_options={o["airport_code"]:o for o in ground_by_city[base]["airport_options"]}
        options=[]
        for option in by_city[base]["airport_options"]:
            pairs={(r["origin"],r["destination"]) for r in
                   option["italy_arrival"]+option["brazil_return"]}
            fares=[deepcopy(p) for p in result["price_references"]
                   if p["scope"]=="airport_pair" and p["unit"]=="person_oneway"
                   and (p["origin"],p["destination"]) in pairs]
            options.append({**deepcopy(option),
                            "ground":deepcopy(ground_options[option["airport_code"]]["observations"]),
                            "fares":fares})
        cities.append({"base_id":base,"options":options})
    return {"cities":cities,"rail":deepcopy(result["rail_corridors"]),
            "sources":deepcopy(result["sources"]),"confirmed_2027":False}


def _ground_time(rows,direction):
    # Never combine distinct samples into a synthetic itinerary or duration.
    candidates=[r for r in rows if r["direction"] in {direction,"both"}]
    timed=[r for r in candidates if r.get("minutes_range")]
    if timed:
        # Prefer a dated itinerary over a minimum/approximation. Show one
        # documented sample; this is not a best-time ranking.
        r=next((r for r in timed if r["kind"]=="dated_sample"),timed[0])
        lo,hi=r["minutes_range"]
        label=(minutes(lo) if lo==hi else minutes(lo)+"–"+minutes(hi))+" · "+BASES_OF_TIME[r["duration_basis"]]
        if r["kind"]=="dated_sample":
            label+=" ("+r["sample"]["date"]+")"
        return label
    return "Serviço documentado · sem tempo" if candidates else UNKNOWN


def _route_options(options,origin,month):
    entries=[]
    for o in options:
        for r in o["italy_arrival"]:
            if r["origin"]==origin:
                label=airport_label(o["airport_code"])
                if month is not None and route_month_context(r,month)=="outside_observed_window":
                    label+=" (alerta sazonal)"
                entries.append(label)
    return ", ".join(dict.fromkeys(entries)) or UNKNOWN


def summary_rows(report,names,arrival_month=None,return_month=None):
    rows=[]
    for c in report["cities"]:
        opts=c["options"]
        def returns(kind):
            labels=[]
            for o in opts:
                for r in o["brazil_return"]:
                    if r["kind"] != kind:
                        continue
                    label=airport_label(o["airport_code"])
                    if return_month is not None:
                        context=route_month_context(r,return_month)
                        if context=="outside_observed_window":
                            label+=" (alerta sazonal)"
                        elif context=="unknown":
                            label+=" (sazonalidade desconhecida)"
                    labels.append(label)
            return ", ".join(dict.fromkeys(labels)) or UNKNOWN
        def access_times(direction,route_key):
            return "; ".join(airport_label(o["airport_code"])+": "+_ground_time(o["ground"],direction)
                             for o in opts if o[route_key]) or UNKNOWN
        def return_prices():
            values=[]
            for o in opts:
                for p in o["fares"]:
                    if p["destination"]=="GRU":
                        values.append(airport_label(o["airport_code"])+": "+
                                      _price_text([v*2 for v in p["amounts"]],p["currency"])+
                                      " ("+PRICE_BASIS[p["basis"]]+")")
            return "; ".join(values) or UNKNOWN
        rows.append({"Cidade-base":names[c["base_id"]],
                     "Aeroportos desde Roma":_route_options(opts,"FCO",arrival_month),
                     "Aeroportos desde Nápoles":_route_options(opts,"NAP",arrival_month),
                     "Retorno direto publicado":returns("published_direct"),
                     "Retorno com conexão":returns("connection"),
                     "Retorno direto anunciado":returns("announced_direct"),
                     "Acesso terrestre na chegada":access_times("from_airport","italy_arrival"),
                     "Acesso terrestre no retorno":access_times("to_airport","brazil_return"),
                     "Retorno · 2 × tarifa individual":return_prices()})
    return rows


def fare_rows(report,names,fx=None):
    rows=[]
    for city in report["cities"]:
        for option in city["options"]:
            for p in option["fares"]:
                couple=[v*2 for v in p["amounts"]]
                row={"Cidade-base":names[city["base_id"]],
                     "Trecho":airport_label(p["origin"])+" → "+airport_label(p["destination"]),
                     "Moeda original":p["currency"],
                     "Por pessoa · ida":_price_text(p["amounts"],p["currency"]),
                     "Casal · ida":_price_text(couple,p["currency"]),
                     "Tipo":PRICE_BASIS[p["basis"]],"Período":p["period"],
                     "Fonte":_source_text([report["sources"][s] for s in p["source_ids"]]),
                     "Limitações":" | ".join(report["sources"][s]["note"] for s in p["source_ids"])}
                if fx is not None:
                    row["Casal · câmbio hipotético (R$)"]=(
                        brl(couple[0]*fx,missing=UNKNOWN) if couple[0]==couple[1] else
                        brl(couple[0]*fx,missing=UNKNOWN)+" – "+brl(couple[1]*fx,missing=UNKNOWN)
                    ) if p["currency"]=="EUR" else "Sem câmbio desta moeda"
                rows.append(row)
    return rows


def _source_text(items):
    return " | ".join(dict.fromkeys(s["url"] for s in items))


def detail_rows(city,arrival_month=None,return_month=None):
    rows=[]
    for o in city["options"]:
        arrival="; ".join(ORIGIN_DISPLAY[r["origin"]]+": "+route_label(r,arrival_month)
                          for r in o["italy_arrival"]) or UNKNOWN
        departure="; ".join(route_label(r,return_month) for r in o["brazil_return"]) or UNKNOWN
        rows.append({"Aeroporto":airport_label(o["airport_code"]),
                     "Nome":o["airport_name"],
                     "Aeroporto → base":_ground_time(o["ground"],"from_airport"),
                     "Base → aeroporto":_ground_time(o["ground"],"to_airport"),
                     "Chegada da Itália":arrival,"Retorno a GRU":departure})
    return rows


def _render_evidence(city,report):
    ground,air,prices=[],[],[]
    for o in city["options"]:
        code=airport_label(o["airport_code"])
        for r in o["ground"]:
            span=r.get("minutes_range")
            time=UNKNOWN if span is None else (minutes(span[0]) if span[0]==span[1] else minutes(span[0])+"–"+minutes(span[1]))
            fare=r.get("fare")
            ground.append({"Aeroporto":code,"Sentido":DIRECTION[r["direction"]],
                           "Pontos":" → ".join(r["path"]) if r["direction"]!="both" else " ↔ ".join(r["path"]),
                           "Evidência":KINDS[r["kind"]],"Tempo":time,
                           "Tarifa pessoa · ida":_price_text([fare["amount"]]*2,fare["currency"]) if fare else UNKNOWN,
                           "Tipo de tarifa":fare["basis"] if fare else UNKNOWN,
                           "Data da amostra":r.get("sample",{}).get("date","—"),
                           "Limitação":r["note"],"Fonte":_source_text(r["source_details"])})
        for r in o["italy_arrival"]+o["brazil_return"]:
            air.append({"Trecho":airport_label(r["origin"])+" → "+airport_label(r["destination"]),
                        "Referência":route_label(r,None),"Companhias":", ".join(r["carriers"]) or UNKNOWN,
                        "Sazonalidade":r["seasonality_note"] or "Não verificada",
                        "Fonte":_source_text(r["source_details"])})
        for p in o["fares"]:
            details=[report["sources"][s] for s in p["source_ids"]]
            prices.append({"Trecho":airport_label(p["origin"])+" → "+airport_label(p["destination"]),
                           "Referência":PRICE_BASIS[p["basis"]],"Amostras":str(p.get("sample_amounts",p["amounts"])),
                           "Moeda":p["currency"],"Limitações":" | ".join(s["note"] for s in details),
                           "Fonte":_source_text(details)})
    for label,rows in (("Acesso terrestre",ground),("Rotas aéreas",air),("Referências tarifárias",prices)):
        if rows:
            st.markdown("**"+label+"**")
            st.dataframe(rows,hide_index=True,width="stretch")


def render_comparison_access(base_ids,names,plan=None,*,compact=False):
    arrival_month,return_month=period_months(plan)
    report=project_access(base_ids)
    with (st.expander("Chegada e retorno da Europa · aeroportos e conexões",expanded=False) if compact else st.container()):
        st.markdown("#### Chegada e retorno da Europa")
        st.caption("LOG02B3 · Rotas e amostras de acesso, não bilhetes de 2027. "
                   "Roma e Nápoles são alternativas; Guarulhos é referência internacional. "
                   "Tempos entre pontos de transporte, não porta a porta; 2 × tarifa individual não é cotação do casal. "
                   "Sem alerta conhecido não significa serviço confirmado.")
        st.dataframe(summary_rows(report,names,arrival_month,return_month),hide_index=True,width="stretch")
        # An expander alone is not lazy in Streamlit. No detail tables until
        # an explicit selection, and never mount every city's evidence at once.
        scope=sha256("|".join(base_ids).encode()).hexdigest()[:12]
        selected=st.selectbox("Detalhar aeroportos e fontes de uma cidade",list(base_ids),
                              index=None,placeholder="Escolha uma cidade (opcional)",
                              format_func=lambda b:names[b],key="log02b3_detail_"+scope)
        if selected in base_ids:
            c=next(c for c in report["cities"] if c["base_id"]==selected)
            with (st.container() if compact else st.expander("Aeroportos, acesso terrestre e fontes",expanded=True)):
                st.markdown("**"+names[c["base_id"]]+"**")
                st.dataframe(detail_rows(c,arrival_month,return_month),hide_index=True,width="stretch")
                st.caption("Tempos entre pontos de transporte, não desde o imóvel nem até o embarque. "
                           "Não somamos serviços independentes; aeroportos sem evidência continuam pendentes.")
                _render_evidence(c,report)
        if st.checkbox("Ver referências de passagens e corredores ferroviários",key="log02b3_fares_"+scope):
            fares=fare_rows(report,names)
            if fares:
                st.dataframe(fares,hide_index=True,width="stretch")
            else:
                st.info("Sem preços de ida para os pares aeroportuários documentados nesta seleção.")
            st.caption("Ofertas de datas distintas, com diferentes conexões e bagagens não verificadas. "
                       "Valor do casal é duas vezes a tarifa individual, não oferta simultânea para dois. "
                       "Não são preços médios, comparação simultânea ou custo integral.")
            rail=[]
            for r in report["rail"]:
                rail.append({"Corredor":r["origin"]+" → "+r["destination"],
                             "Duração":minutes(r["minutes"]) if r["minutes"] is not None else UNKNOWN,
                             "Tipo":BASES_OF_TIME.get(r["minutes_basis"],UNKNOWN),
                             "Fonte":_source_text([report["sources"][s] for s in r["source_ids"]])})
            st.markdown("**Corredores ferroviários compartilhados**")
            st.caption("Alternativas gerais Itália → cidades de conexão; a última perna até cada base não foi validada.")
            if rail:
                st.dataframe(rail,hide_index=True,width="stretch")


def render_budget_access(base_id,base_name,window,fx,provision):
    """Read-only context for the existing manual flight adjustment.

    The aggregate provision also contains other legs, so replacing it by
    a partial return fare would understate cost. Do not return a delta.
    """
    report=project_access([base_id])
    names={base_id:base_name}
    arrival=date.fromisoformat(window["checkin"]).month
    return_month=date.fromisoformat(window["checkout"]).month if window.get("checkout") else None
    with st.expander("Passagens e deslocamentos entre etapas · referências",expanded=False):
        st.caption("Cidade-base hipotética: "+base_name+". Brasil → Itália permanece na verba agregada. "
                   "As referências abaixo são parciais; nenhum valor é aplicado automaticamente.")
        if provision is not None:
            st.caption("Provisão histórica de passagens e deslocamentos do casal: "+brl(provision,missing=UNKNOWN))
        else:
            st.caption("Provisão agregada não identificada de forma única.")
        st.dataframe(summary_rows(report,names,arrival,return_month),hide_index=True,width="stretch")
        fares=fare_rows(report,names,fx)
        if fares:
            st.dataframe(fares,hide_index=True,width="stretch")
        else:
            st.info("Sem referência tarifária de ida para os pares documentados desta base.")
        st.caption("Valor para duas pessoas = 2 × tarifa individual, não cotação real do casal. "
                   "Trecho parcial, não orçamento fechado. "
                   "O retorno pode exigir conexão; não inclui necessariamente acesso ao aeroporto, bagagem ou trecho no Brasil. "
                   "Câmbio EUR/BRL hipotético da simulação; outras moedas permanecem na origem.")
        st.caption("Para testar um custo total próprio de passagens, use a variação em voos já existente "
                   "em Alterações adicionais às outras verbas. Informe somente a diferença em relação à provisão, "
                   "sem somar novamente bilhetes ou deslocamentos já cobertos em Passagens ou Itália.")
