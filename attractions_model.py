"""Adaptive attractions catalog, source-aware routes, and partial couple costs.

Prices are published historic observations, never complete 2027 travel quotes.
"""
from __future__ import annotations

import json
from math import atan2, cos, radians, sin, sqrt, isfinite
from evidence_validation import is_https_url, parse_iso_date
from destination_identity import canonical_destination_id
from copy import deepcopy
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
ATTRACTIONS = ROOT / "data" / "attractions_2027.json"
DOCUMENTARY_REVIEWS = ROOT / "data" / "attraction_documentary_reviews_2026_11.json"
ROUTES = ROOT / "data" / "base_destination_routes_2027.json"
VALID_TICKET_STATUS = {"operator_published", "unknown", "not_applicable"}
VALID_CURRENCIES = {"EUR", "CHF"}
# Frozen historical dataset scope, not the TripPlan eligibility policy.
VALID_BASES = {"mulhouse", "strasbourg", "metz", "nancy"}


def load_attractions(path: Path = ATTRACTIONS) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_attractions(data)
    return data


def load_base_routes(path: Path = ROUTES) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_routes(data)
    return data


def validate_attractions(data: dict) -> None:
    destinations = data["destinations"]
    ids = [d["id"] for d in destinations]
    if len(ids) != len(set(ids)) or not VALID_BASES.issubset(set(ids)):
        raise ValueError("Destino repetido ou cidade-base ausente")
    for dest in destinations:
        if not (-90 <= dest["lat"] <= 90 and -180 <= dest["lon"] <= 180):
            raise ValueError("Coordenadas de destino inválidas")
        if not dest["source_url"].startswith("https://"):
            raise ValueError("Destino sem fonte")
        if dest.get("photo") and not (
            dest["photo"]["url"].startswith("https://commons.wikimedia.org/")
            and dest["photo"]["source_page"].startswith("https://commons.wikimedia.org/")
            and dest["photo"]["author"] and dest["photo"]["license"]
        ):
            raise ValueError("Foto sem crédito/licença")
    seen = set()
    counts = defaultdict(int)
    for a in data["attractions"]:
        if a["id"] in seen or a["destination_id"] not in ids:
            raise ValueError("Atração duplicada ou destino inexistente")
        seen.add(a["id"])
        counts[a["destination_id"]] += 1
        if not a["source_urls"] or not all(str(x).startswith("https://") for x in a["source_urls"]):
            raise ValueError("Atração sem origem oficial")
        if not 10 <= a["visit_minutes"] <= 600 or a["visit_minutes_status"] != "editorial_assumption":
            raise ValueError("Duração de visita sem método")
        ticket = a["ticket"]
        if ticket["status"] not in VALID_TICKET_STATUS:
            raise ValueError("Ticket status inválido")
        if ticket["amount"] is None:
            if ticket["status"] == "operator_published":
                raise ValueError("Não pode declarar ingresso publicado sem preço")
        elif (ticket["amount"] < 0 or ticket["currency"] not in VALID_CURRENCIES or
              ticket["status"] != "operator_published"):
            raise ValueError("Preço ou moeda inválida")
    if any(counts[city] < 5 for city in VALID_BASES):
        raise ValueError("Menos de cinco atrações em uma cidade-base")


def validate_documentary_reviews(payload, *, catalog):
    """Versioned complementary observations keyed by existing catalog identity."""
    if (not isinstance(payload, dict) or set(payload) != {"schema_version", "reviews"}
            or type(payload["schema_version"]) is not int or payload["schema_version"] != 1
            or not isinstance(payload["reviews"], list)):
        raise ValueError("Contrato de revisões documentais inválido")
    identities = {a["id"]: a["destination_id"] for a in catalog["attractions"]}
    result = {}
    for record in payload["reviews"]:
        if not isinstance(record, dict) or set(record) != {"attraction_id", "destination_id", "review"}:
            raise ValueError("Identidade de revisão inválida")
        ident, dest = record["attraction_id"], record["destination_id"]
        if (not isinstance(ident, str) or not isinstance(dest, str) or
                ident not in identities or identities[ident] != dest or ident in result):
            raise ValueError("Atração não reconciliada ou revisão duplicada")
        validate_documentary_review(record["review"])
        result[ident] = deepcopy(record["review"])
    return result


def load_documentary_reviews(path: Path = DOCUMENTARY_REVIEWS, *, catalog=None):
    """Load review evidence without changing the historical catalog or budget."""
    catalog = load_attractions() if catalog is None else catalog
    return validate_documentary_reviews(json.loads(Path(path).read_text(encoding="utf-8")),
                                        catalog=catalog)


def validate_documentary_review(row):
    """Additional source observations, never a selected budget price or routed duration."""
    if not isinstance(row, dict) or set(row) != {"checked_at", "ticket", "access", "valid_for_2027"}:
        raise ValueError("Revisão documental de atração inválida")
    if row["valid_for_2027"] is not False:
        raise ValueError("Revisão documental não confirma visita em 2027")
    checked = parse_iso_date(row["checked_at"])
    def source(value):
        if not is_https_url(value):
            raise ValueError("Fonte inválida")
    def note(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Ressalva documental ausente")
    ticket = row["ticket"]
    if not isinstance(ticket, dict) or set(ticket) != {"state", "amounts", "currency", "unit", "source_url", "note", "valid_until"}:
        raise ValueError("Revisão de ingresso inválida")
    state, amounts = ticket["state"], ticket["amounts"]
    if state not in ("unknown", "free", "fixed", "variable", "expired") or not isinstance(amounts, list):
        raise ValueError("Estado de ingresso inválido")
    if any(type(v) not in (int, float) or not isfinite(v) or v < 0 for v in amounts):
        raise ValueError("Valor de ingresso inválido")
    if len(amounts) != len(set(amounts)) or ticket["currency"] != "EUR" or ticket["unit"] != "adult":
        raise ValueError("Denominação de ingresso inválida")
    if (state == "unknown" and amounts or state == "free" and amounts != [0] or
            state == "fixed" and (len(amounts) != 1 or amounts[0] <= 0) or
            state == "variable" and (len(amounts) < 2 or min(amounts) <= 0) or
            state == "expired" and (not amounts or min(amounts) <= 0)):
        raise ValueError("Estado e valores incompatíveis")
    if state == "expired":
        if ticket["valid_until"] is None or parse_iso_date(ticket["valid_until"]) >= checked:
            raise ValueError("Tarifa expirada precisa de validade anterior")
    elif ticket["valid_until"] is not None:
        raise ValueError("Validade não demonstrada")
    source(ticket["source_url"])
    note(ticket["note"])
    if not isinstance(row["access"], list):
        raise ValueError("Acessos documentais devem ser uma lista")
    for access in row["access"]:
        if not isinstance(access, dict) or set(access) != {"mode", "published_station", "note", "source_url",
                                                         "published_duration_mentions", "duration_min", "distance_m"}:
            raise ValueError("Acesso documental inválido")
        if access["mode"] not in ("walk", "tram", "bus", "unknown"):
            raise ValueError("Modo de acesso inválido")
        if access["duration_min"] is not None or access["distance_m"] is not None:
            raise ValueError("Menção documental não é rota medida")
        if access["published_station"] is not None:
            note(access["published_station"])
        mentions = access["published_duration_mentions"]
        if not isinstance(mentions, list) or any(type(v) is not int or v <= 0 for v in mentions):
            raise ValueError("Menção de duração inválida")
        source(access["source_url"])
        note(access["note"])


def validate_routes(data: dict) -> None:
    destinations = set(data["destinations"])
    rows = data["routes"]
    keys = {(r["base_id"], r["destination_id"]) for r in rows}
    if len(keys) != len(rows):
        raise ValueError("Rota duplicada")
    if keys != {(base, dest) for base in VALID_BASES for dest in destinations}:
        raise ValueError("Matriz base × destino incompleta")
    for row in rows:
        if row["fare_type"] == "discount_carte_fluo" and row["fare_eur_person_oneway"] is None:
            raise ValueError("Desconto sem valor")
        if row["fare_eur_person_oneway"] is not None and row["fare_eur_person_oneway"] < 0:
            raise ValueError("Tarifa negativa")
        if row["train_minutes_one_way"] is not None and row["minutes_scope"] != "station_to_station":
            raise ValueError("Minutos de trem não são porta a porta")
        if not row["source_url"].startswith("https://"):
            raise ValueError("Fonte de rota ausente")
        if row["eligible_2027"] is not False:
            raise ValueError("Tarifa histórica não vale como cotação 2027")


def route_for(routes: dict, base: str, dest: str, *, reference_resolver=None) -> dict:
    for r in routes["routes"]:
        if r["base_id"] == base and r["destination_id"] == dest:
            return r
    from trip_plan_model import BASES
    # Do not mask a broken historical matrix or an unknown destination.
    if base not in BASES or base in VALID_BASES or dest not in routes["destinations"]:
        raise ValueError("Rota ausente na matriz")
    return _partial_planning_route(base, dest, reference_resolver=reference_resolver)


def _partial_planning_route(base, dest, *, reference_resolver=None):
    """A planning placeholder; no automatic rail/return admission from research.

    REC10 usable and REC11 A/B/C are not an operational timetable contract.
    The legacy station-time field drives automatic scheduling and return
    estimates, so keep it unknown until a separate, appropriate qualification
    exists. Research remains available with its original provenance.
    """
    local = canonical_destination_id(base) == canonical_destination_id(dest)
    reference = None
    if not local:
        if reference_resolver is None:
            from base_change_model import planning_route_reference
            reference_resolver = planning_route_reference
        reference = reference_resolver(base, dest)
    return {
        "id": f"{base}__{dest}", "base_id": base, "destination_id": dest,
        "mode": "local" if local else "unknown",
        "departure_point": None, "arrival_point": None,
        "train_minutes_one_way": None, "minutes_scope": "unknown",
        "distance_km": None, "distance_kind": "unknown",
        "transfers": None, "first_last_mile_minutes": None,
        "roundtrip_last_train": None, "weekend_return_verified": False,
        "fare_eur_person_oneway": None, "fare_type": "unknown",
        "normal_fare_eur_person_oneway": None, "fluo_card_cost_eur": None,
        "source_url": None, "retrieved_at": None, "eligible_2027": False,
        "status": "local_to_check" if local else "research_pending",
        "missing": ["local_travel_cost", "local_travel_minutes"] if local else
            ["fare", "last_mile", "return_last_train", "date_specific_schedule", "station_time"],
        "notes": "Projeção parcial; sem cotação ou retorno confirmado para 2027.",
        "planning_reference": reference,
    }


def line_of_sight_km(base: dict, destination: dict) -> float | None:
    """Haversine air distance only: never use it as rail/road distance."""
    if any(point.get(key) is None for point in (base,destination) for key in ("lat","lon")):
        return None
    a1, a2 = radians(base["lat"]), radians(destination["lat"])
    dl = radians(destination["lon"] - base["lon"])
    dp = a2-a1
    q = sin(dp/2)**2 + cos(a1)*cos(a2)*sin(dl/2)**2
    return round(6371 * 2 * atan2(sqrt(q), sqrt(1-q)), 1)


def places_for_base(attractions: dict, routes: dict, base: str, *, reference_resolver=None) -> list[dict]:
    from trip_plan_model import BASES
    if base not in BASES:
        raise ValueError("Cidade-base inválida")
    from base_scenario_model import base_place
    origin = base_place(base,catalog=attractions)
    return [{
        "destination":d,
        "route":route_for(routes,base,d["id"],reference_resolver=reference_resolver),
        "distance_straight_km":line_of_sight_km(origin,d),
        "attractions_count":sum(a["destination_id"]==d["id"] for a in attractions["attractions"]),
    } for d in attractions["destinations"]]


def route_consultation(route: dict, *, reference=None) -> dict:
    """Read-only LOG01C1 view. Never replace primary time, fare or return.

    The live selection is the only qualified filter input. Historic
    primary values remain separately available even if live evidence
    is disputed or absent. Local mobility is not zero.
    """
    local = (canonical_destination_id(route["base_id"]) ==
             canonical_destination_id(route["destination_id"]))
    primary = route.get("train_minutes_one_way")
    if type(primary) is not int or primary <= 0 or local:
        primary = None
    if not local and reference is None:
        reference = route.get("planning_reference")
        if reference is None:
            from base_change_model import planning_route_reference
            reference = planning_route_reference(route["base_id"], route["destination_id"])
    reference = None if local else reference
    selected = (reference or {}).get("selected_duration")
    valid = (isinstance(selected, dict) and type(selected.get("minutes")) is int
             and selected["minutes"] > 0
             and selected.get("reference_type") in ("rail_time", "integral"))
    if not valid:
        selected = None
    qualified = selected if selected and selected.get("qualified") is True else None
    category = ("local" if local else qualified["reference_type"] if qualified else
                "disputed" if selected is not None else "pending")
    return {"category": category, "primary_minutes": primary,
            "primary_source": route.get("source_url") if primary is not None else None,
            "primary_checked_at": route.get("retrieved_at") if primary is not None else None,
            "reference": reference, "selected_duration": selected,
            "qualified_duration": qualified, "valid_for_2027": False}


def consultation_places_for_base(attractions, routes, base):
    """Batch references for both historical and partial catalog rows."""
    from base_change_model import planning_route_references
    refs = planning_route_references(base, [d["id"] for d in attractions["destinations"]])
    items = places_for_base(attractions, routes, base,
                           reference_resolver=lambda b, d: refs[d])
    return [{**item, "consultation": route_consultation(
        item["route"], reference=refs[item["destination"]["id"]])} for item in items]


def consultation_matches(view, *, access="all", max_minutes=None):
    """Filter only qualified durations within the requested scope.

    No implicit cap, no cross-scope duration comparison. Local access
    is admitted by the rail/local filter but never treated as zero.
    """
    category = view["category"]
    if access == "all":
        return True
    if access == "pending":
        return category in ("pending", "disputed")
    if access not in ("rail_time", "integral"):
        raise ValueError("Filtro logístico inválido")
    if category == "local":
        return access == "rail_time"
    if category != access:
        return False
    return max_minutes is None or view["qualified_duration"]["minutes"] <= max_minutes


def consultation_duration_label(view):
    """A single presentation label, independent of tariff/return fields."""
    if view["category"] == "local":
        return "Visita local · deslocamento a verificar"
    selected = view["selected_duration"]
    if selected:
        label = ("Referência ferroviária de ida" if selected["reference_type"] == "rail_time"
                 else "Referência integral de ida")
        if selected["reference_type"] == "integral":
            mode = {"rail": "trem", "bus": "ônibus", "rail_bus": "trem e ônibus",
                    "multimodal": "multimodal", "unknown": "modalidade não determinada"}
            label += " (" + mode.get(selected.get("mode"), "modalidade não determinada") + ")"
        if selected["reference_type"] == "integral":
            scope = "opção integral; não comparável como mínimo ferroviário"
        elif selected.get("comparability") == "indicative_only_not_station_comparable":
            scope = "indicativa; não comparável como mínimo entre estações"
        else:
            scope = {
                "historical_station_to_station": "registro histórico entre estações",
                "city_level_ambiguous": "referência entre cidades; estações a verificar",
                "station_named_in_route_page": "estações citadas na fonte; conferir serviço",
                "reviewed_named_station_chain": "cadeia de estações documentada",
            }.get(selected.get("scope"), "escopo entre estações a verificar")
        status = ("pesquisa qualificada, operação a verificar" if selected.get("qualified") is True
                  else "em revisão, não qualificada")
        return f"{label}: {selected['minutes']} min · {scope} · {status}"
    return "Referência de duração qualificada indisponível"


def consultation_headline(view):
    """The filter and the prominent value use exactly the qualified selection."""
    if view["category"] == "disputed":
        return "Referência de duração em revisão; não qualificada"
    return consultation_duration_label(view)


def consultation_metric(view):
    """Compact prominent value; disputed/history-only numbers stay in details."""
    if view["category"] == "local":
        return "Acesso local", "A verificar"
    qualified = view["qualified_duration"]
    if qualified is not None:
        return ("Trem de ida" if qualified["reference_type"] == "rail_time"
                else "Referência de ida", f"{qualified['minutes']} min")
    return "Referência de ida", ("Em revisão" if view["category"] == "disputed"
                                  else "Não qualificada")


def consultation_feasibility(destination, view):
    """Consultation is not the operational eligibility or legacy heuristic."""
    if destination["kind"] == "overnight":
        return "Pernoite recomendado investigar"
    if view["category"] == "local":
        return "Visita local, horário a verificar"
    if view["qualified_duration"]:
        return "Referência de ida disponível; viabilidade e retorno a confirmar"
    return "Viabilidade não comprovada"


def provisional_day_input(view, visit_minutes):
    """Editorial draft guard; not a new evidence qualification policy.

    Only qualified rail references or local visits inform a single-day draft.
    Integral options remain available for destination selection and separate
    trip review. The 420-minute outbound-plus-visit screen is a conservative
    planning allowance, not a prediction of return or full-day feasibility.
    """
    result = {"eligible": False, "minutes": None, "local": False,
              "source": None, "reference": None,
              "reason": "Duração de ida qualificada indisponível"}
    if type(visit_minutes) is not int or visit_minutes < 0 or visit_minutes > 420:
        return {**result, "reason": "Tempo nas atrações superior a 7h ou inválido"}
    if view["category"] == "local":
        return {**result, "eligible": True, "local": True,
                "reason": "Visita local; deslocamento urbano a verificar"}
    selected = view["qualified_duration"]
    if not selected:
        return {**result, "reason": consultation_headline(view),
                "source": (view["reference"] or {}).get("source")}
    result.update(reference=selected, source=selected["source_url"])
    if selected["reference_type"] != "rail_time":
        return {**result, "reason": "Opção integral exige revisão de conexões e bloco de viagem"}
    minutes = selected["minutes"]
    if minutes + visit_minutes > 420:
        return {**result, "reason": "Ida e visitas excedem a margem editorial de 7h; revisar bloco de viagem"}
    return {**result, "eligible": True, "minutes": minutes,
            "reason": consultation_duration_label(view)}


def attraction_cost(ticket: dict, people: int = 2) -> float | None:
    if ticket["status"] == "not_applicable":
        return 0.0   # Outside/public-place visit; does not imply free interior activities.
    if ticket["amount"] is None:
        return None
    return round(ticket["amount"]*people,2)


def package_cost(attractions: dict, routes: dict, base: str,
                 chosen_attraction_ids: list[str], travelers: int = 2, *,
                 planned_destination_ids: list[str] | None = None,
                 reference_resolver=None, fare_overrides=None, researched_supplements=None,
                 grouped_components=None) -> dict:
    """One intercity estimate per destination, never per attraction.

    Optional explicit LOG01D directional hypotheses replace the legacy return
    illustration; they never add a second fare for the same destination.
    """
    if travelers < 1 or travelers > 20:
        raise ValueError("Número de viajantes inválido")
    if len(set(chosen_attraction_ids)) != len(chosen_attraction_ids):
        raise ValueError("Atração selecionada duas vezes")
    index = {a["id"]:a for a in attractions["attractions"]}
    from ux62_supplemental_outings import supplemental_attractions
    supplemental = supplemental_attractions()
    supplemental_ids = {a["id"] for a in supplemental}
    if len(supplemental_ids) != len(supplemental) or supplemental_ids.intersection(index):
        raise ValueError("Atração suplementar conflita com catálogo canônico")
    index.update({a["id"]: a for a in supplemental})
    if not set(chosen_attraction_ids) <= set(index):
        raise ValueError("Atração não cadastrada")
    grouped = defaultdict(list)
    for key in chosen_attraction_ids:
        grouped[index[key]["destination_id"]].append(index[key])
    if planned_destination_ids is not None:
        from ux62_supplemental_outings import supplemental_allowed
        known = {d["id"] for d in attractions["destinations"]}
        for destination_id in planned_destination_ids:
            if destination_id not in known and supplemental_allowed(destination_id) is None:
                raise ValueError("Cidade planejada não cadastrada")
            grouped.setdefault(destination_id, [])
    amounts = {"EUR":0.0, "CHF":0.0}
    missing = []
    conditional = []
    breakdown = []
    details = {}
    fare_overrides = fare_overrides or {}
    researched_supplements=researched_supplements or {}
    grouped_components=grouped_components or {}
    shared=set()
    for gid,detail in grouped_components.items():
        ids=set(detail["scope"]["destinations"])
        if not ids<=set(grouped) or shared.intersection(ids) or travelers!=2:
            raise ValueError("Grupo fora da cesta ou sobreposto")
        shared.update(ids)
    if set(researched_supplements)-set(grouped) or (researched_supplements and travelers!=2):
        raise ValueError("Complementos fora da cesta ou quantidade de viajantes")
    if set(fare_overrides) - set(grouped) or (fare_overrides and travelers != 2):
        raise ValueError("Hipótese de tarifa fora da cesta ou quantidade de viajantes")
    for dest, items in grouped.items():
        start = (len(breakdown), len(missing), len(conditional))
        try:
            route = (route_for(routes,base,dest) if reference_resolver is None else
                     route_for(routes,base,dest,reference_resolver=reference_resolver))
        except ValueError:
            route = None  # Newly researched city: no historical rail fare.
        if canonical_destination_id(base) == canonical_destination_id(dest):
            missing.append(f"Transporte urbano em {dest}")
        elif dest in shared:
            # Intercity cost is owned by the group, not this destination.
            pass
        elif dest in fare_overrides:
            # Producer receives already scoped reference selections for two,
            # one per direction; do not multiply by travelers or double a leg.
            chosen = fare_overrides[dest]
            for direction, label in (("outbound", "ida"), ("inbound", "retorno")):
                ref = chosen.get(direction)
                if ref is None:
                    missing.append(f"Transporte {label} entre {base} e {dest}")
                    continue
                from money_units import amount
                currency=ref.get("currency","EUR")
                if currency not in amounts:
                    raise ValueError("Moeda direcional incompatível")
                price = float(amount(ref.get("couple_amount",ref.get("couple_eur")), strictly_positive=True))
                amounts[currency] += price
                breakdown.append({"item": f"Transporte {label}: {base} / {dest}",
                                  "currency": currency, "known_eur": price,
                                  "condition": (ref["conditions"] if ref.get("basis")=="private_quote" else
                                                ref.get("selection_reason","Hipótese direcional histórica, não cotação")),
                                  "destination_id": dest, "kind": "rail_direction",
                                  "direction": direction, "travelers": travelers,
                                  "source_url": ref["source_url"], "checked_at": ref["checked_at"],
                                  "observed_date": ref.get("observed_date"), "reference": ref,
                                  **({"decision_origin":ref["decision_origin"],"evidence_kind":"estimate",
                                      "coverage":"partial","selection_reason":ref["selection_reason"],
                                      "unit":"couple_oneway","quantity":1}
                                     if "decision_origin" in ref else {})})
            private=any(ref and ref.get("basis")=="private_quote" for ref in chosen.values())
            qualifier="cotações privadas e/ou referências direcionais" if private else "referências direcionais históricas"
            conditional.append(f"{base} ↔ {dest}: {qualifier}, condições e disponibilidade não confirmadas")
        elif route is None or route["fare_eur_person_oneway"] is None:
            missing.append(f"Transporte entre {base} e {dest}")
        else:
            # The return fare is only illustrative; the 2027 return is unconfirmed.
            price = round(route["fare_eur_person_oneway"]*travelers*2,2)
            amounts["EUR"] += price
            breakdown.append({"item":f"Transporte {base} ↔ {dest}", "currency":"EUR",
                              "known_eur":price, "condition":route["fare_type"],
                              "destination_id":dest, "kind":"legacy_roundtrip", "travelers":travelers,
                              "source_url":route.get("source_url"), "checked_at":route.get("retrieved_at"),
                              "departure_point":route.get("departure_point"),
                              "arrival_point":route.get("arrival_point"),
                              "return_illustrative":True})
            if route["fare_type"]=="discount_carte_fluo":
                conditional.append(f"{base} ↔ {dest}: Carte Fluo não incluída")
        if not items:
            missing.append(f"Atividades a definir em {dest}")
        supplement=researched_supplements.get(dest,{})
        ticket_refs=supplement.get("tickets",{})
        private_tickets=supplement.get("private_tickets",{})
        if (set(ticket_refs)|set(private_tickets))-{item["id"] for item in items} or set(ticket_refs)&set(private_tickets):
            raise ValueError("Ingresso complementar fora da seleção")
        def add_documented(ref,kind,ident,label):
            from money_units import amount
            if (ref["status"]!="official_published" or ref["currency"] not in amounts
                    or ref["unit"] not in ("couple","person") or ref["destination_id"]!=dest
                    or ref.get("category")!=("ticket" if kind=="admission" else "local_transport")
                    or ref.get("attraction_id")!=ident or not is_https_url(ref.get("source_url"))
                    or not ref.get("validity_period") or not ref.get("notes")):
                raise ValueError("Complemento sem escopo/documentação compatível")
            parse_iso_date(ref["verified_at"])
            quantity=travelers if ref["unit"]=="person" else 1
            value=float(amount(ref["amount"])*quantity)
            amounts[ref["currency"]]+=value
            breakdown.append({"item":label,"currency":ref["currency"],"known_eur":value,
                "condition":ref["notes"],"destination_id":dest,"kind":kind,"travelers":travelers,
                "source_url":ref["source_url"],"checked_at":ref["verified_at"],"reference":ref,
                "decision_origin":"automatic","evidence_kind":"published_price","coverage":"partial",
                "documented_free":value==0,"unit":ref["unit"],"quantity":quantity,
                **({"attraction_id":ident} if ident is not None else {})})
        for item in items:
            if item["id"] in private_tickets:
                from quote_research_model import validate_quote
                from money_units import amount
                q=validate_quote(private_tickets[item["id"]])
                b=q.get("binding",{})
                if (q["category"]!="ticket" or b.get("destination_id")!=dest
                        or b.get("attraction_id")!=item["id"] or q["currency"] not in amounts
                        or item["ticket"]["status"]=="not_applicable"):
                    raise ValueError("Cotação privada de ingresso incompatível")
                value=float(amount(q["amount"])*q["quantity"])
                amounts[q["currency"]]+=value
                breakdown.append({"item":item["name"],"currency":q["currency"],"known_eur":value,
                    "condition":b["conditions"],"destination_id":dest,"kind":"admission",
                    "attraction_id":item["id"],"travelers":travelers,"source_url":q["source_url"],
                    "checked_at":q["researched_at"],"reference":{"quote_id":q["id"],
                    "binding_revision":q["binding_revision"],"observed_date":q["start_date"]},
                    "decision_origin":"adopted","evidence_kind":"estimate","coverage":"partial",
                    "unit":q["unit"],"quantity":q["quantity"],"documented_free":value==0})
                continue
            price = attraction_cost(item["ticket"],travelers)
            if price is None and item["id"] in ticket_refs:
                add_documented(ticket_refs[item["id"]],"admission",item["id"],item["name"])
            elif price is None:
                missing.append(f"Ingresso/atividade: {item['name']}")
            elif item["ticket"]["status"]=="operator_published":
                currency=item["ticket"]["currency"]
                amounts[currency] += price
                breakdown.append({"item":item["name"],"currency":currency,
                                  "known_eur":price,"condition":item["ticket"]["status"],
                                  "destination_id":dest,"kind":"admission","attraction_id":item["id"],
                                  "travelers":travelers,"source_urls":item.get("source_urls",[]),
                                  "checked_at":item.get("checked_at"),
                                  "ticket":item["ticket"],
                                  **({"decision_origin":"automatic","evidence_kind":"published_price","coverage":"partial",
                                      "unit":item["ticket"]["per"],"quantity":travelers,
                                      "documented_free":price==0} if researched_supplements else {})})
        for ref in supplement.get("local",[]):
            if ref["category"]!="local_transport" or ref.get("attraction_id") is not None or ref["amount"]!=0:
                raise ValueError("Transporte complementar sem necessidade/quantidade demonstrada")
            add_documented(ref,"local_transport",None,"Transporte público doméstico: "+dest)
        hotel=supplement.get("hotel")
        if hotel is not None and dest in shared:
            raise ValueError("Pernoite compartilhado não pode pertencer também a um destino")
        if hotel is not None:
            from money_units import amount
            if (hotel.get("category")!="extra_hotel" or hotel.get("unit")!="room_night"
                    or hotel.get("destination_id")!=dest or hotel.get("currency") not in amounts
                    or not is_https_url(hotel.get("source_url")) or not hotel.get("validity_period")
                    or type(hotel.get("quantity")) is not int or not 1<=hotel["quantity"]<=100
                    or hotel["quantity"]!=hotel.get("planned_nights")
                    or hotel.get("included_in_budget") is not True
                    or canonical_destination_id(base)==canonical_destination_id(dest)):
                raise ValueError("Pernoite complementar sem escopo compatível")
            parse_iso_date(hotel["verified_at"])
            low=amount(hotel["couple_unit_min"],strictly_positive=True)
            high=amount(hotel["couple_unit_max"],strictly_positive=True)
            price=amount(hotel["planning_unit_amount"],strictly_positive=True)
            if high<low or price!=(low+high)/2:
                raise ValueError("Pernoite sem hipótese sazonal reconciliável")
            value=float(price*hotel["quantity"])
            amounts[hotel["currency"]]+=value
            breakdown.append({"item":"Pernoite externo: "+dest,"currency":hotel["currency"],
                "known_eur":value,"condition":hotel["scope_note"],"destination_id":dest,
                "kind":"extra_hotel","travelers":travelers,"source_url":hotel["source_url"],
                "checked_at":hotel["verified_at"],"reference":hotel,"decision_origin":"automatic",
                "evidence_kind":"estimate","coverage":"partial","unit":"room_night",
                "quantity":hotel["quantity"],"documented_free":False})
        missing.extend(supplement.get("pending",[]))
        details[dest] = {"breakdown": breakdown[start[0]:],
                         "pending": sorted(set(missing[start[1]:])),
                         "conditional": sorted(set(conditional[start[2]:])),
                         "attraction_ids": [a["id"] for a in items]}
    group_details={}
    for gid,detail in grouped_components.items():
        start=len(breakdown)
        scope=detail["scope"]
        from money_units import amount
        for index,leg in enumerate(detail["legs"]):
            ref=leg["reference"]
            if ref is None:
                continue
            if (leg["sequence"]!=index or leg["origin_id"]==leg["destination_id"]
                    or (not leg["day"] and not (ref.get("basis")=="published_tariff" and leg.get("date_window")))
                    or ref["currency"] not in amounts
                    or (ref["origin_id"],ref["destination_id"])!=(leg["origin_id"],leg["destination_id"])
                    or ref.get("decision_origin") not in ("automatic","adopted")
                    or not is_https_url(ref.get("source_url"))):
                raise ValueError("Tarifa compartilhada sem escopo compatível")
            if ref.get("basis")=="published_tariff":
                first,last=(leg["day"],leg["day"]) if leg["day"] else leg["date_window"]
                if not parse_iso_date(ref["valid_from"])<=parse_iso_date(first)<=parse_iso_date(last)<=parse_iso_date(ref["valid_until"]):
                    raise ValueError("Tarifa fora do período publicado")
            price=float(amount(ref["couple_amount"],strictly_positive=True))
            amounts[ref["currency"]]+=price
            breakdown.append({"item":f'Transporte: {leg["origin_id"]} → {leg["destination_id"]}',
                "currency":ref["currency"],"known_eur":price,"condition":ref["selection_reason"],
                "group_id":gid,"occurrence_id":f"{gid}:leg:{index}","kind":"rail_direction",
                "origin_id":leg["origin_id"],"arrival_id":leg["destination_id"],"day":leg["day"],
                "source_url":ref["source_url"],"checked_at":ref["checked_at"],"observed_date":ref.get("observed_date"),
                "reference":ref,"decision_origin":ref["decision_origin"],"travelers":travelers,
                "unit":"couple_oneway","quantity":1,"coverage":"partial","evidence_kind":"estimate"})
        hotel=detail["hotel"]
        if hotel is not None:
            if (hotel["destination_id"]!=scope["overnight_location_id"] or hotel["currency"] not in amounts
                    or hotel["category"]!="extra_hotel" or hotel["unit"]!="room_night"
                    or hotel.get("included_in_budget") is not True
                    or not is_https_url(hotel.get("source_url")) or type(hotel["quantity"]) is not int
                    or hotel["quantity"]!=scope["nights"] or hotel["quantity"]!=hotel["planned_nights"]
                    or hotel["quantity"]<=0):
                raise ValueError("Pernoite compartilhado incompatível")
            parse_iso_date(hotel["verified_at"])
            low,high,mid=(amount(hotel[key],strictly_positive=True) for key in
                          ("couple_unit_min","couple_unit_max","planning_unit_amount"))
            if high<low or mid!=(low+high)/2:
                raise ValueError("Faixa de hotel compartilhado incompatível")
            price=float(mid*hotel["quantity"])
            amounts[hotel["currency"]]+=price
            breakdown.append({"item":"Pernoite externo: "+hotel["destination_id"],
                "currency":hotel["currency"],"known_eur":price,"condition":hotel["scope_note"],
                "group_id":gid,"occurrence_id":gid+":hotel","overnight_location_id":hotel["destination_id"],
                "kind":"extra_hotel","travelers":travelers,"source_url":hotel["source_url"],
                "checked_at":hotel["verified_at"],"reference":hotel,"decision_origin":"automatic",
                "evidence_kind":"estimate","coverage":"partial","unit":"room_night","quantity":hotel["quantity"],
                "documented_free":False})
        pending=tuple(detail["pending"])
        missing.extend(pending)
        group_details[gid]={**detail,"breakdown":breakdown[start:],"pending":pending}
    return {"known_by_currency":{k:round(v,2) for k,v in amounts.items()},
            "missing":sorted(set(missing)),
            "conditional":sorted(set(conditional)),
            "by_destination":{k:[a["id"] for a in v] for k,v in grouped.items()},
            "breakdown":breakdown, "destination_details":details,"group_details":group_details,
            "complete":not missing and bool(grouped),
            "selected_count":len(chosen_attraction_ids)}


def approximate_feasibility(dest: dict, route: dict) -> str:
    """Unverified operational label, not a Sunday timetable check."""
    if dest["kind"] == "overnight":
        return "Pernoite recomendado investigar"
    if canonical_destination_id(dest["id"]) == canonical_destination_id(route["base_id"]):
        return "Visita local, horário a verificar"
    if route["train_minutes_one_way"] is None:
        return "Viabilidade não comprovada"
    if route["train_minutes_one_way"] <= 70:
        return "Bate-volta candidato; volta a verificar"
    return "Dia inteiro candidato; volta a verificar"


def schedule_visit(days: list[dict], assignments: dict[str,str], day_iso: str,
                   destination_id: str, full_day: bool = True) -> dict[str,str]:
    selected = next((row for row in days if row["date"]==day_iso),None)
    if selected is None or selected["stage"] != "França":
        raise ValueError("Dia não pertence à etapa francesa")
    if day_iso in assignments:
        raise ValueError("Já existe um passeio neste dia")
    if selected["activity"] == "Instalação":
        raise ValueError("Dia reservado à instalação")
    if full_day and "Trabalho remoto" in selected["activity"]:
        raise ValueError("Passeio de dia inteiro conflita com trabalho remoto")
    return {**assignments,day_iso:destination_id}


def excursions_overage_brl(known_eur: float, known_chf: float,
                          euro_fx: float, chf_fx: float, allocated_brl: float) -> float:
    """Do not reduce excursion allowance using incomplete historical quotes.

    Only known amount beyond the existing allowance counts as extra, never double count.
    """
    values=(known_eur,known_chf,euro_fx,chf_fx,allocated_brl)
    if any(v<0 for v in values) or euro_fx==0 or chf_fx==0:
        raise ValueError("Conversão inválida")
    return round(max(0.0,known_eur*euro_fx+known_chf*chf_fx-allocated_brl),2)
