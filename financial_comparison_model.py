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


def review_itinerary_change(data, source_live, before, candidate, *, identity,
                            groups=None, candidate_groups=None, adoptions=None,
                            eur_fx=6.3, chf_fx=7.1, current_report=None,
                            private_quote_collection=None):
    """Transient review of a domain-prepared candidate, not a new price engine.

    The caller creates candidate through the existing pure domain operation.
    Legacy current_report is accepted but not trusted without proof of context;
    recompute using current evidence, including on confirmation.
    No session writes, no persistence and no projection per editor field.
    A group-only change supplies the existing plan and its edited sidecar.
    """
    from copy import deepcopy
    from hashlib import sha256
    import json
    from trip_plan_model import validate_plan
    from attractions_model import load_attractions
    from ux48_weekend_groups_model import (prepare_plan_groups,
        validate_plan_timing_groups, prepare_group_change)
    from route_budget_model import grounded_itinerary_projection
    from financial_dashboard_model import planning_reserve_summary

    validate_plan(before)
    validate_plan(candidate)
    if before["plan_id"]!=candidate["plan_id"]:
        raise ValueError("A alternativa pertence a outro roteiro")
    group_only=candidate_groups is not None
    if group_only and candidate!=before:
        raise ValueError("Revise a alteração do roteiro ou do grupo separadamente")
    if candidate!=before and candidate["revision"]!=before["revision"]+1:
        raise ValueError("Revise a alteração sobre a revisão atual do roteiro")
    catalog=load_attractions()
    if group_only:
        prepared_groups=prepare_group_change(before,groups,candidate_groups,catalog)
    else:
        validate_plan_timing_groups(before,candidate,groups,catalog)
        prepared_groups=prepare_plan_groups(before,candidate,groups,catalog)
    records=deepcopy(adoptions or {})
    from financial_adoption_model import reconcile_fare_adoptions
    candidate_records=reconcile_fare_adoptions(before,candidate,records,groups,
                                               prepared_groups,catalog=catalog)
    options=dict(eur_fx=eur_fx,chf_fx=chf_fx,catalog=catalog,adoptions=records,
                 private_quote_collection=private_quote_collection)
    current=grounded_itinerary_projection(data,source_live,before,groups=groups,**options)
    if (current.get("fx_eur")!=eur_fx or current.get("fx_chf")!=chf_fx):
        raise ValueError("Câmbio da projeção anterior incompatível")
    previous_envelope=planning_reserve_summary(current,before)
    if previous_envelope is None:
        raise ValueError("Projeção anterior indisponível para revisão")
    alternative=grounded_itinerary_projection(data,source_live,candidate,
        groups=prepared_groups,**{**options,"adoptions":candidate_records})
    envelope=planning_reserve_summary(alternative,candidate)
    if envelope is None:
        raise ValueError("Projeção candidata indisponível para revisão")
    # Include independent group edits, decisions and actual evidence-backed
    # outputs. Revision prevents overwriting unrelated concurrent edits;
    # it does not invalidate any financial adoption by itself.
    relevant_ids={r["quote_id"] for r in records.get("private_quotes",[]) if not r.get("invalidated")}
    private_context=(None if private_quote_collection is None else
                     sorted((q["id"],q.get("binding_revision")) for q in private_quote_collection["quotes"]
                            if q["id"] in relevant_ids)) if relevant_ids else None
    payload=[identity,before,candidate,groups,prepared_groups,records,candidate_records,source_live,
             data.get("budget_scenarios"),private_context,
             eur_fx,chf_fx,current,alternative,previous_envelope,envelope]
    token=sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,
                            default=str,allow_nan=False).encode()).hexdigest()
    return {"token":token,"candidate":deepcopy(candidate),"groups":prepared_groups,
            "group_only":group_only,"before":current,"after":alternative,
            "before_envelope":previous_envelope,"after_envelope":envelope,
            "comparison":compare_route_estimates(current,alternative)}


def require_current_review(review, refreshed):
    """Reject a stale confirmation before any plan/group writes."""
    if not isinstance(review,dict) or review.get("token")!=refreshed["token"]:
        raise ValueError("O roteiro, os grupos ou as premissas financeiras mudaram; revise novamente")
