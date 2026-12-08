"""Shared documentary directional evidence gates (unchanged DATA51C1)."""
from destination_identity import canonical_destination_id
from evidence_validation import is_https_url

QUALIFIED = frozenset(("indicative", "recovered_reference"))


def pair(a, b):
    return canonical_destination_id(a), canonical_destination_id(b)


def qualified(ref):
    # A sparse recovered reference passes the projection gate, not REC11.
    return (ref["status"] in QUALIFIED and type(ref.get("minutes")) is int
            and ref["minutes"] > 0 and is_https_url(ref.get("source_url"))
            and (ref["status"] != "recovered_reference" or ref.get("projection_qualified") is True))


def describe(ref):
    return {**ref, "qualified_for_documentary_coverage": qualified(ref)}


def semantic_blockers(outbound, inbound):
    """Conservative screening only; not a duration sum or itinerary claim."""
    if not (qualified(outbound) and qualified(inbound)):
        return ["direction_unqualified"]
    reasons = []
    for left, right in (("origin_station","destination_station"),("destination_station","origin_station")):
        a,b = outbound.get(left),inbound.get(right)
        if not a or not b or a.strip().casefold() != b.strip().casefold():
            reasons.append("station_identity_unresolved")
    for field in ("duration_kind","mode","scope","comparability"):
        a,b=outbound.get(field),inbound.get(field)
        if not a or a=="unknown" or a!=b:
            reasons.append("different_or_unknown_"+field)
    # Matching fields are not proof of identical service calendars.
    if not outbound.get("service_date") or outbound.get("service_date") != inbound.get("service_date"):
        reasons.append("service_dates_not_aligned")
    return sorted(set(reasons))


