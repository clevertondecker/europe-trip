"""FIN06B: explicitly adopted estimates, scoped to one account and TripPlan.

Only session decisions, never a booking or a persisted document. Price calculations
remain in FIN02/FIN03B and scenario_total. Incompatible records stay reviewable.
"""
from copy import deepcopy
from math import isfinite

from rec08_economic_comparison_model import housing_window
from housing_finance_model import housing_finance_hypothesis, housing_reconciliation_limit
from italy_honeymoon_model import italy_budget_preview, load_honeymoon, priced_visit_scope

KEY = "fin06b_adoptions"
KINDS = ("housing", "italy")


def _owner(state, plan):
    return (state.get("rec03a_identity"), plan["plan_id"])


def _italian_visits(plan):
    return [v for v in plan.get("flexible_visits", []) if v["stage"] == "Itália"]


def _scope(plan, kind):
    if kind == "housing":
        return (plan["base_city"], housing_window(plan), plan["budget_scenario"])
    if kind == "italy":
        snapshot = plan.get("italy_proposal")
        distribution = None if snapshot is None else {
            k: deepcopy(snapshot.get(k)) for k in (
                "variant", "days", "rome_nights", "coast_nights", "naples_nights",
                "coast_base_proposed", "itinerary_place_ids")
        }
        return (plan["departure_date"], plan["italy_days"], distribution,
                priced_visit_scope(_italian_visits(plan)),
                sorted((v["destination_id"], v.get("exact_date") or "")
                       for v in _italian_visits(plan)))
    raise ValueError("Categoria de hipótese não suportada")


def decisions(state, plan):
    """Return only this identity/plan's records; no cross-plan inheritance."""
    saved = state.get(KEY)
    if not isinstance(saved, dict) or saved.get("owner") != _owner(state, plan):
        return {}
    return deepcopy(saved["records"])


def _save(state, plan, kind, record):
    records = decisions(state, plan)
    records[kind] = {"scope": _scope(plan, kind), **deepcopy(record)}
    state[KEY] = {"owner": _owner(state, plan), "records": records}


def remove_adoption(state, plan, kind):
    records = decisions(state, plan)
    records.pop(kind, None)
    state[KEY] = {"owner": _owner(state, plan), "records": records}


def _fx(value):
    if type(value) not in (float, int) or not isfinite(value) or value <= 0:
        raise ValueError("Câmbio inválido")
    return value


def adopt_housing(state, plan, inputs, tax_provision):
    """Only use the reviewed FIN02 inputs, re-evaluate the existing contract."""
    row = inputs["row"]
    window = housing_window(plan)
    if row["base_id"] != plan["base_city"] or inputs["window"] != window:
        raise ValueError("Moradia não corresponde à cidade e janela do roteiro")
    if inputs["scenario_id"] != plan["budget_scenario"]:
        raise ValueError("Selecione a referência financeira do roteiro atual")
    # These FIN02 adapters have an entire-unit eligibility gate. The remaining
    # historical/simple records can still be simulated, not adopted by default.
    if row["kind"] not in ("structured", "monthly_data47b", "assisted"):
        raise ValueError("Imóvel inteiro e capacidade ainda não comprovados nesta referência")
    eur, chf = _fx(inputs["eur_fx"]), _fx(inputs["chf_fx"])
    h = housing_finance_hypothesis(row, window, eur_fx=eur, chf_fx=chf,
                                   charged_months=inputs["charged_months"],
                                   supplements=inputs["supplements"])
    covered = inputs["included_fee_brl"]
    if type(covered) not in (float, int) or not isfinite(covered) or not 0 <= covered <= housing_reconciliation_limit(h, tax_provision):
        raise ValueError("Dedução de taxas incompatível")
    h.update(included_fee_brl=covered, name=row["name"], kind=row["kind"],
             source_url=row["source_url"], checked_at=row["checked_at"],
             currency=row["currency"], unit=row["unit"],
             charged_months=inputs["charged_months"])
    _save(state, plan, "housing", {"value": h, "eur_fx": eur, "chf_fx": chf,
        "conditions": {"limitations": row["limitations"], "contract_terms": row["contract_terms"],
                       "cancellation_terms": row["cancellation_terms"],
                       "utilities_included": row["utilities_included"],
                       "utilities_excluded": row["utilities_excluded"],
                       "original_amount": row["amount"], "original_components": row["components"],
                       "original_deposit": row["deposit"], "supplements": inputs["supplements"]}})


def adopt_italy(state, plan, inputs):
    """Rebuild only from the confirmed FIN03B editor, not an alternative route."""
    snapshot = plan.get("italy_proposal")
    visits = _italian_visits(plan)
    if inputs["snapshot"] != snapshot or inputs["days"] != plan["italy_days"]:
        raise ValueError("Distribuição italiana não corresponde ao roteiro atual")
    if priced_visit_scope(inputs["visits"]) != priced_visit_scope(visits):
        raise ValueError("Seleção italiana alterada; revise a hipótese")
    if snapshot is None and visits:
        raise ValueError("Adote uma distribuição italiana antes de incluir seus bilhetes")
    preview = italy_budget_preview(load_honeymoon(), inputs["variant"], inputs["values"],
        _fx(inputs["fx"]), italy_days=plan["italy_days"],
        remaining_allowance_eur=inputs["remaining"], airport_allocations=inputs["allocations"],
        snapshot=snapshot, visits=visits)
    if not preview["eligible"]:
        raise ValueError("Hipótese italiana incompleta")
    _save(state, plan, "italy", {"value": preview, "eur_fx": inputs["fx"]})


def resolve_adoptions(plan, records, tax_provision):
    """Fixed BRL amounts at the explicitly reviewed FX; never reconvert them.

    A changed historical tax provision can invalidate a housing deduction.
    Scope mismatches keep the record visible but never apply its value.
    """
    active, status = {}, {}
    for kind in KINDS:
        record = (records or {}).get(kind)
        if record is None:
            continue
        value = record["value"]
        reason = None
        if record["scope"] != _scope(plan, kind):
            reason = ("Cidade, período ou referência financeira de moradia alterados"
                      if kind == "housing" else "Datas, duração, distribuição ou visitas italianas alteradas")
        elif kind == "housing" and value["included_fee_brl"] > housing_reconciliation_limit(value, tax_provision):
            reason = "Provisão de taxas alterada; revise a dedução"
        elif kind == "italy" and value["source_date"] != load_honeymoon()["retrieved_at"]:
            reason = "Pesquisa italiana atualizada; revise a hipótese"
        if reason is None:
            active[kind] = record
        status[kind] = {"state": "review" if reason else "adopted", "reason": reason,
                        "name": value["name"] if kind == "housing" else value["label"],
                        "eur_fx": record["eur_fx"], "chf_fx": record.get("chf_fx"),
                        "conditions": deepcopy(record.get("conditions")),
                        "amount_brl": value["known_expense_brl"] if kind == "housing" else value["replacement_brl"]}
    return active, status
