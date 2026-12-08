"""DATA51C2A: offline editorial effort, not an operational travel planner."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
import json
from pathlib import Path
import subprocess

from rec06_base_research_model import load_rec06
from rec06_composed_rail import STATION_BINDINGS
from tools.audit_data51a_decision_readiness import run_audit, encode
from tools.audit_data51c1_directed_logistics import (
    bilateral_report, pair, qualified, ROOT, DEFAULT_LEDGER, ledger_state,
)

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


def read_internal_evidence():
    """Only retained relevant structured observations; never reselect a source."""
    selected = {pair(*k): v for k, v in load_rec06()["by_pair"].items()}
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


def direction(ref, selected=None, contexts=(), limits=LIMITS):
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
        directions.append(direction(ref, selected.get(key), contexts.get(key, ()), limits))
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


def decision_gate(rows, comparisons, stability_rows, gaps):
    """Editorial sufficiency for comparison, never a winning-base rule.

    Each recommended base needs a recommended peer sharing two comparable
    mandatory destinations, including one quantitative reference.
    """
    recommended = {r["base_id"] for r in rows if r["group"] == "A"}
    peers = {key: [] for key in sorted(recommended)}
    stable = {(x["left"],x["right"]): x for x in stability_rows}
    for c in comparisons:
        a,b = c["left"],c["right"]
        if a not in recommended or b not in recommended:
            continue
        if len(c["mandatory_comparable_ids"]) >= 2 and c["mandatory_quantitative_ids"]:
            data = {"mandatory_common": c["mandatory_comparable_ids"],
                    "mandatory_quantitative": c["mandatory_quantitative_ids"],
                    "stable_duration_advantages": stable[(a,b)]["stable_duration_advantages"]}
            peers[a].append({"peer": b, **data})
            peers[b].append({"peer": a, **data})
    unready = [key for key, values in peers.items() if not values]
    candidates = [g for g in gaps if g.get("new_strategy_verified") is True and g.get("decision_effect_supported") is True][:12]
    ready = bool(recommended) and not unready
    status = "go_comparison" if ready else "go_conditioned_c2b" if candidates else "inconclusive"
    return {"status": status, "shortlist": None,
            "retained_focused_bases": [r["base_id"] for r in rows if r["group"] in ("A","B")],
            "recommended_peer_support": peers, "recommended_without_peer_support": unready,
            "research_candidates": [] if ready else candidates,
            "unresolved_mandatory_directions": gaps,
            "reason": ("Each A base has a peer with at least two common mandatory destinations and at least one quantitative direction; comparison can proceed without new research, not a final choice."
                       if ready else "Some recommended bases lack sufficient common mandatory comparison evidence; retain them, no automatic exclusion or research authorization."),
            "pilot_authorized": False}


def audit(source, *, selected, contexts, ledger, limits=LIMITS):
    ledger_state(ledger)
    rows = []
    for row in bilateral_report(source):
        cells = [outing(c, selected, contexts, limits) for c in row["destinations"]]
        rows.append({"base_id": row["base_id"], "group": row["group"], "category": row["category"],
                     "destinations": cells, "coverage": counts(cells)})
    all_cells = [c for row in rows for c in row["destinations"]]
    groups = {g: counts([c for row in rows if row["group"] == g for c in row["destinations"]])
              for g in ("A", "B", "C", "uniform", "A+B") if g != "A+B"}
    groups["A+B"] = counts([c for row in rows if row["group"] in ("A","B") for c in row["destinations"]])
    # Compare each focused base against others, including non-prioritized bases.
    # This is pairwise common evidence, not a global ranking.
    pairs = [(a,b) for a,b in combinations(rows, 2) if "A" in (a["group"], b["group"])
             or a["group"] == b["group"] == "B"]
    comparisons = [comparison_summary(comparison(a,b,limits=limits)) for a,b in pairs]
    scenarios = {}
    for label, opts in (("lower_thresholds", {"limits": tuple(x-30 for x in limits)}),
                        ("higher_thresholds", {"limits": tuple(x+30 for x in limits)}),
                        ("bilateral_only", {"bilateral_only": True, "limits": limits}),
                        ("without_samples", {"exclude_samples": True, "limits": limits})):
        variants = [comparison_summary(comparison(a,b,**opts)) for a,b in pairs]
        scenarios[label] = [{"left": v["left"], "right": v["right"],
                             "common_directions": v["common_directions"],
                             "left_advantages": v["left_advantages"], "right_advantages": v["right_advantages"],
                             "qualitative_contrasts": v["qualitative_contrasts"]}
                            for v in variants]
    # No search is authorized here. Expose concrete comparison limitations,
    # but do not pretend a new feasible research strategy has been verified.
    prior = defaultdict(list)
    for attempt in ledger["attempts"]:
        prior[pair(attempt["origin_id"],attempt["destination_id"])].append(
            {"strategy": attempt["strategy"], "outcome": attempt["outcome"]})
    gaps = {}
    focused = [r for r in rows if r["group"] in ("A","B")]
    for row in focused:
        for cell in row["destinations"]:
            if not cell["mandatory"] or cell["state"] == "local":
                continue
            for role in ("outbound","inbound"):
                d = cell[role]
                if d["state"] == "classified":
                    continue
                ref = d["reference"]
                key = pair(ref["origin_id"], ref["destination_id"])
                item = gaps.setdefault(key, {"origin_id": key[0], "destination_id": key[1],
                    "occurrences": [], "prior_attempts": prior[key], "status": "not_authorized_no_new_strategy_verified",
                    "reason": "mandatory destination missing directional effort; inspect possible effect before any pilot"})
                item["occurrences"].append({"base_id": row["base_id"], "destination_id": cell["destination_id"],
                                           "role": role})
    # Peer durations are not estimates for an unknown direction.
    for item in gaps.values():
        contrasts = []
        for occurrence in item["occurrences"]:
            for peer in focused:
                if peer["base_id"] == occurrence["base_id"]:
                    continue
                target = next(c for c in peer["destinations"] if c["destination_id"] == occurrence["destination_id"])
                d = target.get(occurrence["role"])
                if d and d["state"] == "classified":
                    contrasts.append({"affected_base": occurrence["base_id"],
                        "peer": peer["base_id"], "destination_id": target["destination_id"],
                        "role": occurrence["role"], "peer_minutes": d["minutes"],
                        "peer_effort": d["effort"], "peer_semantics": d["semantics"],
                        "peer_source": d["reference"]["source_url"]})
        item["peer_references"] = contrasts
        item["decision_effect_supported"] = False
        item["new_strategy_verified"] = False
        item["budget_status"] = "two_strategies_used" if len(item["prior_attempts"]) >= 2 else "no_new_strategy_verified"
        item["reason"] = ("Return or access uncertainty could affect comparison with listed peers, but no plausible duration for the missing direction or new strategy has been established."
                          if contrasts else "No comparable peer evidence supporting a decision effect.")
    ordered_gaps = sorted(gaps.values(), key=lambda g: (-len({x["affected_base"] for x in g["peer_references"]}),
        -len(g["peer_references"]),g["origin_id"],g["destination_id"]))
    stable_rows = stability(comparisons, scenarios)
    # Record outsiders with concrete advantages, not a promotion.
    by_id = {r["base_id"]: r for r in rows}
    outsiders = []
    for c in comparisons:
        for side in ("left","right"):
            city = c[side]
            if by_id[city]["group"] not in ("A","B") and c[side+"_advantages"]:
                outsiders.append({"base_id": city, "compared_with": c["right" if side=="left" else "left"],
                                  "advantages": c[side+"_advantages"]})
    targets = {}
    for key, group, numerator, denominator, pct in (
            ("A", "A", "classifiable", "nonlocal", 85),
            ("A+B", "A+B", "classifiable", "nonlocal", 80),
            ("A_mandatory", "A", "mandatory_classifiable", "mandatory_nonlocal", 90)):
        n,d = groups[group][numerator],groups[group][denominator]
        target = (d*pct+99)//100
        targets[key] = {"actual": n, "denominator": d, "target": target, "met": n>=target}
    return {"revision": source["revision"], "priorities": source["scope"]["priorities"],
            "coverage": counts(all_cells), "groups": groups, "rows": rows, "targets": targets,
            "comparisons": comparisons, "sensitivity": scenarios, "stability": stable_rows, "outsider_advantages": outsiders,
            "contextual_regressions": [{"origin_id": k[0],"destination_id": k[1],
                "observations": [{"observation": compact_observation(x["record"]),
                    "original": compact_observation(x["original"]) if x["original"] else None,
                    "manifest": x["manifest"], "reason": x["reason"]} for x in items]}
                for k,items in sorted(contexts.items())],
            "decision": decision_gate(rows, comparisons, stable_rows, ordered_gaps),
            "limitations": ["Effort references, not typical durations or weekend schedules.",
                "No symmetry assumption, guaranteed return, or 2027 validity.",
                "No productive ranking, budget or itinerary changes.",
                "No external research; no independently verified new research strategy."]}


def summary(report):
    decision = dict(report["decision"])
    decision["recommended_peer_support"] = {k: [{"peer": v["peer"], "mandatory_common": v["mandatory_common"],
        "mandatory_quantitative": v["mandatory_quantitative"]} for v in values]
        for k, values in decision["recommended_peer_support"].items()}
    decision["unresolved_mandatory_directions"] = [{**g, "peer_references": len(g["peer_references"])}
        for g in decision["unresolved_mandatory_directions"]]
    return {k: report[k] for k in ("revision","coverage","groups","targets")} | {"decision": decision,
        "cities": [{k: r[k] for k in ("base_id","group","category","coverage")} for r in report["rows"]],
        "comparison_pairs": len(report["comparisons"]),
        "comparisons_with_common_directions": sum(c["common_directions"]>0 for c in report["comparisons"]),
        "comparison_directions": {k: sum(c[k] for c in report["comparisons"])
            for k in ("quantitative_directions","qualitative_directions","descriptive_directions")},
        "stable_duration_advantages": sum(len(x["stable_duration_advantages"]) for x in report["stability"]),
        "advantages_by_base": {r["base_id"]: sum(len(c[side+"_advantages"]) for c in report["comparisons"]
            for side in ("left","right") if c[side] == r["base_id"]) for r in report["rows"]},
        "outsiders_with_advantages": sorted({v["base_id"] for v in report["outsider_advantages"]}),
        "sensitivity": {k: {"common_directions": sum(x["common_directions"] for x in v),
                            "material_advantages": sum(len(x["left_advantages"])+len(x["right_advantages"]) for x in v)}
                        for k,v in report["sensitivity"].items()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("summary","json"), default="summary")
    parser.add_argument("--original-scope", action="store_true")
    args=parser.parse_args(argv)
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    selected, contexts = read_internal_evidence()
    ledger=json.loads(DEFAULT_LEDGER.read_text(encoding="utf-8"))
    report=audit(run_audit(revision=revision,paris_mandatory=not args.original_scope),
                 selected=selected,contexts=contexts,ledger=ledger)
    print(encode(summary(report) if args.format=="summary" else report))


if __name__ == "__main__":
    main()
