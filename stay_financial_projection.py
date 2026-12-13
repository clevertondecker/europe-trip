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


def stay_financial_scope(plan):
    window=housing_window(plan)
    away=sorted(day for day,destination in plan.get("assignments",{}).items()
                if window["checkin"]<=day<=window["checkout"]
                and outing_destination_id(destination)!=outing_destination_id(plan["base_city"]))
    return {"base_id":plan["base_city"],"window":window,"scenario":plan["budget_scenario"],
            "days":plan["total_days"]-plan["italy_days"],"country":base_country(plan["base_city"]),
            "away_days":away}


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
    # FIN08: fill the planning gap without booking or adopting a property.
    # Exact structured evidence and the original non-finalist path keep precedence.
    if plan["base_city"] in {"selestat","colmar","mulhouse","strasbourg","metz"} and not any(
            row["kind"]=="structured" for row,_ in candidates):
        from housing_finance_model import planning_housing_reference
        planning=planning_housing_reference(plan["base_city"],window,rows,evidence,eur_fx=eur_fx,chf_fx=chf_fx)
        if planning is not None:
            return _planning_housing_components(planning,window,eur_fx)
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
    from housing_finance_model import FEE_FIELDS
    known_fees={k:row["components"].get(k) for k in FEE_FIELDS if row["components"].get(k) is not None}
    if set(known_fees)==set(FEE_FIELDS) and all(v==0 for v in known_fees.values()):
        fees=_na("Sem taxa adicional na decomposição documentada da referência; revalidar 2027.")
    else:
        notes="; ".join(f"{k}: {currency} {v:g}" for k,v in known_fees.items())
        fees=_unknown("Taxas obrigatórias: atribuição frente à provisão geral não confirmada. "
                      +("Referências não somadas: "+notes if notes else "Nenhuma taxa completa documentada."))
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
    period=[window["checkin"],window["checkout"]]
    if planning["kind"]=="seasonal":
        r=planning["row"]
        rent=_component([_entry(r["id"],r["source_url"],r["checked_at"],"EUR","seasonal_stay_rent",
                                r["rent_eur"],1,eur_fx,period,r["reason"])],
                        "FIN08 — Referência sazonal individual de 2027, amostra única; hipótese de aluguel, não cotação nem média.")
        rent["source"]="FIN08 / tarifa sazonal publicada"
        fees=_unknown(f'Taxas fora do aluguel: limpeza EUR {r["cleaning_eur"]}; tributo hipotético EUR {r["tourist_tax_eur"]}. '
                      "Não somadas automaticamente: possível sobreposição com provisão geral e encargos desconhecidos.")
        return rent,fees,_unknown("Contas e internet: inclusão/custo não confirmados."),None
    group=planning["group"]
    samples=group["samples"]
    middle=group["central_samples"]
    conditions=("Hipótese de cobrança por períodos mensais inteiros, arredondados para cima; não regra contratual."
                if group["unit"]=="month" else "Hipótese proporcional da tarifa publicada por 30 dias.")
    entries=[_entry(s["id"],s["source_url"],s["checked_at"],"EUR","weighted_stay_rent",
                    s["rent_eur"],1/len(middle),eur_fx,period,conditions+" "+s["conditions"]) for s in middle]
    evidence="; ".join(f'{s["name"]}: EUR {s["rent_eur"]} ({s["source_url"]})' for s in samples)
    label=("Referência individual, amostra única" if len(samples)==1 else
           f'Mediana de {len(samples)} anúncios de mesmo escopo')
    rent=_component(entries,f"FIN08 — {label}; não é média de mercado nem cotação. "
                    f"Faixa de aluguel: EUR {group['min_eur']}–{group['max_eur']}. "
                    f"{conditions} Fontes: {evidence}. Preço para o casal, condições de trabalho e 2027 a validar.")
    rent["source"]="FIN08 / DATA47B / FIN02"
    # Each fee/deposit belongs to an alternative, not to the median as a property.
    # No automatic fee reconciliation against the indivisible tax provision.
    def stated(key,sample):
        value=sample[key]
        return "desconhecido" if value is None else f"EUR {value:g}"
    details="; ".join(f'{s["name"]}: limpeza {stated("cleaning_eur",s)}, '
                      f'caução {stated("deposit_eur",s)}' for s in samples)
    platform_note=(" MorningCroissant anuncia taxa de serviço do locatário entre EUR 149 e um mês "
                   "de aluguel, sem valor individual confirmado (https://www.morningcroissant.fr/page/frais-de-service, "
                   "consulta 12/12/2026)." if group["platform"]=="morningcroissant" else "")
    fees=_unknown("Limpeza, serviço e tributos não integralmente quantificados; não somar nem deduzir da provisão geral sem conciliação. "
                  "Cauções reembolsáveis fora da despesa; nenhuma propriedade selecionada. "
                  +details+"."+platform_note)
    utilities=(_na("Contas anunciadas incluídas na amostra; consumo excedente e condições ainda a validar.")
               if len(group["utilities_included"])==4 else
               _unknown("Contas parcialmente incluídas; custo das demais e internet efetiva a confirmar."))
    return rent,fees,utilities,None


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
    dates=[start+timedelta(days=i) for i in range(days)
           if (start+timedelta(days=i)).isoformat() not in scope["away_days"]]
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
                           "bebidas e complementos pendentes; datas de passeios atribuídas excluídas, "
                           "passeios não datados e consumo adicional a revisar. "+"; ".join(pending))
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


def researched_stay_estimate(plan,eur_fx,chf_fx,*,active=None,manual_components=()):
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
                groceries,dining=_food(plan,scope,eur_fx)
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
