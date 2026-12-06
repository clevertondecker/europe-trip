"""REC02 transient scope: no wishlist/TripPlan schema or session dependency."""
from __future__ import annotations

from copy import deepcopy
from ux502_destination_interests_model import validate_interests, comparison_interests

STAGE = "europe_season"


def _snapshot(interests, discovery):
    from comparison_destinations_model import ComparisonDestinations
    if isinstance(interests,ComparisonDestinations):
        return {"revision":interests.revision,"plan_id":interests.plan_id,
                "items":sorted((key,priority) for key,priority,_,_ in interests.entries),
                "wishlist_items":sorted((key,original) for key,_,original,_ in interests.entries if original is not None),
                "planned_ids":sorted(key for key,_,_,planned in interests.entries if planned)}
    doc = validate_interests(interests, discovery)
    return {
        "revision": doc["revision"],
        "items": sorted((x["destination_id"], x["priority"]) for x in comparison_interests(doc, discovery)),
    }


def _active(snapshot):
    return {key for key, priority in snapshot["items"] if priority != "discarded"}


def confirm_scope(interests, destination_ids, discovery, *, stage=STAGE):
    """Explicit user action only. Return a disposable, session-local value."""
    snapshot = _snapshot(interests, discovery)
    # The wishlist resolves historical aliases; an explicit scope must use
    # the exact active IDs of the current projection, not silently coerce input.
    if (stage != STAGE or not isinstance(destination_ids, list)
            or not destination_ids
            or any(not isinstance(x, str) or x not in _active(snapshot)
                   for x in destination_ids)
            or len(set(destination_ids)) != len(destination_ids)):
        raise ValueError("Selecione destinos ativos distintos para a temporada")
    return {"stage": stage, "destination_ids": sorted(destination_ids),
            "snapshot": snapshot, "confirmed": True, "pending_ids": []}


def reconcile_scope(interests, scope, discovery, *, reset=False):
    """Reconcile edits; restore/import/account changes must pass reset=True.

    Same revision + changed content and backwards revision are stale contexts.
    New active IDs require explicit review; removing a wish never adds another.
    No data is persisted. Malformed restored widget state fails closed.
    """
    now = _snapshot(interests, discovery)
    active = _active(now)
    if not active:
        return {"state": "no_destinations", "scope": None, "pending_ids": []}
    if reset or scope is None:
        return {"state": "scope_required", "scope": None, "pending_ids": sorted(active)}
    try:
        if (not isinstance(scope, dict) or scope["stage"] != STAGE
                or type(scope["confirmed"]) is not bool):
            raise ValueError("Escopo inválido")
        old = scope["snapshot"]
        old_items = old["items"]
        if (type(old["revision"]) is not int or old["revision"] < 0
                or not isinstance(old_items, list)
                or any(not isinstance(x, (list, tuple)) or len(x) != 2
                       or not isinstance(x[0], str)
                       or x[1] not in ("must_visit", "interested", "maybe", "discarded", "planned_only")
                       for x in old_items)
                or len({x[0] for x in old_items}) != len(old_items)):
            raise ValueError("Snapshot inválido")
        old = {"revision": old["revision"], "items": sorted(tuple(x) for x in old_items),
               **({"plan_id":old["plan_id"]} if "plan_id" in old else {})}
        raw_snapshot=scope["snapshot"]
        def wishlist_items(snapshot):
            rows=snapshot.get("wishlist_items",snapshot["items"])
            if (not isinstance(rows,list) or any(not isinstance(x,(tuple,list)) or len(x)!=2
                    or not isinstance(x[0],str) or x[1] not in
                    ("must_visit","interested","maybe","discarded") for x in rows)
                    or len({x[0] for x in rows})!=len(rows)):
                raise ValueError("Lista inválida")
            return sorted(tuple(x) for x in rows)
        if "plan_id" in old and "wishlist_items" not in raw_snapshot:
            raise ValueError("Escopo anterior sem origem")
        old_wishes=wishlist_items(raw_snapshot)
        new_wishes=wishlist_items(now)
        if "plan_id" in old and old.get("plan_id")!=now.get("plan_id"):
            raise ValueError("Roteiro substituído")
        chosen, pending = scope["destination_ids"], scope["pending_ids"]
        for ids in (chosen, pending):
            if (not isinstance(ids, list) or any(not isinstance(x, str) for x in ids)
                    or len(set(ids)) != len(ids)):
                raise ValueError("IDs inválidos")
        if not set(chosen) <= _active(old) or not set(pending) <= _active(old):
            raise ValueError("Escopo inconsistente")
        if now["revision"] < old["revision"] or (
                now["revision"] == old["revision"] and new_wishes != old_wishes):
            raise ValueError("Documento substituído")
    except (KeyError, TypeError, ValueError):
        return {"state": "scope_required", "scope": None, "pending_ids": sorted(active)}
    picked = sorted(set(chosen) & active)
    review = sorted((set(pending) | (active - _active(old))) & active)
    # A legacy wishlist scope may retain deliberate exclusions; new candidates
    # require explicit confirmation. A plan revision alone is immaterial.
    confirmed = bool(picked) and scope["confirmed"] and not review
    updated = {"stage": STAGE, "destination_ids": picked, "snapshot": now,
               "confirmed": confirmed, "pending_ids": review}
    return {"state": "ready" if confirmed else "scope_required",
            "scope": deepcopy(updated), "pending_ids": review}
