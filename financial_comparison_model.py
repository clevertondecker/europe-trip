"""FIN05C: compare two reconciled route estimates without pricing anything."""
from financial_dashboard_model import GROUPS, ZERO, dashboard_projection


def _amount(group, key):
    if group is None:
        # These are explicit accounting adjustments, not missing expenses.
        return ZERO if key == "reconciliation" else None
    if group["missing"]:
        return group["amount_brl"] if group["amount_brl"] else None
    return group["amount_brl"]


def _origin(group, key):
    if group is None:
        return "Sem ajuste" if key == "reconciliation" else "A pesquisar"
    return " · ".join(group["states"])


def _status(key, a, b, current, alternative):
    if key == "reconciliation":
        return "Conciliação; não é despesa"
    if a is None or b is None or a["missing"] or b["missing"]:
        return "Cobertura insuficiente"
    if key == "outings":
        if current["price_state"] == alternative["price_state"] == "empty":
            return "Sem passeios selecionados"
        return "Referências incompletas; não equivalentes a custo total"
    if key == "italy":
        if any(r.get("italy_comparable_to_history") is False for r in (current,alternative)):
            return "Escopos italianos não certificados como comparáveis"
        if (current["italy_days"] != alternative["italy_days"]
                or any(not r.get("italy_hypothesis_applied",r["italy_hypothesis_adopted"])
                       and r["italy_days"] != r["italy_reference_days"]
                       for r in (current, alternative))):
            return "Duração italiana sem equivalência de custos"
    if key in ("housing", "food", "transport") and (
            current["base_id"] != alternative["base_id"]
            or current["base_days"] != alternative["base_days"]):
        return "Cidade ou duração diferente; valores não equivalentes"
    if any("Provisão" in s for g in (a, b) for s in g["states"]):
        return "Inclui provisões; não confirma preço local"
    return "Hipóteses ou parcelas consideradas; não são preços finais"


def compare_route_estimates(current, alternative):
    """Show arithmetic only, never savings or a ranking from partial coverage."""
    if current is None or alternative is None:
        return None
    left, right = dashboard_projection(current), dashboard_projection(alternative)
    if left is None or right is None:
        return None
    rows = []
    for key, label in GROUPS.items():
        a, b = left["by_key"].get(key), right["by_key"].get(key)
        if a is None and b is None:
            continue
        av, bv = _amount(a, key), _amount(b, key)
        status = _status(key, a, b, current, alternative)
        # A missing or partial outing basket does not support a category delta.
        # Other deltas are explicitly arithmetic, even for different hypotheses.
        delta = None
        if av is not None and bv is not None and (
                key == "reconciliation" or
                (a is not None and b is not None and not a["missing"] and not b["missing"]
                 and (key != "outings" or current["price_state"] == alternative["price_state"] == "empty"))):
            delta = bv - av
        if key == "italy" and any(not r.get("italy_hypothesis_applied",r["italy_hypothesis_adopted"]) and r["italy_days"] != r["italy_reference_days"] for r in (current, alternative)):
            delta = None
        if key=="italy" and any(r.get("italy_comparable_to_history") is False for r in (current,alternative)):
            delta=None
        stay_keys={"housing":{"rent","housing_fees","utilities"},"food":{"groceries","dining"},"transport":{"transport"}}
        if key in stay_keys and any(stay_keys[key]&set(r.get("stay_automatic_keys",())) for r in (current,alternative)):
            delta=None
            status="Escopo da temporada não certificado como comparável"
        if key=="outings" and any(r.get("outing_comparable_to_history") is False for r in (current,alternative)):
            delta=None
        rows.append({"key": key, "label": label, "current_brl": av, "alternative_brl": bv,
                     "delta_brl": delta, "current_origin": _origin(a, key),
                     "alternative_origin": _origin(b, key), "status": status})
    comparable=not any(r.get("italy_comparable_to_history") is False or r.get("stay_estimate_coverage")
                       or r.get("outing_comparable_to_history") is False
                       for r in (current,alternative))
    total_delta = right["total_brl"] - left["total_brl"] if comparable else None
    shown_delta = sum((r["delta_brl"] for r in rows if r["delta_brl"] is not None), ZERO)
    return {"current": left, "alternative": right, "rows": tuple(rows),
            "partial_delta_brl": total_delta,
            "expense_delta_brl": right["expenses_brl"] - left["expenses_brl"] if comparable else None,
            "reserve_delta_brl": right["reserve_brl"] - left["reserve_brl"],
            "assumptions_differ": (current["rows"] != alternative["rows"] or
                current.get("breakdown") != alternative.get("breakdown") or any(
                current[k] != alternative[k] for k in ("base_id","base_days","italy_days","reference_label",
                    "reference_source","fx_eur","fx_chf","italy_hypothesis_adopted","deposit_brl"))),
            "unallocated_delta_brl": total_delta - shown_delta if total_delta is not None else None,
            "coverage_differs": not comparable or any(current[k] != alternative[k] for k in
                                    ("base_id", "base_days", "italy_days", "basket",
                                     "price_state", "pending", "conditional", "other_pending",
                                     "reference_source", "italy_hypothesis_adopted"))}
