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


def _select_direction(direction,day):
    references=(direction or {}).get("references",[])
    valid=[]
    for ref in references:
        notes=(ref.get("conditions") or "").casefold()
        if (not notes or any(x in notes for x in ("carte fluo","carte avantage","half fare","bahncard",
                                                  "desconto obrigatório","discount required","reseller","revendedor"))
                or ref.get("basis") not in ("calendar_from","historical_from")):
            continue
        if not is_https_url(ref.get("source_url")) or not ref.get("checked_at"):
            continue
        try:
            parse_iso_date(ref["checked_at"])
            amount(ref["couple_eur"],strictly_positive=True)
            if ref.get("observed_date"):
                date.fromisoformat(ref["observed_date"])
        except (ValueError,KeyError,TypeError):
            continue
        valid.append(ref)
    if not valid:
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
    calendars=[r for r in valid if r["basis"]=="calendar_from"]
    if calendars:
        valid=calendars
    # Alias observations of the same commercial/service scope and price
    # can be equivalent across dates. Differences in price, brand, station
    # or class cannot be resolved by cheapest/newest.
    def signature(ref):
        return (ref["couple_eur"],ref.get("brand"),ref.get("fare_class"),
                ref.get("origin_station"),ref.get("destination_station"),
                ref.get("source_scope"),ref.get("eligibility_verified"),
                # Ignore dates, not contractual wording. A same-price offer
                # with a materially different restriction is still an alternative.
                re.sub(r"\b\d{1,4}[/-]\d{1,2}(?:[/-]\d{1,4})?\b","DATE",
                       " ".join((ref.get("conditions") or "").casefold().split())))
    if len({signature(r) for r in valid})!=1:
        alternatives="; ".join(f'{r["couple_eur"]} EUR/casal · {r.get("observed_date") or "histórico"} · {r["source_url"]}'
                               for r in valid)
        return None,"Alternativas direcionais não equivalentes; "+alternatives
    chosen=sorted(valid,key=lambda r:(r["checked_at"],r.get("observed_date") or "",r["source_url"]),reverse=True)[0]
    reason="Referência direcional histórica de preço desde; não comprova elegibilidade, serviço ou dois lugares em 2027."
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


def _supplements(dest,selected,catalog,evidence,grouped,visit,signature,base):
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
    if visit.get("kind")=="dated_span" and hotel is None:
        pending.append("Pernoite potencial: "+str(visit.get("candidate_external_nights"))+
                       " noite(s); confirmar hospedagem externa e tarifa compatível.")
    if grouped:
        pending.append("Agrupamento: trechos explícitos não definidos; não duplicar bate-voltas.")
    return {"tickets":tickets,"local":local,"hotel":hotel,"pending":pending,"contextual_references":refs}


def _direction_days(visit,signature,base):
    """Use the scoped single-destination overnight window, not guessed dates."""
    if signature and len(signature[0])==1 and signature[1]==base and signature[3] and signature[4]>0:
        first=date.fromisoformat(signature[3])
        return (first.isoformat(),(first+timedelta(days=signature[4])).isoformat())
    dates=visit["dates"]
    return (dates[0],dates[-1]) if dates else (None,None)


def resolve_researched_outings(plan,by_destination,references,adopted,catalog,evidence,groups=None):
    overrides={}
    supplements={}
    decisions={}
    visits={v["destination_id"]:v for v in comparison_basket(by_destination,plan)["visits"]}
    for dest,selected in by_destination.items():
        visit=visits[dest]
        current=references.get(dest) or {}
        grouped=(grouped_journey(plan,dest,groups) or visit["kind"]=="grouping_unresolved"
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
                    "Datas do passeio incompatíveis com a janela simulada." if incompatible_dates else "Percurso agrupado sem trecho definido.")
            elif (adopted.get(dest) or {}).get(direction) is not None:
                chosen[direction]={**adopted[dest][direction],"decision_origin":"adopted",
                                   "selection_reason":"Escolha direcional explícita e compatível."}
                reasons[direction]=chosen[direction]["selection_reason"]
            else:
                chosen[direction],reasons[direction]=_select_direction(current.get(direction),days[index])
        overrides[dest]=chosen
        supplement=_supplements(dest,selected,catalog,evidence,grouped,visit,signature if not incompatible_dates else None,base)
        if incompatible_dates:
            supplement["pending"].append("Datas do passeio incompatíveis com a temporada; revise a distribuição. Ingressos selecionados são referências históricas.")
        if not local:
            supplement["pending"].extend(direction+": "+reason for direction,reason in reasons.items()
                                         if chosen[direction] is None)
        supplements[dest]=supplement
        # UX48 reserves at least Saturday and Sunday even with zero nights.
        # Exact destination assignments take precedence over a group window;
        # otherwise a lunch on any allowed day remains only a hypothesis.
        lunch_dates=tuple(visit["dates"])
        lunch_group_window=None
        if signature:
            lunch_group_window=(signature[0],signature[1],signature[3],signature[4])
            if signature[3] and not grouped and not lunch_dates:
                start=date.fromisoformat(signature[3])
                lunch_dates=tuple((start+timedelta(days=i)).isoformat()
                                  for i in range(max(2,signature[4]+1)))
        decisions[dest]={"lunch_dates":lunch_dates,"lunch_group_window":lunch_group_window,
                         "grouping_unresolved":grouped,"dates_incompatible":incompatible_dates,"direction_reasons":reasons,
                         "direction_days":dict(zip(("outbound","inbound"),days)),
                         "direction_origins":{k:v["decision_origin"] if v else "unknown" for k,v in chosen.items()},
                         "included_supplement_ids":tuple(supplement["tickets"]),
                         "documented_local_free":bool(supplement["local"]),
                         "hotel_reference_id":supplement["hotel"]["id"] if supplement["hotel"] else None,
                         "contextual_references":supplement["contextual_references"]}
    return overrides,supplements,decisions
