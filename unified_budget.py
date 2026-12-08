"""Unified, read-only travel scenarios reconciled to the currently displayed budget.

No quotes are inferred. Drive components win when live; snapshot fallback is explicit.
"""
from __future__ import annotations
from math import isfinite
from finance_lifestyle import FRENCH_BUDGET
from money_units import money_delta

PARTS = ("rent", "groceries", "dining", "transport", "excursions")
ITALY_COMPONENT = "Itália (~10 dias)"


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
                   food_fx_brl_per_eur: float | None = None) -> dict:
    """Replace already budgeted subcategories, then add only other true deltas."""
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
    # A negative delta is valid only if the *resulting* expense remains valid.
    if any(not isfinite(float(v)) or float(v)<0 for v in new_items.values()):
        raise ValueError("A economia excede a despesa desta categoria")
    changed = sum(new_items.values()) - sum(original.values())
    original_reserve = scenario["emergency_reserve_brl"]
    reserve = original_reserve if reserve_override_brl is None else reserve_override_brl
    fee_delta=housing_fee_brl-included_housing_fee_brl
    italy_delta=0. if italy_override_brl is None else italy_override_brl-italy_reference_amount(scenario)
    projected = round(scenario["reported_total_brl"] + changed + flight_delta_brl + reserve-original_reserve + fee_delta + italy_delta, 2)
    if not isfinite(projected) or projected<0:
        raise ValueError("O total da viagem não pode ser negativo")
    cap = comparison_cap_brl if comparison_cap_brl is not None else (scenario["cap_brl"] if compare_historical_cap else None)
    margin = round(cap - projected, 2) if cap is not None else None
    if cap is None: status = "sem_meta"
    elif margin < 0: status = "acima_do_teto"
    elif margin < cap * .05: status = "apertado"
    else: status = "margem_condicional"
    return {
        "total": projected, "margin": margin, "status": status,
        "reserve_already_in_total": reserve,
        "new_components": {k: round(v,2) for k,v in new_items.items()},
        "deltas": {k:round(new_items[k]-original[k],2) for k in PARTS},
        "flight_delta": flight_delta_brl, "source": budget["source"],
        "budget_fraction": round(projected/cap, 4) if cap is not None else None,
        "comparison_cap_brl": cap,
        "expense_excluding_reserve_brl": round(projected-reserve,2),
        "reserve_delta_brl": round(reserve-original_reserve,2),
        "housing_fee_delta_brl": round(fee_delta,2),
        "housing_fee_brl": round(housing_fee_brl,2),
        "included_housing_fee_brl": round(included_housing_fee_brl,2),
        "lodging_nights": lodging_nights,
        "fx_repriced": reprice_euro_components and reference_fx is not None,
        "reference_fx_eur": reference_fx,
        "days":french_days,
        **({"italy_override_brl":italy_override_brl,"italy_delta_brl":round(italy_delta,2)}
           if italy_override_brl is not None else {}),
    }
