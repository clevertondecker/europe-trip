"""DATA51C2A shared editorial effort; no ranking, ledger, UI or network."""
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import json

from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_composed_rail import COMPOSED_KIND
from rec06_composed_rail import STATION_BINDINGS
from directed_outing_evidence_model import pair, qualified, describe, semantic_blockers

ROOT = Path(__file__).resolve().parent

LIMITS = (90, 150, 210)
CLASSES = ("low", "moderate", "high", "consider_overnight")
MINIMUM_KINDS = frozenset(("historical_minimum", "published_day_minimum",
    "published_route_minimum", "published_minimum", "published_city_minimum",
    "legacy_historical", "historical_time"))
SAMPLE_KINDS = frozenset(("service_duration", "dated_service", "composed_schedule_elapsed",
    "dated_weekday_service_2026"))
# Legacy labels describe the historical projection's minimum_oneway_min field.
LEGACY_MINIMUM_KINDS = frozenset(("historical", "operator_published_2026",
    "secondary_timetable_reference_2026", "official_operator_timetable_2026",
    "operator_overview_not_date_specific"))
OPTION_KINDS = frozenset(("published_option_duration",))
RAIL_SCOPES = frozenset(("historical_station_to_station", "station_to_station",
    "station_named_in_route_page", "reviewed_named_station_chain", "city_level_ambiguous"))
INTEGRAL_SCOPE = "integral_option_not_rail_minimum"
CONTEXT_MANIFESTS = (
    "data51c1_round2b_admissions_2026_12.json",
    "data51c1_round3a_admissions_2026_12.json",
    "data51c1_round3b_admissions_2026_12.json",
)


def effort(minutes, limits=LIMITS):
    if type(minutes) is not int or minutes <= 0:
        raise ValueError("Positive integer reference minutes required")
    return CLASSES[sum(minutes > threshold for threshold in limits)]


def semantics(kind, scope=None):
    if kind in MINIMUM_KINDS or (scope == "historical_station_to_station" and kind in LEGACY_MINIMUM_KINDS):
        return "minimum"
    if kind in SAMPLE_KINDS:
        return "sample"
    if kind in OPTION_KINDS:
        return "option"
    return "unknown"


def station_id(name):
    if not isinstance(name, str) or not name.strip():
        return None
    key = name.strip().casefold()
    matches = {v[0] for k, v in STATION_BINDINGS.items() if k.strip().casefold() == key}
    return next(iter(matches)) if len(matches) == 1 else key


def scope_family(ref):
    scope = ref.get("scope")
    if scope in RAIL_SCOPES and ref.get("mode") == "rail":
        return "rail"
    if scope == INTEGRAL_SCOPE and ref.get("mode") in ("rail", "bus", "rail_bus", "multimodal"):
        return "integral"
    return None


def read_internal_evidence(rec06_overlay=None):
    """Only retained relevant structured observations; never reselect a source."""
    overlay = load_rec06() if rec06_overlay is None else rec06_overlay
    selected = {pair(*k): v for k, v in overlay["by_pair"].items()}
    contexts = defaultdict(list)
    for filename in CONTEXT_MANIFESTS:
        payload = json.loads((ROOT / "docs/audits" / filename).read_text(encoding="utf-8"))
        entries = payload.get("contextual_observations", []) + payload.get("contextual_valid_compositions", [])
        for entry in entries:
            row = entry.get("record")
            if row is None:
                continue
            key = pair(row["base_id"], row["destination_id"])
            contexts[key].append({
                "record": row, "original": entry.get("original"),
                "reason": entry.get("reason") or "contextual_valid_composition",
                "manifest": filename, "selected_precedence": entry.get("selected_precedence"),
            })
    return selected, dict(contexts)


def compact_observation(row):
    return {k: row.get(k) for k in ("base_id", "destination_id", "duration_min",
        "duration_kind", "source_url", "service_date", "origin_station",
        "destination_station", "mode", "kind", "notes")}


def direction(ref, selected=None, contexts=(), limits=LIMITS, *, role=None):
    """Classify one selected direction; an attachment is not a selection."""
    status = ref["status"]
    minutes = ref.get("minutes")
    alerts = set()
    mode = ref.get("mode")
    family = scope_family(ref)
    semantic = semantics(ref.get("duration_kind"), ref.get("scope"))
    extra = {}
    # Supplement only an exact selected observation, not a route with a different
    # source or duration. The original projection remains authoritative.
    if (selected and pair(selected["base_id"], selected["destination_id"]) ==
            pair(ref["origin_id"], ref["destination_id"])
            and selected["source_url"] == ref.get("source_url")
            and selected["duration_min"] == minutes
            and selected.get("duration_kind") == ref.get("duration_kind")):
        sample = selected.get("service_sample") or {}
        review = selected.get("source_crosscheck") or {}
        extra = {"kind": selected.get("kind"), "transfers": sample.get("transfers"),
                 "source_crosscheck": review.get("status"),
                 "concordance": review.get("concordance"),
                 "connection_review": selected.get("connection_review"),
                 "notes": selected.get("notes")}
        from rec06_data52_multimodal import KIND, validate_multimodal_composition
        if selected.get("kind") == KIND and qualified(ref):
            extra["multimodal_composition"] = validate_multimodal_composition(selected)
        # REC11 matrix references expose the selected family and kind;
        # sparse recovery exposes the actual projection provenance. An
        # attached REC06 record with identical minutes/URL is not enough.
        selected_rail = (
            (ref["status"] == "indicative" and ref.get("family") == "rec06_rail"
             and ref.get("kind") == COMPOSED_KIND)
            or (ref["status"] == "recovered_reference"
                and ref.get("provenance") == "rec06_rail_reference")
        )
        if (qualified(ref) and selected_rail and selected.get("kind") == COMPOSED_KIND
                and ref.get("mode") == "rail"
                and all(ref.get(field) and ref[field] == selected.get(field)
                        for field in ("service_date", "origin_station", "destination_station"))):
            extra["rail_composition"] = composed_rail_detail(selected)
            extra["sample_departure"] = sample["departure_local"]
            extra["sample_arrival"] = sample["arrival_local"]
            if role == "inbound" and sample["departure_local"][:5] < "12:00":
                alerts.add("morning_return_sample")
        if (qualified(ref) and "oeschinen" in pair(ref["origin_id"], ref["destination_id"])
                and "Kandersteg" in (selected.get("origin_station"), selected.get("destination_station"))):
            alerts.add("kandersteg_station_not_lake")
        if review.get("concordance") == "same_duration_shared_operator_feed":
            alerts.add("shared_feed_not_independent")
        if selected.get("connection_review"):
            alerts.add("connection_review_available")
    if ref.get("crosscheck") == "pending" or extra.get("source_crosscheck") == "pending":
        alerts.add("crosscheck_pending")
    # The no-rail destination must not be represented by a partial rail feeder.
    partial = (ref.get("duration_kind") == "inconclusive_summary"
               or status == "corridor_context"
               or (mode == "rail" and "vianden" in pair(ref["origin_id"], ref["destination_id"])))
    valid = qualified(ref) and not partial
    if partial:
        alerts.add("incomplete_or_inconclusive_journey")
    if valid:
        if not family:
            alerts.add("scope_unresolved")
        if semantic == "unknown":
            alerts.add("duration_semantics_unresolved")
        if not ref.get("origin_station") or not ref.get("destination_station"):
            alerts.add("station_identity_incomplete")
        if semantic == "minimum":
            alerts.add("minimum_not_typical")
        if semantic in ("sample", "option"):
            alerts.add("single_option_not_typical")
        if mode != "rail":
            alerts.add("integral_option_check_last_mile")
        if ref.get("service_date"):
            day = date.fromisoformat(ref["service_date"])
            alerts.add("weekday_sample_not_weekend_proof" if day.weekday() < 5
                       else "weekend_sample_not_future_availability")
        else:
            alerts.add("weekend_availability_unknown")
    observations = []
    possible = {effort(minutes, limits)} if valid else set()
    for item in contexts:
        row = item["record"]
        observation = compact_observation(row)
        original = item.get("original") or {}
        observed = effort(row["duration_min"], limits)
        historical = effort(original["duration_min"], limits) if type(original.get("duration_min")) is int else None
        observations.append({"observation": observation,
                             "original": compact_observation(original) if original else None,
                             "reason": item["reason"], "manifest": item["manifest"],
                             "contextual_effort": observed, "original_effort": historical,
                             "counts_as_selected": False})
        if (valid and observed != effort(minutes, limits)) or (historical and historical != observed):
            alerts.add("material_context_divergence")
            if valid:
                possible.add(observed)
    state = ("classified" if valid else "context_insufficient" if partial or observations
             or status == "unusable_reference" or ref.get("evidence_present") or ref.get("corridor_context")
             else "unknown")
    return {"reference": dict(ref), "state": state, "minutes": minutes if valid else None,
            "effort": effort(minutes, limits) if valid else None,
            "possible_efforts": sorted(possible, key=CLASSES.index),
            "semantics": semantic, "scope_family": family, "details": extra,
            "context": observations, "alerts": sorted(alerts),
            "valid_for_2027": False, "operational_return_verified": False}


def endpoint_compatible(left, right):
    a, b = station_id(left), station_id(right)
    return a is None or b is None or a == b


def compatible_directions(go, back):
    """Approximate place-level compatibility; exact sums use a stricter gate."""
    a, b = go["reference"], back["reference"]
    reasons = []
    if not go["scope_family"] or go["scope_family"] != back["scope_family"]:
        reasons.append("scope_incompatible_or_unknown")
    if not a.get("mode") or a.get("mode") != b.get("mode"):
        reasons.append("mode_incompatible_or_unknown")
    for x, y in (("origin_station", "destination_station"), ("destination_station", "origin_station")):
        if not endpoint_compatible(a.get(x), b.get(y)):
            reasons.append("station_mismatch")
    if "interlaken" in pair(a["origin_id"], a["destination_id"]):
        if not all(a.get(k) and b.get(k) for k in ("origin_station", "destination_station")):
            reasons.append("interlaken_station_unresolved")
    return sorted(set(reasons))


def sum_label(go, back):
    a, b = go["reference"], back["reference"]
    if (go["semantics"] != back["semantics"] or go["semantics"] == "unknown"
            or not all(a.get(k) and b.get(k) for k in ("origin_station", "destination_station"))
            or a.get("scope") == "city_level_ambiguous" or b.get("scope") == "city_level_ambiguous"
            or any("material_context_divergence" in d["alerts"] for d in (go, back))):
        return None
    return {"minimum": "sum_of_published_minima", "sample": "indicative_sum_of_samples",
            "option": "indicative_sum_of_published_options"}[go["semantics"]]


def outing(cell, selected, contexts, limits=LIMITS):
    if cell["local"]:
        return {"destination_id": cell["destination_id"], "mandatory": cell["mandatory"],
                "state": "local", "effort": None, "outbound": None, "inbound": None,
                "total_reference": None, "alerts": [], "documentary_bilateral": False}
    directions = []
    for role in ("outbound", "inbound"):
        ref = cell[role]
        key = pair(ref["origin_id"], ref["destination_id"])
        directions.append(direction(ref, selected.get(key), contexts.get(key, ()), limits, role=role))
    go, back = directions
    a, b = (x["state"] == "classified" for x in directions)
    alerts = set(go["alerts"]) | set(back["alerts"])
    classification, total, maximum = None, None, None
    if a and b:
        reasons = compatible_directions(go, back)
        alerts.update(reasons)
        state = "two_directions_incompatible" if reasons else "bilateral_approximate"
        if not reasons:
            maximum = max(go["minutes"], back["minutes"])
            if go["semantics"] != back["semantics"] or go["semantics"] == "unknown":
                alerts.add("mixed_or_unknown_duration_semantics_no_joint_class")
                if go["semantics"] != back["semantics"]:
                    alerts.add("mixed_duration_semantics_no_sum")
            elif not any("material_context_divergence" in x["alerts"] for x in directions):
                classification = effort(maximum, limits)
            label = sum_label(go, back)
            if label:
                total = {"minutes": go["minutes"] + back["minutes"], "kind": label,
                         "operational_itinerary": False}
    elif a or b:
        state = "outbound_only" if a else "inbound_only"
    else:
        state = "context_insufficient" if any(x["state"] == "context_insufficient" for x in directions) else "unknown"
    return {"destination_id": cell["destination_id"], "mandatory": cell["mandatory"],
            "state": state, "effort": classification, "maximum_reference_minutes": maximum,
            "outbound": go, "inbound": back, "total_reference": total,
            "alerts": sorted(alerts), "documentary_bilateral": cell["bilateral"],
            "strict_semantic_blockers": cell["semantic_blockers"], "valid_for_2027": False}


def has_direction(cell):
    return any((cell.get(role) or {}).get("state") == "classified" for role in ("outbound", "inbound"))


def counts(cells):
    nonlocal_cells = [c for c in cells if c["state"] != "local"]
    required = [c for c in nonlocal_cells if c["mandatory"]]
    return {"total": len(cells), "nonlocal": len(nonlocal_cells),
            "local": len(cells)-len(nonlocal_cells),
            "states": dict(sorted(Counter(c["state"] for c in cells).items())),
            "classifiable": sum(has_direction(c) for c in nonlocal_cells),
            "documentary_bilateral": sum(c["documentary_bilateral"] for c in nonlocal_cells),
            "bilateral_approximate": sum(c["state"] == "bilateral_approximate" for c in nonlocal_cells),
            "bilateral_effort": dict(sorted(Counter(c["effort"] or "joint_class_indeterminate" for c in nonlocal_cells
                if c["state"] == "bilateral_approximate").items())),
            "directional_effort": {role: dict(sorted(Counter(c[role]["effort"] for c in nonlocal_cells
                if c[role]["state"] == "classified").items())) for role in ("outbound", "inbound")},
            "mandatory_nonlocal": len(required),
            "mandatory_classifiable": sum(has_direction(c) for c in required),
            "mandatory_bilateral_approximate": sum(c["state"] == "bilateral_approximate" for c in required)}


def comparison_level(a, b, role, *, exclude_samples=False):
    """Qualitative contrasts never masquerade as quantitative advantages."""
    if a["state"] != "classified" or b["state"] != "classified":
        return None
    x, y = a["reference"], b["reference"]
    endpoint = "destination_station" if role == "outbound" else "origin_station"
    if (not a["scope_family"] or a["scope_family"] != b["scope_family"]
            or not x.get("mode") or x.get("mode") != y.get("mode")
            or any("material_context_divergence" in d["alerts"] for d in (a,b))
            or not endpoint_compatible(x.get(endpoint), y.get(endpoint))
            or (exclude_samples and any(d["semantics"] in ("sample","option") for d in (a,b)))):
        return None
    place = pair(x["origin_id"], x["destination_id"])[1 if role=="outbound" else 0]
    if place == "interlaken" and not (x.get(endpoint) and y.get(endpoint)):
        return None
    if a["semantics"] != b["semantics"] or a["semantics"] == "unknown":
        return "descriptive_only"
    if (x.get(endpoint) and y.get(endpoint)
            and x.get("scope") != "city_level_ambiguous" and y.get("scope") != "city_level_ambiguous"):
        return "quantitative"
    return "qualitative"


def comparable(a, b, role, *, exclude_samples=False):
    return comparison_level(a,b,role,exclude_samples=exclude_samples) == "quantitative"


def comparison(left, right, *, bilateral_only=False, exclude_samples=False, limits=LIMITS):
    """Compare same destination and direction; no score or cross-basket sum."""
    a = {c["destination_id"]: c for c in left["destinations"]}
    b = {c["destination_id"]: c for c in right["destinations"]}
    if a.keys() != b.keys():
        raise ValueError("Comparison must use the same public scope")
    common, unavailable, locals_ = [], [], []
    for key in sorted(a):
        x, y = a[key], b[key]
        if x["mandatory"] != y["mandatory"]:
            raise ValueError("Comparison priority mismatch")
        if "local" in (x["state"], y["state"]):
            locals_.append({"destination_id": key, "left_local": x["state"] == "local",
                            "right_local": y["state"] == "local"})
            continue
        roles = []
        if not bilateral_only or x["state"] == y["state"] == "bilateral_approximate":
            for role in ("outbound", "inbound"):
                d, e = x[role], y[role]
                level = comparison_level(d,e,role,exclude_samples=exclude_samples)
                if level:
                    delta = d["minutes"]-e["minutes"] if level == "quantitative" else None
                    roles.append({"role": role, "left_minutes": d["minutes"], "right_minutes": e["minutes"],
                                  "level": level, "semantics": d["semantics"],
                                  "right_semantics": e["semantics"], "delta_minutes": delta,
                                  "left_effort": effort(d["minutes"], limits), "right_effort": effort(e["minutes"], limits),
                                  "material_difference": delta is not None and abs(delta) >= 30})
        if bilateral_only and (len(roles) != 2 or any(d["level"] == "descriptive_only" for d in roles)):
            roles = []
        if roles:
            common.append({"destination_id": key, "mandatory": x["mandatory"], "directions": roles})
        if len(roles) < 2:
            unavailable.append({"destination_id": key, "mandatory": x["mandatory"],
                                "missing_roles": [r for r in ("outbound", "inbound")
                                                  if r not in {v["role"] for v in roles}]})
    return {"left": left["base_id"], "right": right["base_id"], "common": common,
            "not_comparable": unavailable, "local_access": locals_}


def comparison_summary(result):
    rows = [(c, d) for c in result["common"] for d in c["directions"]]
    def advantage(c, d):
        return d["level"] == "quantitative" and d["material_difference"]
    def contrast(d):
        return d["level"] == "qualitative" and d["left_effort"] != d["right_effort"]
    return {"left": result["left"], "right": result["right"],
            "common_destinations": len(result["common"]), "common_directions": len(rows),
            "mandatory_common": sum(c["mandatory"] for c in result["common"]),
            "quantitative_directions": sum(d["level"] == "quantitative" for c,d in rows),
            "qualitative_directions": sum(d["level"] == "qualitative" for c,d in rows),
            "descriptive_directions": sum(d["level"] == "descriptive_only" for c,d in rows),
            "mandatory_comparable_ids": [c["destination_id"] for c in result["common"]
                if c["mandatory"] and any(d["level"] != "descriptive_only" for d in c["directions"])],
            "mandatory_quantitative_ids": [c["destination_id"] for c in result["common"]
                if c["mandatory"] and any(d["level"] == "quantitative" for d in c["directions"])],
            "qualitative_contrasts": [{"destination_id": c["destination_id"], **d}
                                      for c,d in rows if contrast(d)],
            "left_advantages": [{"destination_id": c["destination_id"], **d} for c,d in rows
                                if advantage(c,d) and d["delta_minutes"] < 0],
            "right_advantages": [{"destination_id": c["destination_id"], **d} for c,d in rows
                                 if advantage(c,d) and d["delta_minutes"] > 0],
            "not_comparable": result["not_comparable"], "local_access": result["local_access"]}


def advantage_keys(result):
    return {(side, d["destination_id"], d["role"]) for side in ("left","right")
            for d in result[side+"_advantages"]}


def stability(comparisons, scenarios):
    variants = {name: {(x["left"],x["right"]): x for x in values}
                for name,values in scenarios.items()}
    out = []
    for c in comparisons:
        key = (c["left"],c["right"])
        central = advantage_keys(c)
        retained = {name: central & advantage_keys(items[key]) for name,items in variants.items()}
        stable = central & retained["lower_thresholds"] & retained["higher_thresholds"]
        out.append({"left": key[0], "right": key[1],
                    "stable_duration_advantages": [list(v) for v in sorted(stable)],
                    "lost_by_scenario": {name: [list(v) for v in sorted(central-keys)]
                                         for name,keys in retained.items()}})
    return out




def common_baskets(rows):
    """Identical destinations, role and semantic stratum for every base.

    No local-as-zero, no extrapolation and no mixture of minimum/sample/option.
    Round-trip totals require the existing C2A internal sum gate as well.
    """
    from itertools import combinations
    if len(rows) < 2 or len({r["base_id"] for r in rows}) != len(rows):
        raise ValueError("Comparação requer bases distintas")
    indexed = [{c["destination_id"]:c for c in r["destinations"]} for r in rows]
    ids = list(indexed[0])
    if any(set(m) != set(ids) for m in indexed):
        raise ValueError("Cestas de destinos diferentes")
    out = []
    for role in ("roundtrip","outbound"):
        strata = {k: [] for k in ("minimum","sample","option")}
        excluded = {}
        for dest in ids:
            cells = [m[dest] for m in indexed]
            if any(c["mandatory"] != cells[0]["mandatory"] for c in cells):
                raise ValueError("Prioridades diferentes")
            if any(c["state"] == "local" for c in cells):
                excluded[dest] = "local_access"
                continue
            roles = ("outbound","inbound") if role=="roundtrip" else ("outbound",)
            if not all(c[r]["state"]=="classified" for c in cells for r in roles):
                excluded[dest] = "missing_direction"
                continue
            if not all(comparison_level(a[r],b[r],r)=="quantitative"
                       for a,b in combinations(cells,2) for r in roles):
                excluded[dest] = "not_quantitatively_comparable"
                continue
            kinds = {c[r]["semantics"] for c in cells for r in roles}
            if len(kinds)!=1 or not kinds <= strata.keys():
                excluded[dest] = "mixed_semantics"
                continue
            if role=="roundtrip" and not all(c["total_reference"] for c in cells):
                excluded[dest] = "internal_roundtrip_incompatible"
                continue
            strata[next(iter(kinds))].append(dest)
        for kind,included in strata.items():
            if not included:
                continue
            omitted = {d:excluded.get(d,"different_semantic_stratum") for d in ids if d not in included}
            out.append({"role":role,"semantics":kind,"destination_ids":included,
                "omitted":omitted,"mandatory_omitted":[d for d in omitted if indexed[0][d]["mandatory"]],
                "scope_count":len(ids),"display_total":len(included)>=2,
                "totals":{row["base_id"]:sum(
                    m[d]["total_reference"]["minutes"] if role=="roundtrip" else m[d]["outbound"]["minutes"]
                    for d in included) for row,m in zip(rows,indexed)}})
    return out


def project_selected_logistics(recommendation, scope, base_ids, destinations, *,
                               rec06_overlay=None, lookup=None, evidence=None):
    """Live scope only, independent journeys, no persistence or recommendation rerun."""
    from itertools import combinations
    from functools import partial
    from rec12c_grouped_outings_model import project_independent_references, recover_directed_references
    if not 2<=len(base_ids)<=5 or len(set(base_ids))!=len(base_ids):
        raise ValueError("Selecione duas a cinco bases distintas")
    if recommendation.get("scope") != scope:
        raise ValueError("Recomendação de outro escopo")
    expected = {d["id"]:d["priority"] for d in recommendation["destinations"]}
    actual = {d["id"]:d["priority"] for d in destinations}
    if (not actual or actual != expected or len(actual)!=len(destinations)
            or set(actual)!=set(scope["destination_ids"])):
        raise ValueError("Destinos ou prioridades incompatíveis")
    overlay = load_rec06() if rec06_overlay is None else rec06_overlay
    selected,contexts = read_internal_evidence(overlay) if evidence is None else evidence
    lookup = lookup or partial(recover_directed_references,projection_options={"rec06_overlay":overlay})
    refs = project_independent_references(recommendation,base_ids,lookup=lookup)
    rows = []
    for base in base_ids:
        cells = []
        for d in destinations:
            go,back = pair(base,d["id"]),pair(d["id"],base)
            a,b = refs[go],refs[back]
            local = go[0]==go[1]
            if (a["status"]=="local")!=local or (b["status"]=="local")!=local:
                raise ValueError("Identidade local inconsistente")
            cell = outing({"destination_id":d["id"],"mandatory":d["priority"]=="must_visit",
                "local":local,"outbound":describe(a),"inbound":describe(b),
                "bilateral":not local and qualified(a) and qualified(b),
                "semantic_blockers":[] if local else semantic_blockers(a,b)},selected,contexts)
            cells.append(cell)
        rows.append({"base_id":base,"destinations":cells,"coverage":counts(cells)})
    pairs = list(combinations(rows,2))
    summaries = [comparison_summary(comparison(a,b)) for a,b in pairs]
    scenarios = {name:[comparison_summary(comparison(a,b,**opts)) for a,b in pairs]
        for name,opts in (("lower_thresholds",{"limits":tuple(x-30 for x in LIMITS)}),
                          ("higher_thresholds",{"limits":tuple(x+30 for x in LIMITS)}),
                          ("bilateral_only",{"bilateral_only":True}),
                          ("without_samples",{"exclude_samples":True}))}
    return {"base_ids":list(base_ids),"destinations":list(destinations),"rows":rows,
            "comparisons":summaries,"stability":stability(summaries,scenarios),
            "baskets":common_baskets(rows),"official_plan_modified":False,
            "ranking_available":False,"valid_for_2027":False}


def context_crosses_limit(direction, limit):
    """A retained observation crosses a selected documentary time threshold.

    The observation is contextual only; it never replaces the selection.
    Use the original and reviewed observations without introducing new bands.
    """
    minutes=direction.get("minutes")
    if type(minutes) is not int:
        return False
    above=minutes>limit
    return any((value["duration_min"] > limit) != above
               for item in direction.get("context", ())
               for value in (item["observation"], item.get("original"))
               if value and type(value.get("duration_min")) is int)


def time_limit_direction(d, limit):
    """Explain why one documentary direction can or cannot meet a limit."""
    if d["state"] != "classified":
        return "unknown", "sem referência qualificada"
    if ("station_identity_incomplete" in d["alerts"]
            or d["reference"].get("scope") == "city_level_ambiguous"):
        return "unknown", "estações não reconciliadas"
    if not d["scope_family"] or d["semantics"] == "unknown":
        return "unknown", "escopo ou tipo de referência incerto"
    above = d["minutes"] > limit
    # A contextual observation can cross this particular limit without
    # crossing an existing effort band. Context is not another selection.
    if ("material_context_divergence" in d["alerts"]
            or context_crosses_limit(d,limit)):
        return "unknown", "referências divergentes"
    return ("above", "acima do limite") if above else ("within", "dentro do limite")


def time_limit_status(directions, limit):
    """A per-direction documentary limit, never an operational itinerary."""
    if type(limit) is not int or not 1 <= limit <= 1440 or not directions:
        raise ValueError("Limite de deslocamento inválido")
    outcomes = [time_limit_direction(d,limit)[0] for d in directions]
    if "above" in outcomes:
        return "not_met"
    return "indeterminate" if "unknown" in outcomes else "met"


def project_destination_time_limit(recommendation, base_ids, destination_id, limit, *,
                                   include_return=True, projection_options=None,
                                   lookup=None, evidence=None):
    """Read one confirmed destination only; no new matrix or ranking."""
    from functools import partial
    from rec06_base_research_model import current_projection_options
    from rec12c_grouped_outings_model import project_independent_references, recover_directed_references
    if type(limit) is not int or not 1 <= limit <= 1440:
        raise ValueError("Limite de deslocamento inválido")
    options = current_projection_options() if projection_options is None else projection_options
    selected, contexts = (read_internal_evidence(options.get("rec06_overlay"))
                          if evidence is None else evidence)
    refs = project_independent_references(
        recommendation, base_ids, destination_ids=[destination_id],
        include_return=include_return, lookup=lookup or partial(
            recover_directed_references, projection_options=options))
    rows = {}
    for base in base_ids:
        go, back = pair(base,destination_id), pair(destination_id,base)
        if go[0] == go[1]:
            rows[base] = {"status":"indeterminate","local":True,"outbound":None,"inbound":None}
            continue
        roles = {"outbound":go, **({"inbound":back} if include_return else {})}
        directions = {role:direction(describe(refs[key]), selected.get(key),
                                     contexts.get(key,()), role=role)
                      for role,key in roles.items()}
        rows[base] = {"status":time_limit_status(list(directions.values()),limit),
                      "local":False,"outbound":directions["outbound"],
                      "inbound":directions.get("inbound"),
                      "direction_outcomes":{role:time_limit_direction(d,limit)
                                            for role,d in directions.items()}}
    return rows
