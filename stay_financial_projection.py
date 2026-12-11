"""FIN07A/C: public recurring evidence -> canonical transient budget.

No selected listing, booking or private decisions inferred. No second ledger.
"""
from datetime import date,timedelta
from decimal import Decimal,ROUND_HALF_UP

from base_scenario_model import base_country
from rec08_economic_comparison_model import housing_window,_add_months,_urban,scenario_urban_reference
from housing_finance_model import (housing_finance_options,housing_finance_hypothesis,
                                   monthly_finance_rows,listing_key)
from city_market import routine_cost_examples,routine_grocery_period_amount,project_market_evidence,ROUTINE_BASKET_URL
from money_units import amount
from unified_budget import normalize_stay_estimate

CENT=Decimal("0.01")


def stay_financial_scope(plan):
    return {"base_id":plan["base_city"],"window":housing_window(plan),"scenario":plan["budget_scenario"],
            "days":plan["total_days"]-plan["italy_days"],"country":base_country(plan["base_city"])}


def _unknown(reason):
    return {"amount_brl":None,"coverage":"unknown","evidence_kind":"unknown","reason":reason}


def _na(reason):
    return {"amount_brl":None,"coverage":"not_applicable","evidence_kind":"not_applicable","reason":reason}


def _entry(ident,url,checked,currency,unit,price,quantity,fx,period,conditions):
    total=(amount(price)*amount(quantity)*amount(fx,strictly_positive=True)).quantize(CENT,rounding=ROUND_HALF_UP)
    return {"reference_id":ident,"source_url":url,"checked_at":checked,"currency":currency,
            "unit":unit,"unit_amount":float(amount(price)),"quantity":quantity,"fx":float(fx),
            "period":period,"conditions":conditions,"amount_brl":float(total)}


def _component(entries,reason,complete=False):
    if not entries:
        return _unknown(reason)
    total=sum((amount(x["amount_brl"]) for x in entries),Decimal(0))
    return {"amount_brl":float(total),"coverage":"complete" if complete else "partial",
            "evidence_kind":"estimate" if total else "published_price","documented_free":total==0,
            "source":"FIN02 / DATA47E / FIN06C1","reason":reason,"provenance":entries}


def _billing_months(window):
    start,end=map(date.fromisoformat,(window["checkin"],window["checkout"]))
    for n in range(1,13):
        if _add_months(start,n)==end:
            return n
    return None


def _housing(plan,window,eur_fx,chf_fx):
    from base_research_expanded_model import load_research
    from data26a_housing_evidence_model import project_housing_evidence
    from rec06_base_research_model import load_rec06
    research=load_research(include_candidates=True)
    evidence=project_housing_evidence(research=research)
    rows=housing_finance_options(window,research,evidence,load_rec06())
    # REC06 must correspond to a qualified whole-unit DATA47 identity, as in
    # REC08 scenario_housing_options; maintain the original alias precedence.
    qualified={listing_key(r["source_url"]) for r in monthly_finance_rows(
        evidence["monthly_offers"]["records_by_base"].get(plan["base_city"],[]),window,set())}
    candidates=[]
    context=[]
    months=_billing_months(window)
    for row in rows:
        if row["base_id"]!=plan["base_city"] or not row["applicable"] or row["amount"] is None:
            continue
        if row["kind"] not in ("structured","monthly_data47b","historical_rec06"):
            continue
        if row["kind"]=="historical_rec06" and listing_key(row["source_url"]) not in qualified:
            continue
        context.append(f'{row["name"]}: {row["currency"]} {row["amount"]}/{row["unit"]} ({row["source_url"]})')
        # A calendar monthly price is not permission to prorate 59 nights.
        if row["unit"]=="month" and months is None:
            continue
        if row["unit"] not in ("month","30_nights","stay"):
            continue
        hyp=housing_finance_hypothesis(row,window,eur_fx=eur_fx,chf_fx=chf_fx,
                                       charged_months=months if row["unit"]=="month" else None)
        candidates.append((row,hyp))
    # Do not choose the cheapest of different apartments or mix inclusive
    # and room-only scopes. The FIN02 producer already suppresses aliases.
    if len(candidates)!=1:
        note=("Nenhuma cobrança integral/proporcional defensável para a janela." if not candidates
              else "Mais de uma alternativa com escopo/condições distintos; não selecionar menor preço.")
        return _unknown(note+" Referências: "+("; ".join(context) or "sem oferta qualificada.")),_unknown(
            "Taxas obrigatórias e sobreposição com provisão geral a confirmar."),_unknown(
            "Contas e internet a confirmar."),None
    row,hyp=candidates[0]
    currency=row["currency"]
    fx={"EUR":eur_fx,"CHF":chf_fx,"BRL":1}[currency]
    qty=months if row["unit"]=="month" else window["nights"]/30 if row["unit"]=="30_nights" else 1
    original=row["components"]["rent_total"] if row["kind"]=="structured" else row["amount"]
    entry=_entry(row["id"],row["source_url"],row["checked_at"],currency,row["unit"],original,qty,fx,
                 [window["checkin"],window["checkout"]],"; ".join(row["limitations"]))
    # FIN02 is the pricing authority; provenance is reconciled against it.
    if amount(entry["amount_brl"])!=amount(hyp["rent_brl"]):
        raise ValueError("Aluguel e proveniência divergentes")
    rent=_component([entry],"Referência única compatível com janela e cobrança; condições e disponibilidade a confirmar.")
    # The historical general tax/insurance aggregate is not decomposable.
    # Preserve even documented fees as contextual pending evidence, not a
    # second expense or a fabricated deduction.
    fees=_unknown(f'Taxas adicionais identificadas pelo FIN02: R$ {hyp["reconcilable_fee_brl"]:.2f} considerados na hipótese de referência, '
                  "não somados sem atribuição frente à provisão geral; demais encargos a confirmar.")
    utilities_included=set(row.get("utilities_included",[]))
    fully_included={"water","electricity","heating","internet"}<=utilities_included
    utilities=(_na("Água, luz, aquecimento e internet anunciados incluídos; confirmar condições.")
               if fully_included else _unknown("Contas/internet: inclusão ou valor total adicional não comprovado."))
    deposit=None
    if row["deposit"] is not None:
        deposit=_component([_entry(row["id"]+":deposit",row["source_url"],row["checked_at"],currency,
            "refundable_deposit",row["deposit"],1,fx,[window["checkin"],window["checkout"]],
            "Caução anunciada, fora de despesas; confirmar restituição.")],"Caução separada das despesas.",complete=True)
    return rent,fees,utilities,deposit


def _food(plan,scope,eur_fx):
    routine=routine_cost_examples()
    days=scope["days"]
    total=routine_grocery_period_amount(days)
    grocery=_component([_entry("fin06c1:basket",ROUTINE_BASKET_URL,
        max(x["checked_at"] for x in routine["rows"]),"EUR","couple_period",total,1,eur_fx,
        scope["window"],f'{routine["consumed_eur"]:.2f} EUR/7 dias, casal, {days} dias de consumo; '
        f'compra inicial {routine["purchase_eur"]:.2f} EUR não cumulativa. {routine["scope"]}')],
        "Cesta ilustrativa não local, cobertura parcial de consumo doméstico; higiene, bebidas e demais compras a validar.")
    start=date.fromisoformat(scope["window"]["checkin"])
    # Two editorial outings/week, one Saturday and one Sunday when inside
    # the consumption window. Never treat missing Sunday as a zero meal.
    dates=[start+timedelta(days=i) for i in range(days)]
    rows=[]
    pending=[]
    for weekday,label in ((5,"sat"),(6,"sun")):
        n=sum(day.weekday()==weekday for day in dates)
        if not n:
            continue
        options=[x for x in routine["menus"] if x["city"]==plan["base_city"] and label in x["days"]
                 and x["status"]=="operator_menu_2026"]
        if len(options)!=1:
            pending.append(f'{label}: {n} refeições do casal sem referência inequívoca; alternativas: '+
                ("; ".join(f'{x["venue"]} EUR {x["price_per_person"]}/pessoa ({x["source_url"]})' for x in options)
                 or "sem cardápio comparável"))
            continue
        x=options[0]
        rows.append(_entry(x["venue"]+":"+label,x["source_url"],x["checked_at"],"EUR",
            "person_main_dish",x["price_per_person"],2*n,eur_fx,scope["window"],
            x["menu"]+" · "+x["notes"]))
    dining=_component(rows,"Hipótese editorial de duas saídas semanais (sábado/domingo); apenas pratos principais, "
                           "bebidas e complementos pendentes. "+"; ".join(pending))
    return grocery,dining


def _transport(plan,scope,eur_fx):
    from rec06_base_research_model import load_rec06
    window=scope["window"]
    start,end=map(date.fromisoformat,(window["checkin"],window["checkout"]))
    rolling=1
    while _add_months(start,rolling)<end:
        rolling+=1
    basket={**window,"calendar_months":(end.year-start.year)*12+end.month-start.month+1-int(end.day==1),
            "rolling_month_periods":rolling}
    raw=_urban(plan["base_city"],basket,{"rec06":load_rec06(),"market":project_market_evidence()})
    urban=scenario_urban_reference({"base_id":plan["base_city"],"urban":raw},basket)
    if urban is None:
        return _unknown("Passe regular, período de cobrança ou elegibilidade sem referência compatível.")
    qty=urban["hypothetical_periods"]*2
    entry=_entry("urban:"+plan["base_city"],urban["source_url"],urban["checked_at"],"EUR",
        "person_pass_period",urban["amount_eur"],qty,eur_fx,window,
        urban.get("eligibility",urban.get("notes",""))+" · Hipótese de passe regular; confirmar elegibilidade e cartão.")
    return _component([entry],"Passe urbano: períodos documentados de cobrança para dois adultos; cartão e condições de 2027 pendentes.")


def researched_stay_estimate(plan,eur_fx,chf_fx,*,active=None):
    amount(eur_fx,strictly_positive=True)
    amount(chf_fx,strictly_positive=True)
    scope=stay_financial_scope(plan)
    active=active or {}
    components={}
    deposit=None
    if "housing" not in active:
        try:
            rent,fees,utilities,deposit=_housing(plan,scope["window"],eur_fx,chf_fx)
        except (OSError,ValueError,KeyError,TypeError):
            rent=fees=utilities=_unknown("Catálogo de moradia indisponível ou incompatível.")
        components.update(rent=rent,housing_fees=fees,utilities=utilities)
    if "food" not in active:
        if scope["country"]=="França":
            try:
                groceries,dining=_food(plan,scope,eur_fx)
            except (OSError,ValueError,KeyError,TypeError):
                groceries=dining=_unknown("Catálogo de consumo indisponível ou incompatível.")
        else:
            groceries=dining=_unknown("Referências francesas de consumo não comprovam preços nesta base estrangeira.")
        components.update(groceries=groceries,dining=dining)
    try:
        components["transport"]=_transport(plan,scope,eur_fx)
    except (OSError,ValueError,KeyError,TypeError):
        components["transport"]=_unknown("Catálogo urbano indisponível ou incompatível.")
    fallback=[k for k in ("rent","groceries","dining","transport") if k in components
              and components[k]["coverage"]=="unknown" and scope["country"]=="França"]
    return normalize_stay_estimate({"scope":scope,"components":components,"historical_fallback":fallback,"deposit":deposit})
