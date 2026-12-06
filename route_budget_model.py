"""FIN04A: independent itinerary-cost projection, not a target-constrained quote.

Reuse the canonical calculator for non-outing provisions and package_cost for
the selected destinations. Replace the entire existing outing allowance once.
Unknown costs remain unknown; an optional range is a user hypothesis only.
"""
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite

from attractions_model import load_attractions, load_base_routes
from data_model import get_scenario
from official_budget_model import planned_outing_costs, REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from rec08_economic_comparison_model import housing_window
from unified_budget import resolve_french_budget, scenario_total

CENT = Decimal("0.01")


def _money(value):
    if type(value) not in (int, float, Decimal) or not isfinite(value) or value < 0:
        raise ValueError("Valor inválido para a estimativa do roteiro")
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def itinerary_cost_basis(data, source_live, plan):
    """Canonical baseline with actual stage duration, no cap comparison.

    Other provisions remain historical. Italy's indivisible historical amount
    is not prorated or treated as a fresh quote; FIN03B can replace it in a
    custom simulation.
    """
    scenario = get_scenario(data, plan["budget_scenario"])
    budget = resolve_french_budget(scenario, source_live)
    window = housing_window(plan)
    result = scenario_total(scenario, budget,
                            french_days=plan["total_days"] - plan["italy_days"],
                            lodging_nights=window["nights"], outings_weekly=0,
                            outing_couple_eur=0, use_budget_dining=True,
                            fx_brl_per_eur=REFERENCE_EUR_BRL, compare_historical_cap=False)
    return result


def route_budget_projection(plan, result, *, catalog=None, routes=None,
                            eur_fx=REFERENCE_EUR_BRL, chf_fx=REFERENCE_CHF_BRL,
                            pending_range=None, target=None):
    """Distinct, partial planning projection from a reconciled cost basis.

    The target is used only after calculating the amount. The return fare is
    illustrative and one round-trip per destination, not an optimized itinerary.
    """
    catalog = load_attractions() if catalog is None else catalog
    routes = load_base_routes() if routes is None else routes
    for fx in (eur_fx, chf_fx):
        if type(fx) not in (int, float) or not isfinite(fx) or fx <= 0:
            raise ValueError("Câmbio inválido")
    costs = planned_outing_costs(plan, catalog, routes)
    available = costs.get("available", True)
    known = costs["known_by_currency"]
    known_brl = (_money(known["EUR"]) * Decimal(str(eur_fx)) +
                 _money(known["CHF"]) * Decimal(str(chf_fx))).quantize(CENT, rounding=ROUND_HALF_UP)
    original_outings = _money(result["new_components"]["excursions"])
    non_outing_total = _money(result["total"]) - original_outings
    if non_outing_total < 0:
        raise ValueError("Composição financeira incompatível")
    reserve = _money(result["reserve_already_in_total"])
    if reserve > non_outing_total:
        raise ValueError("Reserva incompatível com a composição")
    ids = tuple(costs.get("destination_ids", ()))
    missing = list(costs.get("missing", ()))
    conditional = list(costs.get("conditional", ()))
    overnight = {d["id"]: d["name"] for d in catalog["destinations"] if d["kind"] == "overnight"}
    for dest in ids:
        if dest in overnight:
            missing.append("Pernoite a verificar: " + overnight[dest])
    if ids:
        missing.append("Retornos, última milha e despesas complementares dos passeios a validar")
    if not available:
        missing.append("Seleção do roteiro indisponível; revise os destinos antigos")
    elif not ids:
        missing.append("Nenhum passeio europeu selecionado; valor não representa visitas futuras")
    partial = non_outing_total + known_brl if available else None
    interval = None
    if pending_range is not None:
        if not available or not ids or not missing:
            raise ValueError("Provisão adicional exige roteiro disponível com passeios pendentes")
        if len(pending_range) != 2:
            raise ValueError("Informe os dois extremos da hipótese")
        low, high = map(_money, pending_range)
        if low > high:
            raise ValueError("A provisão mínima não pode exceder a máxima")
        interval = (partial + low, partial + high)
    if target is not None:
        target = _money(target)
        if target <= 0:
            raise ValueError("Meta inválida")
    return {
        "available": available,
        "base_id": plan["base_city"],
        "base_days": result["days"],
        "italy_days": plan["italy_days"],
        "italy_hypothesis_adopted": result.get("italy_override_brl") is not None,
        "destination_ids": ids,
        "known_by_currency": dict(known),
        "known_outings_brl": known_brl if available else None,
        "historical_outing_provision_brl": original_outings,
        "other_provisions_with_reserve_brl": non_outing_total,
        "reserve_brl": reserve,
        "partial_total_brl": partial,
        "conditional_range_brl": interval,
        "target_brl": target,
        "partial_difference_to_target_brl": partial - target if partial is not None and target is not None else None,
        "range_difference_to_target_brl": tuple(v-target for v in interval) if interval is not None and target is not None else None,
        "breakdown": tuple(costs.get("breakdown", ())),
        "pending": tuple(dict.fromkeys(missing)),
        "conditional": tuple(conditional),
        "fx_eur": eur_fx,
        "fx_chf": chf_fx,
        "confirmed_2027": False,
        "complete": False,
    }
