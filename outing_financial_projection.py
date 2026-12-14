"""FIN07A/D: directional evidence and selected supplements for package_cost.

Selection only; money is aggregated by package_cost and route_budget_projection.
No fare adoption, route optimizer or persisted state.
"""
from datetime import date,timedelta
from decimal import Decimal
import re
from evidence_validation import is_https_url,parse_iso_date
from financial_adoption_model import grouped_journey,group_signature
from rec08_economic_comparison_model import comparison_basket,housing_window
from destination_identity import outing_destination_id
from outing_cost_evidence import evidence_for_outing,planning_references_for_destination
from money_units import amount


def _select_direction(direction,day,*,window=None):
    references=(direction or {}).get("references",[])
    valid=[]
    for ref in references:
        notes=(ref.get("conditions") or "").casefold()
        if (not notes or any(x in notes for x in ("carte fluo","carte avantage","half fare","bahncard",
                                                  "desconto obrigatório","discount required","reseller","revendedor"))
                or ref.get("basis") not in ("calendar_from","historical_from","published_tariff","observed_regular")):
            continue
        if not is_https_url(ref.get("source_url")) or not ref.get("checked_at"):
            continue
        try:
            parse_iso_date(ref["checked_at"])
            if ref.get("currency","EUR") not in ("EUR","CHF"):
                continue
            amount(ref.get("couple_amount",ref.get("couple_eur")),strictly_positive=True)
            if ref.get("observed_date"):
                date.fromisoformat(ref["observed_date"])
            if ref["basis"]=="published_tariff":
                first,last=(day,day) if day else window or (None,None)
                if not first or not last or not date.fromisoformat(ref["valid_from"])<=date.fromisoformat(first)<=date.fromisoformat(last)<=date.fromisoformat(ref["valid_until"]):
                    continue
            elif ref["basis"]=="observed_regular":
                if (not day or not ref.get("observed_date") or ref.get("eligibility_verified") is not True
                        or ref.get("through_ticket") is not False):
                    continue  # Dated, comparable weekday only, no invented through fare.
            elif day is None and window is not None:
                continue  # No assumed weekday for an advertised price.
        except (ValueError,KeyError,TypeError):
            continue
        valid.append(ref)
    if not valid:
        if day is None and window is not None:
            return None,"Sem tarifa publicada para toda a janela; dia exato ainda a definir."
        return None,"Sem referência direcional compatível; descontos não presumidos."
    # A dated visit can use the same weekday historical calendar, never a
    # different weekday as an equivalent confirmed fare. Undated visits
    # keep every alternative within the preferred documentary tier.
    if day:
        weekday=date.fromisoformat(day).weekday()
        valid=[r for r in valid if not r.get("observed_date") or
               date.fromisoformat(r["observed_date"]).weekday()==weekday]
        if not valid:
            return None,"Sem observação de calendário para o dia da semana selecionado."
    published=[r for r in valid if r["basis"]=="published_tariff"]
    regular=[r for r in valid if r["basis"]=="observed_regular"]
    calendars=[r for r in valid if r["basis"]=="calendar_from"]
    if published:
        valid=published
    elif regular:
        valid=regular
    elif calendars:
        valid=calendars
    # Alias observations of the same commercial/service scope and price
    # can be equivalent across dates. Differences in price, brand, station
    # or class cannot be resolved by cheapest/newest.
    def signature(ref):
        return (ref.get("currency","EUR"),ref.get("couple_amount",ref.get("couple_eur")),ref.get("brand"),ref.get("fare_class"),
                ref.get("origin_station"),ref.get("destination_station"),
                ref.get("source_scope"),ref.get("eligibility_verified"),
                tuple((p["origin_id"],p["destination_id"],p["amount_minor"],p["label"]) for p in ref.get("products",[])),
                # Ignore dates, not contractual wording. A same-price offer
                # with a materially different restriction is still an alternative.
                re.sub(r"\b\d{1,4}[/-]\d{1,2}(?:[/-]\d{1,4})?\b","DATE",
                       " ".join((ref.get("conditions") or "").casefold().split())))
    if len({signature(r) for r in valid})!=1:
        alternatives="; ".join(f'{r.get("couple_amount",r.get("couple_eur"))} {r.get("currency","EUR")}/casal · {r.get("observed_date") or "histórico"} · {r["source_url"]}'
                               for r in valid)
        return None,"Alternativas direcionais não equivalentes; "+alternatives
    chosen=sorted(valid,key=lambda r:(r["checked_at"],r.get("observed_date") or "",r["source_url"]),reverse=True)[0]
    reason=("Tarifa individual publicada para o período; sujeita a alteração, sem confirmação de serviço ou disponibilidade."
            if chosen["basis"]=="published_tariff" else
            "Oferta normal observada em outro dia comparável; estimativa para o casal, não cotação do roteiro. Dois produtos separados, confirmar conexão e preços." if chosen["basis"]=="observed_regular" else
            "Referência direcional histórica de preço desde; não comprova elegibilidade, serviço ou dois lugares em 2027.")
    return {**chosen,"decision_origin":"automatic","selection_reason":reason},reason


def _hotel_context(ref,visit,signature,base,dest):
    """Qualify seasonal context; the selector separately decides whether to estimate."""
    if dest==base or visit["kind"]=="dated_day" and not signature:
        return None
    nights=None
    start=None
    if signature and len(signature[0])==1 and signature[1]==base:
        nights=signature[4]
        start=signature[3]
    elif visit["kind"]=="dated_span" and visit["dates"]:
        nights=visit["candidate_external_nights"]
        start=visit["dates"][0]
    if nights==0:
        return None
    if nights and start:
        match=re.match(r"(\d{2})/(\d{2})[–-](\d{2})/(\d{2})",ref["validity_period"])
        if match:
            d1,m1,d2,m2=map(int,match.groups())
            first=date.fromisoformat(start)
            last=first+timedelta(days=nights-1)
            if first.year!=last.year or not date(first.year,m1,d1)<=first<=last<=date(first.year,m2,d2):
                return None
        return {**ref,"planned_nights":nights,"scope_note":"Faixa por quarto/noite; datas compatíveis quando documentadas, disponibilidade/condições e preço pontual pendentes."}
    return {**ref,"planned_nights":None,"scope_note":"Pernoite e janela ainda não atribuídos a este destino."}


def _regional_seasonal_ticket(item, visit, *, dates_compatible=True):
    """Select only a documented tariff whose period covers all assigned days.

    No inferred opening, no guest discount, and no selection for undated visits.
    """
    days = visit.get("dates", [])
    if not dates_compatible or not days or visit.get("kind") == "grouping_unresolved":
        return None
    dates = [date.fromisoformat(day) for day in days]
    if item["id"] != "grindelwald_first_cliff":
        return None  # Triberg's summer/winter tariff is not confirmed for 2027.
    first, last = date(2027, 5, 1), date(2027, 10, 24)
    if not all(first <= day <= last for day in dates):
        return None
    source = "https://dam.media.jungfrau.ch/image/upload/v1796629497/Jungfraubahnen_Fahrpreise_Preisliste_2027.pdf"
    if source not in item.get("source_urls", []) or not item.get("checked_at"):
        return None
    return {"id": "regional_first_2027_season2", "destination_id": item["destination_id"],
            "attraction_id": item["id"], "category": "ticket", "status": "official_published",
            "amount": 80, "currency": "CHF", "unit": "person", "source_url": source,
            "verified_at": item["checked_at"], "validity_period": "01/05/2027–24/10/2027 (interseção tarifa e operação anunciada)",
            "notes": "Teleférico First ida e volta, adulto sem desconto; Cliff Walk sem cobrança separada. Operação, clima e tarifa sujeitos a confirmação."}


def _supplements(dest,selected,catalog,evidence,grouped,visit,signature,base,*,shared=False,dates_compatible=True):
    from ux62_supplemental_outings import supplemental_attractions
    index={a["id"]:a for a in (*catalog["attractions"],*supplemental_attractions())}
    items=evidence_for_outing(dest,selected,evidence)["items"]
    tickets={}
    local=[]
    pending=[]
    for aid in selected:
        if index[aid]["ticket"]["status"]!="unknown":
            continue
        options=[x for x in items if x["category"]=="ticket" and x.get("attraction_id")==aid
                 and x["status"]=="official_published" and x["amount"] is not None
                 and x["unit"] in ("couple","person") and x["currency"] in ("EUR","CHF")]
        seasonal = _regional_seasonal_ticket(index[aid], visit, dates_compatible=dates_compatible)
        if seasonal is not None:
            options.append(seasonal)
        if len(options)==1:
            tickets[aid]=options[0]
        elif options:
            pending.append("Ingressos complementares concorrentes: "+aid)
    # Free domestic public transport is a documented price for the scoped
    # service only; international trains/taxi and actual routes stay pending.
    options=[x for x in items if x["category"]=="local_transport" and x.get("attraction_id") is None
             and x["status"]=="official_published" and x["amount"]==0 and x["unit"]=="couple"
             and x["currency"] in ("EUR","CHF")]
    if len(options)==1:
        local=options
    refs=[]
    hotel_candidates=[]
    for ref in planning_references_for_destination(dest,evidence):
        if ref["category"]=="extra_hotel":
            if shared:
                continue  # The group owns hotel selection and nights.
            compatible=_hotel_context(ref,visit,signature,base,dest)
            if compatible is not None:
                refs.append(compatible)
                # Only an explicit, dated, single-destination overnight group
                # supplies hotel nights. Adjacent assignments alone do not.
                if (not grouped and signature and len(signature[0])==1
                        and signature[1]==base and signature[3] and signature[4]>0
                        and compatible["planned_nights"]==signature[4]
                        and re.match(r"\d{2}/\d{2}[–-]\d{2}/\d{2}",ref["validity_period"])):
                    hotel_candidates.append(compatible)
                else:
                    pending.append("Pernoite: "+ref["id"]+" — "+compatible["scope_note"])
        else:
            refs.append(ref)
            pending.append("Última milha: "+ref["id"]+" — trajeto, cobertura e quantidade não demonstrados; não somado.")
    hotel=None
    if len(hotel_candidates)==1:
        ref=hotel_candidates[0]
        # Same-room seasonal range: midpoint is an editorial planning value,
        # never a quote, minimum guarantee or a new financial reserve.
        price=(amount(ref["couple_unit_min"])+amount(ref["couple_unit_max"]))/Decimal(2)
        hotel={**ref,"planning_unit_amount":float(price),
               "quantity":ref["planned_nights"],"included_in_budget":True,
               "scope_note":"Hipótese de planejamento: ponto médio da faixa sazonal do mesmo quarto para dois; confirmar tarifa, eventos, condições e disponibilidade. Café incluído na referência; não há dedução alimentar presumida."}
        refs=[hotel if x["id"]==hotel["id"] else x for x in refs]
        pending.append("Pernoite: "+ref["id"]+" — preço indicativo; confirmar tarifa e disponibilidade, sem deduzir aluguel da base.")
    elif hotel_candidates:
        pending.append("Pernoite: alternativas concorrentes; não somar quartos nem selecionar menor preço.")
    if visit.get("kind")=="dated_span" and hotel is None and not shared:
        pending.append("Pernoite potencial: "+str(visit.get("candidate_external_nights"))+
                       " noite(s); confirmar hospedagem externa e tarifa compatível.")
    if grouped and not shared:
        pending.append("Agrupamento: trechos explícitos não definidos; não duplicar bate-voltas.")
    return {"tickets":tickets,"local":local,"hotel":hotel,"pending":pending,"contextual_references":refs}


def _direction_days(visit,signature,base):
    """Use the scoped single-destination overnight window, not guessed dates."""
    if signature and len(signature[0])==1 and signature[1]==base and signature[3] and signature[4]>0:
        first=date.fromisoformat(signature[3])
        return (first.isoformat(),(first+timedelta(days=signature[4])).isoformat())
    dates=visit["dates"]
    return (dates[0],dates[-1]) if dates else (None,None)


def resolve_researched_outings(plan,by_destination,references,adopted,catalog,evidence,groups=None,*,shared_destinations=()):
    overrides={}
    supplements={}
    decisions={}
    visits={v["destination_id"]:v for v in comparison_basket(by_destination,plan)["visits"]}
    from log01d_fare_planning_model import regular_direction_references
    base=outing_destination_id(plan["base_city"])
    pairs={(a,b) for d in by_destination for a,b in ((base,d),(d,base)) if a!=b}
    try:
        regular=regular_direction_references(pairs)
    except (OSError,ValueError,KeyError,TypeError):
        regular={}
    for dest,selected in by_destination.items():
        visit=visits[dest]
        current=references.get(dest) or {}
        grouped=(dest in shared_destinations or grouped_journey(plan,dest,groups) or visit["kind"]=="grouping_unresolved"
                 or current.get("kind")=="grouping_unresolved")
        base=outing_destination_id(plan["base_city"])
        local=base==dest
        signature=group_signature(plan,dest,groups)
        window=housing_window(plan)
        # A hypothetical duration may move an already scheduled outing
        # outside the base stage. Do not silently turn it into an undated trip.
        incompatible_dates=any(outing_destination_id(value)==dest and not
            window["checkin"]<=day<window["checkout"] for day,value in plan.get("assignments",{}).items())
        if signature and signature[3]:
            first=date.fromisoformat(signature[3])
            last=first+timedelta(days=max(1,signature[4]))
            incompatible_dates=incompatible_dates or not window["checkin"]<=first.isoformat()<=last.isoformat()<window["checkout"]
        days=_direction_days(visit,signature,base) if not incompatible_dates else (None,None)
        chosen={}
        reasons={}
        for direction,index in (("outbound",0),("inbound",-1)):
            if local or grouped or incompatible_dates:
                chosen[direction]=None
                reasons[direction]=("Deslocamento interurbano não aplicável." if local else
                    "Datas do passeio incompatíveis com a janela simulada." if incompatible_dates else
                    "Transporte tratado no grupo." if dest in shared_destinations else "Percurso agrupado sem trecho definido.")
            elif (adopted.get(dest) or {}).get(direction) is not None:
                chosen[direction]={**adopted[dest][direction],"decision_origin":"adopted",
                                   "selection_reason":"Escolha direcional explícita e compatível."}
                reasons[direction]=chosen[direction]["selection_reason"]
            else:
                pair=(base,dest) if direction=="outbound" else (dest,base)
                options=current.get(direction) or {}
                extra=regular.get(pair,[])
                chosen[direction],reasons[direction]=_select_direction(
                    {**options,"references":options.get("references",[])+extra},days[index])
        overrides[dest]=chosen
        supplement=_supplements(dest,selected,catalog,evidence,grouped,visit,signature if not incompatible_dates else None,base,
                                shared=dest in shared_destinations, dates_compatible=not incompatible_dates)
        if incompatible_dates:
            supplement["pending"].append("Datas do passeio incompatíveis com a temporada; revise a distribuição. Ingressos selecionados são referências históricas.")
        if not local and dest not in shared_destinations:
            supplement["pending"].extend(direction+": "+reason for direction,reason in reasons.items()
                                         if chosen[direction] is None)
        supplements[dest]=supplement
        # UX48 reserves at least Saturday and Sunday even with zero nights.
        # Exact destination assignments take precedence over a group window;
        # otherwise a lunch on any allowed day remains only a hypothesis.
        lunch_dates=tuple(visit["dates"])
        lunch_group_window=None
        if signature and dest not in shared_destinations:
            lunch_group_window=(signature[0],signature[1],signature[3],signature[4])
            if signature[3] and not grouped and not lunch_dates:
                start=date.fromisoformat(signature[3])
                lunch_dates=tuple((start+timedelta(days=i)).isoformat()
                                  for i in range(max(2,signature[4]+1)))
        regular_context=[]
        if not local and dest not in shared_destinations:
            for direction,pair in (("outbound",(base,dest)),("inbound",(dest,base))):
                for ref in regular.get(pair,[]):
                    regular_context.append({**ref,"direction":direction,
                        "included_in_budget":bool(chosen[direction] and
                            all(chosen[direction].get(k)==v for k,v in ref.items()))})
        decisions[dest]={"lunch_dates":lunch_dates,"lunch_group_window":lunch_group_window,
                         "regular_direction_context":tuple(regular_context),
                         "grouping_unresolved":grouped,"dates_incompatible":incompatible_dates,"direction_reasons":reasons,
                         "direction_days":dict(zip(("outbound","inbound"),days)),
                         "direction_origins":{k:v["decision_origin"] if v else "unknown" for k,v in chosen.items()},
                         "included_supplement_ids":tuple(supplement["tickets"]),
                         "documented_local_free":bool(supplement["local"]),
                         "hotel_reference_id":supplement["hotel"]["id"] if supplement["hotel"] else None,
                         "contextual_references":supplement["contextual_references"]}
    return overrides,supplements,decisions


def apply_reviewed_private_quotes(plan,catalog,groups,collection,choices,overrides,
                                  supplements,decisions,shared_destinations):
    """Replace existing producer inputs for explicitly reviewed private quotes.

    This is a pure projection boundary, not persistent adoption or a cloud read.
    Reject stale/ambiguous choices rather than silently calculating a different
    candidate. The original public references remain available for comparison.
    """
    from copy import deepcopy
    from quote_research_model import reviewed_bound_quote
    from decimal import Decimal
    overrides,supplements,decisions=deepcopy((overrides,supplements,decisions))
    seen=set()
    for quote_id,revision in choices:
        q,occurrence=reviewed_bound_quote(collection,plan,catalog,quote_id,revision,groups)
        slot=occurrence["slot"]
        kind,dest,service=slot
        if slot in seen or dest in shared_destinations or dest not in decisions:
            raise ValueError("Ocorrência duplicada ou fora da projeção independente")
        seen.add(slot)
        detail=decisions[dest]
        if detail["grouping_unresolved"] or detail["dates_incompatible"]:
            raise ValueError("Ocorrência incompatível com a projeção")
        supp=supplements[dest]
        if kind=="ticket":
            supp.setdefault("private_tickets",{})[service]=q
            supp["tickets"].pop(service,None)
            detail["included_supplement_ids"]=tuple(supp["tickets"])
            supp["pending"]=[p for p in supp["pending"]
                             if p!="Ingressos complementares concorrentes: "+service]
        else:
            if detail["direction_days"][service]!=q["start_date"]:
                raise ValueError("Data do trecho divergente")
            reason="Cotação privada escolhida para esta projeção; não é reserva."
            previous_reason=detail["direction_reasons"][service]
            overrides[dest][service]={"currency":q["currency"],
                "couple_amount":str(Decimal(q["amount"])*q["quantity"]),
                "source_url":q["source_url"],"checked_at":q["researched_at"],
                "observed_date":q["start_date"],"decision_origin":"adopted",
                "selection_reason":reason,"basis":"private_quote",
                "conditions":q["binding"]["conditions"],"quote_id":q["id"],
                "binding_revision":q["binding_revision"]}
            detail["direction_reasons"][service]=reason
            detail["direction_origins"][service]="adopted"
            for ref in detail["regular_direction_context"]:
                if ref["direction"]==service:
                    ref["included_in_budget"]=False
            supp["pending"]=[p for p in supp["pending"] if p!=service+": "+previous_reason]
    return overrides,supplements,decisions


def resolve_grouped_outings(plan,by_destination,catalog,evidence,groups,*,fare_records=None,active_fares=None,lookup=None):
    """Selections only: shared occurrences belong to the UX48 group.

    Dates are intentionally conservative. An editorial weekend without exact
    visit dates is not a dated itinerary. Unknown legs remain pending even
    when a compatible reference exists. No new persistent decisions.
    """
    from ux48_weekend_groups_model import group_strategy_legs,validate_strategy,validate_groups,_trip_days
    from log01d_fare_planning_model import directed_fare_references
    if not groups or groups.get("plan_id")!=plan["plan_id"]:
        return {},{},{}
    window=housing_window(plan)
    base=outing_destination_id(plan["base_city"])
    output={}
    used=set()
    pairs=set()
    adopted={}
    fare_records=fare_records or {}
    active_fares=active_fares or {}
    # Check conflicts against the whole saved calendar, not only the isolated
    # group. A bad date in another group need not invalidate an unrelated trip.
    occupied={}
    for g in groups["groups"]:
        if g.get("start_date"):
            for day in _trip_days(g["start_date"],g["nights"]):
                occupied.setdefault(day,[]).append(g["id"])
    for rest in groups["rest_weekends"]:
        for day in _trip_days(rest,1):
            occupied.setdefault(day,[]).append(None)
    for group in groups["groups"]:
        strategy,location=validate_strategy(group)
        if strategy=="undefined":
            continue
        ids=tuple(outing_destination_id(d) for d in group["destinations"])
        if strategy!="continuous":
            # Independent excursions have no implied order; an editorial
            # reorder does not alter their financial occurrence identities.
            ids=tuple(sorted(ids))
        if len(set(ids))!=len(ids) or not set(ids)<=set(by_destination) or used.intersection(ids) or group["id"] in output:
            raise ValueError("Escopo de viagem agrupada incompatível")
        used.update(ids)
        dates={d:tuple(sorted(day for day,value in plan.get("assignments",{}).items()
                             if outing_destination_id(value)==d)) for d in ids}
        start=group["start_date"]
        nights=group["nights"]
        scope={"strategy":strategy,"base_city":group["base_city"],"destinations":ids,
               "start_date":start,"nights":nights,"overnight_location_id":location,
               "dates":tuple((d,dates[d]) for d in ids)}
        detail={"name":group["name"],"scope":scope,"legs":[],"hotel":None,"pending":[]}
        output[group["id"]]=detail
        compatible=True
        try:
            validate_groups({**groups,"groups":[group],"rest_weekends":[]},plan,catalog,check_checkout=True)
            if (group["base_city"]!=plan["base_city"] or not start
                    or any(occupied[day]!=[group["id"]] for day in _trip_days(start,nights))):
                raise ValueError("base, data ou ocupação incompatível")
        except (ValueError,TypeError,KeyError):
            compatible=False
            detail["pending"].append("Base ou janela da viagem agrupada a revisar.")
        end=_trip_days(start,nights)[-1] if compatible else None
        if compatible and strategy=="continuous":
            # A single night location covers the whole external stay. Visits
            # before/after it must not contradict the declared order/window.
            dated=[(i,day) for i,d in enumerate(ids) for day in dates[d]]
            if any(i<j and day>other for i,day in dated for j,other in dated):
                compatible=False
                detail["pending"].append("Ordem do percurso contradiz as datas escolhidas.")
            if nights and location is not None:
                pivot=ids.index(location)
                if any((i<pivot and day!=start) or (i>pivot and day!=end) for i,day in dated):
                    compatible=False
                    detail["pending"].append("Datas não demonstram todas as noites no local escolhido.")
            if not nights and len({day for _,day in dated})>1:
                compatible=False
                detail["pending"].append("Percurso contínuo sem noite externa deve caber em um único dia.")
        # An independent excursion is one out-and-back occurrence. Do not
        # treat multiple assigned days as one such occurrence or assume that
        # three undated day trips fit a two-day window.
        ambiguous=set()
        if compatible and strategy in ("independent","temporary_base"):
            pole=base if strategy=="independent" else location
            excursions=[d for d in ids if d!=pole]
            ambiguous={d for d in excursions if len(dates[d])>1}
            occupied_days={day for values in dates.values() for day in values}
            free_days=len(set(_trip_days(start,nights))-occupied_days)
            undated={d for d in excursions if not dates[d]}
            if len(undated)>free_days:
                ambiguous.update(undated)
            if ambiguous:
                detail["pending"].append("Datas de bate-volta insuficientes ou repetidas; revise a distribuição.")
        topology=group_strategy_legs({**group,"destinations":ids})
        for i,(origin,dest,role) in enumerate(topology):
            day=None
            if compatible:
                if strategy=="independent":
                    visit=dest if role=="entry" else origin
                    if len(dates[visit])==1:
                        day=dates[visit][0]
                elif strategy=="temporary_base":
                    if i==0:
                        day=start
                    elif i==len(topology)-1:
                        day=end
                    else:
                        visit=dest if role=="entry" else origin
                        if len(dates[visit])==1:
                            day=dates[visit][0]
                elif nights:
                    if i==0:
                        day=start
                    elif i==len(topology)-1:
                        day=end
                    # Internal day not proven by two adjacent visits.
                else:
                    assigned={day for values in dates.values() for day in values}
                    if len(assigned)==1:
                        day=next(iter(assigned))
            leg={"origin_id":origin,"destination_id":dest,"role":role,"day":day,
                 "sequence":i,"reference":None,"reason":None,
                 "date_window":(start,end) if compatible else None}
            if not compatible or (strategy in ("independent","temporary_base") and
                    (dest if role=="entry" else origin) in ambiguous):
                leg["reason"]="Data ou sequência ainda não demonstrada."
            elif origin==dest:
                leg["reason"]="Trecho local; transporte urbano a verificar."
            else:
                pairs.add((origin,dest))
            detail["legs"].append(leg)
        if nights:
            if compatible and location is not None:
                candidates=[]
                for ref in planning_references_for_destination(location,evidence):
                    if ref["category"]!="extra_hotel":
                        continue
                    # Reuse the exact same seasonal qualification and unit.
                    scoped=_hotel_context(ref,{"kind":"hypothetical_one_visit","dates":[]},
                                          ((location,),base,group["period"],start,nights),base,location)
                    if (scoped and scoped["planned_nights"]==nights and
                            re.match(r"\d{2}/\d{2}[–-]\d{2}/\d{2}",ref["validity_period"])):
                        candidates.append(scoped)
                if len(candidates)==1:
                    ref=candidates[0]
                    detail["hotel"]={**ref,"planning_unit_amount":float(
                        (amount(ref["couple_unit_min"])+amount(ref["couple_unit_max"]))/2),
                        "quantity":nights,"included_in_budget":True,
                        "scope_note":"Hipótese sazonal do mesmo quarto para dois; preço e disponibilidade de 2027 pendentes."}
            if detail["hotel"] is None:
                detail["pending"].append(f"{nights} noite(s) externas sem preço ou local compatível.")
            else:
                detail["pending"].append("Pernoite indicativo; confirmar condições e disponibilidade.")
    try:
        references=(lookup or directed_fare_references)(pairs) if pairs else {}
    except (ValueError,OSError,KeyError,TypeError):
        references={}
    for gid,detail in output.items():
        scope=detail["scope"]
        for leg in detail["legs"]:
            if leg["reason"] is None:
                pair=(leg["origin_id"],leg["destination_id"])
                direction=references.get(pair)
                # Preserve previously adopted independent leg if its old
                # date, base, window, destination and exact reference agree.
                chosen=None
                if leg["day"] and (scope["strategy"]=="independent" or len(scope["destinations"])==1):
                    dest=pair[1] if leg["role"]=="entry" else pair[0]
                    direction_name="outbound" if leg["role"]=="entry" else "inbound"
                    saved=fare_records.get(dest) or {}
                    old=saved.get("scope") or ()
                    choice=(saved.get("choices") or {}).get(direction_name)
                    # An unchanged single-destination adoption was already
                    # validated by resolve_fares. Otherwise only an exact
                    # independent day can carry over from the old scope.
                    single_compatible=(len(scope["destinations"])==1 and
                        (active_fares.get(dest) or {}).get(direction_name)==choice)
                    independent_compatible=(scope["strategy"]=="independent" and
                        len(old)==6 and old[0]==plan["base_city"] and old[1]==window and
                        old[2]==dest and old[3]=="dated_day" and list(old[4])==[leg["day"]]
                        and (old[5] is None or
                             (len(old[5])==5 and list(old[5][0])==[dest] and
                              old[5][1]==plan["base_city"] and old[5][4]==0)))
                    if not saved.get("invalidated") and choice is not None and (single_compatible or independent_compatible):
                        for ref in (direction or {}).get("references",[]):
                            if (ref.get("currency")=="EUR" and
                                    {k:v for k,v in ref.items() if k not in
                                     ("currency","couple_amount","origin_id","destination_id")}==choice):
                                chosen={**ref,"decision_origin":"adopted",
                                        "selection_reason":"Escolha direcional anterior compatível com o trecho e seu escopo."}
                                adopted.setdefault(dest,set()).add(direction_name)
                                break
                if chosen is None:
                    chosen,reason=_select_direction(direction,leg["day"],window=leg["date_window"])
                else:
                    reason=chosen["selection_reason"]
                leg["reference"]=chosen
                leg["reason"]=reason
            if leg["reference"] is None:
                detail["pending"].append(f'{leg["origin_id"]} → {leg["destination_id"]}: {leg["reason"]}')
    # Only mark an old per-destination decision adopted if every selected
    # direction survived; otherwise retain explicit review status.
    statuses={dest:"adopted" if adopted.get(dest,set())=={
                  k for k,v in fare_records[dest]["choices"].items() if v is not None}
              else "review" for dest in used if dest in fare_records}
    return output,used,statuses
