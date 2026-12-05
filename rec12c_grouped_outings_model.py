"""REC12C: read-only grouped outing hypotheses for an existing recommendation scope.

Never count these groups as qualified routes, booked weekends, or savings.
The canonical UX48 draft remains the only editable weekend grouping.
"""
from destination_identity import canonical_destination_id
from rec11_evidence_model import selected_provenance

# Explicit editorial corridor hypotheses, in proposed visit order.
# No overlap, automatic inclusion, optimization, or geographic clustering.
GROUPS = (
    ("jungfrau", "Alpes suíços · Jungfrau", ("interlaken", "lauterbrunnen", "wengen")),
    ("colmar_villages", "Colmar e Riquewihr", ("colmar", "riquewihr")),
    ("strasbourg_obernai", "Strasbourg e Obernai", ("strasbourg", "obernai")),
    ("lux_vianden", "Luxemburgo e Vianden", ("luxembourg", "vianden")),
    ("belgium", "Bruxelas e Bruges", ("brussels", "bruges_be")),
)

# Contextual, explicitly directed corridor references. Not REC06 admissions,
# not same-day timetables, not used by the recommendation policy.
_TOURISM = "https://wengen.swiss/en/service/latest-news/timetable.html"
_OPERATOR = "https://www.jungfrau.ch/en-gb/corporate/jungfrau-railways/jungfraubahn-holding-ag/wengernalpbahn-ag/"
CORRIDOR_REFERENCES = {
    ("interlaken", "lauterbrunnen"): (
        20, _TOURISM, "Interlaken Ost", "Lauterbrunnen",
        "Duração aproximada publicada pelo turismo de Wengen."),
    ("lauterbrunnen", "wengen"): (
        12, _OPERATOR, "Lauterbrunnen", "Wengen",
        "Duração publicada pela operadora; turismo de Wengen indica cerca de 15 min."),
}
CORRIDOR_CHECKED_AT = "2026-12-05"


def _candidate_reference(candidate, dest):
    if candidate is None or dest not in candidate["evidence"]:
        return None
    cell = candidate["evidence"][dest]
    q = candidate["qualification"]
    value = selected_provenance(cell, q, dest)
    if value is None:
        return None
    return {**value, "status": "local" if value["family"] == "local" else "indicative",
            "valid_for_2027": False, "return_verified": False,
            "origin_station": (cell.get("rec06_reference") or {}).get("origin_station")
                if value["family"] == "rec06_rail" else None,
            "destination_station": (cell.get("rec06_reference") or {}).get("destination_station")
                if value["family"] == "rec06_rail" else None}


def _index(items, field):
    indexed = {}
    for item in items:
        key = canonical_destination_id(item[field])
        if key in indexed:
            raise ValueError("Identidades duplicadas no escopo REC12C")
        indexed[key] = item
    return indexed


def group_hypotheses(result):
    """Partition confirmed destination IDs exactly once, preserving priorities."""
    scope = _index(result["destinations"], "id")
    used = set()
    groups = []
    for gid, title, corridor in GROUPS:
        ids = [d for d in corridor if d in scope]
        if len(ids) < 2:
            continue
        if used.intersection(ids):
            raise ValueError("Corredores REC12C sobrepostos")
        used.update(ids)
        groups.append({"id": gid, "title": title,
                       "destinations": [{"id": scope[d]["id"], "priority": scope[d]["priority"]}
                                        for d in ids],
                       "hypothetical": True})
    ungrouped = [{"id": item["id"], "priority": item["priority"]}
                 for d, item in scope.items() if d not in used]
    return {"destination_count": len(scope), "groups": groups, "ungrouped": ungrouped,
            "hypothetical_outing_count": len(groups) + len(ungrouped),
            "weekends_required": None, "operationally_confirmed": False,
            "official_plan_modified": False, "qualification_modified": False}


def _directed_reference(origin, destination, candidates, scope, *, allow_corridor):
    """Use only explicit directed evidence; no reversal or segment sums."""
    left, right = canonical_destination_id(origin), canonical_destination_id(destination)
    if left == right:
        return {"status": "local", "minutes": None, "source_url": None,
                "valid_for_2027": False, "return_verified": False}
    candidate = candidates.get(left)
    dest = scope.get(right)
    value = _candidate_reference(candidate, dest["id"]) if dest else None
    if value is not None:
        return value
    if allow_corridor and (left, right) in CORRIDOR_REFERENCES:
        minutes, source, first, last, note = CORRIDOR_REFERENCES[left, right]
        return {"status": "corridor_context", "minutes": minutes, "source_url": source,
                "origin_station": first, "destination_station": last,
                "notes": note, "checked_at": CORRIDOR_CHECKED_AT,
                "valid_for_2027": False, "return_verified": False}
    return {"status": "unknown", "minutes": None, "source_url": None,
            "valid_for_2027": False, "return_verified": False}


def project_grouped_outings(result, base_ids):
    """Same confirmed groups for every base; separate entry, internal, return.

    Return references are limited to explicit directions already in the scope
    matrix. No total is calculated: independent published minima or context
    are not compatible service samples. Local access is not zero minutes.
    """
    preview = group_hypotheses(result)
    candidates = _index(result["candidates"], "base_id")
    scope = _index(result["destinations"], "id")
    requested = [canonical_destination_id(b) for b in base_ids]
    if len(requested) != len(set(requested)) or not set(requested) <= candidates.keys():
        raise ValueError("Cidades-base inválidas para prévia agrupada")
    rows = []
    for base in requested:
        candidate = candidates[base]
        for group in preview["groups"]:
            ids = [d["id"] for d in group["destinations"]]
            sequence = [(candidate["base_id"], ids[0], "entry")]
            sequence += [(a, b, "internal") for a,b in zip(ids, ids[1:])]
            sequence.append((ids[-1], candidate["base_id"], "return"))
            legs = []
            for origin, dest, role in sequence:
                ref = _directed_reference(origin, dest, candidates, scope,
                                          allow_corridor=role == "internal")
                legs.append({"origin_id": origin, "destination_id": dest,
                             "role": role, **ref})
            rows.append({"base_id": candidate["base_id"], "group_id": group["id"],
                         "legs": legs, "unknown_leg_count": sum(l["status"] == "unknown" for l in legs),
                         "independent_outbound_references": [
                             {"destination_id": d, "reference": _candidate_reference(candidate,d)}
                             for d in ids],
                         "total_travel_minutes": None, "savings_minutes": None,
                         "cost_savings": None, "nights_required": None,
                         "weekend_feasible": False, "valid_for_2027": False})
    return {**preview, "base_ids": [candidates[b]["base_id"] for b in requested], "rows": rows}
