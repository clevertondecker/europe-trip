"""Read-only presentation of DATA24 rail coverage; no recommendation logic."""
from evidence_validation import is_https_url
from copy import deepcopy
from ux132_coverage_shared import search_key
from data24_coverage_model import coverage_counts, rail_coverage
from rec10_recommendation_policy import usable_time, time_evidence_disputed, select_integral_option
from data25_priority_rail_model import RESEARCH_BASE_IDS
from base_research_expanded_model import load_research
from trip01_supplemental_discovery import build_exploration_discovery
from directed_outing_evidence_model import pair as directed_pair, qualified as qualified_direction


def build_coverage_view(*, research=None, discovery=None, projection_options=None):
    research = load_research(include_candidates=True) if research is None else research
    discovery = build_exploration_discovery() if discovery is None else discovery
    coverage = rail_coverage(research=research, discovery=discovery,
                             projection_options=projection_options)
    # REC12C already owns sparse recovery outside the canonical outbound matrix.
    # Ask it only for exact reverse directions not already represented there.
    from rec12c_grouped_outings_model import recover_directed_references
    coverage["reverse_pairs"] = {directed_pair(*key): value for key, value in coverage["pairs"].items()}
    matrix_keys = coverage["reverse_pairs"].keys()
    outside = {directed_pair(dest, base) for (base, dest), value in coverage["pairs"].items()
               if value["cell"]["category"] != "local"
               and directed_pair(dest, base) not in matrix_keys}
    coverage["recovered_returns"] = recover_directed_references(
        outside, projection_options=projection_options or {})
    view = project_coverage_view(
        coverage,
        {row["id"]: row["name"] for row in research["cities"]},
        {row["id"]: row["name"] for row in discovery["destinations"]},
    )
    # Retain this execution's public projection for on-demand detail; no new matrix.
    view["pairs"] = coverage["pairs"]
    # Keep exact directed evidence available across filtered scopes.
    view["reverse_pairs"] = coverage["reverse_pairs"]
    view["recovered_returns"] = coverage["recovered_returns"]
    return view


def integral_coverage_state(cell):
    """Presentation of existing qualification, not a new admission policy."""
    if cell["category"] == "local":
        return "local"
    disputed = time_evidence_disputed(cell) or cell.get("contradiction_confirmed")
    if usable_time(cell) and not disputed:
        return "usable_rail"
    if select_integral_option(cell) is not None:
        return "usable_integral"
    if (disputed or cell["category"] in ("historical", "reference_only")
            or cell.get("rec06_reference") or cell.get("village_connection")):
        return "inconclusive"
    return "gap"


def integral_counts(cells):
    from collections import Counter
    counts = Counter(integral_coverage_state(cell) for cell in cells)
    eligible = sum(counts.values()) - counts["local"]
    usable = counts["usable_rail"] + counts["usable_integral"]
    return {"usable_rail": counts["usable_rail"],
            "usable_integral": counts["usable_integral"],
            "inconclusive": counts["inconclusive"], "gap": counts["gap"],
            "usable": usable, "usable_fraction": usable / eligible if eligible else None}


def research_baseline(view):
    """Directional baseline of the canonical outbound matrix; no inferred return."""
    for (base, dest), pair in view["pairs"].items():
        cell = pair["cell"]
        state = integral_coverage_state(cell)
        option = select_integral_option(cell) if state == "usable_integral" else None
        detail = _documentary_detail(cell, pair["row"])
        yield {"base_id": base, "destination_id": dest, "direction": "outbound",
               "category": cell["category"], "state": state,
               "disputed": bool(time_evidence_disputed(cell) or cell.get("contradiction_confirmed")),
               "source_url": cell.get("source_url") or pair["row"].get("source_url"),
               "rail_documented": cell["category"] in ("historical", "reference_only"),
               "rail_reference": detail,
               "integral_reference": deepcopy(cell.get("rec06_reference")),
               "integral_option": deepcopy(option),
               "mode": "rail" if state == "usable_rail" else (option[1].get("mode") or option[0]) if option else None,
               "gap_reason": ("divergent_or_incomplete_evidence" if state == "inconclusive" else "no_qualified_reference" if state == "gap" else None),
               "return_state": reverse_evidence_state(view.get("reverse_pairs", view["pairs"]), base, dest, cell, view.get("recovered_returns")),
               "return_reference": return_reference(view, base, dest),
               "needs_research": state in ("inconclusive", "gap")}


def reverse_evidence_state(pairs, base, dest, cell, recovered=None):
    """Independent reverse matrix cell or exact sparse REC12C recovery."""
    if cell["category"] == "local":
        return "local"
    reverse = pairs.get(directed_pair(dest, base))
    if reverse is not None:
        state = integral_coverage_state(reverse["cell"])
        return "inconclusive" if state == "local" else state
    ref = (recovered or {}).get(directed_pair(dest, base))
    if ref is None:
        return "not_assessed"
    if qualified_direction(ref):
        return "usable_rail" if ref.get("mode") == "rail" and ref.get("scope") != "integral_option_not_rail_minimum" else "usable_integral"
    return "inconclusive" if ref.get("evidence_present") else "gap"


def return_reference(view, base, dest):
    reverse = view.get("reverse_pairs", view["pairs"]).get(directed_pair(dest, base))
    if reverse is not None:
        cell = reverse["cell"]
        return {"matrix": True, "rail": _documentary_detail(cell, reverse["row"]),
                "integral_option": deepcopy(select_integral_option(cell)),
                "state": integral_coverage_state(cell)}
    return deepcopy(view.get("recovered_returns", {}).get(directed_pair(dest, base)))

def direction_counts(pairs, reverse_pairs, recovered=None):
    """Independent directional evidence, not actual weekend viability."""
    counts = {"return_assessed": 0, "return_usable": 0, "return_not_assessed": 0,
              "return_inconclusive": 0, "return_gap": 0, "bilateral_usable": 0}
    for (base, dest), pair in pairs.items():
        state = reverse_evidence_state(reverse_pairs, base, dest, pair["cell"], recovered)
        if state == "local":
            continue
        if state == "not_assessed":
            counts["return_not_assessed"] += 1
            continue
        counts["return_assessed"] += 1
        if state in ("usable_rail", "usable_integral"):
            counts["return_usable"] += 1
            if integral_coverage_state(pair["cell"]) in ("usable_rail", "usable_integral"):
                counts["bilateral_usable"] += 1
        elif state == "inconclusive":
            counts["return_inconclusive"] += 1
        elif state == "gap":
            counts["return_gap"] += 1
    return counts


def project_coverage_view(coverage, base_names, destination_names):
    """Aggregate directed pairs using the canonical DATA24 denominator."""
    base_ids = coverage["base_ids"]
    destination_ids = coverage["destination_ids"]
    pairs = coverage["pairs"]
    reverse_pairs = coverage.get("reverse_pairs", pairs)
    recovered = coverage.get("recovered_returns", {})
    by_base = {base: [] for base in base_ids}
    by_destination = {dest: [] for dest in destination_ids}
    for (base, dest), pair in pairs.items():
        category = pair["cell"]["category"]
        by_base[base].append((dest, category))
        by_destination[dest].append((base, category))

    def summarize(groups, names, counterpart_names, *, by_origin):
        result = []
        for ident, entries in groups.items():
            result.append({
                "id": ident, "name": names[ident],
                **coverage_counts(category for _, category in entries),
                **integral_counts(pairs[(ident, key) if by_origin else (key, ident)]["cell"] for key, _ in entries),
                **direction_counts({k: pairs[k] for k in
                                    ((ident, key) if by_origin else (key, ident) for key, _ in entries)},
                                   reverse_pairs, recovered),
                "missing_names": sorted(
                    (counterpart_names[key] for key, category in entries
                     if category == "no_time"), key=str.casefold),
            })
        return sorted(result, key=lambda row: row["name"].casefold())

    priority = set(RESEARCH_BASE_IDS).intersection(base_ids)
    return {
        "base_count": len(base_ids),
        "destination_count": len(destination_ids),
        "global": dict(coverage["global"]),
        "integral_global": integral_counts(p["cell"] for p in pairs.values()),
        "direction_global": direction_counts(pairs, reverse_pairs, recovered),
        "priority": coverage_counts(
            category for base in priority for _, category in by_base[base]),
        "priority_ids": sorted(priority),
        "bases": summarize(by_base, base_names, destination_names, by_origin=True),
        "destinations": summarize(by_destination, destination_names, base_names, by_origin=False),
    }


INTEGRAL_LABELS = {"local": "Local", "usable_rail": "Ferrovia utilizável",
                   "usable_integral": "Alternativa integral", "inconclusive": "Divergente ou inconclusiva",
                   "gap": "Lacuna efetiva", "not_assessed": "Sentido ainda não avaliado"}
SORT_OPTIONS = ("Nome", "Mais lacunas", "Menor cobertura", "Mais lacunas efetivas", "Menor cobertura utilizável")
STATUS_OPTIONS = {
    "Sem tempo pesquisado": "no_time",
    "Histórico": "historical",
    "Indicativo": "reference_only",
    "Local": "local",
    "Todas": None,
    "Ferrovia utilizável": "usable_rail",
    "Alternativa integral": "usable_integral",
    "Divergente ou inconclusiva": "inconclusive",
    "Lacuna efetiva": "gap",
}


def filter_coverage_rows(rows, *, query="", gaps_only=False, sort="Nome"):
    """Presentation-only filters: never recompute denominators or rank bases."""
    if sort not in SORT_OPTIONS:
        raise ValueError("Ordenação inválida")
    query = search_key(query)
    filtered = [row for row in rows if query in search_key(row["name"])
                and (not gaps_only or row["missing"] > 0)]
    def key(row):
        name = search_key(row["name"])
        if sort == "Mais lacunas":
            return (-row["missing"], name, row["id"])
        if sort == "Mais lacunas efetivas":
            return (-row["gap"], name, row["id"])
        if sort in ("Menor cobertura", "Menor cobertura utilizável"):
            fraction = row["usable_fraction"] if sort == "Menor cobertura utilizável" else row["fraction"]
            return (fraction is None, fraction if fraction is not None else 0,
                    name, row["id"])
        return (name, row["id"])
    return sorted(filtered, key=key)


def connection_rows(view, axis, ident, status="Sem tempo pesquisado"):
    """Reuse exact directed cells; only expand the selected city's references."""
    if axis not in ("bases", "destinations") or status not in STATUS_OPTIONS:
        raise ValueError("Recorte de conexões inválido")
    if ident not in {row["id"] for row in view[axis]}:
        raise ValueError("Cidade desconhecida")
    names_b = {row["id"]: row["name"] for row in view["bases"]}
    names_d = {row["id"]: row["name"] for row in view["destinations"]}
    category_filter = STATUS_OPTIONS[status]
    result = []
    for (base, dest), pair in view["pairs"].items():
        if (base if axis == "bases" else dest) != ident:
            continue
        cell, raw = pair["cell"], pair["row"]
        category = cell["category"]
        state = integral_coverage_state(cell)
        if category_filter is not None and category_filter not in (category, state):
            continue
        result.append({
            "base_id": base, "destination_id": dest,
            "origin": names_b[base], "destination": names_d[dest],
            "category": category, "label": cell["label"],
            "integral_state": state,
            "disputed": bool(time_evidence_disputed(cell) or cell.get("contradiction_confirmed")),
            "return_state": reverse_evidence_state(view.get("reverse_pairs", view["pairs"]), base, dest, cell, view.get("recovered_returns")),
            "return_reference": return_reference(view, base, dest),
            "integral_option": deepcopy(select_integral_option(cell)) if state == "usable_integral" else None,
            **_documentary_detail(cell, raw),
        })
    counterpart = "destination" if axis == "bases" else "origin"
    return sorted(result, key=lambda r: (search_key(r[counterpart]),
                                         r["base_id"], r["destination_id"]))


def _https(url):
    return url if is_https_url(url) else None


def _documentary_detail(cell, raw):
    """Bind metadata to the already-selected canonical minimum, not to another source."""
    category = cell["category"]
    timed = category in ("historical", "reference_only")
    detail = {
        "minimum": cell.get("display_min") if timed else None,
        "source_url": None, "source_date": None, "station_caveat": None,
        "notes": None, "observations": [], "alternative": None,
        "variation": False,
        "quality_review": deepcopy(cell.get("data26c_quality_review")),
        "reviewed_observation": deepcopy(cell.get("data26c_reviewed_observation")),
        "rec06_reference": deepcopy(cell.get("rec06_reference")),
    }
    if not timed:
        return detail
    observations = deepcopy(raw.get("observations", []))
    detail["variation"] = bool(cell.get("legacy_divergent_sources")
                               or cell.get("reference_differs_from_legacy"))
    if category == "reference_only":
        # The overlay already selected by decorate_comparison owns these fields.
        detail.update(source_url=_https(cell.get("source_url")),
                      source_date=cell.get("gap_checked_at") or cell.get("checked_at"),
                      station_caveat=cell.get("station_caveat"),
                      notes=cell.get("evidence_notes"), observations=observations)
        return detail

    # Historical source is the canonical row's primary observation. Match its
    # full provenance, not just the URL (which can contain several services).
    detail.update(source_url=_https(raw.get("source_url")),
                  source_date=raw.get("source_date"))
    primary = next((obs for obs in observations
                    if obs.get("source_url") == raw.get("source_url")
                    and obs.get("evidence_date") == raw.get("source_date")
                    and obs.get("source_dataset") == raw.get("source_dataset")
                    and obs.get("minimum_oneway_min") == detail["minimum"]), None)
    if primary is not None:
        detail["notes"] = primary.get("notes")
        origin = primary.get("origin_station")
        destination = primary.get("destination_station")
        if origin or destination:
            detail["station_caveat"] = (
                f'Estações registradas nesta observação: {origin or "origem não informada"}'
                f' → {destination or "destino não informado"}.')
        observations.remove(primary)
    detail["observations"] = observations
    # ROUTES7 can coexist with historical precedence. Only corroborated minima
    # are shown as alternatives; unreproduced snapshots are not researched times.
    if (cell.get("reference_display_allowed") and cell.get("fastest_min") is not None
            and _https(cell.get("source_url")) and cell.get("checked_at")):
        detail["alternative"] = {
            "minimum": cell["fastest_min"],
            "source_url": _https(cell["source_url"]),
            "source_date": cell["checked_at"],
            "station_caveat": cell.get("station_caveat"),
            "notes": cell.get("evidence_notes"),
        }
    return detail


def main():
    """Export the public baseline for DATA56 without altering plan or catalogs."""
    import json
    from rec06_base_research_model import current_projection_options
    view = build_coverage_view(projection_options=current_projection_options())
    print(json.dumps({"direction": "outbound", "documentary": view["global"],
                      "qualified": view["integral_global"],
                      "independent_return_evidence": view["direction_global"],
                      "by_base": view["bases"], "by_destination": view["destinations"],
                      "pairs": list(research_baseline(view))}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
