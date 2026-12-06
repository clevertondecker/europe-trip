"""Deterministic risk analysis and evidence-aware advice, no AI provider."""
from __future__ import annotations
from decimal import Decimal
from attractions_model import package_cost,route_for,route_consultation,consultation_duration_label

def _risk(code,severity,message,affected,source="",resolution=""):
    return {"code":code,"severity":severity,"message":message,
            "affected":affected,"source":source,"resolution":resolution}

def assess_plan(plan,attractions,routes,budget=None):
    """Return actionable, deduplicated risks with provenance."""
    entries=[]
    base=plan["base_city"]
    dest_index={d["id"]:d for d in attractions["destinations"]}
    from base_change_model import planning_route_references
    refs=planning_route_references(base,plan["packages"])
    for dest,ids in plan["packages"].items():
        r=route_for(routes,base,dest,reference_resolver=lambda b,d:refs[d])
        source=r["source_url"]
        view=route_consultation(r,reference=refs[dest])
        qualified=view["qualified_duration"]
        selected=view["selected_duration"]
        if view["category"]!="local":
            if qualified:
                entries.append(_risk("ROUTE_REFERENCE","INFO",
                    consultation_duration_label(view),dest,qualified["source_url"],
                    "Confirmar serviço na data, conexões e retorno"))
                # Editorial one-way thresholds, not day-trip eligibility.
                if qualified["minutes"]>150:
                    entries.append(_risk("LONG_TRAVEL","WARNING",
                        consultation_duration_label(view)+"; acima de 2h30 (limiar editorial de ida)",dest,qualified["source_url"],
                        "Comparar uma noite na região; critério editorial"))
                elif qualified["minutes"]>60:
                    entries.append(_risk("MODERATE_TRAVEL","INFO",
                        consultation_duration_label(view)+"; acima de 1h (limiar editorial de ida)",dest,qualified["source_url"],
                        "Verificar tempos porta a porta; critério editorial"))
            elif selected:
                entries.append(_risk("ROUTE_DISPUTED","WARNING",
                    consultation_duration_label(view),dest,selected["source_url"],
                    "Reconciliar evidências antes de utilizar duração"))
            elif view["primary_minutes"] is not None:
                entries.append(_risk("ROUTE_HISTORICAL","INFO",
                    f"Registro histórico de ida: {view['primary_minutes']} min; referência atual não qualificada",
                    dest,source,"Confirmar serviço na data específica"))
            else:
                entries.append(_risk("ROUTE_UNKNOWN","WARNING",
                    "Referência de duração qualificada indisponível",dest,source,
                    "Pesquisar conexões, bilhetes e último retorno"))
        if view["category"]!="local" and not r["weekend_return_verified"]:
            entries.append(_risk("RETURN_UNVERIFIED","WARNING",
                "Último retorno e serviço de fim de semana não confirmados",dest,source,
                "Consultar grade para data específica"))
        if r["fare_type"]=="discount_carte_fluo":
            entries.append(_risk("DISCOUNT_CONDITIONAL","INFO",
                "Tarifa depende de condições Carte Fluo ainda não comprovadas",dest,source,
                "Verificar elegibilidade e preço regular"))
        if dest_index[dest]["kind"]=="overnight":
            entries.append(_risk("OVERNIGHT","WARNING",
                "Região alpina: pernoite pode ser necessário",dest,dest_index[dest]["source_url"],
                "Comparar hotel e trem completo antes de aprovar"))
    known=package_cost(attractions,routes,base,
       [x for ids in plan["packages"].values() for x in ids],
       reference_resolver=lambda b,d:refs.get(d))
    if known["missing"]:
        entries.append(_risk("MISSING_PRICES","WARNING",
            f"{len(known['missing'])} componentes sem preço completo","budget","",
            "Não considerar subtotal conhecido como custo completo"))
    if budget and budget["margin"]<0:
        entries.append(_risk("OVER_BUDGET","CRITICAL",
            "Cenário financeiro ultrapassa o teto","budget","",
            "Reduzir gastos ou rever escolhas"))
    elif budget and budget["margin"]<budget["cap"]*Decimal("0.05"):
        entries.append(_risk("LOW_MARGIN","WARNING",
            "Margem adicional inferior a 5%","budget","",
            "Manter reserva de contingência protegida"))
    return entries

def recommendations(plan,attractions,routes,risks):
    """Explanations are templates grounded in concrete rule firings."""
    output=[]
    for r in risks:
        key=r["code"]+":"+r["affected"]
        output.append({"id":key,"severity":r["severity"],
            "title":r["message"],"reason":r["resolution"],
            "evidence":r["source"],"destination":r["affected"],
            "status":"proposed","auto_apply":False})
    # Long unknown Alpine excursions can be compared with published nearby rail.
    if any(x["code"]=="OVERNIGHT" for x in risks):
        nearby=[]
        from base_change_model import planning_route_references
        base=plan["base_city"]
        from destination_identity import outing_destination_id
        unavailable={outing_destination_id(d) for d in
                     [base,*plan["packages"],*plan.get("excluded_destinations",[]),
                      *(v["destination_id"] for v in plan.get("flexible_visits",[]))]}
        priorities={outing_destination_id(d) for d in plan.get("mandatory_destinations",[])}
        if attractions is None:
            from attractions_model import load_attractions
            attractions=load_attractions()
        candidates=[d["id"] for d in attractions["destinations"]
                    if d["kind"]!="overnight" and outing_destination_id(d["id"]) not in unavailable]
        candidates.sort(key=lambda d: outing_destination_id(d) not in priorities)
        references=planning_route_references(base,candidates)
        for dest in candidates:
            # Alternatives need only the qualified live selection, not the
            # primary route or legacy matrix. The old API allows no catalog
            # or route matrix; consult the real catalog and shared resolver.
            view=route_consultation({"base_id":base,"destination_id":dest},
                                    reference=references[dest])
            qualified=view["qualified_duration"]
            if qualified and qualified["reference_type"]=="rail_time" and qualified["minutes"]<=70:
                nearby.append((dest,qualified))
        if nearby:
            output.append({"id":"ALTERNATIVES:NEARBY","severity":"INFO",
                "title":"Há referências ferroviárias de ida até 70 min: "+", ".join(d for d,_ in nearby),
                "reason":"Alternativas condicionais; não substituem prioridades, não confirmam retorno ou custos",
                "evidence":nearby[0][1]["source_url"],
                "destination":nearby[0][0],"status":"proposed","auto_apply":False,
                "references":[{"destination":d,**ref} for d,ref in nearby]})
    return output

def objective_weights(profile):
    if profile=="balanced":return {"interest":35,"cost":25,"comfort":25,"schedule":15}
    if profile=="economy":return {"interest":20,"cost":45,"comfort":20,"schedule":15}
    if profile=="experience":return {"interest":50,"cost":15,"comfort":15,"schedule":20}
    raise ValueError("Unknown profile")
