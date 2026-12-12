"""DATA52: four reviewed, dated cross-feed rail compositions.

Retained factual fields from the specific archived GTFS rows, not an
independent cross-check, operating timetable guarantee, or generic router.
Only these directions and this sample date are admitted by this registry.
"""
from copy import deepcopy
from datetime import date, time
import re

DAY = "2026-12-20"
CHECKED = "2026-12-10"
FEEDS = {
    "swiss": ("https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020",
              "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", 48552211148, 16408547446),
    "sncf_swiss": ("https://transport.data.gouv.fr/datasets/horaires-sncf",
                   "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", 48552211148, 16408690568),
    "eurostar": ("https://transport.data.gouv.fr/resources/82199",
                 "3c036882dd88b555b27674cca952e50d7669e54b7d1f115cd7795180ed231651", 48562761271, 16413840965),
    "sncf_eurostar": ("https://transport.data.gouv.fr/datasets/horaires-sncf",
                      "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", 48562761271, 16412748264),
}
# Feed-specific stop ID -> (station label, retained parent, physical binding).
STOPS = {
    ("swiss", "ch:1:sloid:7384:0:556843"): ("Lauterbrunnen", "Parentch:1:sloid:7384", "lauterbrunnen"),
    ("swiss", "ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:7492:0:581416"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:10:3:6"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("sncf_swiss", "StopPoint:OCETrain TER-85000109"): ("Basel SBB", "StopArea:OCE85000109", "basel"),
    ("sncf_swiss", "StopPoint:OCETrain TER-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
    ("sncf_swiss", "StopPoint:OCETrain TER-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("eurostar", "amsterdam_centraal"): ("Amsterdam-Centraal", "amsterdam_centraal_station_area", "amsterdam"),
    ("eurostar", "bruxelles_midi_6"): ("Bruxelles-Midi", "bruxelles_midi_station_area", "brussels"),
    ("sncf_eurostar", "StopPoint:OCETGV INOUI-88140010"): ("Bruxelles Midi", "StopArea:OCE88140010", "brussels"),
    ("sncf_eurostar", "StopPoint:OCETGV INOUI-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf_eurostar", "StopPoint:OCETrain TER-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf_eurostar", "StopPoint:OCETrain TER-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
}
# Raw trip / route / agency / route type / service / stop sequence / clocks /
# boarding and alighting flags. The compact registry retains only the reviewed
# cells; the original artifacts and hashes are recorded above.
def _capture(feed, service, trip, route, agency, kind, calendar, origin, dest):
    return dict(feed=feed, service=service, trip_id=trip, route_id=route,
                agency_id=agency, route_type=kind, calendar=calendar,
                origin=origin, destination=dest, frequency_templates=[],
                source_url=FEEDS[feed][0], feed_sha256=FEEDS[feed][1],
                run_id=FEEDS[feed][2], artifact_id=FEEDS[feed][3],
                access_method="reviewed_gtfs_rows", service_date=DAY)

# Endpoint tuple: stop ID, sequence, local clock, pickup, dropoff.
# Calendar: service_id, start/end (or null), weekday flags (Mon–Sun),
# exact positive/negative date exceptions. Swiss captures had no exceptions.
def _swiss(service_id, weekdays):
    return (service_id, "20261213", "20271211", weekdays, ())
def _dated(service_id):
    return (service_id, None, None, None, (("20261220", "1"),))

CAPTURES = {
    "r62": _capture("swiss", "R62 168", ".ojp-91-62.1.TA.39.j27",
        "91-62-j27-1", "35", "106", _swiss("TA", "1111111"),
        ("ch:1:sloid:7384:0:556843", 1, "18:01", "0", "0"),
        ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5, "18:24", "0", "0")),
    "ic61": _capture("swiss", "IC61 984", ".ojp-91-61-A.1.TA.368.j27",
        "91-61-A-j27-1", "11", "102", _swiss("TA+92e00", "0000111"),
        ("ch:1:sloid:7492:0:581416", 1, "18:59", "0", "0"),
        ("ch:1:sloid:10:3:6", 9, "21:00", "0", "0")),
    "ter96250-m": _capture("sncf_swiss", "TER 96250",
        "OCESN96250F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:2239:20261220",
        "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", _dated("000161"),
        ("StopPoint:OCETrain TER-85000109", 0, "21:21", "0", "1"),
        ("StopPoint:OCETrain TER-87182063", 2, "21:43", "0", "0")),
    "ter96250-s": _capture("sncf_swiss", "TER 96250",
        "OCESN96250F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:2239:20261220",
        "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", _dated("000161"),
        ("StopPoint:OCETrain TER-85000109", 0, "21:21", "0", "1"),
        ("StopPoint:OCETrain TER-87212027", 5, "22:39", "1", "0")),
    "es9334": _capture("eurostar", "Eurostar 9334", "9334-1220",
        "NLAMA-FRPNO", "EUROSTAR_CONTINENTAL", "2", _dated("9334-1220"),
        ("amsterdam_centraal", 1, "10:10", "0", "1"),
        ("bruxelles_midi_6", 5, "12:06", "0", "0")),
    "tgv9874": _capture("sncf_eurostar", "TGV INOUI 9874",
        "OCESN9874F1187_F:OUI:FR:Line::53F2E1D2-2532-4CBF-9213-90D7962D5212::88140010:87212027:7:1737:20270110",
        "FR:Line::53F2E1D2-2532-4CBF-9213-90D7962D5212:", "1187", "2", _dated("011437"),
        ("StopPoint:OCETGV INOUI-88140010", 0, "13:17", "0", "1"),
        ("StopPoint:OCETGV INOUI-87212027", 6, "17:37", "1", "0")),
    "ter96281": _capture("sncf_eurostar", "TER 96281",
        "OCESN96281F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:87182063:4:1914:20261220",
        "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", _dated("000161"),
        ("StopPoint:OCETrain TER-87212027", 0, "18:21", "0", "1"),
        ("StopPoint:OCETrain TER-87182063", 3, "19:14", "1", "0")),
}
# Only these exact directed boundaries were reviewed. Interlaken has a
# directional published GTFS minimum of 300 s. Other links use editorial
# thresholds, not a guaranteed connection, or a claimed GTFS rule.
CONNECTIONS = {
    ("r62", "ic61"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("ic61", "ter96250-m"): ("Basel SBB", "basel", 20, None),
    ("ic61", "ter96250-s"): ("Basel SBB", "basel", 20, None),
    ("es9334", "tgv9874"): ("Bruxelles-Midi", "brussels", 60, None),
    ("tgv9874", "ter96281"): ("Strasbourg", "strasbourg", 20, None),
}
CHAINS = {
    ("lauterbrunnen", "mulhouse"): ("r62", "ic61", "ter96250-m"),
    ("lauterbrunnen", "strasbourg"): ("r62", "ic61", "ter96250-s"),
    ("amsterdam", "strasbourg"): ("es9334", "tgv9874"),
    ("amsterdam", "mulhouse"): ("es9334", "tgv9874", "ter96281"),
}

def require(condition):
    if not condition:
        raise ValueError("Invalid DATA52 reviewed cross-feed rail evidence")

def minute(clock):
    t = time.fromisoformat(clock)
    require(t.tzinfo is None and t.isoformat(timespec="minutes") == clock)
    return t.hour * 60 + t.minute

def composition_id(origin, dest):
    return f"data52-gtfs-{origin}-{dest}-{DAY}"

def is_reviewed_crossfeed(row):
    return str(row.get("composition_id", "")).startswith(("data52-gtfs-", "data53-gtfs-", "data54-gtfs-", "data54-outbound-gtfs-", "data54-metz-gtfs-", "data54-lot3-gtfs-", "data54-delfi-gtfs-", "data55-regional-gtfs-", "data55-final-gtfs-", "data56-gtfs-", "data57-gtfs-", "data58-gtfs-", "data59-gtfs-", "data60-gtfs-", "data61-gtfs-", "data62-gtfs-", "data63-gtfs-"))

def validate_capture(capture, day, *, feeds=None, stops=None, rack_trip=None, high_speed_trips=(), interregional_trips=()):
    feeds = FEEDS if feeds is None else feeds
    stops = STOPS if stops is None else stops
    feed = capture["feed"]
    require((capture["source_url"], capture["feed_sha256"], capture["run_id"],
             capture["artifact_id"]) == feeds[feed]
            and capture["service_date"] == day.isoformat()
            and capture["access_method"] == "reviewed_gtfs_rows"
            and capture["frequency_templates"] == []
            and (capture["route_type"] in ("2", "102", "106")
                 or (capture["route_type"] == "101"
                     and (feed, capture["trip_id"], capture["route_id"], capture["agency_id"]) in high_speed_trips)
                 or (capture["route_type"] == "103"
                     and (feed, capture["trip_id"], capture["route_id"], capture["agency_id"]) in interregional_trips)
                 or (capture["route_type"] == "116" and rack_trip is not None
                     and (feed, capture["trip_id"], capture["route_id"], capture["agency_id"]) == rack_trip))
            and all(isinstance(capture[k], str) and capture[k]
                    for k in ("trip_id", "route_id", "agency_id", "service")))
    sid, start, end, weekdays, exceptions = capture["calendar"]
    key = day.strftime("%Y%m%d")
    active = bool(start and end and weekdays and start <= key <= end
                  and weekdays[day.weekday()] == "1")
    applicable = [flag for d, flag in exceptions if d == key]
    require(sid and len(applicable) <= 1 and all(flag in ("1","2") for flag in applicable))
    if applicable:
        active = applicable[0] == "1"
    require(active)
    a, b = capture["origin"], capture["destination"]
    require(a[1] < b[1] and a[3] == "0" and b[4] == "0" and minute(a[2]) < minute(b[2]))
    return stops[(feed, a[0])], stops[(feed, b[0])]

def validate_crossfeed(row):
    """Bind a REC06 row to the exact reviewed sample; fail closed."""
    if str(row.get("composition_id", "")).startswith("data63-gtfs-"):
        import rec06_data63_gtfs as registry
        import rec06_data63_nominal as nominal
        key = row.get("base_id"), row.get("destination_id")
        if key in nominal.CHAINS:
            registry = nominal
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED, service_date=registry.DAY)
    if str(row.get("composition_id", "")).startswith("data62-gtfs-"):
        import rec06_data62_gtfs as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED)
    if str(row.get("composition_id", "")).startswith("data61-gtfs-"):
        import rec06_data61_gtfs as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED)
    if str(row.get("composition_id", "")).startswith("data60-gtfs-"):
        import rec06_data60_gtfs as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED,
                                  high_speed_trips=registry.HIGH_SPEED_TRIPS)
    if str(row.get("composition_id", "")).startswith("data59-gtfs-"):
        import rec06_data59_gtfs as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED)
    if str(row.get("composition_id", "")).startswith("data58-gtfs-"):
        import rec06_data58_gtfs as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED)
    if str(row.get("composition_id", "")).startswith("data57-gtfs-"):
        import rec06_data57_gtfs as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED)
    if str(row.get("composition_id", "")).startswith("data56-gtfs-"):
        import rec06_data56_gtfs as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key), checked_at=registry.CHECKED,
                                  high_speed_trips=registry.HIGH_SPEED_TRIPS, interregional_trips=registry.INTERREGIONAL_TRIPS)
    if str(row.get("composition_id", "")).startswith("data55-final-gtfs-"):
        import rec06_data55_final as registry
        return _validate_registry(row, registry.RAIL_CHAINS, registry.CAPTURES, registry.RAIL_RULES,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role="base_to_destination")
    if str(row.get("composition_id", "")).startswith("data55-regional-gtfs-"):
        import rec06_data55_regional as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  role=registry.ROLES.get(key))
    if str(row.get("composition_id", "")).startswith("data54-outbound-gtfs-"):
        import rec06_data54_outbound as registry
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  rack_trip=registry.RACK_TRIP, role="base_to_destination")
    if str(row.get("composition_id", "")).startswith("data54-delfi-gtfs-"):
        import rec06_data54_delfi as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  rack_trip=registry.RACK_BY_CHAIN.get(key), role=registry.ROLES.get(key),
                                  high_speed_trips=registry.HIGH_SPEED_TRIPS, through=registry.THROUGH)
    if str(row.get("composition_id", "")).startswith("data54-lot3-gtfs-"):
        import rec06_data54_lot3 as registry
        key = row.get("base_id"), row.get("destination_id")
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  rack_trip=registry.RACK_BY_CHAIN.get(key), role=registry.ROLES.get(key))
    if str(row.get("composition_id", "")).startswith("data54-metz-gtfs-"):
        import rec06_data54_metz_returns as registry
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  rack_trip=registry.RACK_TRIP)
    if str(row.get("composition_id", "")).startswith("data54-gtfs-"):
        import rec06_data54_crossfeed as registry
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  rack_trip=registry.RACK_TRIP)
    if str(row.get("composition_id", "")).startswith("data53-gtfs-"):
        import rec06_data53_crossfeed as registry
        return _validate_registry(row, registry.CHAINS, registry.CAPTURES, registry.CONNECTIONS,
                                  registry.composition_id, feeds=registry.FEEDS, stops=registry.STOPS,
                                  rack_trip=registry.RACK_TRIP)
    return _validate_registry(row, CHAINS, CAPTURES, CONNECTIONS, composition_id)


def _validate_registry(row, chains, captures, rules, make_id, *, feeds=None, stops=None, rack_trip=None,
                       role="destination_to_base", high_speed_trips=(), through=None, checked_at=CHECKED, interregional_trips=(), service_date=DAY):
    try:
        key = row["base_id"], row["destination_id"]
        ids = chains[key]
        require(row["composition_id"] == make_id(*key)
                and row["direction_scope"] == role
                and row["mode"] == "rail" and row["kind"] == "official_composed_rail_schedule"
                and row["duration_kind"] == "composed_schedule_elapsed"
                and row["service_date"] == service_date and row["checked_at"] == checked_at
                and row["valid_for_2027"] is False and row["return_verified"] is False
                and row["average_min"] is None and row["price_range_eur"] is None
                and row["price_scope"] is None
                and not any(k in row for k in ("source_crosscheck", "legacy_reconciliation",
                                                "connection_review", "capture_origin", "weekday_sample")))
        day = date.fromisoformat(service_date)
        legs, used_trips = [], []
        through = through or {}
        for cid in ids:
            raw_ids = through[cid] if cid in through else (cid,)
            raw = [captures[c] for c in raw_ids]
            require(len(raw) in (1, 2))
            stations = [validate_capture(c, day, feeds=feeds, stops=stops, rack_trip=rack_trip,
                                         high_speed_trips=high_speed_trips, interregional_trips=interregional_trips) for c in raw]
            first, last = raw[0], raw[-1]
            a, b = stations[0][0], stations[-1][1]
            leg = {"capture_id": cid, "service": first["service"], "from": a[0], "to": b[0],
                   "from_station_id": a[2], "to_station_id": b[2],
                   "departure": first["origin"][2], "arrival": last["destination"][2],
                   "source_url": first["source_url"], "access_method": first["access_method"],
                   "opened_table_date": None}
            if len(raw) == 2:
                # Only the curated DELFI same-feed blocks are admitted, not
                # cross-feed clock matching or short passenger transfers.
                require(cid in through and first["feed"] == last["feed"] == "delfi"
                        and first["route_type"] == last["route_type"] == "101"
                        and first["service"] == last["service"]
                        and first["calendar"] == last["calendar"]
                        and first["block_id"] == last["block_id"] and bool(first["block_id"])
                        and first["destination"][0] == last["origin"][0]
                        and stations[0][1] == stations[1][0]
                        and first["destination"][1] == first["terminal_sequence"]
                        and last["origin"][1] == last["initial_sequence"])
                dwell = minute(last["origin"][2]) - minute(first["destination"][2])
                require((first["service"], first["block_id"], dwell)
                        in (("ICE 279", "221975", 11), ("ICE 100", "220727", 16)))
                leg["through_evidence"] = {
                    "kind": "same_feed_same_service_block",
                    "block_id": first["block_id"],
                    "trip_ids": [c["trip_id"] for c in raw],
                    "station": stations[0][1][0], "dwell_min": dwell,
                    "operation_verified": False,
                }
            else:
                require(cid not in through)
            used_trips.extend(c["trip_id"] for c in raw)
            legs.append(leg)
        require(len(set(used_trips)) == len(used_trips))
        connections = []
        for lid, rid, l, r in zip(ids, ids[1:], legs, legs[1:]):
            station, binding, minimum, published = rules[(lid, rid)]
            wait = minute(r["departure"]) - minute(l["arrival"])
            require(l["to_station_id"] == r["from_station_id"] == binding
                    and wait >= minimum >= 20 and (published is None or wait >= published))
            connections.append({"station": station, "station_id": binding,
                "wait_min": wait, "relation": "same_reviewed_station",
                "rule": "editorial_threshold_not_official_minimum",
                "operation_verified": False, "published_minimum_min": published})
        first, last = legs[0], legs[-1]
        elapsed = minute(last["arrival"]) - minute(first["departure"])
        require(first["from_station_id"] == key[0] and last["to_station_id"] == key[1]
                and row["origin_station"] == first["from"]
                and row["destination_station"] == last["to"]
                and row["source_url"] == first["source_url"]
                and type(row["duration_min"]) is int and row["duration_min"] == elapsed
                and row["service_sample"] == {"date": service_date, "departure_local": first["departure"],
                  "arrival_local": last["arrival"], "duration_min": elapsed, "transfers": len(legs)-1}
                and type(row["service_sample"]["duration_min"]) is int
                and type(row["service_sample"]["transfers"]) is int)
        return {"id": row["composition_id"], "base_id": key[0], "destination_id": key[1],
                "service_date": service_date, "review_status": "reviewed_crossfeed_gtfs_rows",
                "independent_crosscheck": False, "operation_verified": False,
                "legs": deepcopy(legs), "connections": deepcopy(connections)}
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("Invalid DATA52 reviewed cross-feed rail evidence") from exc
