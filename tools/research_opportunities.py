"""DATA45B: offline research advice, not routing, qualification or admission."""
from collections import Counter, defaultdict

from rec06_base_research_model import composed_rail_detail, source_crosscheck_pending
from rec06_composed_rail import COMPOSED_KIND, MINIMUM_EDITORIAL_WAIT, STATION_BINDINGS, minute


def _pair(row):
    return row["base_id"], row["destination_id"]


def _reference(row):
    return {k: row[k] for k in ("base_id", "destination_id", "kind", "source_url",
                                "origin_station", "destination_station", "service_date",
                                "duration_min", "return_verified", "valid_for_2027")}


def _blocks(details):
    """Only contiguous slices of validated compositions; no inferred stop roles."""
    blocks = {}
    for journey in details:
        legs = journey["legs"]
        for start in range(len(legs)):
            for end in range(start + 1, min(start + 3, len(legs)) + 1):
                segment = legs[start:end]
                ids = tuple(leg["capture_id"] for leg in segment)
                block = {"service_date": journey["service_date"], "legs": segment}
                if ids in blocks and blocks[ids] != block:
                    raise ValueError("inconsistent retained capture slice")
                blocks[ids] = block
    return list(blocks.values())


def _origin(block):
    return block["legs"][0]["from_station_id"]


def _destination(block):
    return block["legs"][-1]["to_station_id"]


def _departure(block):
    return minute(block["legs"][0]["departure"])


def _arrival(block):
    return minute(block["legs"][-1]["arrival"])


def _join(left, right):
    if (left["service_date"] != right["service_date"]
            or _destination(left) != _origin(right)):
        return None
    legs = left["legs"] + right["legs"]
    stations = [legs[0]["from_station_id"]] + [leg["to_station_id"] for leg in legs]
    if (len(legs) > 4 or len({leg["service"] for leg in legs}) != len(legs)
            or len(set(stations)) != len(stations)):
        return None
    wait = _departure(right) - _arrival(left)
    if wait < MINIMUM_EDITORIAL_WAIT:
        return None
    return {"service_date": left["service_date"], "legs": legs, "join_wait_min": wait,
            "elapsed_min": _arrival(right) - _departure(left)}


def _endpoint_stations(details):
    # A place may have several reviewed stations. For ambiguous places, only
    # use a unique outer endpoint already established by a validated journey.
    stations = defaultdict(set)
    outer = defaultdict(set)
    for binding in STATION_BINDINGS.values():
        stations[binding[1]].add(binding[0])
    for j in details:
        outer[j["base_id"]].add(j["legs"][0]["from_station_id"])
        outer[j["destination_id"]].add(j["legs"][-1]["to_station_id"])
    return {place: next(iter(ids if len(ids) == 1 else outer[place]))
            for place, ids in stations.items() if len(ids) == 1 or len(outer[place]) == 1}


def _missing_segment(block, corridor, side, singles):
    """A known directional corridor is a research anchor, not a missing service."""
    before = side == "before"
    station_ids = {block["legs"][0]["from_station_id"],
                   *(leg["to_station_id"] for leg in block["legs"])}
    if (corridor[0] if before else corridor[1]) in station_ids:
        return None
    cutoff = (_departure(block) - MINIMUM_EDITORIAL_WAIT if before
              else _arrival(block) + MINIMUM_EDITORIAL_WAIT)
    if not 0 <= cutoff < 1440:
        return None
    for candidate in singles:
        if (_origin(candidate), _destination(candidate)) == corridor:
            if (_join(candidate, block) if before else _join(block, candidate)) is not None:
                return None
    return {"block": block, "condition": "arrival_at_or_before" if before else "departure_at_or_after",
            "clock": f"{cutoff // 60:02d}:{cutoff % 60:02d}"}


def research_report(gap_inventory, by_pair, *, detail=composed_rail_detail):
    """Use the existing ordered gap inventory, never invent coverage or rank bases."""
    details = [detail(row) for _, row in sorted(by_pair.items()) if row["kind"] == COMPOSED_KIND]
    blocks = _blocks(details)
    singles = [b for b in blocks if len(b["legs"]) == 1]
    station = _endpoint_stations(details)
    names = {v[0]: name for name, v in STATION_BINDINGS.items()}
    outgoing, incoming, anchors = defaultdict(list), defaultdict(list), defaultdict(list)
    for block in blocks:
        outgoing[_origin(block)].append(block)
        incoming[_destination(block)].append(block)
    for b in singles:
        anchors[(_origin(b), _destination(b))].append(b)
    for (base, dest), row in sorted(by_pair.items()):
        a, b = station.get(base), station.get(dest)
        if (a and b and row["kind"] != COMPOSED_KIND and row["mode"] == "rail"
                and row["origin_station"] == names[a] and row["destination_station"] == names[b]
                and not source_crosscheck_pending(row)):
            anchors[a, b].append(_reference(row))

    gaps, opportunities = [], {}
    seen = set()
    preferred = set(gap_inventory["preferred_bases"])
    # Official local bus references and preferred-base complete nonrail
    # references provide context only: no endpoint equivalence or sum of times.
    tails = [row for row in by_pair.values()
             if not source_crosscheck_pending(row)
             and (row["kind"] == "official_bus_timetable"
                  or (row["kind"] == "secondary_complete_option" and row["base_id"] in preferred
                      and row["destination_id"] not in station))]
    tails.sort(key=_pair)
    local = {}
    for gap in gap_inventory["gaps"]:
        key = _pair(gap)
        if gap["usable"] or key in seen:
            raise ValueError("expected unique unusable priority pairs")
        seen.add(key)
        a, b = (station.get(place) for place in key)
        left, right = outgoing.get(a, []), incoming.get(b, [])
        direct = [x for x in left if _destination(x) == b and len(x["legs"]) == 1]
        joins = [j for x in left for y in right if (j := _join(x, y)) is not None]
        best = min(joins, key=lambda x: (x["elapsed_min"], x["service_date"],
                   tuple(l["capture_id"] for l in x["legs"])), default=None)
        combinations = bool(direct or best)
        missing_keys = set()
        if a and b:
            for block, side in [(x, "after") for x in left] + [(x, "before") for x in right]:
                corridor = (_destination(block), b) if side == "after" else (a, _origin(block))
                if corridor[0] == corridor[1] or corridor not in anchors:
                    continue
                hypothesis = _missing_segment(block, corridor, side, singles)
                if hypothesis is None:
                    continue
                group = (*corridor, block["service_date"])
                if group not in opportunities:
                    opportunities[group] = {"from_station_id": corridor[0], "to_station_id": corridor[1],
                        "from": names[corridor[0]], "to": names[corridor[1]], "service_date": group[2],
                        "anchors": anchors[corridor], "pairs": {}}
                item = opportunities[group]["pairs"].setdefault(key, {
                    "pair": list(key), "already_has_combination": combinations, "constraints": []})
                if hypothesis not in item["constraints"]:
                    item["constraints"].append(hypothesis)
                missing_keys.add(group)

        contexts = []
        for tail in tails:
            hub = tail["base_id"]
            if tail["destination_id"] != key[1] or hub == key[0]:
                continue
            prefix = by_pair.get((key[0], hub))
            if (prefix is None or prefix["mode"] == "noncomparable"
                    or source_crosscheck_pending(prefix)):
                continue
            context = {"prefix": _reference(prefix), "tail": _reference(tail)}
            contexts.append(context)
            local.setdefault((hub, key[1]), {"tail": _reference(tail), "pairs": []})["pairs"].append(list(key))
        if gap["outcome"] == "disputed":
            strategy = "reconcile_existing_reference"
            reason = "Existing REC11 dispute requires documentary reconciliation."
        elif not b and (contexts or any(t["destination_id"] == key[1] for t in tails)):
            strategy = "research_last_mile_or_complete_multimodal"
            reason = "No reviewed rail endpoint; retained nonrail reference needs calendar and access review."
        elif key[0] in preferred:
            strategy = "research_complete_pair"
            reason = "Explicit preferred base; compare complete options and return before optimizing reuse."
        elif combinations:
            strategy = "review_known_combination_or_complete_pair"
            reason = "Retained observations offer a diagnostic combination, not a representative minimum."
        elif missing_keys:
            strategy = "investigate_missing_segment_or_complete_pair"
            reason = "Known directional anchor and required clock window; compare with complete search."
        else:
            strategy = "research_complete_pair"
            reason = "Insufficient matched observations; use full search or defer if low decision value."
        gaps.append({**gap, "strategy": strategy, "research_reason": reason, "origin_station_id": a, "destination_station_id": b,
                     "has_origin_evidence": bool(left), "has_destination_evidence": bool(right),
                     "direct_observations": direct, "best_plausible_join": best,
                     "missing_corridors": [list(k) for k in sorted(missing_keys)],
                     "multimodal_contexts": contexts,
                     "existing_rec06": _reference(by_pair[key]) if key in by_pair else None})

    groups = []
    for item in opportunities.values():
        pairs = list(item["pairs"].values())
        groups.append({**item, "pairs": pairs, "potential_pairs": len(pairs)})
    # Dict insertion order follows DATA44C's gap order; no second priority score.
    unique = {tuple(p["pair"]) for g in groups for p in g["pairs"]}
    new = {tuple(p["pair"]) for g in groups for p in g["pairs"] if not p["already_has_combination"]}
    counts = Counter(l["capture_id"] for j in details for l in j["legs"])
    gap_destinations = {g["destination_id"] for g in gaps}
    quality = [_reference(row) for key, row in sorted(by_pair.items())
               if key[0] in preferred and key[1] in gap_destinations and key not in seen]
    return {
        "summary": {"gaps": len(gaps), "referenced_captures": len(counts),
                    "capture_references": sum(counts.values()),
                    "additional_references": sum(counts.values()) - len(counts),
                    "gaps_with_endpoint_evidence": sum(g["has_origin_evidence"] or g["has_destination_evidence"] for g in gaps),
                    "gaps_with_both_stations": sum(bool(g["origin_station_id"] and g["destination_station_id"]) for g in gaps),
                    "gaps_with_plausible_join": sum(g["best_plausible_join"] is not None for g in gaps),
                    "missing_segment_groups": len(groups), "potential_unique_pairs": len(unique),
                    "potential_pairs_without_known_combination": len(new), "confirmed_gains": 0},
        "preferred_bases": gap_inventory["preferred_bases"],
        "preferred_destinations": gap_inventory["preferred_destinations"],
        "gaps": gaps, "missing_segment_opportunities": groups,
        "multimodal_context_groups": list(local.values()), "preferred_base_reference_review": quality,
        "limitations": [
            "Only captures referenced by validated REC06 compositions; unreferenced captures excluded.",
            "One join between retained blocks, at most four legs; editorial wait is not an operator guarantee.",
            "Known anchors and local references do not prove a service, same-date connection or endpoint equivalence.",
            "No routing minimum, return, 2027 operation, independent corroboration or new admission.",
            "Preferred-base reference review covers destinations with at least one current gap; not a selected-reference report.",
            "Research priority follows the existing gap order; defer low-value work by editorial decision."
        ]}
