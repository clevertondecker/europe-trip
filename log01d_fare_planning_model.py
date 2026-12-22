"""Indicative intercity fares from REC08's existing projection, never a quote."""
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations
from destination_identity import outing_destination_id
from data26b1_fare_reference_model import official_source, official_regional_product_source
from ux44_finance_comparison_model import _money

LEGACY_KINDS = {"advertised_from_not_normal_verified", "advertised_from_conditional"}


def _rounded(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _range(values):
    return [min(values), max(values)] if values else None


def _sum_ranges(ranges):
    return [_rounded(sum(r[i] for r in ranges)) for i in (0, 1)] if ranges else None


def _legacy_exclusion(row):
    """Conservative admission of indicative, not ordinary/discount-free fares."""
    amount=row.get("fare_from_eur_person_oneway")
    if type(amount) not in (int,float) or _money(amount)<=0:
        return "missing_price"
    if row.get("mode")!="rail" or row.get("fare_conditions") not in LEGACY_KINDS:
        return "special_or_unqualified_fare"
    # The old adapter used generic advertised_from labels even for Carte
    # Fluo and reseller evidence. Preserve and inspect original caveats.
    # Absence of these markers is NOT proof of ordinary fare eligibility.
    notes=row.get("fare_original_notes")
    if not isinstance(notes,str) or not notes.strip():
        return "missing_original_conditions"
    normalized=notes.casefold()
    if ("fluo" in normalized or "carte " in normalized or "half fare" in normalized
            or "bahncard" in normalized or "desconto" in normalized):
        return "special_discount_conditions"
    if "revendedor" in normalized or "reseller" in normalized:
        return "reseller_price"
    if not official_source(row.get("fare_source_url")) or not row.get("evidence_date"):
        return "missing_fare_provenance"
    return None


def _direction(calendar, legacy, *, financial_metadata=False, currency="EUR"):
    """Use one evidence tier per direction; observations are alternatives."""
    refs=[]
    rejected=[]
    for r in calendar:
        if (r.get("status")=="observed_calendar" and r.get("currency")==currency
                and r.get("passengers")==1 and r.get("direction")=="oneway"
                and r.get("kind")=="advertised_from" and r.get("transport_mode")=="rail_label"
                and r.get("fare_class") in (None,"second")
                and type(r.get("amount_minor")) is int and r["amount_minor"]>0
                and official_source(r.get("source_url")) and r.get("travel_date")
                and r.get("researched_at")):
            refs.append({("couple_eur" if currency=="EUR" else "couple_amount"):_rounded(Decimal(r["amount_minor"])/50),
                         "source_url":r["source_url"],"observed_date":r["travel_date"],
                         "checked_at":r["researched_at"],"basis":"calendar_from",
                         "brand":r.get("commercial_brand"),"fare_class":r.get("fare_class"),
                         "conditions":r.get("evidence_note"),"eligibility_verified":False})
            if financial_metadata:
                refs[-1].update(origin_station=r.get("origin_station"), destination_station=r.get("destination_station"))
        else:
            rejected.append({"reason":"unqualified_calendar","source_url":r.get("source_url")})
    # A generic duplicate of a known special fare must not re-enter via a
    # different legacy dataset with less complete conditions.
    assessed=[(r,_legacy_exclusion(r)) for r in legacy]
    blocked_prices={r.get("fare_from_eur_person_oneway") for r,reason in assessed
                    if reason in ("special_discount_conditions","special_or_unqualified_fare","reseller_price")}
    legacy_refs=[]
    for r,reason in assessed:
        amount=r.get("fare_from_eur_person_oneway")
        if reason is None and amount in blocked_prices:
            reason="same_price_as_restricted_reference"
        if reason:
            rejected.append({"reason":reason,"source_url":r.get("fare_source_url") or r.get("source_url"),
                             "amount_person_eur":amount,"conditions":r.get("fare_original_notes")})
            continue
        legacy_refs.append({"couple_eur":_rounded(Decimal(str(amount))*2),
                            "source_url":r["fare_source_url"],"observed_date":None,
                            "checked_at":r["evidence_date"],"basis":"historical_from",
                            "source_scope":r.get("fare_source_scope"),
                            "conditions":r["fare_original_notes"],"eligibility_verified":False})
        if financial_metadata:
            legacy_refs[-1].update(origin_station=r.get("origin_station"), destination_station=r.get("destination_station"))
    if not refs:
        refs=legacy_refs if currency=="EUR" else []
    refs=list({tuple(r.items()):r for r in refs}.values())
    return {("range_eur" if currency=="EUR" else "range_native"):_range([r["couple_eur" if currency=="EUR" else "couple_amount"] for r in refs]),"references":refs,
            "rejected":rejected,"eligible_legacy_references":legacy_refs}


def published_fin18_range_index(sources):
    """Exact-direction regular fare bounds; documentary alternatives only."""
    from datetime import date
    from data26b1_fare_reference_model import validate_fin18_published_ranges
    fares = sources["fares"]
    rows = fares.get("fin18_published_fare_ranges", [])
    if not rows:
        return {}
    validate_fin18_published_ranges(rows, date.fromisoformat(fares["checked_at"]))
    result = {}
    for row in rows:
        key = (outing_destination_id(row["origin_id"]), outing_destination_id(row["destination_id"]))
        result.setdefault(key, []).append({
            **row, "basis": "published_normal_range",
            "couple_range_eur": [_rounded(Decimal(row[k]) / 50)
                                 for k in ("amount_min_minor", "amount_max_minor")],
            "requires_feeder_confirmation": "87300822" in (row["origin_uic"], row["destination_uic"]),
            "service_compatibility_verified": False,
            "eligibility_verified": False,
            "availability_verified": False,
            "included_in_budget": False,
        })
    return result


def _visit(row, *, financial_metadata=False):
    result={"destination_id":row["destination_id"],"kind":row["visit"]["kind"],
            "outbound":None,"inbound":None,"observed_legs_eur":None,
            "two_direction_eur":None,"status":"pending"}
    if row.get("published_normal_ranges") and not financial_metadata:
        from copy import deepcopy
        result["published_normal_ranges"] = deepcopy(row["published_normal_ranges"])
    if row["visit"]["kind"] not in ("dated_day","dated_span","hypothetical_one_visit"):
        return {**result,"status":"grouping_unresolved"}
    if row["local"]:
        return {**result,"two_direction_eur":[0,0],"status":"local_intercity_only"}
    out=_direction(row["outbound_references"],row["legacy_outbound"],financial_metadata=financial_metadata)
    back=_direction(row["inbound_references"],row["legacy_inbound"],financial_metadata=financial_metadata)
    ranges=[r["range_eur"] for r in (out,back) if r["range_eur"] is not None]
    total=_sum_ranges(ranges)
    return {**result,"outbound":out,"inbound":back,"observed_legs_eur":total,
            "two_direction_eur":total if len(ranges)==2 else None,
            "status":"two_direction_indicative" if len(ranges)==2 else
                     "one_direction_only" if ranges else "pending"}


def regional_price_options(products):
    """Unit prices only, not coverage, route selection or pass optimization."""
    result=[]
    for p in products:
        if (p.get("currency") not in ("EUR","CHF","GBP") or type(p.get("amount_minor")) is not int
                or p["amount_minor"]<=0 or p.get("couple_use") not in ("group_allowed","individual_ticket")
                or not official_regional_product_source(p.get("source_url"))):
            continue
        unit=p["price_unit"]
        if unit=="group_day" and p["couple_use"]=="group_allowed" and p["group_min"]<=2<=p["group_max"]:
            multiplier=1
        elif unit in ("person_day","person_roundtrip") and p["couple_use"]=="individual_ticket":
            multiplier=2
        else:
            continue
        result.append({**p,"couple_amount":_rounded(Decimal(p["amount_minor"])*multiplier/100)})
    return result


def corridor_candidates(base,destination,products,*,itinerary=False,fin18_corridors=()):
    base,destination=map(outing_destination_id,(base,destination))
    ids=set()
    # FIN09B extends the selected itinerary only, not the base comparison.
    if itinerary:
        if base=="selestat" and destination=="obernai":
            ids.update(("fluo_group_weekend","alsa_group_alsace","alsa_group_department"))
        if base in {"selestat","colmar","mulhouse","strasbourg"} and destination=="basel":
            ids.update(("fluo_group_weekend","alsa_group_alsace"))
        if base in {"selestat","colmar","mulhouse","strasbourg","metz"} and destination=="interlaken":
            ids.add("sbb_saver_day_no_card")  # Swiss portion only, never entire journey.
    # Versioned research-only geography. Replaying an older catalog with
    # no FIN18 corridor rows must preserve the original candidate output.
    if not itinerary:
        for record in fin18_corridors:
            if (record["base_id"], record["destination_id"]) == (base, destination):
                ids.update(record["product_ids"])
    if {base,destination}=={"mulhouse","freiburg"}:
        ids.update(("dual_1","dual_2_rvf","dual_2_combi_rvf"))
    if (base,destination)==("trier","luxembourg"):
        ids.add("db_luxemburg_spezial")
    return [p["id"] for p in products if p["id"] in ids]


def project_fare_planning(projection, *, financial_metadata=False):
    products=regional_price_options(projection.get("regional_products",[]))
    cities={}
    for base in projection["base_ids"]:
        visits={}
        for row in projection["cities"][base]["intercity"]["visits"]:
            v=_visit(row, financial_metadata=financial_metadata)
            v["regional_candidates"]=(corridor_candidates(base,v["destination_id"],products,
                                                          fin18_corridors=projection.get("fin18_regional_corridors", ())
                                                          if not financial_metadata else ())
                                      if v["status"] not in ("local_intercity_only","grouping_unresolved")
                                      and v["kind"]!="dated_span" else [])
            visits[v["destination_id"]]=v
        known=[v["observed_legs_eur"] for v in visits.values() if v["observed_legs_eur"] is not None]
        paired=[v["two_direction_eur"] for v in visits.values() if v["two_direction_eur"] is not None]
        cities[base]={"visits":visits,"observed_legs_eur":_sum_ranges(known),
                      "two_direction_subtotal_eur":_sum_ranges(paired),
                      "observed_destination_ids":[d for d,v in visits.items() if v["observed_legs_eur"] is not None],
                      "paired_destination_ids":[d for d,v in visits.items() if v["two_direction_eur"] is not None],
                      "pending_destination_ids":[d for d,v in visits.items() if v["two_direction_eur"] is None]}
    pairs=[]
    for a,b in combinations(cities,2):
        first,second=cities[a]["visits"],cities[b]["visits"]
        shared=[d for d in first if d in second and first[d]["two_direction_eur"] is not None
                and second[d]["two_direction_eur"] is not None
                and first[d]["kind"]==second[d]["kind"]]
        av=_sum_ranges([first[d]["two_direction_eur"] for d in shared])
        bv=_sum_ranges([second[d]["two_direction_eur"] for d in shared])
        pairs.append({"base_ids":[a,b],"destination_ids":shared,
                      "omitted_destination_ids":sorted((set(first)|set(second))-set(shared)),
                      "subtotals_eur":{a:av,b:bv},
                      "difference_range_eur":[_rounded(av[0]-bv[1]),_rounded(av[1]-bv[0])] if shared else None})
    return {"cities":cities,"pairs":pairs,"regional_products":products,
            "valid_for_2027":False,"official_plan_modified":False,"applied_to_official_budget":False}


def common_fare_scope(cities):
    """Intersect the existing bilateral projections; no extrapolation or ranking."""
    first=next(iter(cities.values()),{}).get("visits",{})
    common=[d for d in first if all(d in c["visits"]
        and c["visits"][d]["two_direction_eur"] is not None
        and c["visits"][d]["kind"]==first[d]["kind"] for c in cities.values())]
    all_ids=sorted({d for c in cities.values() for d in c["visits"]})
    subtotals={b:_sum_ranges([c["visits"][d]["two_direction_eur"] for d in common])
               for b,c in cities.items()}
    return {"destination_ids":common,"subtotals_eur":subtotals,
            "omitted_destination_ids":[d for d in all_ids if d not in common],
            "destination_rows":[{"destination_id":d,"included":d in common,
                "by_base":{b:{"status":v["status"],"range_eur":v["two_direction_eur"],
                    "observed_legs_eur":v["observed_legs_eur"]}
                    if (v:=c["visits"].get(d)) is not None else
                    {"status":"pending","range_eur":None,"observed_legs_eur":None}
                    for b,c in cities.items()}} for d in all_ids],
            "differences":[{"base_ids":[a,b],
                "difference_range_eur":[_rounded(subtotals[a][0]-subtotals[b][1]),
                    _rounded(subtotals[a][1]-subtotals[b][0])]}
                for a,b in combinations(cities,2) if common]}


def itinerary_fare_references(plan, destination_ids):
    """Directional historical prices for the selected TripPlan; no new pricing."""
    if not destination_ids:
        return {}
    from rec08_economic_comparison_model import project_itinerary_intercity
    projection = project_itinerary_intercity(plan, destination_ids)
    base = outing_destination_id(plan["base_city"])
    report=project_fare_planning(projection, financial_metadata=True)
    visits=report["cities"][base]["visits"]
    for dest,visit in visits.items():
        ids=set(corridor_candidates(base,dest,report["regional_products"],itinerary=True)
                if visit["status"] not in ("local_intercity_only","grouping_unresolved")
                and visit["kind"]!="dated_span" else [])
        visit["regional_candidates"]=[p["id"] for p in report["regional_products"] if p["id"] in ids]
        visit["regional_alternatives"]=[{**p,"potentially_relevant":True,"included_in_budget":False}
            for p in report["regional_products"] if p["id"] in ids]
    return visits


def regular_direction_references(pairs, *, sources=None):
    """Same sparse directional contract, with a distinct dated-offer basis."""
    from datetime import date
    from rec08_economic_comparison_model import _itinerary_rail_sources
    from data26b1_fare_reference_model import (validate_observed_regular_directions,
        validate_fin18_ter_regular_directions)
    keys=set(pairs)
    if not keys:
        return {}
    sources=_itinerary_rail_sources() if sources is None else sources
    rows=sources["fares"].get("observed_regular_directions",[])
    if rows:
        validate_observed_regular_directions(rows,date.fromisoformat(sources["fares"]["checked_at"]))
    result={}
    for row in rows:
        key=(outing_destination_id(row["origin_id"]),outing_destination_id(row["destination_id"]))
        if key not in keys:
            continue
        result.setdefault(key,[]).append({"origin_id":key[0],"destination_id":key[1],
            "currency":row["currency"],"couple_amount":_rounded(Decimal(row["amount_minor"])/50),
            "source_url":row["source_url"],"observed_date":row["travel_date"],
            "checked_at":row["researched_at"],"basis":"observed_regular",
            "brand":row["operator"],"fare_class":row["fare_class"],
            "origin_station":row["origin_station"],"destination_station":row["destination_station"],
            "conditions":row["evidence_note"],"eligibility_verified":True,
            "original_amount_minor":row["amount_minor"],"original_passengers":row["passengers"],
            "products":row["products"],"through_ticket":False})
    ter_rows = sources["fares"].get("fin18_ter_regular_directions", [])
    if ter_rows:
        validate_fin18_ter_regular_directions(ter_rows, date.fromisoformat(sources["fares"]["checked_at"]))
    for row in ter_rows:
        key = (outing_destination_id(row["origin_id"]), outing_destination_id(row["destination_id"]))
        if key not in keys:
            continue
        result.setdefault(key, []).append({
            "origin_id": key[0], "destination_id": key[1], "currency": row["currency"],
            # Already collected for two adults; do not double the total.
            "couple_amount": _rounded(Decimal(row["amount_minor"]) / 100),
            "source_url": row["source_url"], "observed_date": row["travel_date"],
            "checked_at": row["researched_at"], "basis": "observed_regular",
            "brand": row["commercial_brand"], "operator": row["operator"],
            "fare_class": row["fare_class"], "origin_station": row["origin_station"],
            "destination_station": row["destination_station"], "conditions": row["evidence_note"],
            "eligibility_verified": True, "original_amount_minor": row["amount_minor"],
            "original_passengers": row["passengers"], "through_ticket": True,
            "products": [{"origin_id": key[0], "destination_id": key[1],
                          "amount_minor": row["amount_minor"], "label": row["fare_profile"]}],
            "service_ids": row["service_ids"], "departure_local": row["departure_local"],
            "arrival_local": row["arrival_local"], "included_in_budget": False,
            "service_compatibility_verified": False, "valid_for_2027": False,
        })
    return result


def directed_fare_references(pairs, *, sources=None):
    """Sparse directional references, never a base comparison or inferred return.

    Keep the existing EUR LOG01D contract for the legacy producer. CHF
    observations are separately qualified, never relabeled EUR. No roundtrip
    quote is split into legs and no timetable is treated as a price.
    """
    from rec08_economic_comparison_model import directional_reference_indexes,_itinerary_rail_sources
    keys=sorted({(outing_destination_id(a),outing_destination_id(b)) for a,b in pairs
                 if outing_destination_id(a)!=outing_destination_id(b)})
    if not keys:
        return {}
    sources=_itinerary_rail_sources() if sources is None else sources
    refs,legacy=directional_reference_indexes(sources)
    from data26b1_fare_reference_model import validate_published_directional_tariffs
    published=sources["fares"].get("published_directional_tariffs",[])
    if published:
        from datetime import date
        validate_published_directional_tariffs(published,date.fromisoformat(sources["fares"]["checked_at"]))
    surface = sources["fares"].get("fin18_surface_fares", [])
    surface_index = {}
    if surface:
        from datetime import date
        from data26b1_fare_reference_model import validate_fin18_surface_fares
        validate_fin18_surface_fares(surface, date.fromisoformat(sources["fares"]["checked_at"]))
        for row in surface:
            key = (outing_destination_id(row["origin_id"]),
                   outing_destination_id(row["destination_id"]))
            surface_index.setdefault(key, []).append({**row,
                "couple_amount": _rounded(Decimal(row["amount_minor"])/50),
                "basis": "published_surface_tariff", "included_in_budget": False,
                "service_compatibility_verified": False})
    connections = sources["fares"].get("fin18_surface_connections", [])
    connection_index = {}
    if connections:
        from datetime import date
        from data26b1_fare_reference_model import validate_fin18_surface_connections
        validate_fin18_surface_connections(connections, date.fromisoformat(sources["fares"]["checked_at"]))
        for row in connections:
            key = (outing_destination_id(row["origin_id"]), outing_destination_id(row["destination_id"]))
            connection_index.setdefault(key, []).append({**row,
                "couple_amount": _rounded(Decimal(row["amount_minor"])/50),
                "basis": "published_connection_tariff", "included_in_budget": False,
                "service_compatibility_verified": False})
    regular=regular_direction_references(keys,sources=sources)
    published_ranges=published_fin18_range_index(sources)
    result={}
    for key in keys:
        calendar=refs.get(key,[])
        direction=_direction([r for r in calendar if r.get("currency")=="EUR"],
                             legacy.get(key,[]),financial_metadata=True)
        # CHF uses the same admission rules but keeps its native currency.
        swiss=_direction([r for r in calendar if r.get("currency")=="CHF"],[],
                         financial_metadata=True,currency="CHF")
        combined=[]
        for cur,part in (("EUR",direction),("CHF",swiss)):
            for ref in part["references"]:
                value=ref["couple_eur"] if cur=="EUR" else ref["couple_amount"]
                combined.append({**ref,"currency":cur,"couple_amount":value,
                                 "origin_id":key[0],"destination_id":key[1]})
        for row in published:
            if (outing_destination_id(row["origin_id"]),outing_destination_id(row["destination_id"]))!=key:
                continue
            combined.append({"origin_id":key[0],"destination_id":key[1],"currency":row["currency"],
                "couple_amount":_rounded(Decimal(row["amount_minor"])/50),
                "source_url":row["source_url"],"source_page":row["source_page"],
                "observed_date":None,"checked_at":row["researched_at"],"basis":"published_tariff",
                "brand":row["operator"],"fare_class":row["fare_class"],
                "origin_station":row["origin_station"],"destination_station":row["destination_station"],
                "conditions":row["evidence_note"],"valid_from":row["valid_from"],"valid_until":row["valid_until"],
                "eligibility_verified":False,"original_amount_minor":row["amount_minor"],
                "original_passengers":row["passengers"],"tax_included":row["tax_included"]})
        result[key]={"references":combined+regular.get(key,[]),"rejected":direction["rejected"]+swiss["rejected"]}
        if key in published_ranges:
            result[key]["published_normal_ranges"] = published_ranges[key]
        if key in surface_index:
            result[key]["published_surface_fares"] = surface_index[key]
        if key in connection_index:
            result[key]["published_surface_connections"] = connection_index[key]
    return result
