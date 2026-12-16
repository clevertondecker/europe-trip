"""FIN02 read-only adapters; pricing and booking evidence retain original scope."""
from datetime import date, timedelta
from hashlib import sha256
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite
import json

from housing_assisted_model import validate_collection, eligible_market_price, stable_id
from quote_research_model import validate_quote, housing_quote_amount
from urllib.parse import urlsplit
import re
from money_units import known_brl

from data26a_housing_evidence_model import PRICES as DOCUMENTED_PRICES

PRICES=tuple(k for k in DOCUMENTED_PRICES if k!="refundable_deposit")
FEE_FIELDS=("cleaning_fee","service_fee","mandatory_taxes")
SUPPLEMENT_FIELDS=(*FEE_FIELDS,"utilities_total","refundable_deposit")

def listing_key(url):
    """Canonicalize known platform listing aliases, not unrelated catalogues."""
    if not url:
        return None
    p=urlsplit(url)
    host=(p.hostname or "").removeprefix("www.")
    if host in ("morningcroissant.fr","morningcroissant.com"):
        match=re.search(r"-(\d+)/?$",p.path)
        if match:
            return "morningcroissant:"+match.group(1)
    if host.startswith("airbnb.") and re.fullmatch(r"/rooms/\d+/?",p.path):
        return "airbnb:"+p.path.rstrip("/").split("/")[-1]
    if host == "flatio.com":
        match=re.fullmatch(r"/rent/apartment/(\d+)-[a-z0-9-]+/?", p.path)
        if match:
            return "flatio:"+match.group(1)
    if host == "immobilienscout24.de":
        match=re.fullmatch(r"/expose/(\d+)/?", p.path)
        if match:
            return "immoscout24:"+match.group(1)
    return host+p.path.rstrip("/") + ("?"+p.query if p.query else "")


def known_property_key(url):
    """Only established individual listing identities; never group catalogues."""
    key=listing_key(url)
    return key if key and key.startswith(("morningcroissant:", "airbnb:", "flatio:", "immoscout24:")) else None


def rec06_monthly_caveats(source, records):
    """Keep REC06's price precedence, not outdated claims of included costs.

    Only exact validated listing identities within the same base qualify;
    a newer price caveat is context, not a second financial observation.
    Unknown utilities must not be advertised as unconditionally included.
    """
    key = known_property_key(source["source_url"])
    matches = [row for row in records if key is not None
               and row["base_id"] == source["base_id"]
               and known_property_key(row["source_url"]) == key
               and row.get("price_source_caveat")]
    if not matches:
        return {}
    included = list(source.get("utilities_included", []))
    excluded = list(source.get("utilities_excluded", []))
    for row in matches:
        included = [k for k in included if row["utilities"].get(k) is True]
        excluded = [k for k in excluded if row["utilities"].get(k) is False]
    return {"caveats": list(dict.fromkeys(row["price_source_caveat"] for row in matches)),
            "utilities_included": included, "utilities_excluded": excluded}


def group_property_observations(rows):
    """Group same-property observations without merging different price scopes."""
    counts={}
    for row in rows:
        key=row.get("property_key") or known_property_key(row.get("source_url"))
        row["property_key"]=key
        if key is not None:
            group=(row["base_id"], key)
            counts[group]=counts.get(group,0)+1
    for row in rows:
        row["related_observations"]=counts.get((row["base_id"],row["property_key"]),1)
    return rows

def rec06_monthly_terms(row,window):
    """One policy for documented stay bounds and short-stay surcharge."""
    from rec08_economic_comparison_model import _add_months
    start,end=map(date.fromisoformat,(window["checkin"],window["checkout"]))
    minimum=end>=_add_months(start,row["minimum_months"])
    maximum_months=row.get("maximum_months")
    maximum=None if maximum_months is None else end<=_add_months(start,maximum_months)
    surcharge=row.get("short_stay_surcharge_eur_month")
    threshold=row.get("short_stay_threshold_months")
    applies=surcharge is not None and threshold is not None and end<_add_months(start,threshold)
    return {"applicable":minimum and maximum is not False and (surcharge is None or threshold is not None),
            "minimum_met":minimum,"maximum_met":maximum,"surcharge_applies":applies,
            "monthly":round(row["monthly_eur_incl_charges"]+(surcharge if applies else 0),2)}

def monthly_reference_terms(row, window):
    """DATA47B monthly asking-price bounds, not a total or a booking.
    
    Input must come from the validated DATA26A projection. Negotiated
    extensions and preliminary records never satisfy the minimum gate.
    """
    maximum = row["max_stay_months"]
    minimum_days = row.get("min_stay_days")
    terms = rec06_monthly_terms({
        "minimum_months": row["min_stay_months"] if row["min_stay_months"] is not None else 0,
        "maximum_months": maximum if type(maximum) is int else None,
        "monthly_eur_incl_charges": row["advertised_monthly"],
    }, window)
    if minimum_days is not None:
        start, end = map(date.fromisoformat, (window["checkin"], window["checkout"]))
        terms["minimum_met"] = (end - start).days >= minimum_days
    if row["min_stay_months"] is None and minimum_days is None:
        terms["minimum_met"] = None
    applicable = (row["evidence_state"] == "qualified"
                  and (minimum_days is None or row.get("platform") == "flatio")
                  and (type(maximum) is int or maximum == "unlimited")
                  and terms["minimum_met"] and terms["maximum_met"] is not False)
    return {"minimum_met": terms["minimum_met"],
            "maximum_met": True if maximum == "unlimited" else terms["maximum_met"],
            "applicable": applicable,
            "basis": ("historical_rented_reference" if row.get("historical_rented_since")
                      else "monthly_documentary_reference"),
            "complete_expense": False}


def monthly_group_applicable_count(group, references):
    """Count compatible documentary stay bounds without changing historical statistics."""
    applicable = {(r["platform"], r["listing_id"]) for r in references
                  if r["stay_terms"]["applicable"]}
    return sum((r["platform"], r["listing_id"]) in applicable for r in group["records"])


def structured_price_eligible(record):
    q,e=record["quote"],record["evaluation"]
    return (e["expense_total"] is not None and q["mandatory_fees_verified"] is True
            and q["travelers"]==2 and all(q[k] is True for k in
              ("private_entire_unit","furnished","short_stay_allowed","available_on_dates")))



def _row(kind, ident, base, name, currency, source, checked, **fields):
    return {"kind":kind,"id":kind+":"+str(ident),"base_id":base,"name":name,
            "currency":currency,"source_url":source,"checked_at":checked,
            "independently_verified":False,"amount":None,"unit":None,
            "components":{},"deposit":None,"complete_expense":False,
            "applicable":False,"limitations":[],"checkin":None,"checkout":None,
            "contract_terms":None,"cancellation_terms":None,"requires_confirmation":False,
            "quantity":1,"quote":None,"utilities_included":[], "utilities_excluded":[],**fields}


def _matches(row, window):
    return (row["checkin"],row["checkout"])==(window["checkin"],window["checkout"])


def monthly_finance_rows(records, window, seen):
    """DATA47B -> FIN02 estimate, shared with REC08. Validated public rows only.

    REC06 aliases retain their established conditions; qualified monthly
    records suppress older direct listing aliases even when incompatible.
    Do not infer special tariffs, additional fee classification or availability.
    """
    rows = []
    for x in records:
        if x.get("evidence_state") != "qualified":
            continue
        key = listing_key(x["source_url"])
        if key in seen:
            continue
        seen.add(key)
        terms = monthly_reference_terms(x, window)
        if (not terms["applicable"] or x.get("private_entire_unit") is not True
                or x.get("furnished") is not True or (x.get("capacity") or 0) < 2
                or x.get("price_terms") or x.get("seasonal_surcharges")
                or x.get("other_fee") is not None):
            continue
        basis = x["price_basis"]
        if basis not in ("advertised_calendar_month_with_listed_charges",
                         "advertised_monthly_total_undecomposed",
                         "advertised_average_per_30_days"):
            continue
        unit = "30_nights" if basis == "advertised_average_per_30_days" else "month"
        utilities = x["utilities"]
        included = [k for k, v in utilities.items() if v is True]
        excluded = [k for k, v in utilities.items() if v is False]
        unknown = [k for k, v in utilities.items() if v is None]
        notes = [
            "DATA47B: consulta " + x["checked_at"] + "; anúncio histórico, não cotação de 2027.",
            "Preço anunciado da unidade; confirmar tarifa para dois adultos e condições do contrato.",
            ("Média publicada por 30 dias; hipótese proporcional por noite."
             if unit == "30_nights" else
             "Preço mensal anunciado; pró-rata de 30 noites é hipótese, não regra contratual."),
            "Utilidades incluídas: " + (", ".join(included) or "não discriminadas"),
            "Utilidades excluídas: " + (", ".join(excluded) or "nenhuma explicitada"),
            "Utilidades desconhecidas: " + (", ".join(unknown) or "nenhuma"),
            "Taxas obrigatórias completas, disponibilidade, internet e espaço de trabalho não verificados.",
        ]
        if x.get("price_source_caveat"):
            notes.append(x["price_source_caveat"])
        rows.append(_row("monthly_data47b", x["platform"] + ":" + x["listing_id"],
                         x["base_id"], x["name"], x["currency"], x["source_url"], x["checked_at"],
                         amount=x["advertised_monthly"], unit=unit,
                         components={"cleaning_fee": x["cleaning_fee"]},
                         deposit=x["refundable_deposit"], applicable=True,
                         requires_confirmation=True, limitations=notes,
                         contract_terms="Limites anunciados: mínimo " + str(
                             x.get("min_stay_days") or x["min_stay_months"]) +
                             (" dias" if x.get("min_stay_days") is not None else " mês(es)") +
                             "; máximo " + str(x["max_stay_months"]) + ".",
                         utilities_included=included, utilities_excluded=excluded,
                         monthly_reference= x,
                         planning_window=[window["checkin"], window["checkout"]]))
    return rows


def housing_finance_options(window, research, evidence, rec06, market_records=(), simple_quotes=(), plan_id=None):
    """Adapters consume validated source projections, never mutate storage or infer availability."""
    start,end=map(date.fromisoformat,(window["checkin"],window["checkout"]))
    if (end-start).days!=window["nights"] or not 1<=window["nights"]<=100 or window.get("travelers",2)!=2:
        raise ValueError("Janela de hospedagem inconsistente")
    cities={c["id"]:c for c in research["cities"]}
    rows=[]
    seen_direct=set()
    for x in rec06["housing"]:
        base=x["base_id"]
        if base not in cities:
            continue
        terms=rec06_monthly_terms(x,window)
        minimum=terms["minimum_met"]
        surcharge=x.get("short_stay_surcharge_eur_month")
        known_surcharge=surcharge is None or x.get("short_stay_threshold_months") is not None
        monthly=terms["monthly"]
        context=rec06_monthly_caveats(x, evidence.get("monthly_offers", {}).get("records_by_base", {}).get(base, []))
        included=context.get("utilities_included", x["utilities_included"])
        excluded=context.get("utilities_excluded", x["utilities_excluded"])
        notes=["Anúncio histórico; disponibilidade, condições de cobrança, contas e taxas a confirmar.",
               "Utilidades anunciadas incluídas: "+(", ".join(included) or "não discriminadas"),
               "Utilidades anunciadas excluídas: "+(", ".join(excluded) or "não discriminadas"),
               x["remote_work_note"], *context.get("caveats", [])]
        if terms["surcharge_applies"]:
            notes.append(f"Sobretaxa mensal anunciada de €{surcharge} já incluída na referência.")
        if not minimum:
            notes.append("Janela inferior à estadia mínima anunciada.")
        maximum_months=x.get("maximum_months")
        if terms["maximum_met"] is False:
            notes.append("Janela superior à estadia máxima anunciada.")
        elif maximum_months is None:
            notes.append("Estadia máxima não documentada; confirmar condições.")
        contract=f'Estadia mínima anunciada: {x["minimum_months"]} mês(es).'
        if maximum_months is not None:
            contract+=f" Estadia máxima anunciada: {maximum_months} mês(es)."
        if not known_surcharge:
            notes.append("Aplicabilidade da sobretaxa desconhecida.")
        if x.get("cleaning_eur") is not None:
            notes.append("Limpeza anunciada separadamente; verificar inclusão e conciliar com taxas.")
        seen_direct.add(listing_key(x["source_url"]))
        rows.append(_row("historical_rec06",listing_key(x["source_url"]),base,x["name"],"EUR",x["source_url"],x["checked_at"],
                         amount=monthly,unit="month",components={"cleaning_fee":x.get("cleaning_eur")},
                         deposit=x.get("deposit_eur"),applicable=terms["applicable"],
                          utilities_included=included,utilities_excluded=excluded,
                         limitations=notes,contract_terms=contract))
    for base, records in evidence.get("monthly_offers", {}).get("records_by_base", {}).items():
        if base in cities:
            rows.extend(monthly_finance_rows(records, window, seen_direct))
    for base,city in cities.items():
        for x in city["housing_offers"]:
            direct=x.get("listing_url")
            if direct and listing_key(direct) in seen_direct:
                continue
            rows.append(_row("historical_expanded",base+":"+str(x["listing_ref"]),base,x["observed_title_or_address"],
                             "EUR",direct or x.get("catalogue_url"),x.get("checked_at"),
                             amount=x["monthly_eur"],unit="month",
                              applicable=x.get("two_adults_confirmed") is not False,
                              requires_confirmation=True,
                             limitations=["Preço anunciado histórico; estadia mínima, encargos, elegibilidade e disponibilidade não comprovados."]))
    for base,group in evidence["quotes"]["by_base"].items():
        for g in group["groups"]:
            for record in g["records"]:
                q,e=record["quote"],record["evaluation"]
                scope={"checkin":q["checkin"],"checkout":q["checkout"]}
                complete=(e["expense_total"] is not None and q["mandatory_fees_verified"] is True)
                eligible=structured_price_eligible(record)
                rows.append(_row("structured",record["id"],base,record["listing_id"],q["currency"],
                    q["source_url"],q["checked_at"],amount=e["expense_total"],unit="stay",
                    components={k:q.get(k) for k in PRICES},deposit=q.get("refundable_deposit"),
                    complete_expense=complete,applicable=eligible and _matches(scope,window),
                    requires_confirmation=not all(q[k] is True for k in ("internet_verified","work_space_verified","kitchen_verified","laundry_verified","station_access_verified")),
                    limitations=["Observação documental, não verificada ao vivo.",*record["missing_requirements"]],
                    contract_terms=record["contract_terms"],cancellation_terms=record["cancellation_terms"],**scope))
    for base,items in evidence["candidates"]["by_base"].items():
        for x in items:
            booking_key = ("booking:" + x["id"].split(":booking-", 1)[1]
                           if re.fullmatch(re.escape(base) + r":booking-\d+", x["id"])
                           and any(o["unit"] == "displayed_stay_total" for o in x.get("planning_observations", []))
                           else None)
            rows.append(_row("candidate",x["id"],base,x["name"],None,x["source_url"],x["checked_at"],
                         property_key=booking_key,
                         limitations=["Candidato documental sem cotação, taxas, caução ou disponibilidade comprovadas."]))
            for obs in x.get("planning_observations", []):
                if obs["unit"] == "displayed_stay_total":
                    rows.append(_row("preliminary_stay_total",
                        x["id"] + ":" + obs["checkin"] + ":" + obs["checkout"],
                        base, x["name"], obs["currency"], obs["source_url"], x["checked_at"],
                        amount=obs["amount"], unit="displayed_stay_total",
                        property_key=booking_key,
                        checkin=obs["checkin"], checkout=obs["checkout"],
                        components=dict(obs["components"]),
                        requires_confirmation=True, applicable=False,
                        limitations=["Total publicado para as datas e dois adultos; referência de pesquisa, não cotação adotável.",
                                     "Encargos publicados agregados já incluídos; não são apenas tributo turístico. Outros encargos e caução a confirmar.",
                                     "Disponibilidade, condições de reserva e adequação ao trabalho remoto a confirmar."]))
                    continue
                rows.append(_row("preliminary_monthly", x["id"] + ":" + obs["checkin"] + ":" + obs["checkout"],
                    base, x["name"], obs["currency"], obs["source_url"], x["checked_at"],
                    amount=obs["amount"], unit="displayed_monthly",
                    checkin=obs["checkin"], checkout=obs["checkout"],
                    components={"mandatory_taxes":obs["components"]["tax"]},
                    requires_confirmation=True, applicable=False,
                    limitations=["Preço mensal exibido para as datas e dois adultos; não é total integral nem cotação adotável.",
                                 "Imposto discriminado já incluído no preço anunciado; demais encargos e caução a confirmar.",
                                 "Mesa confortável para duas pessoas e internet adequada a confirmar; dois escritórios opcionais."]))
    for x in validate_collection(list(market_records),list(cities)):
        scope={"checkin":x["checkin"],"checkout":x["checkout"]}
        complete=x["mandatory_fees_included"] is True and x["total"] is not None
        eligible=eligible_market_price(x)
        rows.append(_row("assisted",stable_id(x),x["base_id"],x["name"],x["currency"],x["source_url"],
                    x["checked_at"],amount=x["total"],unit="stay",deposit=x["refundable_deposit"],
                    complete_expense=complete,applicable=eligible and _matches(scope,window),
                    limitations=["Total inclusivo declarado pelo usuário; componentes não discriminados.",
                                 "Disponibilidade e internet não confirmadas independentemente."],
                    contract_terms=x["commercial_terms"] or x["payment_terms"],
                    cancellation_terms=x["cancellation_terms"],requires_confirmation=x["available_on_dates"] is not True,**scope))
    for raw in simple_quotes:
        q=validate_quote(raw)
        if (q["plan_id"]!=plan_id or q["category"]!="housing" or
                q["city_id"] not in cities or q["travelers"]!=2):
            continue
        scope={"checkin":q["start_date"],"checkout":q["end_date"]}
        unit=q["unit"]
        qty=q["quantity"]
        try:
            housing_quote_amount(q)
            valid=True
        except ValueError:
            valid=False
        rows.append(_row("simple",q["id"],q["city_id"],q["name"],q["currency"],q["source_url"],
                         q["researched_at"],amount=float(Decimal(q["amount"])),unit=unit,
                         applicable=valid and _matches(scope,window),quantity=qty,quote=q,requires_confirmation=True,
                         limitations=["Cotação simples; taxas, contas, caução e condições não discriminadas. "
                                      "Utilizar somente como hipótese de aluguel, não como total inclusivo."],**scope))
    for row in rows:
        row["planning_window"]=[window["checkin"],window["checkout"]]
    return group_property_observations(rows)


def dated_stay_context(scope, window, rows, *, eur_fx):
    """Descriptive prices for the exact stay; never consumed by the ledger.

    Only explicitly curated Booking property identities, same currency and
    window. Keep price+published fees paired; no inferred missing charges.
    Duplicate observations of one identity are counted once; conflicting
    observations are omitted rather than choosing the cheapest.
    """
    from collections import defaultdict
    from statistics import median
    from money_units import amount
    fx = amount(eur_fx, strictly_positive=True)
    grouped = defaultdict(dict)
    conflicts = defaultdict(set)
    scope = set(scope)
    for row in rows:
        if (row["kind"] != "preliminary_stay_total" or row["base_id"] not in scope
                or row["currency"] != "EUR" or not _matches(row, window)
                or window.get("travelers", 2) != 2 or not row.get("property_key")
                or row["applicable"] or row["complete_expense"]):
            continue
        base, ident = row["base_id"], row["property_key"]
        value = Decimal(str(row["amount"]))
        components = tuple(sorted(row["components"].items()))
        prior = grouped[base].get(ident)
        if prior is not None and (prior["amount"], prior["components"]) != (value, components):
            conflicts[base].add(ident)
        grouped[base][ident] = {"amount": value, "components": components, "name": row["name"],
                                "source_url": row["source_url"], "property_key": ident}
    results = []
    for base, items in sorted(grouped.items()):
        samples = sorted((v for ident, v in items.items() if ident not in conflicts[base]),
                         key=lambda r: (r["amount"], r["property_key"]))
        if not samples:
            continue
        values = [r["amount"] for r in samples]
        n = len(values)
        central = median(values)
        band = {"min": values[0], "median": central, "max": values[-1]}
        sensitivity = (max(abs(median(values[:i]+values[i+1:])-central)/central
                           for i in range(n)) if n >= 2 else None)
        results.append({"base_id": base, "count": n, "conflicts_excluded": len(conflicts[base]),
                        "window": [window["checkin"], window["checkout"]],
                        "eur": band,
                        "brl": {k:(v*fx).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
                                for k,v in band.items()},
                        "leave_one_out_max_fraction": sensitivity,
                        "samples": samples, "adoptable": False,
                        "coverage": "limited", "independently_verified": False})
    return results


def evidence_token(row,window,context):
    """A selection is invalidated by changed price, conditions, dates or identity."""
    return sha256(json.dumps([row,window,context],sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def _brl(value,currency,eur_fx,chf_fx):
    if value is None:
        return None
    if type(value) not in (int,float) or not isfinite(value) or value<0:
        raise ValueError("Valor de hospedagem inválido")
    if currency=="BRL":
        return round(value,2)
    if currency not in ("EUR","CHF"):
        raise ValueError("Moeda sem conversão")
    return known_brl({currency:value},eur_fx,chf_fx)


def monthly_stay_amount(monthly, nights, charged_months=None):
    if charged_months is not None and (type(charged_months) is not int or not 1<=charged_months<=12):
        raise ValueError("Quantidade de meses cobrados inválida")
    return monthly*(charged_months if charged_months is not None else nights/30)


def housing_finance_hypothesis(row,window,*,eur_fx,chf_fx,charged_months=None,supplements=None):
    """One alternative only. Return replacement rent, separately reconciled fees and deposit."""
    if not row["applicable"] or row["amount"] is None:
        raise ValueError("Referência não aplicável à janela selecionada")
    if (date.fromisoformat(window["checkout"])-date.fromisoformat(window["checkin"])).days!=window["nights"] or not 1<=window["nights"]<=100:
        raise ValueError("Janela de hospedagem inconsistente")
    if row.get("planning_window")!=[window["checkin"],window["checkout"]] or window.get("travelers",2)!=2:
        raise ValueError("Reavalie a referência na janela e composição atuais")
    if charged_months is not None and row["unit"]!="month":
        raise ValueError("Mensalidades só se aplicam a referências mensais")
    if row["kind"] in ("structured","assisted","simple") and not _matches(row,window):
        raise ValueError("Datas não equivalentes; não extrapolar cotação")
    if row["kind"]=="simple":
        amount=float(housing_quote_amount(row["quote"],charged_months=charged_months))
    elif row["unit"]=="month":
        amount=monthly_stay_amount(row["amount"],window["nights"],charged_months)
    elif row["unit"]=="30_nights":
        amount=monthly_stay_amount(row["amount"],window["nights"])
    elif row["unit"]=="night":
        amount=row["amount"]*window["nights"]
    elif row["unit"]=="stay":
        amount=row["amount"]
    else:
        raise ValueError("Unidade sem interpretação financeira")
    values={k:row["components"].get(k) for k in PRICES[1:]}
    values["refundable_deposit"]=row["deposit"]
    if row["kind"]=="structured":
        amount=row["components"]["rent_total"]
    supplements=supplements or {}
    allowed=missing_supplement_fields(row)
    if set(supplements)-set(allowed):
        raise ValueError("Componente já incluído ou conhecido; não duplicar")
    for k,v in supplements.items():
        if v is not None:
            _brl(v,row["currency"],eur_fx,chf_fx)
            values[k]=v
    fee=sum(values[k] or 0 for k in FEE_FIELDS)
    utilities=values["utilities_total"] or 0
    rent=_brl(amount,row["currency"],eur_fx,chf_fx)
    fee_brl=_brl(fee,row["currency"],eur_fx,chf_fx)
    utilities_brl=_brl(utilities,row["currency"],eur_fx,chf_fx)
    fees=round(fee_brl+utilities_brl,2)
    deposit=_brl(values["refundable_deposit"],row["currency"],eur_fx,chf_fx)
    expense=round(rent+fees,2)
    return {"rent_brl":rent,"fees_brl":fees,"reconcilable_fee_brl":fee_brl,
            "utilities_brl":utilities_brl,"deposit_brl":deposit,
            "known_expense_brl":expense,"complete_expense":row["complete_expense"],
            "housing_resources_brl":round(expense+deposit,2) if deposit is not None else None,
            "independently_verified":False}

def missing_supplement_fields(row):
    """Inclusive totals forbid fee additions; known zero is not unknown."""
    allowed=[]
    if not row["complete_expense"]:
        allowed.extend(k for k in FEE_FIELDS if row["components"].get(k) is None)
    # Assisted inclusive mandatory fees do not imply all utilities or internet.
    # Structured prices explicitly account for utility totals.
    all_monthly_utilities_included = (row["kind"] == "monthly_data47b" and
        all(row["monthly_reference"]["utilities"].get(k) is True
            for k in ("water", "electricity", "heating", "internet")))
    if (row["kind"]!="structured" and not all_monthly_utilities_included
            and row["components"].get("utilities_total") is None):
        allowed.append("utilities_total")
    if row["deposit"] is None:
        allowed.append("refundable_deposit")
    return allowed


def comparison_housing_reference(saved, window, *, plan_id, identity, scope):
    """Read the existing REC08 adoption only if its original context still matches."""
    housing=(saved or {}).get("housing") or {}
    origin=housing.get("housing_origin") or {}
    if (origin.get("finance_context")!=[plan_id,identity] or
            origin.get("finance_scope")!=scope or
            origin.get("finance_window")!=[window["checkin"],window["checkout"]]):
        return None
    if origin.get("kind")=="market" and origin.get("window")!=origin["finance_window"]:
        return None  # A cross-window REC08 estimate is not a FIN02 stay quote.
    if not origin.get("finance_id"):
        return None
    return {"id":origin["finance_id"],"source_url":origin.get("source_url"),
            "reference_amount_eur":origin.get("reference_amount_eur"),
            "previous_amount_eur":housing.get("amount")}


def housing_reconciliation_limit(hypothesis, tax_provision_brl):
    """Only identified non-utility fees may replace the historical provision."""
    if tax_provision_brl is None:
        return 0.
    return max(0.,min(float(tax_provision_brl),hypothesis["reconcilable_fee_brl"]))


# FIN08: published seasonal tariff context, never an adoptable FIN02 offer.
def load_seasonal_housing_tariffs():
    from pathlib import Path
    from evidence_validation import is_https_url, parse_iso_date
    payload=json.loads((Path(__file__).resolve().parent/"data"/"housing_seasonal_tariffs_2027.json").read_text(encoding="utf-8"))
    if set(payload)-{"planning_alternatives"}!={"schema_version","tariffs"} or payload["schema_version"]!=1:
        raise ValueError("Catálogo sazonal incompatível")
    seen=set()
    for row in payload["tariffs"]:
        if (set(row)-{"duration_pricing"}!={"id","base_id","name","source_url","checked_at","bands","cleaning_eur",
                       "tax_per_person_night_eur","deposit_eur","limitations"}
                or row["id"] in seen or not row["id"].startswith(row["base_id"]+":")
                or not is_https_url(row["source_url"]) or not row["limitations"] or not row["bands"]):
            raise ValueError("Referência sazonal inválida")
        seen.add(row["id"])
        checked=parse_iso_date(row["checked_at"])
        last=None
        for band in row["bands"]:
            a,b=map(parse_iso_date,(band["start"],band["end"]))
            if (set(band)!={"start","end","weekly_eur","nightly_eur","min_nights"}
                    or a.year!=2027 or b.year!=2027 or checked>a or a>=b or last and a<last
                    or type(band["min_nights"]) is not int or band["min_nights"]<1
                    or any(type(band[k]) not in (int,float) or not isfinite(band[k]) or band[k]<=0
                           for k in ("weekly_eur","nightly_eur"))):
                raise ValueError("Faixa sazonal inválida")
            last=b
        duration=row.get("duration_pricing")
        if duration is not None:
            if (not isinstance(duration,dict) or set(duration)!={"weekly_totals_eur","extra_week_eur","max_months"}
                    or not isinstance(duration["weekly_totals_eur"],list)
                    or len(duration["weekly_totals_eur"])!=4
                    or any(type(v) not in (int,float) or not isfinite(v) or v<=0
                           for v in [*duration["weekly_totals_eur"],duration["extra_week_eur"]])
                    or sorted(duration["weekly_totals_eur"])!=duration["weekly_totals_eur"]
                    or type(duration["max_months"]) is not int or not 1<=duration["max_months"]<=12):
                raise ValueError("Tarifa por duração inválida")
        for k in ("cleaning_eur","tax_per_person_night_eur","deposit_eur"):
            v=row[k]
            if v is None and k=="deposit_eur":
                continue
            if type(v) not in (int,float) or not isfinite(v) or v<0:
                raise ValueError("Encargo sazonal inválido")
    return payload["tariffs"]


def _replacement_housing_context(base,window):
    """Documentary substitution stress, not a comparable monthly sample."""
    from pathlib import Path
    payload=json.loads((Path(__file__).resolve().parent/"data"/"housing_seasonal_tariffs_2027.json").read_text(encoding="utf-8"))
    start=date.fromisoformat(window["checkin"])
    nights=window["nights"]
    months={(start+timedelta(days=i)).month for i in range(nights)}
    cold=sum((start+timedelta(days=i)).month in (10,11,12,1,2,3) for i in range(nights))
    weeks,remainder=divmod(nights,7)
    result=[]
    for r in payload.get("planning_alternatives",[]):
        if r["base_id"]!=base or not months<=set(r["months"]):
            continue
        # September early-season Pâtissier prices differ; no extrapolation.
        if r["id"].startswith("patissier-") and start.month==9 and start.day<15:
            continue
        D=lambda v:Decimal(str(v))
        if remainder and r["nightly_eur"] is None:
            continue
        rent=D(r["weekly_eur"])*weeks+D(r["nightly_eur"] or 0)*remainder
        if r.get("monthly_eur") is not None:
            from rec08_economic_comparison_model import _add_months
            end=date.fromisoformat(window["checkout"])
            billing=1
            while _add_months(start,billing)<end:
                billing+=1
            rent=min(rent,D(r["monthly_eur"])*billing)
        # Unknown charges: use the same existing researched proxies, not zero.
        cleaning=D(r["cleaning_eur"] if r["cleaning_eur"] is not None else 150)
        tax=D(r["tax_person_night_eur"] if r["tax_person_night_eur"] is not None else 3)*2*nights
        heating=(D(r["heating_cold_night_eur"])*cold if r["heating_cold_night_eur"] is not None
                 else D(1521)*(nights+D("0.5")*cold)/365)
        other=D(r["other_eur"] if r["other_eur"] is not None else 0)
        result.append({**r,"rent_eur":rent,"expense_eur":rent+cleaning+tax+heating+other})
    return result


def seasonal_housing_context(base_ids, window, *, eur_fx, chf_fx):
    """Read-only illustration; dates are exclusive at checkout.
    
    Whole weeks plus residual nights is an explicit billing assumption.
    Do not extrapolate across bands or infer discounts or tax caps.
    """
    start,end=map(date.fromisoformat,(window["checkin"],window["checkout"]))
    nights=(end-start).days
    if (type(window["nights"]) is not int or nights!=window["nights"]
            or not 1<=nights<=100 or window.get("travelers")!=2):
        raise ValueError("Janela sazonal incompatível")
    rows=[]
    for row in load_seasonal_housing_tariffs():
        if row["base_id"] not in base_ids:
            continue
        bands=row["bands"]
        matching=[b for b in bands if date.fromisoformat(b["start"])<=start
                  and end<=date.fromisoformat(b["end"]) and nights>=b["min_nights"]]
        rent=tourist=subtotal=None
        reason="Janela fora de uma única faixa publicada ou mínimo não atendido; não extrapolar."
        if len(matching)==1:
            band=matching[0]
            weeks,remainder=divmod(nights,7)
            duration=row.get("duration_pricing")
            if duration is None:
                rent=Decimal(str(band["weekly_eur"]))*weeks+Decimal(str(band["nightly_eur"]))*remainder
                reason="Hipótese: semanas completas + noites restantes à tarifa diária."
            else:
                from rec08_economic_comparison_model import _add_months
                if end>_add_months(start,duration["max_months"]):
                    reason="Janela superior à duração máxima anunciada."
                elif remainder or not weeks:
                    reason="Tarifa longa publicada por semanas completas; dias restantes não cotados."
                else:
                    totals=duration["weekly_totals_eur"]
                    rent=Decimal(str(totals[min(weeks,4)-1]))+Decimal(str(duration["extra_week_eur"]))*max(weeks-4,0)
                    reason="Hipótese de tarifa regressiva publicada por semanas completas; sem extrapolar diárias."
            if rent is not None:
                tourist=Decimal(str(row["tax_per_person_night_eur"]))*2*nights
                subtotal=rent+Decimal(str(row["cleaning_eur"]))+tourist
                reason+=" Tributo anunciado para todas as noites, sem confirmação de limite."
        rows.append({**{k:row[k] for k in ("id","base_id","name","source_url","checked_at","cleaning_eur","deposit_eur")},
                     "nights":nights,
                     "tariffs":"; ".join(f"{b['start']} a {b['end']} (saída): EUR {b['weekly_eur']}/semana, "
                                         f"{b['nightly_eur']}/noite, mínimo {b['min_nights']} noites" for b in bands)
                               + (" · Faixas de 1/2/3/4 semanas: EUR "+"/".join(str(v) for v in row["duration_pricing"]["weekly_totals_eur"])
                                  +f"; semana adicional EUR {row['duration_pricing']['extra_week_eur']}" if row.get("duration_pricing") else ""),
                     "duration_pricing":row.get("duration_pricing"),
                     "rent_eur":rent,"tourist_tax_eur":tourist,"partial_expense_eur":subtotal,
                     "partial_expense_brl":_brl(float(subtotal),"EUR",eur_fx,chf_fx) if subtotal is not None else None,
                     "reason":reason+" "+row["limitations"],"confirmed_total_eur":None,
                     "availability_confirmed":False,"adoptable":False})
    return rows


def planning_central_samples(samples, price_key):
    """FIN08 median contributors; preserve their paired price components."""
    ordered=sorted(samples,key=lambda x:(x[price_key],x["id"]))
    n=len(ordered)
    if not n:
        raise ValueError("Amostra de moradia vazia")
    return ordered,ordered[(n-1)//2:n//2+1]


def planning_housing_groups(base_ids, window, rows, evidence):
    """Same-scope documentary rent scenarios using existing FIN02 adapters.

    No new quote or adoption path. Use rounded-up rolling monthly periods
    as a conservative planning assumption, not a landlord billing rule.
    Separate bedroom counts, platforms, price units and utility inclusions.
    """
    from collections import defaultdict
    from rec08_economic_comparison_model import _add_months
    start,end=map(date.fromisoformat,(window["checkin"],window["checkout"]))
    if (window.get("travelers")!=2 or (end-start).days!=window["nights"]
            or not 1<=window["nights"]<=100):
        raise ValueError("Janela de planejamento inválida")
    months=1
    while _add_months(start,months)<end:
        months+=1
    groups=defaultdict(list)
    seen=set()
    for base in sorted(set(base_ids)):
        records=evidence["monthly_offers"]["records_by_base"].get(base,[])
        qualified={listing_key(x["source_url"]):x for x in records
                   if x.get("bedrooms",0)>=1 and x.get("source_status")=="individual_rechecked"
                   and monthly_reference_terms(x,window)["applicable"]
                   and not x.get("price_terms") and not x.get("seasonal_surcharges")
                   and x.get("other_fee") is None}
        for row in rows:
            key=listing_key(row.get("source_url"))
            source=qualified.get(key)
            if (row["base_id"]!=base or (base,key) in seen or source is None
                    or row["kind"] not in ("monthly_data47b","historical_rec06")
                    or not row["applicable"] or row["currency"]!="EUR"
                    or row["amount"] is None or row["unit"] not in ("month","30_nights")):
                continue
            utilities=tuple(source["utilities"][k] for k in ("water","electricity","heating","internet"))
            # Unknown inclusion cannot create a comparable group. Internet
            # explicitly excluded is not a usable remote-work reference.
            if None in utilities or utilities[-1] is not True:
                continue
            included=tuple(k for k,v in zip(("water","electricity","heating","internet"),utilities) if v)
            quantity=months if row["unit"]=="month" else Decimal(window["nights"])/30
            cost=Decimal(str(row["amount"]))*quantity
            cost=cost.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
            groups[(base,source["platform"],source["bedrooms"],row["unit"],included)].append(
                {"id":row["id"],"source_url":row["source_url"],"checked_at":source.get("source_rechecked_at") or row["checked_at"],
                 "name":row["name"],"rent_eur":cost,"monthly_eur":row["amount"],
                 "quantity":quantity,"cleaning_eur":row["components"].get("cleaning_fee"),
                 "deposit_eur":row["deposit"],
                 "conditions":"; ".join(row["limitations"])+" "+source["notes"]})
            seen.add((base,key))
    result=[]
    for (base,platform,bedrooms,unit,included),samples in groups.items():
        samples,middle=planning_central_samples(samples,"rent_eur")
        n=len(samples)
        central=sum((s["rent_eur"] for s in middle),Decimal(0))/len(middle)
        result.append({"base_id":base,"platform":platform,"bedrooms":bedrooms,"unit":unit,
                       "utilities_included":included,"count":n,"samples":samples,
                       "central_eur":central,"min_eur":samples[0]["rent_eur"],
                       "max_eur":samples[-1]["rent_eur"],"central_samples":middle,
                       "billing_months":months if unit=="month" else None,
                       "confidence":"limited" if n<5 else "documentary_sample",
                       "cleaning_documented_count":sum(s["cleaning_eur"] is not None for s in samples),
                       "deposit_documented_count":sum(s["deposit_eur"] is not None for s in samples),
                       "confirmed_total_eur":None,"adoptable":False})
    return sorted(result,key=lambda g:(g["base_id"],-len(g["utilities_included"]),
                    g["bedrooms"],-g["count"],g["platform"],g["unit"],g["utilities_included"]))


def planning_housing_reference(base,window,rows,evidence,*,eur_fx,chf_fx):
    """Choose a transparent planning reference, not a property or market mean.

    Prefer a group with all core utilities, one bedroom, and the largest
    like-for-like sample. When the scope is sparse, a dated seasonal tariff
    is preferred to an incomplete monthly asking price. No price-based ranking.
    """
    groups=planning_housing_groups([base],window,rows,evidence)
    full=[g for g in groups if len(g["utilities_included"])==4]
    seasonal=[r for r in seasonal_housing_context([base],window,eur_fx=eur_fx,chf_fx=chf_fx)
              if r["rent_eur"] is not None]
    if len(seasonal)==1 and not any(g["count"]>=3 for g in full):
        return {"kind":"seasonal","row":seasonal[0],"groups":groups}
    if full:
        group=full[0]
    elif len(seasonal)==1:
        return {"kind":"seasonal","row":seasonal[0],"groups":groups}
    elif groups:
        group=groups[0]
    else:
        return None
    # A tie on suitability is unresolved, not a reason to select cheaper.
    rank=lambda g:(len(g["utilities_included"]),g["bedrooms"],g["count"])
    if sum(rank(g)==rank(group) for g in groups)>1:
        return None
    return {"kind":"monthly","group":group,"groups":groups}


def paid_month_housing_reference(base,window,rows,evidence,*,eur_fx,chf_fx):
    """Conditional fallback for stays just short of a documented full month.

    Pay one complete calendar month, leaving before its end; do not alter
    the itinerary, prorate a monthly display, or qualify a shorter contract.
    Exact/ordinary planning and dated partial observations take precedence
    in the stay producer. Only individually checked monthly records with
    known compatible terms may enter the existing like-for-like groups.
    """
    from rec08_economic_comparison_model import _add_months
    start,end=map(date.fromisoformat,(window["checkin"],window["checkout"]))
    paid_end=_add_months(start,1)
    if (window.get("travelers")!=2 or (end-start).days!=window["nights"]
            or not 28<=window["nights"]<=30 or not 0<(paid_end-end).days<=3):
        return None
    paid={**window,"checkout":paid_end.isoformat(),"nights":(paid_end-start).days}
    records=evidence.get("monthly_offers",{}).get("records_by_base",{}).get(base,[])
    records=[r for r in records if r.get("min_stay_months")==1
             and r.get("min_stay_days") is None
             and monthly_reference_terms(r,paid)["applicable"]]
    if not records:
        return None
    # Reuse FIN02's historical alias and surcharge rules for the paid
    # window. Do not turn the new window into an eligible adoption.
    from rec06_base_research_model import load_rec06
    filtered={"monthly_offers":{"records_by_base":{base:records}},
              "quotes":{"by_base":{}},"candidates":{"by_base":{}}}
    # Only this base's REC06 aliases can qualify; avoid rebuilding the
    # expanded research and unrelated catalogue rows for the paid window.
    rec06={"housing":[r for r in load_rec06()["housing"] if r["base_id"]==base]}
    research={"cities":[{"id":base,"housing_offers":[]}]}
    monthly=housing_finance_options(paid,research,filtered,rec06)
    monthly=[r for r in monthly if r["unit"]=="month"]
    groups=planning_housing_groups([base],paid,monthly,filtered)
    if not groups:
        return None
    group=groups[0]
    rank=lambda g:(len(g["utilities_included"]),g["bedrooms"],g["count"])
    if sum(rank(g)==rank(group) for g in groups)>1:
        return None
    return {"kind":"monthly","group":group,"groups":groups,
            "paid_month_window":paid}

# Planning references, not supplier quotes. Documented ranges from the source
# audit are kept here beside the existing FIN02 planning adapter.
_SERVICE_URL="https://www.morningcroissant.fr/page/frais-de-service"
_PAP_SERVICE_URL="https://www.papvacances.fr/tarifs"
_ENERGY_URL="https://www.totalenergies.fr/particuliers/electricite/tout-savoir-electricite/consommation-electricite"
_ENERGY_HIGH_URL="https://www.lesfurets.com/energie/guide/facture-moyenne-electricite-appartement"
_INSURANCE_URL="https://www.lesfurets.com/assurance-habitation/contrat/prix"


def planning_housing_band(planning,window):
    """Complementary planning range. One central amount drives FIN07.
    
    Existing min/central/max are descriptive, not guaranteed market prices.
    Small samples use observed interior dispersion or a documented
    replacement stress. No new scenario ledger and no implied probability.
    """
    D=lambda v:Decimal(str(v))
    cents=lambda v:v.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
    nights=window["nights"]
    start=date.fromisoformat(window["checkin"])
    cold=sum((start+timedelta(days=i)).month in (10,11,12,1,2,3) for i in range(nights))
    # Published 50 m² / two occupants: EUR 485–775 annually, excluding
    # subscription; second source EUR 1521 including subscription.
    # Conservative proxy for autumn: 1521 annual profile, with a 50%
    # uplift on cold nights (explicit stress assumption, not tariff).
    energy=[D(485)*nights/365,D(775)*(nights+D("0.5")*cold)/365,
            D(1521)*(nights+D("0.5")*cold)/365]
    service=[D(0)]*3
    insurance=[D(0)]*3
    if planning["kind"]=="seasonal":
        r=planning["row"]
        rent=[D(r["rent_eur"])]*3
        cleaning=[D(r["cleaning_eur"])]*3
        tax=[D(r["tourist_tax_eur"])]*3
        deposit=[r["deposit_eur"]]*3
        # PAP: pagamento direto sem taxa ou reserva com 6% para o viajante.
        # O ponto central de 3% é premissa de planejamento, não taxa contratual.
        if "papvacances.fr/" in r["source_url"]:
            service=[D(0),rent[1]*D("0.03"),rent[2]*D("0.06")]
        if r["base_id"]=="selestat":
            # Pâtissier publica EUR4/dia out–abr; anúncio PAP histórico EUR6/dia.
            # Use o maior proxy, nunca dois encargos de aquecimento simultâneos.
            energy[1]=max(energy[1],D(4)*cold)
            energy[2]=max(energy[2],D(6)*cold)
        if r.get("duration_pricing") and r["base_id"]=="haguenau":
            # Published supplement EUR40/month Nov–Mar; partial month
            # billed in full in central/conservative planning.
            winter={(day.year,day.month) for i in range(nights)
                    if (day:=start+timedelta(days=i)).month in (11,12,1,2,3)}
            energy=[D(40)*sum((start+timedelta(days=i)).month in (11,12,1,2,3)
                              for i in range(nights))/30,D(40)*len(winter),D(40)*len(winter)]
        count=1
        note=("Tarifa sazonal individual; aluguel fixo na faixa. Limpeza e tributo anunciados; "
              "PAP: serviço de 0% a 6% sobre aluguel (3% como ponto central); modalidade e base de incidência a confirmar. "
              "Seguro e demais condições pendentes. Energia estimada, não medida; Sélestat usa também proxy local de aquecimento.")
    else:
        g=planning["group"]
        samples=g["samples"]; count=len(samples)
        center=D(g["central_eur"])
        ordered,middle=planning_central_samples(samples,"rent_eur")
        # Bound the cost using a whole observed rental alternative, not the
        # independently cheapest rent, cheapest cleaning and cheapest deposit.
        # Within this legacy group utility inclusions and charging unit agree.
        periods=D(g["billing_months"]) if g["billing_months"] else D(nights)/30
        def costs(sample, index):
            r=D(sample["rent_eur"])
            c=(D(sample["cleaning_eur"]) if sample["cleaning_eur"] is not None
               else (D(45),D("97.5"),D(150))[index])
            fee=D(0)
            if g["platform"]=="morningcroissant":
                cap=max(D(149),r/periods)
                fee=(D(149),(D(149)+cap)/2,cap)[index]
            return r,c,fee
        # Existing rental-median central is retained for incomplete legacy
        # groups; charges follow precisely those contributors. Full-cost
        # grouping across differing scopes needs documented equivalence.
        middle_costs=[costs(sample,1) for sample in middle]
        central_cleaning=sum((c for _,c,_ in middle_costs),D(0))/len(middle)
        central_service=sum((f for _,_,f in middle_costs),D(0))/len(middle)
        def whole_bound(index):
            options=sorted(ordered,key=lambda sample:(sum(costs(sample,index),D(0)),sample["id"]))
            # Use an actual observation rather than interpolating incompatible
            # component extrema; larger samples use an interior observation.
            pos=(0 if index==0 else len(options)-1)
            if len(options)>=5:
                q=D("0.25") if index==0 else D("0.75")
                raw=D(len(options)-1)*q
                pos=int(raw) if index==0 else int(raw.to_integral_value(rounding="ROUND_CEILING"))
            sample=options[pos]
            return sample,costs(sample,index)
        low,low_costs=whole_bound(0)
        high,high_costs=whole_bound(2)
        rent=[low_costs[0],center,high_costs[0]]
        cleaning=[low_costs[1],central_cleaning,high_costs[1]]
        service=[low_costs[2],central_service,high_costs[2]]
        # Keep the documented tax/insurance stress assumptions pending
        # property-specific contract evidence. Neither is a confirmed charge.
        tax=[D(0),D("1.85")*2*nights,D(3)*2*nights]
        insurance=[D(0),D(139),D(139)]
        if {"electricity","heating"}<=set(g["utilities_included"]):
            energy=[D(0)]*3
        central_deposit=(sum((D(s["deposit_eur"]) for s in middle),D(0))/len(middle)
                         if all(s["deposit_eur"] is not None for s in middle) else None)
        deposit=[low["deposit_eur"],central_deposit,high["deposit_eur"]]
        # Conservative deposit may additionally represent an independent
        # liquidity stress, explicitly identified instead of a single offer.
        known_deposits=[D(s["deposit_eur"]) for s in samples if s["deposit_eur"] is not None]
        if known_deposits:
            deposit[2]=max(known_deposits)
        note=("Aluguel temporário; cobrança por períodos inteiros ou 30 noites conforme modalidade. "
              "Serviço, tributo e seguro são premissas contratuais, não preços confirmados. "
              "Limpeza e serviço acompanham os imóveis de cada cenário; ausência de limpeza usa proxies explícitos EUR45/97,50/150. Caução central desconhecida permanece pendente; máximo é estresse independente de caixa, não caução do imóvel central ou necessariamente do substituto. Energia usa perfis anuais com estresse de outono. "
              "Água, internet, limites e demais encargos não comprovados continuam pendentes.")
    values={}
    for i,key in enumerate(("economy","likely","conservative")):
        fees=cents(cleaning[i]+tax[i]+service[i]+insurance[i])
        utilities=cents(energy[i])
        values[key]={"rent_eur":cents(rent[i]),"cleaning_eur":cents(cleaning[i]),
                     "tax_eur":cents(tax[i]),"service_eur":cents(service[i]),
                     "insurance_eur":cents(insurance[i]),"fees_eur":fees,
                     "utilities_eur":utilities,"expense_eur":cents(rent[i])+fees+utilities,
                     "deposit_eur":None if deposit[i] is None else cents(D(deposit[i]))}
    # The legacy central is rent-median-based; unequal charges can place an
    # interior alternative outside a cost bound. Never publish an inverted
    # envelope: copy the coherent central scenario rather than mixing parts.
    if values["economy"]["expense_eur"]>values["likely"]["expense_eur"]:
        values["economy"]=dict(values["likely"])
    if values["conservative"]["expense_eur"]<values["likely"]["expense_eur"]:
        stress_deposit=values["conservative"]["deposit_eur"]
        values["conservative"]=dict(values["likely"])
        known=[v for v in (stress_deposit,values["likely"]["deposit_eur"]) if v is not None]
        values["conservative"]["deposit_eur"]=max(known) if known else None
    base=planning["row"]["base_id"] if planning["kind"]=="seasonal" else planning["group"]["base_id"]
    alternatives=_replacement_housing_context(base,window)
    # Keep the central estimate and decomposition unchanged. Replacement
    # accommodation has different charges; stress the TOTAL, not both totals.
    replacement=None
    if alternatives:
        upper=sorted(a["expense_eur"] for a in alternatives)
        # A handful of alternatives cannot support an upper-quartile
        # estimate of substitution risk. Keep the observed highest cost
        # in small samples; this is a stress case, not a market percentile.
        pos=D(len(upper)-1)*D("0.75")
        lo=int(pos)
        stress=(cents(upper[-1]) if len(upper)<5 else
                cents(upper[lo]+(upper[min(lo+1,len(upper)-1)]-upper[lo])*(pos-lo)))
        replacement={"expense_eur":stress,"count":len(alternatives),
                     "sources":[a["source_url"] for a in alternatives]}
        if stress>values["conservative"]["expense_eur"]:
            # Record a substitution allowance as a complementary rent uplift;
            # it is the difference in TOTAL cost, not a quoted nightly rate.
            uplift=stress-values["conservative"]["expense_eur"]
            values["conservative"]["rent_eur"]+=uplift
            values["conservative"]["expense_eur"]+=uplift
            note+=" Conservador inclui diferença de custo de substituição por tarifa semanal; não é aumento confirmado do aluguel."
        note+=" Caução máxima de alternativas é estresse independente de liquidez, não composição de uma oferta integral."
        known_deposits=[D(a["deposit_eur"]) for a in alternatives if a["deposit_eur"] is not None]
        current=values["conservative"]["deposit_eur"]
        if known_deposits:
            values["conservative"]["deposit_eur"]=max(known_deposits+([current] if current is not None else []))
    # Contract incidence is still unknown. Expose coherent conditional
    # alternatives without asserting an exemption or removing reserves.
    # The existing combined amount is a precautionary liquidity/expense
    # envelope, not evidence that both charges apply to any given lease.
    contract_scenarios=[]
    if planning["kind"]=="monthly":
        p=values["likely"]
        common=p["expense_eur"]-p["tax_eur"]-p["insurance_eur"]
        contract_scenarios.append({"condition":"Seguro aplicável, não incidência de tributo comprovada",
            "expense_eur":common+p["insurance_eur"],"tax_eur":None,"insurance_eur":p["insurance_eur"],
            "conditional_exclusion":"tax_eur","confirmed":False})
        if planning["group"]["platform"]!="morningcroissant":
            contract_scenarios.append({"condition":"Tributo aplicável, ausência de obrigação de seguro comprovada",
                "expense_eur":common+p["tax_eur"],"tax_eur":p["tax_eur"],"insurance_eur":None,
                "conditional_exclusion":"insurance_eur","confirmed":False})
        contract_scenarios.append({"condition":"Ambos aplicáveis ou incidência ainda pendente: envelope de precaução",
            "expense_eur":p["expense_eur"],"tax_eur":p["tax_eur"],"insurance_eur":p["insurance_eur"],
            "conditional_exclusion":None,"confirmed":False})
        note+=" Incidência contratual não confirmada: central é envelope de precaução, não oferta com ambos os encargos comprovados. Alternativa condicional se não incidência tributária for demonstrada: EUR "+str(contract_scenarios[0]["expense_eur"])+"."
    if count<5:
        note+=" Amostra pequena: limites observados, sem inferência de percentis de mercado."
    supported=(count>=2 and rent[0]!=rent[2]) or (replacement is not None and replacement["expense_eur"]>values["likely"]["expense_eur"])
    if not supported:
        note+=" Amostra sem dispersão de aluguel verificável; o extremo superior cobre apenas encargos, não indisponibilidade do imóvel."
    return {"scenarios":values,"count":count,"confidence":"low" if count<3 else "limited",
            "replacement":replacement,"rent_dispersion_supported":supported,
            "reason":note,"sources":[_SERVICE_URL,_PAP_SERVICE_URL,_ENERGY_URL,_ENERGY_HIGH_URL,_INSURANCE_URL]+
                ([a["source_url"] for a in alternatives]),
            "confirmed":False,"conditional_contract_scenarios":contract_scenarios}
