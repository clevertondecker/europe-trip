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
    ("obernai", "saverne"): {
        "minutes": 74, "source_url": "https://www.sncf-connect.com/train/horaires/obernai/nancy",
        "origin_station": "Obernai", "destination_station": "Saverne",
        "notes": (
            "Trecho inicial de itinerário publicado para Nancy; parada Saverne às 19:13, troca de 18 min em Strasbourg. Domingo histórico, não cotação direta ou horário de 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-09-20", "departure_local": "17:59",
            "arrival_local": "19:13", "service_label": "TER 31783 / 30328",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
        },
    },
    ("obernai", "saint_louis"): {
        "minutes": 94, "source_url": "https://www.sncf-connect.com/train/horaires/obernai/bale",
        "origin_station": "Obernai", "destination_station": "Saint-Louis",
        "notes": (
            "Trecho inicial de itinerário publicado para Basel SBB; parada Saint-Louis (não La Chaussée), troca de 11 min em Sélestat. Quinta-feira histórica, não horário de fim de semana ou de 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-11-05", "departure_local": "19:26",
            "arrival_local": "21:00", "service_label": "TER 31720 / 96239",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
        },
    },
    ("interlaken", "mulhouse"): {
        "minutes": 159, "source_url": "https://www.thetrainline.com/en/train-times/interlaken-ost-to-mulhouse",
        "origin_station": "Interlaken Ost", "destination_station": "Mulhouse",
        "notes": (
            "Tabela datada de terça-feira, uma troca, sem identificação dos serviços ou estação de troca. Fonte secundária; não confirma operação, estação Mulhouse Ville específica, retorno noturno ou 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-10-27", "departure_local": "16:04",
            "arrival_local": "18:43", "service_label": "Amostra Trainline (1 troca)",
            "duration_kind": "dated_service", "source_kind": "secondary_timetable",
        },
    },
    ("lauterbrunnen", "mulhouse"): {
        "minutes": 188, "source_url": "https://www.thetrainline.com/en/train-times/lauterbrunnen-to-mulhouse",
        "origin_station": "Lauterbrunnen", "destination_station": "Mulhouse",
        "notes": (
            "Tabela datada de terça-feira, duas trocas, sem identificação dos serviços ou estações de troca. Fonte secundária; não confirma operação, estação Mulhouse Ville específica, retorno noturno ou 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-09-08", "departure_local": "15:01",
            "arrival_local": "18:09", "service_label": "Amostra Trainline (2 trocas)",
            "duration_kind": "dated_service", "source_kind": "secondary_timetable",
        },
    },
    ("obernai", "selestat"): {
        "minutes": 33, "source_url": "https://www.sncf-connect.com/train/horaires/obernai/selestat",
        "origin_station": "Obernai", "destination_station": "Sélestat",
        "notes": (
            "Amostra SNCF publicada para domingo 06/12/2026, às 19:31. "
            "Direto. Não confirma operação em 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-12-06", "departure_local": "19:31",
            "arrival_local": "20:04", "service_label": "TER 31786",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
        },
    },
    ("obernai", "colmar"): {
        "minutes": 50, "source_url": "https://www.sncf-connect.com/train/horaires/obernai/colmar",
        "origin_station": "Obernai", "destination_station": "Colmar",
        "notes": (
            "Amostra SNCF publicada para domingo 06/12/2026, às 19:31. "
            "Troca publicada de 7 min em Sélestat, incluída na duração. Não confirma operação em 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-12-06", "departure_local": "19:31",
            "arrival_local": "20:21", "service_label": "TER 31786 / 96239",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
        },
    },
    ("obernai", "mulhouse"): {
        "minutes": 73, "source_url": "https://www.sncf-connect.com/train/horaires/obernai/mulhouse",
        "origin_station": "Obernai", "destination_station": "Mulhouse",
        "notes": (
            "Amostra SNCF publicada para domingo 06/12/2026, às 19:31. "
            "Troca publicada de 7 min em Sélestat, incluída na duração. Não confirma operação em 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-12-06", "departure_local": "19:31",
            "arrival_local": "20:44", "service_label": "TER 31786 / 96239",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
        },
    },
    ("interlaken", "lauterbrunnen"): {
        "minutes": 20, "source_url": _TOURISM,
        "origin_station": "Interlaken Ost", "destination_station": "Lauterbrunnen",
        "notes": (
            "Duração aproximada publicada pelo turismo de Wengen."),
    },
    ("lauterbrunnen", "wengen"): {
        "minutes": 12, "source_url": _OPERATOR,
        "origin_station": "Lauterbrunnen", "destination_station": "Wengen",
        "notes": (
            "Duração publicada pela operadora; turismo de Wengen indica cerca de 15 min."),
    },
    ("obernai", "strasbourg"): {
        "minutes": 30, "source_url": "https://www.sncf-connect.com/train/horaires/obernai/strasbourg",
        "origin_station": "Obernai", "destination_station": "Strasbourg",
        "notes": (
            "Amostra TER 31771 publicada para 06/12/2026; não é horário confirmado de 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-12-06", "departure_local": "07:54",
            "arrival_local": "08:24", "service_label": "TER 31771",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
        },
    },
    ("riquewihr", "colmar"): {
        "minutes": 32, "source_url": "https://services.fluo.grandest.fr/fr/schedules/line/30671",
        "origin_station": "RIQUEWIHR - Poste", "destination_station": "COLMAR - Gare SNCF",
        "notes": (
            "Linha 816: amostra de 05/12/2026; parada Place Scheurer Kestner tem duração diferente. "
            "Serviço sob alterações dos mercados de Natal; página dinâmica pode abrir na direção oposta. "
            "Conferir sentido Colmar; não generalizar para 2027."),
        "sample": {
            "mode": "bus", "service_date": "2026-12-05", "departure_local": "15:19",
            "arrival_local": "15:51", "service_label": "816",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
            "context_url": "https://transport.data.gouv.fr/resources/83713?locale=fr",
            "supporting_url": "https://busmaps.com/en/france/public_transit-line-816-161491488-3100151043",
        },
    },
    ("lauterbrunnen", "interlaken"): {
        "minutes": 23, "source_url": "https://schilthorn.swiss/cmsfiles/fahrplan_ab_juni_2026.pdf",
        "origin_station": "Lauterbrunnen", "destination_station": "Interlaken Ost",
        "notes": (
            "Amostra de tabela da operadora vigente de 02/04 a 12/12/2026; "
            "não é Interlaken West nem confirma operação efetiva ou retorno de 2027."),
        "sample": {
            "mode": "rail", "service_date": "2026-12-05", "departure_local": "17:31",
            "arrival_local": "17:54", "service_label": "BOB",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
            "context_url": "https://widgets.oev-info.ch/publikation/entwurfsfpl/311.pdf",
        },
    },
    ("riquewihr", "selestat"): {
        "minutes": 40, "source_url": "https://ter-fiches-horaires.sncf.fr/publish/A23%20S%C3%83%C2%A9lestat%20Ribeauvill%C3%83%C2%A9%20%28Riquewihr%29%20cars%20%28du%204%20juillet%20au%2012%20d%C3%83%C2%A9cembre%202026%29%20mod1206.pdf",
        "origin_station": "Riquewihr (Poste)", "destination_station": "Sélestat",
        "notes": (
            "Car Fluo 44036: tabela dominical vigente em 06/12/2026 e partida corroborada pela SNCF; "
            "não generalizar para sábados ou 2027."),
        "sample": {
            "mode": "bus", "service_date": "2026-12-06", "departure_local": "16:23",
            "arrival_local": "17:03", "service_label": "Car Fluo 44036",
            "duration_kind": "dated_service", "source_kind": "operator_timetable",
            "supporting_url": "https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/riquewihr-poste-87702076",
        },
    },
}
# Derived diagnostic view; the observation has one source of truth.
CORRIDOR_SAMPLES = {pair: ref['sample'] for pair, ref in CORRIDOR_REFERENCES.items() if 'sample' in ref}
CORRIDOR_CHECKED_AT = "2026-12-05"


def _candidate_reference(candidate, dest):
    if candidate is None or dest not in candidate["evidence"]:
        return None
    cell = candidate["evidence"][dest]
    q = candidate["qualification"]
    value = selected_provenance(cell, q, dest)
    if value is None:
        return None
    selected = cell.get("selected_duration") or {}
    return {**value, "status": "local" if value["family"] == "local" else "indicative",
            "checked_at": selected.get("checked_at"), "mode": selected.get("mode"),
            "service_date": selected.get("service_date"), "scope": selected.get("scope"),
            "comparability": selected.get("comparability"),
            "valid_for_2027": False, "return_verified": False,
            "origin_station": selected.get("origin_station") if selected else (
                (cell.get("rec06_reference") or {}).get("origin_station")
                if value["family"] == "rec06_rail" else None),
            "destination_station": selected.get("destination_station") if selected else (
                (cell.get("rec06_reference") or {}).get("destination_station")
                if value["family"] == "rec06_rail" else None)}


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


def recover_directed_references(pairs, *, rail=None, exploration=None, projection_options=None):
    """Sparse directed lookup using the existing display projection, not a new policy.

    Only callers outside the recommendation matrix use these results. The
    projection's qualification is retained separately from REC11 assessment.
    """
    from evidence_query_model import get_rail_evidence
    from rail_evidence_unified_model import load_rail_evidence
    from base_explorer_model import load_exploration
    from rail_pair_projection_model import pair_projection_row
    from rail_reference_projection_model import decorate_comparison
    from rec06_base_research_model import current_projection_options
    from evidence_validation import is_https_url
    from rec10_recommendation_policy import time_evidence_disputed

    keys = sorted({(canonical_destination_id(a), canonical_destination_id(b))
                   for a,b in pairs if canonical_destination_id(a) != canonical_destination_id(b)})
    if not keys:
        return {}
    rail = load_rail_evidence() if rail is None else rail
    exploration = load_exploration() if exploration is None else exploration
    options = dict(current_projection_options() if projection_options is None else projection_options)
    options["include_selected_duration"] = True
    # selected_duration is only emitted by the contemporary projection.
    if options.get("rec06_overlay") is None:
        options["rec06_overlay"] = {"by_pair": {}}
    # Preserve the exact REC06 catalog identity when projecting a canonical
    # request. Validated overlays reject duplicate canonical pairs. Never
    # reverse the stored direction or pass a row under a different station
    # binding; the projection's exact-composition guard remains unchanged.
    catalog_keys = {}
    for original, record in options["rec06_overlay"]["by_pair"].items():
        if tuple(original) != (record["base_id"], record["destination_id"]):
            raise ValueError("REC06 overlay key does not match record")
        canonical = tuple(canonical_destination_id(x) for x in original)
        if canonical in catalog_keys:
            raise ValueError("Ambiguous REC06 directed catalog identity")
        catalog_keys[canonical] = original
    rows = []
    for a,b in keys:
        evidence = get_rail_evidence(a,b,rail=rail,exploration=exploration)
        # Source-key aliases are allowed, not a different place or reversal.
        for observation in (evidence, *evidence["observations"]):
            if (canonical_destination_id(observation["origin_id"]),
                    canonical_destination_id(observation["destination_id"])) != (a,b):
                raise ValueError("Evidência direcional incompatível com o par solicitado")
        original = catalog_keys.get((a,b), (a,b))
        rows.append(pair_projection_row(*original, evidence))
    cells = decorate_comparison({"rows": rows}, **options)["cells"]
    output = {}
    for row in rows:
        key = row["base_id"],row["destination_id"]
        cell = cells[key]
        selected = cell.get("selected_duration") or {}
        present = bool(row["observations"] or cell.get("rec06_reference")
                       or cell.get("village_connection") or cell.get("reference_source_url")
                       or cell.get("source_url"))
        usable = (selected.get("qualified") is True
                  and type(selected.get("minutes")) is int and selected["minutes"] > 0
                  and is_https_url(selected.get("source_url")))
        canonical = tuple(canonical_destination_id(x) for x in key)
        output[canonical] = {
            "status": "recovered_reference" if usable else "unusable_reference" if present else "unknown",
            "minutes": selected["minutes"] if usable else None,
            "source_url": selected["source_url"] if usable else None,
            "origin_station": selected.get("origin_station") if usable else None,
            "destination_station": selected.get("destination_station") if usable else None,
            "duration_kind": selected.get("duration_kind") if usable else None,
            "mode": selected.get("mode") if usable else None,
            "checked_at": selected.get("checked_at") if usable else None,
            "provenance": selected.get("provenance"),
            "service_date": selected.get("service_date"),
            "scope": selected.get("scope"), "comparability": selected.get("comparability"),
            "documentary_sources": sorted({url for url in [
                *(o.get("source_url") for o in row["observations"]),
                cell.get("source_url"), cell.get("reference_source_url"),
                (cell.get("rec06_reference") or {}).get("source_url"),
                ((cell.get("village_connection") or {}).get("full_journey_review") or {}).get("source_url"),
            ] if is_https_url(url)}),
            "diagnostic_flags": [flag for flag, active in (
                ("projection_disputed", time_evidence_disputed(cell)),
                ("selected_duration_not_usable", bool(selected) and not usable),
                ("no_selected_duration", not selected),
            ) if active],
            "projection_qualified": bool(usable), "rec11_assessed": False,
            "evidence_present": present, "projection_status": cell["status"],
            "valid_for_2027": False, "return_verified": False,
        }
    return output


def directed_strategy_legs(base, destinations, *, strategy="grouped"):
    """Shared directed composition, retaining local legs."""
    ids = list(destinations)
    if not ids:
        return []
    if strategy == "individual":
        return [(a,b,role) for d in ids
                for a,b,role in ((base,d,"entry"),(d,base,"return"))]
    if strategy not in ("grouped","reverse"):
        raise ValueError("Estratégia desconhecida")
    if strategy == "reverse":
        ids.reverse()
    return [(base,ids[0],"entry"), *((a,b,"internal") for a,b in zip(ids,ids[1:])),
            (ids[-1],base,"return")]


def outside_matrix_pairs(pairs, candidates, scope):
    return {(a,b) for origin,destination in pairs
            for a,b in [(canonical_destination_id(origin),canonical_destination_id(destination))]
            if a != b and not (a in candidates and b in scope and
                               scope[b]["id"] in candidates[a]["evidence"])}


def _corridor_context(left,right,allow_corridor):
    # A documented exact pair can also occur as a group's entry or return.
    # Older approximate editorial corridors keep their internal-only scope.
    if (left,right) not in CORRIDOR_REFERENCES or (
            not allow_corridor and (left,right) not in CORRIDOR_SAMPLES):
        return None
    ref = CORRIDOR_REFERENCES[left,right]
    return {"status":"corridor_context",
            **{k: v for k, v in ref.items() if k != "sample"},
            "checked_at":CORRIDOR_CHECKED_AT,"valid_for_2027":False,"return_verified":False,
            **ref.get("sample", {})}


def _directed_reference(origin, destination, candidates, scope, *, allow_corridor, recovered=None,
                        include_dated_context=True):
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
    context = (_corridor_context(left,right,allow_corridor)
               if include_dated_context or (left,right) not in CORRIDOR_SAMPLES else None)
    # A rejected matrix cell stays rejected; a second query must not bypass it.
    if recovered is not None and candidate is not None and dest is not None:
        cell = candidate["evidence"].get(dest["id"])
        if cell is not None:
            from rec11_evidence_model import diagnostic_flags
            reasons = diagnostic_flags(cell,candidate["qualification"],dest["id"],None)
            present = bool(cell.get("display_min") is not None or cell.get("source_url")
                           or cell.get("rec06_reference") or cell.get("village_connection"))
            if present:
                return {"status":"unusable_reference", "minutes":None, "source_url":None,
                        "evidence_present":True, "diagnostic_flags":reasons,
                        "projection_status":cell.get("status"),
                        "documentary_sources": sorted({url for url in (
                            cell.get("source_url"),cell.get("reference_source_url"),
                            (cell.get("rec06_reference") or {}).get("source_url"),
                            ((cell.get("village_connection") or {}).get("full_journey_review") or {}).get("source_url")
                        ) if isinstance(url,str) and url.startswith("https://")}),
                        "corridor_context":context,
                        "valid_for_2027":False,"return_verified":False}
    alternative = (recovered or {}).get((left,right))
    if alternative and alternative["status"] != "unknown":
        return {**alternative, "corridor_context":context} if alternative["status"] == "unusable_reference" else alternative
    if context is not None:
        return context
    return {"status": "unknown", "minutes": None, "source_url": None,
            "valid_for_2027": False, "return_verified": False}


def project_grouped_outings(result, base_ids, *, recover=False, group_id=None, lookup=None):
    """Same confirmed groups for every base; separate entry, internal, return.

    Optional recovery queries exact pairs outside the matrix using the shared
    projection. No total is calculated: independent published minima or context
    are not compatible service samples. Local access is not zero minutes.
    """
    preview = group_hypotheses(result)
    candidates = _index(result["candidates"], "base_id")
    scope = _index(result["destinations"], "id")
    requested = [canonical_destination_id(b) for b in base_ids]
    if len(requested) != len(set(requested)) or not set(requested) <= candidates.keys():
        raise ValueError("Cidades-base inválidas para prévia agrupada")
    groups = [g for g in preview["groups"] if group_id is None or g["id"] == group_id]
    if group_id is not None and not groups:
        raise ValueError("Grupo inexistente no escopo")
    pairs = set()
    if recover:
        for base in requested:
            for group in groups:
                ids = [canonical_destination_id(d["id"]) for d in group["destinations"]]
                pairs.update((a,b) for a,b,_ in directed_strategy_legs(base,ids))
                pairs.update((a,b) for a,b,_ in directed_strategy_legs(base,ids,strategy="individual"))
        pairs = outside_matrix_pairs(pairs,candidates,scope)
    recovered = (lookup or recover_directed_references)(pairs) if recover and pairs else {} if recover else None
    rows = []
    for base in requested:
        candidate = candidates[base]
        for group in groups:
            ids = [d["id"] for d in group["destinations"]]
            sequence = directed_strategy_legs(candidate["base_id"],ids)
            legs = []
            for origin, dest, role in sequence:
                ref = _directed_reference(origin, dest, candidates, scope,
                                          allow_corridor=role == "internal", recovered=recovered)
                legs.append({"origin_id": origin, "destination_id": dest,
                             "role": role, **ref})
            rows.append({"base_id": candidate["base_id"], "group_id": group["id"],
                         "legs": legs, "unknown_leg_count": sum(l["status"] in ("unknown","unusable_reference") for l in legs),
                         "independent_outbound_references": [
                             {"destination_id": d, "reference": _candidate_reference(candidate,d)}
                             for d in ids],
                         "total_travel_minutes": None, "savings_minutes": None,
                         "cost_savings": None, "nights_required": None,
                         "weekend_feasible": False, "valid_for_2027": False})
            if recover:
                rows[-1]["independent_return_references"] = [
                    {"destination_id":d,"reference":_directed_reference(
                        d,candidate["base_id"],candidates,scope,allow_corridor=False,recovered=recovered)}
                    for d in ids]
    return {**preview, "base_ids": [candidates[b]["base_id"] for b in requested], "rows": rows}


def project_independent_references(result, base_ids, *, lookup=None,
                                   destination_ids=None, include_return=True):
    """Exact independent directed references for the live confirmed scope.

    Keep all recommendation candidates for source precedence even if only
    some are selected. Recover only exact pairs outside the matrix.
    """
    candidates = _index(result["candidates"], "base_id")
    scope = _index(result["destinations"], "id")
    bases = [canonical_destination_id(b) for b in base_ids]
    if not bases or len(set(bases)) != len(bases) or not set(bases) <= candidates.keys():
        raise ValueError("Seleção de cidades incompatível com a recomendação")
    destinations = list(scope) if destination_ids is None else [
        canonical_destination_id(d) for d in destination_ids]
    if not destinations or len(set(destinations)) != len(destinations) or not set(destinations) <= scope.keys():
        raise ValueError("Destinos incompatíveis com o escopo confirmado")
    keys = {(b,d) for b in bases for d in destinations}
    if include_return:
        keys.update((d,b) for b in bases for d in destinations)
    outside = outside_matrix_pairs(keys,candidates,scope)
    recovered = (lookup or recover_directed_references)(outside) if outside else {}
    if not set(recovered) <= outside:
        raise ValueError("Recuperação devolveu par não solicitado")
    return {key: {"origin_id": key[0], "destination_id": key[1],
                  "internal_context_allowed": False,
                  **_directed_reference(*key,candidates,scope,allow_corridor=False,recovered=recovered)}
            for key in sorted(keys)}
