"""FIN07A/C: public recurring evidence -> canonical transient budget.

No selected listing, booking or private decisions inferred. No second ledger.
"""
from datetime import date,timedelta
from decimal import Decimal,ROUND_HALF_UP

from base_scenario_model import base_country
from destination_identity import outing_destination_id
from rec08_economic_comparison_model import housing_window,_add_months,_urban,scenario_urban_reference
from housing_finance_model import (housing_finance_options,housing_finance_hypothesis,
                                   monthly_finance_rows,listing_key)
from city_market import routine_cost_examples,routine_grocery_period_amount,project_market_evidence,ROUTINE_BASKET_URL
from money_units import amount
from unified_budget import normalize_stay_estimate

CENT=Decimal("0.01")


def food_period_counts(plan):
    """Disjoint French consumption periods, not persisted daily entities.

    Vacation includes setup. Remote weekdays are Mon–Fri; weekends are
    Sat/Sun, without assuming extra holidays. The checkout day is still a
    consumption day. Works for isolated shorter-duration producer tests.
    """
    start=date.fromisoformat(plan["departure_date"])+timedelta(days=plan["italy_days"])
    days=plan["total_days"]-plan["italy_days"]
    vacation=min(days,max(0,plan["vacation_days"]-plan["italy_days"]))
    if days<1:
        raise ValueError("Período francês inválido")
    remote=days-vacation
    full_weeks,remainder=divmod(remote,7)
    remote_start=start+timedelta(days=vacation)
    weekends=2*full_weeks+sum((remote_start+timedelta(days=i)).weekday()>=5
                             for i in range(remainder))
    return {"vacation":vacation,"remote_weekdays":remote-weekends,"remote_weekends":weekends}


def stay_financial_scope(plan):
    window=housing_window(plan)
    away=sorted(day for day,destination in plan.get("assignments",{}).items()
                if window["checkin"]<=day<=window["checkout"]
                and outing_destination_id(destination)!=outing_destination_id(plan["base_city"]))
    return {"base_id":plan["base_city"],"window":window,"scenario":plan["budget_scenario"],
            "days":plan["total_days"]-plan["italy_days"],"country":base_country(plan["base_city"]),
            "away_days":away,"food_periods":food_period_counts(plan)}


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


def _preliminary_housing(base, window, evidence, eur_fx, chf_fx):
    """Use comparable observed monthly displays as partial planning proxies.

    Exact requested dates, one monthly billing period at most. Longer
    windows need documented complete billing; never multiply a display.
    Unknown workspace dimensions/ergonomics are a booking check, not a
    price veto. Explicitly unsuitable housing remains excluded.
    """
    start, end = map(date.fromisoformat, (window["checkin"], window["checkout"]))
    if (window.get("travelers") != 2 or window["nights"] != (end-start).days
            or not 1 <= window["nights"] <= 30 or end > _add_months(start, 1)):
        return None
    matches = []
    for candidate in evidence.get("candidates", {}).get("by_base", {}).get(base, []):
        for obs in candidate.get("planning_observations", []):
            if (obs["checkin"] != window["checkin"] or obs["checkout"] != window["checkout"]
                    or obs["travelers"] != 2 or obs["unit"] != "displayed_monthly"
                    or not all(obs[k] is True for k in ("private_unit", "separate_bedroom",
                                                         "private_bathroom", "kitchen"))
                    or obs["internet_advertised"] is False or obs["workspace"] == "inadequate"):
                continue
            matches.append((candidate, obs))
    if not matches:
        return None
    from housing_finance_model import known_property_key, planning_central_samples
    # Same platform, date, occupancy, display unit and reconciled tax
    # decomposition. Currency is not a separate commercial scope here:
    # compare the observed partial amount at the scenario FX. This is
    # deliberately NOT a full-stay or cross-platform price comparison.
    rates = {"BRL": amount(1), "EUR": amount(eur_fx,strictly_positive=True),
             "CHF": amount(chf_fx,strictly_positive=True)}
    unique = {}
    for candidate, obs in matches:
        property_key = known_property_key(candidate["source_url"])
        key = property_key or candidate["id"]
        sample = {"id": candidate["id"], "gross": amount(obs["amount"]),
                  "gross_brl": amount(obs["amount"])*rates[obs["currency"]],
                  "candidate": candidate, "observation": obs, "property_key": property_key}
        if key in unique:
            previous = unique[key]["observation"]
            if any(previous[k] != obs[k] for k in ("currency", "unit", "amount", "components")):
                return None  # Conflicting observations of one property.
            continue
        unique[key] = sample
    samples = list(unique.values())
    scopes = {(s["property_key"].split(":",1)[0] if s["property_key"] else None,
               s["observation"]["unit"]) for s in samples}
    if len(scopes) != 1 or (len(samples)>1 and any(not s["property_key"] for s in samples)):
        return None
    currencies={s["observation"]["currency"] for s in samples}
    price_key="gross" if len(currencies)==1 else "gross_brl"
    ordered, middle = planning_central_samples(samples, price_key)
    range_currency=next(iter(currencies)) if len(currencies)==1 else "BRL"
    reason = ("Preço mensal anunciado para as datas e casal, usado uma única vez como "
              "referência parcial de planejamento; não é total integral da estadia. "
              "Impostos discriminados já incluídos, não somar novamente. "
              "Confirmar limpeza, serviço, contas, disponibilidade e caução; "
              "mesa confortável para duas pessoas e internet adequada antes de reservar. "
              "Dois escritórios independentes são opcionais.")
    if len(ordered)>1:
        reason += (f' Mediana FIN08 de {len(ordered)} imóveis distintos; faixa observada mensal '
                   f'{range_currency} {ordered[0][price_key]:.2f}–{ordered[-1][price_key]:.2f}. '
                   "Amostra limitada, não faixa integral nem previsão de mercado.")
    if len(currencies)>1:
        reason += " Displays na mesma plataforma normalizados pelo câmbio do cenário; moedas originais preservadas, encargos desconhecidos não comparados."
    period = [window["checkin"], window["checkout"]]
    weight = 1/len(middle)
    rent_entries, fee_entries = [], []
    fee_reason = ("Imposto discriminado no preço mensal, separado do aluguel para conciliação. "
                  "Limpeza, serviço e demais encargos continuam desconhecidos.")
    for s in middle:
        candidate, obs = s["candidate"], s["observation"]
        currency=obs["currency"]
        fx=rates[currency]
        tax = amount(obs["components"]["tax"])
        net = amount(obs["amount"]) - tax
        rent_entries.append(_entry(candidate["id"] + ":planning", obs["source_url"], candidate["checked_at"],
                                   currency, "displayed_monthly", net, weight, fx, period, reason))
        if tax > 0:
            fee_entries.append(_entry(candidate["id"] + ":tax", obs["source_url"], candidate["checked_at"],
                                      currency, "mandatory_taxes", tax, weight, fx, period, fee_reason))
    rent = _component(rent_entries, reason)
    rent["source"] = "DATA26A / FIN11C — referência mensal parcial"
    fees = _component(fee_entries, fee_reason)
    if fee_entries:
        fees["source"] = rent["source"]
    return rent, fees, _unknown("Contas adicionais e internet a confirmar."), None


def _housing(plan,window,eur_fx,chf_fx,*,rows=None,evidence=None,planning_context=None):
    if rows is None or evidence is None:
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
    # Same policy for every catalog base; exact full-window evidence wins.
    exact=[(row,hyp) for row,hyp in candidates if row["kind"]=="structured"]
    if exact:
        candidates=exact
    else:
        from housing_finance_model import planning_housing_reference
        planning=planning_housing_reference(plan["base_city"],window,rows,evidence,eur_fx=eur_fx,chf_fx=chf_fx)
        if planning is not None:
            if planning_context is not None:
                planning_context["selected"]=planning
            return _planning_housing_components(planning,window,eur_fx)
        # Keep distinct documentary groups visible even when an equal-rank
        # tie cannot establish a common central amount. No fallback to the
        # cheapest group or to catalogue order; no cross-platform pooling
        # without complete commercial equivalence.
        from housing_finance_model import planning_housing_groups, planning_housing_band
        groups=planning_housing_groups([plan["base_city"]],window,rows,evidence)
        if len(groups)>1:
            for g in groups:
                band=planning_housing_band({"kind":"monthly","group":g},window)
                p=band["scenarios"]
                context.append(f'Grupo condicional {g["platform"]}, {g["bedrooms"]} quarto(s), '
                    f'{g["count"]} referência(s), {g["unit"]}, utilidades: '
                    f'{", ".join(g["utilities_included"])}; despesa provisionada '
                    f'EUR {p["economy"]["expense_eur"]} / {p["likely"]["expense_eur"]} / '
                    f'{p["conservative"]["expense_eur"]}; não combinado. '
                    f'{band["reason"]}')

    # Do not choose the cheapest of different apartments or mix inclusive
    # and room-only scopes. The FIN02 producer already suppresses aliases.
    if not candidates:
        preliminary = _preliminary_housing(plan["base_city"], window, evidence, eur_fx, chf_fx)
        if preliminary is not None:
            return preliminary
        from housing_finance_model import paid_month_housing_reference
        paid=paid_month_housing_reference(plan["base_city"],window,rows,evidence,
                                          eur_fx=eur_fx,chf_fx=chf_fx)
        if paid is not None:
            if planning_context is not None:
                planning_context["selected"]=paid
            return _planning_housing_components(paid,window,eur_fx)
        context.extend(f'{row["name"]}: {row["currency"]} {row["amount"]}/mês exibido '
                       f'({row["checkin"]}–{row["checkout"]}; referência parcial, '
                       f'cobrança integral ou agrupamento compatível não demonstrado; {row["source_url"]})'
                       for row in rows if row["base_id"]==plan["base_city"]
                       and row["kind"]=="preliminary_monthly"
                       and (row["checkin"],row["checkout"])==(window["checkin"],window["checkout"]))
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
    from housing_finance_model import FEE_FIELDS
    known_fees={k:row["components"].get(k) for k in FEE_FIELDS if row["components"].get(k) is not None}
    fee_entries=[_entry(row["id"]+":"+k,row["source_url"],row["checked_at"],currency,k,v,1,fx,
                      [window["checkin"],window["checkout"]],"Encargo publicado separado do aluguel.")
                 for k,v in known_fees.items() if v>0]
    if fee_entries:
        fees=_component(fee_entries,"Encargos publicados; demais parcelas a validar.",
                        complete=set(known_fees)==set(FEE_FIELDS) and row["complete_expense"])
    elif set(known_fees)==set(FEE_FIELDS):
        fees=_na("Sem taxa adicional na decomposição documentada.")
    else:
        fees=_unknown("Taxas obrigatórias ainda não quantificadas.")
    utilities_included=set(row.get("utilities_included",[]))
    fully_included={"water","electricity","heating","internet"}<=utilities_included
    utility_value=row["components"].get("utilities_total")
    if row["kind"]=="structured" and utility_value is not None and utility_value>0:
        utilities=_component([_entry(row["id"]+":utilities",row["source_url"],row["checked_at"],
            currency,"stay_utilities",utility_value,1,fx,[window["checkin"],window["checkout"]],
            "Total separado do aluguel na decomposição FIN02, não taxa de seguro.")],
            "Contas adicionais separadas do aluguel na cotação documental.",complete=True)
        if amount(utilities["amount_brl"])!=amount(hyp["utilities_brl"]):
            raise ValueError("Contas e proveniência divergentes")
    elif fully_included or row["kind"]=="structured" and utility_value==0:
        utilities=_na("Contas anunciadas incluídas ou sem adicional na decomposição; confirmar condições.")
    else:
        utilities=_unknown("Contas/internet: inclusão ou valor total adicional não comprovado.")
    deposit=None
    if row["deposit"] is not None:
        deposit=_component([_entry(row["id"]+":deposit",row["source_url"],row["checked_at"],currency,
            "refundable_deposit",row["deposit"],1,fx,[window["checkin"],window["checkout"]],
            "Caução anunciada, fora de despesas; confirmar restituição.")],"Caução separada das despesas.",complete=True)
    return rent,fees,utilities,deposit


def _planning_housing_components(planning,window,eur_fx):
    from housing_finance_model import (planning_housing_band,_SERVICE_URL,_PAP_SERVICE_URL,_ENERGY_URL,_INSURANCE_URL)
    paid=planning.get("paid_month_window")
    pricing_window=paid or window
    period=[pricing_window["checkin"],pricing_window["checkout"]]
    band=planning_housing_band(planning,pricing_window)
    if paid:
        band["reason"]+=(" Hipótese condicional: pagar um mês completo até "+paid["checkout"]+
            ", embora a saída da viagem seja "+window["checkout"]+
            ". Não altera roteiro, não comprova contrato mais curto; encargos provisionados para o mês pago.")
    p=band["scenarios"]["likely"]
    if planning["kind"]=="seasonal":
        r=planning["row"]
        middle=[{"id":r["id"],"source_url":r["source_url"],"checked_at":r["checked_at"],
                  "rent_eur":r["rent_eur"],"conditions":r["reason"]}]
        label="Tarifa sazonal individual de 2027"
    else:
        g=planning["group"]; middle=g["central_samples"]
        label=("Referência individual" if g["count"]==1 else f'Mediana de {g["count"]} anúncios de mesmo escopo')
    first=middle[0]
    entries=[_entry(s["id"],s["source_url"],s["checked_at"],"EUR","weighted_stay_rent",
                    s["rent_eur"],1/len(middle),eur_fx,period,s["conditions"]) for s in middle]
    rent=_component(entries,label+"; não cotação. "+band["reason"])
    rent["source"]="FIN08 / FIN02"
    fee_entries=[]
    monthly=planning["kind"]=="monthly"
    # A composite estimate is not a charge published by its first property.
    # Retain every contributing source in the conditions of the existing
    # aggregate provenance row, without introducing a second ledger.
    contributors="; ".join(f'{x["id"]} ({x["source_url"]}, {x["checked_at"]})' for x in middle)
    cleaning_url=(first["source_url"] if not monthly or
                  len(middle)==1 and first["cleaning_eur"] is not None
                  else "data/housing_quote_observations_2027.json")
    tax_url=("data/housing_seasonal_tariffs_2027.json" if monthly else first["source_url"])
    for k,url in (("cleaning_eur",cleaning_url),("tax_eur",tax_url),
                  ("service_eur",_PAP_SERVICE_URL if not monthly else _SERVICE_URL),("insurance_eur",_INSURANCE_URL)):
        if p[k]>0:
            detail=""
            if monthly and k=="cleaning_eur":
                detail=" Componentes centrais: "+ "; ".join(
                    f'{x["id"]}: EUR {x["cleaning_eur"]}' if x["cleaning_eur"] is not None
                    else f'{x["id"]}: desconhecido; proxy EUR97,50' for x in middle)+". "+contributors
            elif monthly and k=="tax_eur":
                detail=" Provisão de referência sazonal; não é tributo publicado por este imóvel."
            fee_entries.append(_entry("fin08:"+k,url,"2026-12-12","EUR",k,p[k],1,eur_fx,
                period,"Premissa de planejamento; "+band["reason"]+detail))
    fees=_component(fee_entries,"Encargos previstos; limpeza, tributo, serviço e seguro conforme escopo. "+band["reason"])
    utilities=(_component([_entry("fin08:energy",_ENERGY_URL,"2026-12-12","EUR",
                "planning_energy",p["utilities_eur"],1,eur_fx,period,band["reason"])],
                "Provisão de energia/aquecimento; não medição do imóvel.") if p["utilities_eur"]>0
               else _na("Contas anunciadas incluídas; limites a verificar.")
               if planning["kind"]=="monthly" and len(planning["group"]["utilities_included"])==4
               else _unknown("Energia adicional não quantificada; confirmar inclusão e demais contas."))
    deposit=None
    if p["deposit_eur"] is not None:
        deposit_source=("data/housing_quote_observations_2027.json" if monthly and len(middle)>1
                        else first["source_url"])
        detail=(" Componentes centrais: "+"; ".join(f'{x["id"]}: EUR {x["deposit_eur"]}' for x in middle)
                +". "+contributors if monthly else "")
        deposit=_component([_entry("fin08:deposit",deposit_source,first["checked_at"],"EUR",
            "planning_deposit",p["deposit_eur"],1,eur_fx,period,"Caução de referência, não despesa."+detail)],
            "Caução de planejamento; confirmar valor e devolução.")
    return rent,fees,utilities,deposit


# FIN09A consumption hypotheses, not observed market frequencies.
# Rates per couple per calendar day; each dinner is simple or special.
FOOD_FREQUENCIES={
    "vacation":{"lunch":0.75,"dinner":0.35,"special":0.15,"cafe":0.5,"dessert":0.25,"drink":0.6},
    "remote_weekdays":{"lunch":0.15,"dinner":0.1,"special":0.025,"cafe":0.2,"dessert":0.05,"drink":0.1},
    "remote_weekends":{"lunch":0.75,"dinner":0.35,"special":0.15,"cafe":0.5,"dessert":0.25,"drink":0.6},
}
# Only these ingredients are allocated wholly to domestic lunch/dinner.
# Eggs, cheese, oil and other mixed-purpose items are deliberately retained.
MEAL_INGREDIENT_IDS=frozenset(("retail-02","retail-03","retail-05","retail-07","retail-11",
                              "retail-14","retail-15","retail-17","retail-18","retail-19",
                              "retail-20","retail-24","retail-27"))
# Household quantities for two per week; no initial package accumulation.
# Laundry assumes an in-apartment machine, not paid laundromat.
HOUSEHOLD_PACKAGES={
    "papel higiênico 12 rolos":0.5,"detergente de louça 500 ml":0.25,
    "gel de banho Le Petit Marseillais 250 ml":1,
    "dentifrício Colgate Max Fresh 75 ml":0.25,
    "shampoo Head & Shoulders 330 ml":0.25,
    "sabão líquido mãos 250 ml":0.25,
    "lessive Savon de Marseille 1,2 L / 24 doses":0.125,
    "desodorante stick Mennen 60 ml":0.5,
}


def french_food_quantities(plan):
    counts=food_period_counts(plan)
    rates={key:sum(Decimal(str(FOOD_FREQUENCIES[period][key]))*n for period,n in counts.items())
           for key in FOOD_FREQUENCIES["vacation"]}
    days=sum(counts.values())
    external=rates["lunch"]+rates["dinner"]+rates["special"]
    if not 0<=external<=2*days:
        raise ValueError("Refeições externas excedem consumo")
    return counts,rates


def french_grocery_breakdown(routine,days,external_meals):
    """Replace only the identified main-meal ingredients; retain recurring basket."""
    D=lambda v:Decimal(str(v))
    external=D(external_meals)
    if type(days) is not int or days<1 or not external.is_finite() or not 0<=external<=2*days:
        raise ValueError("Quantidade de refeições inválida")
    scale=D(days)/7
    meal=sum((D(row["consumed_eur"]) for row in routine["rows"]
              if row["observation_id"] in MEAL_INGREDIENT_IDS),Decimal(0))
    recurring=sum((D(row["consumed_eur"]) for row in routine["rows"]
                   if row["observation_id"] not in MEAL_INGREDIENT_IDS),Decimal(0))
    household=[]
    missing=[]
    for unit,quantity in HOUSEHOLD_PACKAGES.items():
        options=[x for x in routine["recurring"] if x["city"]=="franca" and x["unit"]==unit]
        if len(options)!=1:
            missing.append(unit)
            continue
        row=options[0]
        household.append((row,D(quantity)*scale))
    full=meal*scale
    removed=full*(external/(2*days))
    return {"meal_full_eur":full,"meal_replaced_eur":removed,"meal_remaining_eur":full-removed,
            "recurring_eur":recurring*scale,"household":household,"missing_household":missing,
            "household_eur":sum((D(x["amount_eur"])*q for x,q in household),Decimal(0))}


def _food(plan,scope,eur_fx,*,external_meals=None):
    routine=routine_cost_examples()
    counts,rates=french_food_quantities(plan)
    days=scope["days"]
    external=rates["lunch"]+rates["dinner"]+rates["special"]
    period=scope["window"]
    detail=" / ".join(f"{k}: {n} dias" for k,n in counts.items())
    try:
        basket=french_grocery_breakdown(routine,days,external if external_meals is None else external_meals)
        checked=max((x["checked_at"] for x in routine["rows"]),default=None)
        domestic=[]
        for key,label in (("meal_remaining_eur","Ingredientes de almoço/jantar não substituídos"),
                          ("recurring_eur","Café da manhã, frutas, bebidas e itens de uso misto preservados")):
            value=basket[key].quantize(CENT,rounding=ROUND_HALF_UP)
            if value>0:
                domestic.append(_entry("fin09a:basket:"+key,ROUTINE_BASKET_URL,checked,"EUR",
                    "couple_period",value,1,eur_fx,period,label+"; "+detail))
        for row,quantity in basket["household"]:
            domestic.append(_entry("fin09a:household:"+row["unit"],row["source_url"],row["checked_at"],
                "EUR",row["unit"],row["amount_eur"],float(quantity),eur_fx,period,
                row["notes"]+" · Consumo proporcional por casal; não soma compra inicial."))
        grocery=_component(domestic,"FIN09A: cesta de supermercado e higiene/limpeza; substituição só de ingredientes "
            f"de almoço/jantar (EUR {basket['meal_replaced_eur']:.2f}); demais itens preservados. "
            "Amostra francesa não local, preços variáveis, consumo editorial; álcool doméstico e outros itens fora da cesta não quantificados. "+detail)
        if not routine["rows"]:
            grocery["reason"]+=" Cesta de alimentos sem referência."
        if basket["missing_household"]:
            grocery["reason"]+=" Referências domésticas pendentes: "+", ".join(basket["missing_household"])+"."
        grocery["source"]="FIN06C1 / FIN09A"
    except (OSError, ValueError, KeyError, TypeError):
        grocery=_unknown("Cesta doméstica indisponível ou incompatível.")
    rows=[]
    missing=[]
    regional=routine["recurring"]
    # Each alternative receives an equal share of the assumed consumption,
    # not an asserted booking or probability. All prices are per person.
    groups={
        "lunch":[x for x in regional if x["category"]=="Almoço simples regular"],
        "dinner":[x for x in routine["menus"] if x["city"]==plan["base_city"]],
        "special":[x for x in regional if x["category"]=="Jantar especial"],
        "cafe":[x for x in regional if x["category"]=="Café e doce"],
        "dessert":[x for x in regional if x["category"]=="Sobremesa"],
        "drink":[x for x in regional if x["category"]=="Bebida"],
    }
    if not groups["dinner"]:
        groups["dinner"]=routine["menus"]
    for key,options in groups.items():
        if rates[key]==0:
            continue
        if not options:
            missing.append(key)
            continue
        quantity=float(2*rates[key]/len(options))
        for x in options:
            proxy=x["city"]!=plan["base_city"]
            unit="person_main_dish" if key=="dinner" else "person_consumption"
            rows.append(_entry("fin09a:"+key+":"+x["venue"]+":"+x.get("menu",x.get("unit","")),
                x["source_url"],x["checked_at"],"EUR",unit,
                x.get("price_per_person",x.get("amount_eur")),quantity,eur_fx,period,
                x["notes"]+" · "+("Proxy regional Grand Est. " if proxy else "Referência local. ")+
                "Frequência editorial; alternativa de preço, não reserva ou serviço confirmado nesse dia."))
    dining=_component(rows,"FIN09A: refeições simples/especiais, bebida, sobremesa em refeição simples e café/lanche "
        "em ocasião separada. Água da torneira presumida; menu especial já inclui sobremesa. "
        "Frequências do casal, proxies regionais quando necessário; mantém consumo em dias de passeio; "
        "diferencial internacional e pernoites pendentes FIN09B. "+detail)
    if missing:
        dining["reason"]+=" Referências pendentes: "+", ".join(missing)+"."
    dining["source"]="FIN06C1 / FIN09A"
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
    if amount(entry["amount_brl"]) != (amount(urban["hypothetical_couple_eur"])*amount(eur_fx)).quantize(CENT,rounding=ROUND_HALF_UP):
        raise ValueError("Passe e referência REC08 divergentes")
    return _component([entry],"Passe urbano: períodos documentados de cobrança para dois adultos; cartão e condições de 2027 pendentes.")


def researched_stay_estimate(plan,eur_fx,chf_fx,*,active=None,manual_components=(),manual_outings_weekly=None):
    amount(eur_fx,strictly_positive=True)
    amount(chf_fx,strictly_positive=True)
    scope=stay_financial_scope(plan)
    active=active or {}
    manual=set(manual_components)
    if not manual<={"housing","groceries","dining","transport"}:
        raise ValueError("Categoria manual inválida")
    components={}
    deposit=None
    if "housing" not in active and "housing" not in manual:
        try:
            rent,fees,utilities,deposit=_housing(plan,scope["window"],eur_fx,chf_fx)
        except (OSError,ValueError,KeyError,TypeError):
            rent=fees=utilities=_unknown("Catálogo de moradia indisponível ou incompatível.")
        components.update(rent=rent,housing_fees=fees,utilities=utilities)
    if "food" not in active and not {"groceries","dining"}<=manual:
        if scope["country"]=="França":
            try:
                groceries,dining=(_food(plan,scope,eur_fx,external_meals=Decimal(str(manual_outings_weekly))*scope["days"]/7)
                                  if "dining" in manual and manual_outings_weekly is not None
                                  else _food(plan,scope,eur_fx))
            except (OSError,ValueError,KeyError,TypeError):
                groceries=dining=_unknown("Catálogo de consumo indisponível ou incompatível.")
        else:
            groceries=dining=_unknown("Referências francesas de consumo não comprovam preços nesta base estrangeira.")
        if "groceries" not in manual:
            components["groceries"]=groceries
        if "dining" not in manual:
            components["dining"]=dining
    if "transport" not in manual:
        try:
            components["transport"]=_transport(plan,scope,eur_fx)
        except (OSError,ValueError,KeyError,TypeError):
            components["transport"]=_unknown("Catálogo urbano indisponível ou incompatível.")
    if not components:
        return None
    fallback=[k for k in ("rent","groceries","dining","transport") if k in components
              and components[k]["coverage"]=="unknown" and scope["country"]=="França"]
    return normalize_stay_estimate({"scope":scope,"components":components,"historical_fallback":fallback,"deposit":deposit})


def housing_planning_summary(base,window,rows,evidence,eur_fx,chf_fx):
    from housing_finance_model import planning_housing_band, paid_month_housing_reference
    def _cents(v):
        return Decimal(str(v)).quantize(CENT,rounding=ROUND_HALF_UP)
    planning_context={}
    rent,fees,utilities,deposit=_housing({"base_city":base},window,eur_fx,chf_fx,rows=rows,
                                         evidence=evidence,planning_context=planning_context)
    if rent["amount_brl"] is None:
        return None
    parts=[rent,fees,utilities]
    expense=sum((_cents(c["amount_brl"]) for c in parts if c["amount_brl"] is not None),Decimal(0))
    sources=list(dict.fromkeys(p["source_url"] for c in parts for p in c.get("provenance",[])))
    # Structured or uniquely compatible FIN02 rows need no synthetic range.
    selected=planning_context.get("selected")
    paid=selected.get("paid_month_window") if selected else None
    band=planning_housing_band(selected,paid or window) if selected else None
    fx=amount(eur_fx,strictly_positive=True)
    deposit_value=_cents(deposit["amount_brl"]) if deposit and deposit["amount_brl"] is not None else None
    displayed=any(p.get("unit")=="displayed_monthly" for p in rent.get("provenance",[]))
    alternative=None
    if displayed:
        # The alternative is a distinct contract hypothesis, not a range
        # attached to the observed display or a new ledger decision.
        fallback=paid_month_housing_reference(base,window,rows,evidence,eur_fx=eur_fx,chf_fx=chf_fx)
        if fallback:
            paid_window=fallback["paid_month_window"]
            stress=planning_housing_band(fallback,paid_window)
            upper=stress["scenarios"]["conservative"]["deposit_eur"]
            alternative={"paid_checkout":paid_window["checkout"],
                         "band_brl":{k:_cents(v["expense_eur"]*fx) for k,v in stress["scenarios"].items()},
                         "conservative_deposit_brl":_cents(upper*fx) if upper is not None else None,
                         "count":stress["count"],"adoptable":False,
                         "sources":list(dict.fromkeys([s["source_url"] for s in fallback["group"]["samples"]]+stress["sources"])),
                         "limitations":stress["reason"]+" Mês pago integral; disponibilidade e contrato não confirmados."}
    scope=("provisioned" if band else
           "documented" if all(p["coverage"] in ("complete","not_applicable") for p in parts) else "partial")
    return {"amount_eur":_cents(_cents(rent["amount_brl"])/fx),"amount_brl":_cents(rent["amount_brl"]),
            "expense_brl":expense,"deposit_brl":deposit_value,
            "comparison_scope":scope,"paid_month_alternative":alternative,
            "band_brl":({k:_cents(v["expense_eur"]*fx) for k,v in band["scenarios"].items()} if band else None),
            "conservative_deposit_brl":(_cents(band["scenarios"]["conservative"]["deposit_eur"]*fx)
                if band and band["scenarios"]["conservative"]["deposit_eur"] is not None else deposit_value),
            "basis":("Planejamento · hipótese de mês completo pago" if paid else
                     "Planejamento · dispersão de aluguel insuficiente" if band and not band["rent_dispersion_supported"] else
                     "Planejamento · amostra única + substituição documental" if band and band["count"]==1 else
                     "Planejamento · amostra limitada" if band else "Preço mensal parcial · não é total integral" if any(
                         p.get("unit")=="displayed_monthly" for p in rent.get("provenance",[])) else "Referência FIN02 compatível"),
            "count":band["count"] if band else 1,
            "rent_dispersion_supported":band["rent_dispersion_supported"] if band else False,
            "replacement_count":band["replacement"]["count"] if band and band["replacement"] else 0,
            "sources":list(dict.fromkeys(sources+(band["sources"] if band else []))),
            "limitations":"; ".join(c["reason"] for c in parts)+(("; "+band["reason"]) if band else ""),
            "utilities_scope":"Incluídas conforme referência" if utilities["coverage"]=="not_applicable" else "Provisão ou pendência",
            "bedrooms":selected["group"]["bedrooms"] if selected and selected["kind"]=="monthly" else None,
            **({"conditional_contract_scenarios":band["conditional_contract_scenarios"]}
               if band and band.get("conditional_contract_scenarios") else {})}
