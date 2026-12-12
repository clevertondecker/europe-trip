"""Read-only logistics sufficiency diagnostic, using the canonical UX132 projection.

Counts describe the selected documentary references, not timetable minima or
a probability of a viable outing. Bounds hold known observations fixed and
vary only missing directions. Never use them as an app recommendation score.
"""
import argparse
from collections import defaultdict
from datetime import date, time
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

GOOD = frozenset(("usable_rail", "usable_integral"))
THRESHOLDS = (60, 90, 120, 180)
FOCUS = ("selestat", "saverne", "saint_louis", "colmar", "strasbourg", "mulhouse", "metz")
PARIS = "paris"
MIN_VISIT_MIN = 240


def _positive(value):
    if type(value) is not int or value <= 0:
        raise ValueError("Qualified direction requires positive integer minutes")
    return value


def direction_minutes(row, *, inbound=False):
    state = row["return_state" if inbound else "state"]
    if state not in GOOD:
        return None
    ref = row["return_reference"] if inbound else row
    if inbound and not ref.get("matrix"):
        return _positive(ref["minutes"])
    if state == "usable_rail":
        return _positive(ref["rail" if inbound else "rail_reference"]["minimum"])
    return _positive(ref["integral_option"][1]["duration_min"])


def projection_signature(snapshot):
    pairs = {}
    for r in snapshot["pairs"]:
        key = r["base_id"], r["destination_id"]
        if key in pairs:
            raise ValueError("Duplicate directional matrix key")
        if (r["state"] == "local") != (r["return_state"] == "local"):
            raise ValueError("Inconsistent local identity")
        pairs[key] = (r["state"], r["return_state"], direction_minutes(r),
                      direction_minutes(r, inbound=True))
    return pairs


def signature_digest(snapshot):
    rows = [list(key)+list(value) for key,value in sorted(projection_signature(snapshot).items())]
    return sha256(json.dumps(rows,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()


def live_provenance(snapshot):
    """Reuse the selected_duration contract, including sparse exact returns."""
    from ux132_research_coverage_model import build_coverage_view, research_baseline
    from rec06_base_research_model import current_projection_options
    from directed_outing_evidence_model import pair
    view = build_coverage_view(projection_options=current_projection_options())
    if projection_signature({"pairs":list(research_baseline(view))}) != projection_signature(snapshot):
        raise ValueError("Live selection differs from supplied projection")
    result = {}
    for key, item in view["pairs"].items():
        reverse = pair(*key[::-1])
        other = view["reverse_pairs"].get(reverse)
        result[key] = (item["cell"].get("selected_duration"),
            other["cell"].get("selected_duration") if other is not None
            else view["recovered_returns"].get(reverse))
    return result


def _clock(value):
    """Accept exact local HH:MM or HH:MM:SS, retaining source precision."""
    t = time.fromisoformat(value)
    if (t.tzinfo is not None or t.microsecond
            or value not in (t.isoformat(timespec="minutes"), t.isoformat(timespec="seconds"))):
        raise ValueError("Expected local minute or second clock")
    return (t.hour * 60 + t.minute) * 60 + t.second


def selected_sample(row, catalog, *, inbound=False, provenance=None):
    """Bind an actual retained sample to the selected reference, not another time."""
    state = row["return_state" if inbound else "state"]
    if state not in GOOD or not provenance:
        return None
    if provenance.get("provenance") not in ("rec06_rail_reference","rec06_nonrail"):
        return None
    if not (provenance.get("qualified") is True or provenance.get("projection_qualified") is True):
        return None
    key = row["base_id"], row["destination_id"]
    if inbound:
        key = key[::-1]
    record = catalog.get(key)
    if not record:
        return None
    ref = row["return_reference"] if inbound else row
    minutes = direction_minutes(row, inbound=inbound)
    if inbound and not ref.get("matrix"):
        source = ref.get("source_url")
        if (record.get("service_date") != ref.get("service_date")
                or record.get("duration_kind") != ref.get("duration_kind")
                or record.get("mode") != ref.get("mode")
                or any(record.get(k) != ref.get(k) for k in ("origin_station", "destination_station"))):
            return None
    elif state == "usable_rail":
        selected = ref["rail" if inbound else "rail_reference"]
        source = selected.get("source_url")
        if selected.get("rec06_reference") != record:
            return None
    else:
        option = ref["integral_option"][1]
        source = option.get("source_url")
        if option != record:
            return None
    # Require the selected provenance itself, not an attached REC06 candidate.
    if (provenance.get("minutes") != minutes or
            any(provenance.get(k) != record.get(k) for k in
                ("source_url","service_date","duration_kind","origin_station","destination_station"))):
        return None
    sample = record.get("service_sample") or {}
    day = record.get("service_date")
    if (not day or sample.get("date") != day or not source
            or source != record.get("source_url")
            or sample.get("duration_min") != minutes or record.get("duration_min") != minutes
            or record.get("duration_kind") not in ("service_duration", "dated_service", "composed_schedule_elapsed")
            or record.get("valid_for_2027") is not False or record.get("return_verified") is not False
            or not record.get("origin_station") or not record.get("destination_station")):
        return None
    dep, arr = _clock(sample["departure_local"]), _clock(sample["arrival_local"])
    elapsed = arr-dep
    exact_seconds = record.get("duration_seconds")
    # Existing multimodal compositions round displayed duration upwards.
    if (elapsed <= 0 or (elapsed+59)//60 != minutes
            or (exact_seconds is not None and
                (type(exact_seconds) is not int or exact_seconds != elapsed))
            or (exact_seconds is None and elapsed != minutes*60)):
        return None
    return {"date": day, "departure_seconds": dep, "arrival_seconds": arr,
            "origin_station": record["origin_station"], "destination_station": record["destination_station"],
            "source_url": source, "mode": record.get("mode")}


def sample_window(row, catalog, provenance=(None,None)):
    go = selected_sample(row, catalog, provenance=provenance[0])
    back = selected_sample(row, catalog, inbound=True, provenance=provenance[1])
    if not go or not back:
        return {"state": "missing_exact_selected_samples"}
    if go["date"] != back["date"]:
        return {"state": "different_sample_dates"}
    if date.fromisoformat(go["date"]).weekday() < 5:
        return {"state": "weekday_sample"}
    if (go["origin_station"] != back["destination_station"]
            or go["destination_station"] != back["origin_station"]):
        return {"state": "station_labels_not_exactly_reversed"}
    # Equal labels alone are not proven physical identity across feeds.
    visit = back["departure_seconds"]-go["arrival_seconds"]
    return {"state": "nominal_window_meets_editorial_test" if
            360*60 <= go["departure_seconds"] <= 720*60
            and 900*60 <= back["departure_seconds"] <= 1320*60
            and back["arrival_seconds"] <= 1440*60 and visit >= MIN_VISIT_MIN*60
            else "nominal_window_not_demonstrated",
            "date": go["date"], "station_label_match_only": True,
            "visit_window_seconds": visit, "visit_window_min": visit//60,
            "outbound": go, "inbound": back, "operation_verified": False}


def threshold_counts(rows, limit):
    known = [r for r in rows if r["outbound_min"] is not None and r["return_min"] is not None
             and max(r["outbound_min"], r["return_min"]) <= limit]
    possible = [r for r in rows if (r["outbound_min"] is None or r["outbound_min"] <= limit)
                and (r["return_min"] is None or r["return_min"] <= limit)]
    return {"known_bilateral_within": len(known),
            "optimistic_if_missing_directions_qualify": len(possible),
            "unresolved_headroom": len(possible)-len(known)}


def audit(snapshot, catalog_rows, *, focus=FOCUS, provenance=None):
    signature = projection_signature(snapshot)
    catalog = {(r["base_id"], r["destination_id"]): r for r in catalog_rows}
    if len(catalog) != len(catalog_rows):
        raise ValueError("Duplicate catalog keys")
    by_base = defaultdict(list)
    for row in snapshot["pairs"]:
        base, dest = row["base_id"], row["destination_id"]
        if row["state"] == "local":
            continue
        a, b = signature[base, dest][2:]
        selected = (provenance or {}).get((base,dest),(None,None))
        by_base[base].append({"destination_id": dest, "outbound_min": a, "return_min": b,
                             "outbound_provenance": selected[0], "return_provenance": selected[1],
                             "outbound_state": row["state"], "return_state": row["return_state"],
                             "sample_window": sample_window(row, catalog, selected) if a is not None and b is not None
                             else {"state": "not_documentary_bilateral"}})
    summaries = {}
    for base, rows in sorted(by_base.items()):
        rows.sort(key=lambda r:r["destination_id"])
        paris = next((r for r in rows if r["destination_id"] == PARIS), None)
        summaries[base] = {"eligible":len(rows),
            "outbound":sum(r["outbound_min"] is not None for r in rows),
            "return":sum(r["return_min"] is not None for r in rows),
            "bilateral":sum(r["outbound_min"] is not None and r["return_min"] is not None for r in rows),
            "thresholds":{str(t):threshold_counts(rows,t) for t in THRESHOLDS},
            "paris":paris,
            "nominal_window_candidates": [r["destination_id"] for r in rows
                 if r["sample_window"]["state"] == "nominal_window_meets_editorial_test"],
            "nominal_short_window_candidates": [r["destination_id"] for r in rows
                 if r["sample_window"]["state"] == "nominal_window_meets_editorial_test"
                 and max(r["outbound_min"],r["return_min"])<=120],
            "destinations":rows}
    if not set(focus) <= summaries.keys():
        raise ValueError("Missing focus base")
    # Freeze the canonical denominator and check all aggregate counts.
    actual = {name:sum(s[name] for s in summaries.values()) for name in ("eligible","outbound","return","bilateral")}
    expected = {"eligible":sum(r["eligible"] for r in snapshot["by_base"]),
        "outbound":snapshot["qualified"]["usable"],
        "return":snapshot["independent_return_evidence"]["return_usable"],
        "bilateral":snapshot["independent_return_evidence"]["bilateral_usable"]}
    if actual != expected:
        raise ValueError("Projection count mismatch")
    tasks = {}
    for base in focus:
        for row in by_base[base]:
            dest = row["destination_id"]
            a, b = row["outbound_min"], row["return_min"]
            # Only promote a missing direction to a targeted hypothesis when
            # the other direction has a qualified short observation; no geo guess.
            for direction, missing, opposite, key in (
                    ("outbound", a, b, (base,dest)), ("return", b, a, (dest,base))):
                if missing is not None:
                    continue
                if dest != PARIS and (opposite is None or opposite > 120):
                    continue
                task = tasks.setdefault(key, {"origin":key[0], "destination":key[1],
                                             "roles":[], "admission":False})
                task["roles"].append({"base_id":base,"destination_id":dest,"direction":direction,
                    "reason":"mandatory_paris_missing_direction" if dest==PARIS else "known_opposite_within_120",
                    "opposite_min":opposite,
                    "missing_state":row["outbound_state" if direction=="outbound" else "return_state"]})
    comparisons = []
    for left,right in combinations(focus,2):
        a,b = summaries[left],summaries[right]
        lm,rm = ({r["destination_id"]:r for r in s["destinations"]} for s in (a,b))
        common = [d for d in sorted(lm.keys() & rm.keys())
                  if all(x is not None for r in (lm[d],rm[d]) for x in (r["outbound_min"],r["return_min"]))]
        bands = {}
        for t in THRESHOLDS:
            x,y = a["thresholds"][str(t)],b["thresholds"][str(t)]
            l,u = x["known_bilateral_within"],x["optimistic_if_missing_directions_qualify"]
            m,n = y["known_bilateral_within"],y["optimistic_if_missing_directions_qualify"]
            bands[str(t)] = {"fixed_reference_intervals_overlap":not (l>n or m>u),
                "common_basket_left_within":threshold_counts([lm[d] for d in common],t)["known_bilateral_within"],
                "common_basket_right_within":threshold_counts([rm[d] for d in common],t)["known_bilateral_within"]}
        comparisons.append({"left":left,"right":right,"common_bilateral_destinations":common,"thresholds":bands})
    return {"schema_version":1,"global":actual,"focus":list(focus),"thresholds":list(THRESHOLDS),
        "bases":summaries,"focus_comparisons":comparisons,"targeted_gap_hypotheses":list(tasks.values()),
        "limitations":["Selected documentary references, including indicative minima and complete options; not comparable operational itineraries.",
            "Optimistic intervals hold existing times fixed and assume missing directions may qualify; they are not bounds on the real network or ranking.",
            "Nominal weekend window requires two exact selected dated samples, reversed station labels and >=240 min between arrival/departure; label match is not physical verification or actual available visit time.",
            "Paris threshold and focus bases are audit scenarios, not a private wishlist or an app recommendation.",
            "No operational confirmation, 2027 guarantee, fare, frequency, ranking change or evidence admission."],
        "valid_for_2027":False,"official_plan_modified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("projection",type=Path)
    p.add_argument("--catalog",type=Path,default=Path("data/rec06_base_research_2026_11.json"))
    p.add_argument("--reference",type=Path)
    p.add_argument("--expected-signature")
    p.add_argument("--live-provenance",action="store_true")
    args=p.parse_args()
    payload=args.projection.read_bytes()
    snapshot=json.loads(payload)
    if args.reference:
        reference=args.reference.read_bytes()
        if projection_signature(snapshot)!=projection_signature(json.loads(reference)):
            raise ValueError("Projection changed since validated baseline; reconcile before audit")
    digest=signature_digest(snapshot)
    if args.expected_signature and digest != args.expected_signature:
        raise ValueError("Projection signature differs from frozen DATA63 evidence")
    selected=live_provenance(snapshot) if args.live_provenance else None
    result=audit(snapshot,json.loads(args.catalog.read_text(encoding="utf-8"))["routes"],provenance=selected)
    result["projection_signature_sha256"]=digest
    result["live_provenance_checked"]=args.live_provenance
    result["projection_sha256"]=sha256(payload).hexdigest()
    if args.reference:
        result["reference_sha256"]=sha256(reference).hexdigest()
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
