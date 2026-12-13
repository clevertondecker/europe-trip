"""Unified, read-only travel scenarios reconciled to the currently displayed budget.

No quotes are inferred. Drive components win when live; snapshot fallback is explicit.
"""
from __future__ import annotations
from math import isfinite
from finance_lifestyle import FRENCH_BUDGET
from decimal import Decimal, ROUND_HALF_UP
from copy import deepcopy
from money_units import amount, money_delta

PARTS = ("rent", "groceries", "dining", "transport", "excursions")
ITALY_COMPONENT = "Itália (~10 dias)"

# Disjoint scopes, not a second ledger. Producers must account for every
# applicable scope or explicitly explain why its price is still unknown.
ITALY_ESTIMATE_LABELS = {
    "lodging": "Hospedagem", "food": "Alimentação",
    "intercity": "Transporte entre hospedagens", "local_transport": "Transporte local",
    "attractions": "Atrações e experiências", "taxes": "Taxas e encargos",
    "airport_transfer": "Traslados atribuídos à Itália", "other": "Demais despesas italianas",
}
EVIDENCE_KINDS = frozenset(("published_price", "estimate", "quote", "provision", "unknown", "not_applicable"))
COVERAGE_STATES = frozenset(("complete", "partial", "unknown", "not_applicable"))


def normalize_estimate_component(item):
    """Validate the common monetary/provenance fields; no price selection."""
    if not isinstance(item, dict):
        raise ValueError("Componente financeiro inválido")
    coverage, evidence = item.get("coverage"), item.get("evidence_kind")
    reason = item.get("reason")
    if (not isinstance(coverage,str) or coverage not in COVERAGE_STATES
            or not isinstance(evidence,str) or evidence not in EVIDENCE_KINDS
            or not isinstance(reason,str) or not reason.strip()):
        raise ValueError("Origem, cobertura e justificativa obrigatórias")
    value = item.get("amount_brl")
    free = item.get("documented_free") is True
    if coverage in ("unknown", "not_applicable"):
        if value is not None or evidence != coverage or free:
            raise ValueError("Custo desconhecido/não aplicável deve permanecer nulo")
        number = None
    else:
        if evidence in ("unknown", "not_applicable") or value is None:
            raise ValueError("Parcela quantificada exige valor e evidência")
        if not isinstance(item.get("source"),str) or not item["source"].strip():
            raise ValueError("Parcela quantificada exige fonte")
        raw = amount(value)
        number = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if number == 0 and (evidence not in ("published_price", "quote") or not free):
            raise ValueError("Zero exige gratuidade documentada")
        if free and raw != 0:
            raise ValueError("Gratuidade incompatível com valor positivo")
    # A component can have several original prices. Keep the original evidence
    # separately from BRL; never reprice already converted values here.
    provenance = item.get("provenance", [])
    if not isinstance(provenance,(list,tuple)):
        raise ValueError("Proveniência inválida")
    evidence_rows = []
    for row in provenance:
        if not isinstance(row,dict):
            raise ValueError("Referência monetária inválida")
        fields = ("reference_id","source_url","checked_at","period","currency","unit",
                  "unit_amount","quantity","fx","conditions","amount_brl")
        kept = {k:deepcopy(row[k]) for k in fields if k in row}
        if kept.get("currency") not in ("EUR","CHF","BRL",None):
            raise ValueError("Moeda de origem inválida")
        for key in ("unit_amount","quantity","amount_brl","fx"):
            if kept.get(key) is not None:
                amount(kept[key],strictly_positive=key=="fx")
        if kept.get("currency")=="BRL" and kept.get("fx") is not None and amount(kept["fx"])!=1:
            raise ValueError("BRL não deve ser reconvertido")
        if all(kept.get(k) is not None for k in ("unit_amount","quantity","fx","amount_brl")):
            expected=(amount(kept["unit_amount"])*amount(kept["quantity"])*amount(kept["fx"])).quantize(
                Decimal("0.01"),rounding=ROUND_HALF_UP)
            if expected!=amount(kept["amount_brl"]).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP):
                raise ValueError("Valor convertido não coincide com a proveniência monetária")
        evidence_rows.append(kept)
    if number is None and any(row.get("amount_brl") is not None for row in evidence_rows):
        raise ValueError("Parcela desconhecida/não aplicável não pode conter valores considerados")
    if number is not None and evidence_rows and all(row.get("amount_brl") is not None for row in evidence_rows):
        observed=sum((amount(row["amount_brl"]).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
                      for row in evidence_rows),Decimal(0))
        if observed!=number:
            raise ValueError("Proveniência monetária não reconciliada com o componente")
    return {"amount_brl":None if number is None else float(number),
            "coverage":coverage,"evidence_kind":evidence,"reason":reason,
            "source":item.get("source"),"decision_origin":"automatic",
            "documented_free":free,"provenance":evidence_rows}


def normalize_italy_estimate(estimate):
    """Validate a transient automatic estimate, never an adoptable FIN03B record.

    All monetary inputs are already converted to BRL by the source adapter.
    Unknown and non-applicable components remain null in the canonical ledger.
    Scope completeness is independent of future price confirmation.
    """
    if not isinstance(estimate, dict) or type(estimate.get("italy_days")) is not int or estimate["italy_days"] < 1:
        raise ValueError("Escopo da estimativa italiana inválido")
    components = estimate.get("components")
    if not isinstance(components, dict) or set(components) != set(ITALY_ESTIMATE_LABELS):
        raise ValueError("Inventário italiano deve explicitar todos os componentes")
    normalized = {}
    for key in ITALY_ESTIMATE_LABELS:
        normalized[key] = normalize_estimate_component(components[key])
    coverage = ("partial" if any(v["coverage"] in ("unknown", "partial") for v in normalized.values())
                else "complete")
    if all(v["amount_brl"] is None for v in normalized.values()):
        coverage = "unknown" if any(v["coverage"] == "unknown" for v in normalized.values()) else "not_applicable"
    if coverage=="not_applicable":
        raise ValueError("Etapa italiana ativa não pode ser integralmente não aplicável")
    scope=estimate.get("scope")
    if not isinstance(scope,(list,tuple)) or len(scope)!=5 or scope[1]!=estimate["italy_days"]:
        raise ValueError("Escopo financeiro italiano obrigatório")
    pct=estimate.get("contingency_pct",0)
    if type(pct) is not int or not 0<=pct<=100:
        raise ValueError("Percentual de margem da Itália inválido")
    blocker=estimate.get("blocker")
    if blocker is not None and (not isinstance(blocker,dict) or set(blocker)!={"code","detail"}
            or blocker["code"] not in ("missing_proposal","distribution_mismatch","calendar_conflict","catalog_unavailable")
            or not isinstance(blocker["detail"],str) or not blocker["detail"].strip()
            or coverage!="unknown" or any(v["reason"]!=blocker["detail"] for v in normalized.values())):
        raise ValueError("Diagnóstico italiano incompatível com as parcelas")
    return {"italy_days": estimate["italy_days"], "scope":deepcopy(scope),
            "components": normalized, "coverage": coverage,
            **({"blocker":deepcopy(blocker)} if blocker is not None else {}),
            **({"contingency_pct":pct} if "contingency_pct" in estimate else {})}


def italy_contingency(estimate):
    """Only quantified expense estimates, never unknowns or another provision.

    A planning buffer is not price evidence and does not change coverage.
    Manual/adopted or historical budgets do not acquire an automatic buffer.
    """
    pct=estimate.get("contingency_pct",0)
    if type(pct) is not int or not 0<=pct<=100:
        raise ValueError("Percentual de margem da Itália inválido")
    base=sum((Decimal(str(v["amount_brl"])) for v in estimate["components"].values()
              if v["amount_brl"] is not None and v["evidence_kind"]!="provision"),Decimal(0))
    margin=(base*Decimal(pct)/100).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
    return base,margin,pct



STAY_ESTIMATE_KEYS=frozenset(("rent","groceries","dining","transport","housing_fees","utilities"))


def normalize_stay_estimate(estimate):
    """Same transient component contract as Italy, with explicit fallback scope."""
    if not isinstance(estimate,dict) or not isinstance(estimate.get("scope"),dict):
        raise ValueError("Escopo da temporada inválido")
    scope=estimate["scope"]
    if set(scope)-{"food_periods"}!={"base_id","window","scenario","days","country","away_days"}:
        raise ValueError("Escopo da temporada incompleto")
    from datetime import date
    window=scope["window"]
    if (not isinstance(window,dict) or set(window)!={"checkin","checkout","nights","window_basis","travelers"}
            or type(scope["days"]) is not int or not 30<=scope["days"]<=100
            or type(window["nights"]) is not int or window["nights"]!=scope["days"]-1
            or window["travelers"]!=2 or (date.fromisoformat(window["checkout"])-date.fromisoformat(window["checkin"])).days!=window["nights"]
            or not isinstance(scope["away_days"],list) or sorted(set(scope["away_days"]))!=scope["away_days"]
            or any(not window["checkin"]<=day<=window["checkout"] for day in scope["away_days"])):
        raise ValueError("Janela/consumo da temporada inválidos")
    if "food_periods" in scope:
        periods=scope["food_periods"]
        if (not isinstance(periods,dict) or set(periods)!={"vacation","remote_weekdays","remote_weekends"}
                or any(type(n) is not int or n<0 for n in periods.values())
                or sum(periods.values())!=scope["days"]):
            raise ValueError("Distribuição de consumo inválida")
    components=estimate.get("components")
    if not isinstance(components,dict) or not components or not set(components)<=STAY_ESTIMATE_KEYS:
        raise ValueError("Inventário da temporada inválido")
    if bool(set(components)&{"rent","housing_fees","utilities"}) and not {"rent","housing_fees","utilities"}<=set(components):
        raise ValueError("Moradia automática exige aluguel, taxas e contas")
    # Explicit simulation inputs may replace individual routine components.
    # Housing remains atomic for rent, utilities and charges.
    normalized={key:normalize_estimate_component(item) for key,item in components.items()}
    if normalized.get("housing_fees",{}).get("amount_brl") is not None and normalized.get("rent",{}).get("amount_brl") is None:
        raise ValueError("Taxas automáticas exigem aluguel de escopo conhecido")
    if normalized.get("utilities",{}).get("amount_brl") is not None and normalized.get("rent",{}).get("amount_brl") is None:
        raise ValueError("Contas adicionais exigem aluguel de escopo conhecido")
    fallback=estimate.get("historical_fallback",[])
    if (not isinstance(fallback,(list,tuple)) or len(fallback)!=len(set(fallback))
            or not set(fallback)<=set(normalized)&set(PARTS)-{"excursions"}
            or fallback and scope["country"]!="França"
            or any(normalized[k]["coverage"]!="unknown" for k in fallback)):
        raise ValueError("Fallback da temporada incompatível")
    deposit=estimate.get("deposit")
    if deposit is not None:
        if "rent" not in normalized or normalized["rent"]["amount_brl"] is None:
            raise ValueError("Caução automática exige moradia selecionada")
        deposit=normalize_estimate_component(deposit)
    coverage=("partial" if fallback or any(v["coverage"] in ("partial","unknown")
               for v in normalized.values()) else "complete")
    if not fallback and all(v["amount_brl"] is None for v in normalized.values()) and coverage=="partial":
        coverage="unknown"
    return {"scope":deepcopy(scope),"components":normalized,"historical_fallback":sorted(fallback),
            "deposit":deposit,"coverage":coverage}


def italy_reference_amount(scenario):
    """Only replace the single existing Italy allowance; no guessed allocation."""
    from money_units import amount
    matches=[row["amount"] for row in scenario["components"] if row["name"]==ITALY_COMPONENT]
    if len(matches)!=1:
        raise ValueError("Rubrica única da Itália não identificada na referência.")
    return float(amount(matches[0]))
# Historical workbook: 14/11/2026, EUR 6.24611 plus 3% margin.
SNAPSHOT_EFFECTIVE_EUR_BRL = 6.4334933
EUR_PARTS = ("rent", "groceries", "dining", "transport")
HISTORICAL_TAX_PROVISION = {"60k": 850., "70k": 1000.}
LIVE_MATCH = {
    "rent": "França · aluguel mobiliado",
    "groceries": "França · supermercado",
    "dining": "França · bares e restaurantes",
    "transport": "França · transporte urbano",
    "excursions": "França · passeios e viagens",
}

def resolve_french_budget(scenario: dict, source_live: bool) -> dict:
    sid = scenario["id"]
    known = {row["name"]: float(row["amount"]) for row in scenario["components"]}
    if source_live:
        missing = [label for label in LIVE_MATCH.values() if label not in known]
        if missing:
            raise ValueError("Componentes franceses ausentes da planilha sincronizada: " + ", ".join(missing))
        amounts = {key: known[title] for key, title in LIVE_MATCH.items()}
        source = "drive"
    else:
        amounts = {key: float(FRENCH_BUDGET[sid][key]) for key in PARTS}
        source = "snapshot_2026"
    # The historical workbook has a ten-day Italy reference, not a rule for TripPlan.
    expected_days = scenario.get("reference_base_days", int(scenario["days"]) - 10)
    if type(expected_days) is not int or expected_days <= 0:
        raise ValueError("Duração de referência inválida")
    tax_provision = (known.get("Taxas e despesas diversas") if source_live else
                     HISTORICAL_TAX_PROVISION.get(sid))
    # Live workbook metadata is optional for older snapshots and test fixtures.
    reference_fx = scenario.get("effective_eur_brl") if source_live else SNAPSHOT_EFFECTIVE_EUR_BRL
    if reference_fx is not None and (type(reference_fx) not in (int,float) or not isfinite(reference_fx) or reference_fx<=0):
        raise ValueError("Câmbio efetivo de origem inválido")
    gap = sum(amounts.values())
    if source_live:
        french_total = gap
        if gap <= 0:
            raise ValueError("Despesas da França não podem ser nulas")
    else:
        french_total = gap
    return {"amounts": amounts, "source": source, "french_days": expected_days,
            "france_subtotal": french_total, "reference_fx_eur": reference_fx,
            "reference_tax_provision_brl": tax_provision}

def scenario_total(scenario: dict, budget: dict, *,
                   french_days: int, outings_weekly: float, outing_couple_eur: float,
                   fx_brl_per_eur: float, rent_override_eur_month: float | None = None,
                   flight_delta_brl: float = 0, excursions_delta_brl: float = 0,
                   local_transport_delta_brl: float = 0, rent_delta_brl: float = 0,
                   use_budget_dining: bool = False,
                   reprice_euro_components: bool = False,
                   groceries_override_eur_day: float | None = None,
                   rent_override_charge_months: int | None = None,
                   reserve_override_brl: float | None = None,
                   comparison_cap_brl: float | None = None,
                   compare_historical_cap: bool = True,
                   lodging_nights: int | None = None,
                   housing_fee_brl: float = 0,
                   included_housing_fee_brl: float = 0,
                   rent_override_total_brl: float | None = None,
                   italy_override_brl: float | None = None,
                   food_fx_brl_per_eur: float | None = None,
                   italy_estimate: dict | None = None,
                   italy_override_origin: str = "manual",
                   stay_estimate: dict | None = None) -> dict:
    """Replace already budgeted subcategories, then add only other true deltas."""
    if italy_override_origin not in ("manual", "adopted"):
        raise ValueError("Origem da hipótese italiana inválida")
    if italy_estimate is not None:
        if italy_override_brl is not None:
            raise ValueError("Estimativa automática não pode sobrepor hipótese italiana")
        italy_estimate = normalize_italy_estimate(italy_estimate)
    if stay_estimate is not None:
        stay_estimate=normalize_stay_estimate(stay_estimate)
        if (stay_estimate["scope"]["days"]!=french_days or stay_estimate["scope"]["scenario"]!=scenario["id"]
                or stay_estimate["scope"]["window"]["nights"]!=lodging_nights):
            raise ValueError("Escopo da temporada incompatível com o cálculo")
        keys=stay_estimate["components"]
        if (("rent" in keys and (rent_override_total_brl is not None or rent_override_eur_month is not None
                                or rent_delta_brl or housing_fee_brl or included_housing_fee_brl))
                or ("groceries" in keys and groceries_override_eur_day is not None)
                or ("dining" in keys and not use_budget_dining)
                or ("transport" in keys and local_transport_delta_brl)):
            raise ValueError("Estimativa automática não pode sobrepor hipótese manual/adotada")
    if not 30 <= french_days <= 100:
        raise ValueError("Estadia na França fora do intervalo de simulação")
    if lodging_nights is not None and (type(lodging_nights) is not int or not 1<=lodging_nights<=french_days):
        raise ValueError("Noites de hospedagem inválidas")
    required_nonnegative=[outings_weekly,outing_couple_eur,fx_brl_per_eur,housing_fee_brl,included_housing_fee_brl]
    for optional in (rent_override_eur_month,groceries_override_eur_day,reserve_override_brl,rent_override_total_brl,italy_override_brl):
        if optional is not None:
            required_nonnegative.append(optional)
    if rent_override_total_brl is not None and (rent_override_eur_month is not None or rent_override_charge_months is not None or rent_delta_brl != 0):
        raise ValueError("Use uma única hipótese de aluguel, sem ajuste duplicado")
    if rent_override_charge_months is not None and (
        type(rent_override_charge_months) is not int or not 1<=rent_override_charge_months<=12
        or rent_override_eur_month is None):
        raise ValueError("Meses cobrados exigem aluguel mensal e quantidade inteira positiva")
    if comparison_cap_brl is not None and (
        type(comparison_cap_brl) not in (int,float) or not isfinite(comparison_cap_brl) or comparison_cap_brl<=0):
        raise ValueError("Referência de orçamento inválida")
    if any(not isinstance(v,(int,float)) or not isfinite(v) or v<0
           for v in required_nonnegative):
        raise ValueError("Parâmetros de consumo e câmbio devem ser não negativos e finitos")
    tax_provision=budget.get("reference_tax_provision_brl")
    if included_housing_fee_brl and (tax_provision is None or included_housing_fee_brl>tax_provision):
        raise ValueError("Parcela de taxas substituída excede a provisão identificada")
    # Deltas describe signed changes: a cheaper flight or lower rent is a saving.
    signed=(flight_delta_brl,excursions_delta_brl,
            local_transport_delta_brl,rent_delta_brl)
    for adjustment in signed:
        if not isinstance(adjustment,(int,float)) or not isfinite(adjustment):
            raise ValueError("O ajuste deve ser numérico e finito")
        money_delta(adjustment)
    if outings_weekly>7 or fx_brl_per_eur<=0:
        raise ValueError("Frequência ou câmbio inválidos")
    food_fx = fx_brl_per_eur if food_fx_brl_per_eur is None else food_fx_brl_per_eur
    if type(food_fx) not in (int, float) or not isfinite(food_fx) or food_fx <= 0:
        raise ValueError("Câmbio de alimentação inválido")
    original = budget["amounts"]
    ratio = french_days / budget["french_days"]
    reference_fx = budget.get("reference_fx_eur")
    fx_factor = fx_brl_per_eur/reference_fx if reprice_euro_components and reference_fx is not None else 1
    charged_months = rent_override_charge_months if rent_override_charge_months is not None else (lodging_nights if lodging_nights is not None else french_days)/30
    new_items = {
        "groceries": (original["groceries"] * ratio * fx_factor if groceries_override_eur_day is None else
                      groceries_override_eur_day * french_days * food_fx),
        "transport": original["transport"] * ratio * fx_factor + local_transport_delta_brl,
        "excursions": original["excursions"] * ratio + excursions_delta_brl,
        "dining": (original["dining"] * ratio * fx_factor if use_budget_dining else
                   (french_days / 7) * outings_weekly * outing_couple_eur * food_fx),
        "rent": (original["rent"] * ratio * fx_factor if rent_override_eur_month is None else
                 rent_override_eur_month * charged_months * fx_brl_per_eur),
    }
    if rent_override_total_brl is not None:
        new_items["rent"] = rent_override_total_brl
    new_items["rent"] += rent_delta_brl
    if stay_estimate is not None:
        for key,component in stay_estimate["components"].items():
            if key not in new_items or key in stay_estimate["historical_fallback"]:
                continue
            # Numeric zero is internal to the existing total only; the ledger
            # preserves unknown as null and never exposes zero as a price.
            new_items[key]=component["amount_brl"] if component["amount_brl"] is not None else 0.
        # Automatic fees and the tax provision are reconciled below.
    # A negative delta is valid only if the *resulting* expense remains valid.
    if any(not isfinite(float(v)) or float(v)<0 for v in new_items.values()):
        raise ValueError("A economia excede a despesa desta categoria")
    changed = sum(new_items.values()) - sum(original.values())
    original_reserve = scenario["emergency_reserve_brl"]
    reserve = original_reserve if reserve_override_brl is None else reserve_override_brl
    automatic_utilities=(stay_estimate or {}).get("components",{}).get("utilities",{}).get("amount_brl") or 0.
    auto_fee_component=(stay_estimate or {}).get("components",{}).get("housing_fees",{})
    automatic_fees=auto_fee_component.get("amount_brl") or 0.
    # Only the tourism tax portion may consume the historical tax allowance;
    # do not treat cleaning, platform or insurance as already paid.
    auto_tax=sum(float(p["amount_brl"]) for p in auto_fee_component.get("provenance",[])
                 if p.get("unit") in ("tax_eur","mandatory_taxes"))
    automatic_fee_credit=min(automatic_fees,auto_tax,tax_provision or 0.)
    fee_delta=housing_fee_brl-included_housing_fee_brl+automatic_utilities+automatic_fees-automatic_fee_credit
    italy_amount = italy_override_brl
    italy_fallback = False
    italy_margin=Decimal(0)
    if italy_estimate is not None:
        # Only the original duration with no explicit distribution/visits is
        # compatible with the generic historical allowance. Keep its gaps visible.
        scope=italy_estimate["scope"]
        italy_fallback=(italy_estimate["coverage"]=="unknown"
                        and italy_estimate["italy_days"]==scenario.get("reference_italy_days",10)
                        and scope[2] is None and not scope[3] and not scope[4])
        italy_amount = float(sum((Decimal(str(v["amount_brl"])) for v in italy_estimate["components"].values()
                                  if v["amount_brl"] is not None), Decimal(0)))
        _,italy_margin,_=italy_contingency(italy_estimate)
        italy_amount=float(Decimal(str(italy_amount))+italy_margin)
    if italy_fallback:
        italy_amount=italy_reference_amount(scenario)
    italy_delta=0. if italy_amount is None else italy_amount-italy_reference_amount(scenario)
    projected = round(scenario["reported_total_brl"] + changed + flight_delta_brl + reserve-original_reserve + fee_delta + italy_delta, 2)
    if not isfinite(projected) or projected<0:
        raise ValueError("O total da viagem não pode ser negativo")
    cap = comparison_cap_brl if comparison_cap_brl is not None else (scenario["cap_brl"] if compare_historical_cap else None)
    margin = round(cap - projected, 2) if cap is not None else None
    if ((italy_estimate is not None and italy_estimate["coverage"] != "complete")
            or (stay_estimate is not None and stay_estimate["coverage"] != "complete")):
        margin = None
        status = "cobertura_parcial"
    elif cap is None: status = "sem_meta"
    elif margin < 0: status = "acima_do_teto"
    elif margin < cap * .05: status = "apertado"
    else: status = "margem_condicional"
    return {
        "total": projected, "margin": margin, "status": status,
        "reserve_already_in_total": reserve,
        "new_components": {k: round(v,2) for k,v in new_items.items()},
        "deltas": {k:round(new_items[k]-original[k],2) for k in PARTS},
        "flight_delta": flight_delta_brl, "source": budget["source"],
        "budget_fraction": round(projected/cap, 4) if cap is not None and margin is not None else None,
        "comparison_cap_brl": cap,
        "expense_excluding_reserve_brl": round(projected-reserve,2),
        "reserve_delta_brl": round(reserve-original_reserve,2),
        "housing_fee_delta_brl": round(fee_delta,2),
        "housing_fee_brl": round(housing_fee_brl,2),
        **({"automatic_housing_fee_credit_brl":round(automatic_fee_credit,2)}
           if stay_estimate is not None else {}),
        "included_housing_fee_brl": round(included_housing_fee_brl,2),
        "lodging_nights": lodging_nights,
        "fx_repriced": reprice_euro_components and reference_fx is not None,
        "reference_fx_eur": reference_fx,
        "days":french_days,
        **({"stay_estimate":stay_estimate} if stay_estimate is not None else {}),
        **({"italy_override_brl":italy_override_brl,"italy_delta_brl":round(italy_delta,2),
            "italy_decision_origin":italy_override_origin} if italy_override_brl is not None else {}),
        **({"italy_estimate": italy_estimate, "italy_decision_origin": "automatic",
            "italy_estimate_brl": italy_amount if not italy_fallback else 0.,
            "italy_contingency_brl":float(italy_margin),
            "italy_historical_fallback":italy_fallback,
            "italy_reference_brl": italy_reference_amount(scenario)} if italy_estimate is not None else {}),
    }
