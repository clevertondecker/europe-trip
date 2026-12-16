"""DATA52: exact reviewed bus-first compositions; documentary level C only.

Source rows and physical station bindings are limited to the reviewed Sunday
sample (docs/audits/DATA52_MULTIMODAL_ADMISSION_REVIEW.md). A physical binding
and an editorial wait are not a published directional transfer rule.
"""
from datetime import date, time

KIND = "official_composed_multimodal_schedule"
DURATION = "composed_schedule_elapsed"
DAY = "2026-12-20"
CHECKED = "2026-12-10"
SHUTTLE = "https://www.haut-koenigsbourg.fr/media/gduhsbbx/chateau-haut-koenigsbourg-ligne-500-fh-2026-web.pdf"
LU = "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/"
SNCF = "https://transport.data.gouv.fr/datasets/horaires-sncf"
FEEDS = {
    "lu": (LU, "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", 48562761271, 16411424889),
    "hk_rail": (SNCF, "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", 48568756503, 16414814699),
    "vianden_rail": (SNCF, "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", 48562761271, 16412748264),
}
# Exact retained station names and physical bindings. Printed L500 names are
# separate from GTFS stop IDs; the two table locators are not invented stop IDs.
STOPS = {
    ("l500", "Château"): ("Château", "haut_koenigsbourg"),
    ("l500", "Sélestat Gare SNCF"): ("Sélestat Gare SNCF", "selestat"),
    ("lu", "000130301006"): ("Vianden, Gare", "vianden"),
    ("lu", "000140701053"): ("Ettelbruck, Gare routière", "ettelbruck"),
    ("lu", "000140701022"): ("Ettelbruck, Gare", "ettelbruck"),
    ("lu", "000200405060"): ("Luxembourg, Gare Centrale", "luxembourg"),
}
for feed in ("hk_rail", "vianden_rail"):
    for code, name, binding in (
        ("87214056", "Sélestat", "selestat"),
        ("87182063", "Mulhouse", "mulhouse"),
        ("87212027", "Strasbourg", "strasbourg"),
        ("82001000", "Luxembourg", "luxembourg"),
        ("87192039", "Metz", "metz"),
    ):
        STOPS[(feed, "StopPoint:OCETrain TER-" + code)] = (name, binding)

# Origin/destination: source locator, stop sequence, local clock, pickup,
# dropoff. Printed shuttle table has no GTFS fields.
def _capture(feed, service, trip, route, agency, route_type, calendar, origin, destination):
    url, digest, run, artifact = FEEDS[feed]
    return dict(feed=feed, service=service, trip_id=trip, route_id=route,
                agency_id=agency, route_type=route_type, calendar=calendar,
                origin=origin, destination=destination, frequency_templates=[],
                source_url=url, feed_sha256=digest, run_id=run, artifact_id=artifact)

def _dated(service):
    return (service, None, None, None, (("20261220", "1"),))

def _lu(service, weekdays):
    return (service, "20261209", "20270702", weekdays, ())

def _ter(feed, number, route, suffix, service, origin, destination):
    return _capture(feed, "TER " + number,
                    "OCESN" + number + "F1187_F:TER:" + route + ":" + suffix,
                    route, "1187", "2", _dated(service), origin, destination)

K200 = "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:"
C40 = "FR:Line::6c285671-9f9c-44db-80ac-068653b4e95a:"
K32 = "FR:Line::D3E2AC70-911E-45D3-BE45-9A2F846681A9:"

CAPTURES = {
    "l500": {
        "feed": "l500", "service": "Fluo 500", "source_url": SHUTTLE,
        "page": 1, "winter_start": "2026-11-07", "winter_end": "2027-01-03",
        "reviewed_date": DAY, "calendar_colour": "orange",
        "origin": ("Château", None, "15:35:00", None, None),
        "destination": ("Sélestat Gare SNCF", None, "16:05:00", None, None),
    },
    "96227": _ter("hk_rail", "96227", K200, "87212027:85000109:6:1738:20261220", "000161",
        ("StopPoint:OCETrain TER-87214056", 1, "16:41:00", "0", "0"),
        ("StopPoint:OCETrain TER-87182063", 3, "17:14:00", "0", "0")),
    "96262": _ter("hk_rail", "96262", K200, "85000109:87212027:6:1739:20261220", "001244",
        ("StopPoint:OCETrain TER-87214056", 4, "17:19:00", "0", "0"),
        ("StopPoint:OCETrain TER-87212027", 5, "17:39:00", "1", "0")),
    "181": _capture("lu", "Bus 181", "24907564", "2872", "1", "3", _lu("519", "0000011"),
        ("000130301006", 12, "16:36:30", "0", "0"),
        ("000140701053", 32, "17:03:30", "0", "0")),
    "03542": _capture("lu", "RB 03542", "24978652", "299", "11", "2", _lu("192", "1111111"),
        ("000140701022", 1, "17:28:00", "0", "0"),
        ("000200405060", 12, "18:08:00", "0", "0")),
    "88534": _ter("vianden_rail", "88534", C40, "82001000:87141002:10:2010:20270530", "009825",
        ("StopPoint:OCETrain TER-82001000", 0, "18:39:00", "0", "1"),
        ("StopPoint:OCETrain TER-87192039", 6, "19:28:00", "0", "0")),
    "830319": _ter("vianden_rail", "830319", K32, "87192039:87212027:6:2212:20270530", "005102",
        ("StopPoint:OCETrain TER-87192039", 0, "20:41:00", "0", "1"),
        ("StopPoint:OCETrain TER-87212027", 5, "22:12:00", "1", "0")),
    "832325": _ter("vianden_rail", "832325", K200, "87212027:87182063:4:2344:20261220", "000161",
        ("StopPoint:OCETrain TER-87212027", 0, "22:51:00", "0", "1"),
        ("StopPoint:OCETrain TER-87182063", 3, "23:44:00", "1", "0")),
}
CHAINS = {
    ("haut_koenigsbourg", "mulhouse"): ("l500", "96227"),
    ("haut_koenigsbourg", "strasbourg"): ("l500", "96262"),
    ("vianden", "strasbourg"): ("181", "03542", "88534", "830319"),
    ("vianden", "mulhouse"): ("181", "03542", "88534", "830319", "832325"),
}
# No claimed directional rule on any distinct-stop boundary. Exact pairs,
# physical interchange review, and conservative editorial seconds only.
CONNECTIONS = {
    ("l500", "96227"): ("selestat", 1800, "published_possible_interchange_not_minimum"),
    ("l500", "96262"): ("selestat", 1800, "published_possible_interchange_not_minimum"),
    ("181", "03542"): ("ettelbruck", 1200, "reviewed_interchange_pole_not_minimum"),
    ("03542", "88534"): ("luxembourg", 1800, "reviewed_interchange_pole_not_minimum"),
    ("88534", "830319"): ("metz", 1200, "same_stop_editorial_wait"),
    ("830319", "832325"): ("strasbourg", 1200, "same_stop_editorial_wait"),
}

def require(condition):
    if not condition:
        raise ValueError("Invalid DATA52 reviewed multimodal composition")

def seconds(clock):
    t = time.fromisoformat(clock)
    require(t.tzinfo is None and t.isoformat(timespec="seconds") == clock)
    return t.hour * 3600 + t.minute * 60 + t.second

def validate_capture(c, day):
    feed = c["feed"]
    a, b = c["origin"], c["destination"]
    if feed == "l500":
        require(c["source_url"] == SHUTTLE and c["page"] == 1
                and c["winter_start"] <= day <= c["winter_end"]
                and c["reviewed_date"] == day and c["calendar_colour"] == "orange"
                and (a, b) == (("Château", None, "15:35:00", None, None),
                               ("Sélestat Gare SNCF", None, "16:05:00", None, None)))
    else:
        require((c["source_url"], c["feed_sha256"], c["run_id"], c["artifact_id"]) == FEEDS[feed]
                and c["route_type"] in ("2", "3") and c["frequency_templates"] == []
                and all(isinstance(c[k], str) and c[k] for k in
                        ("trip_id", "route_id", "agency_id", "service")))
        sid, start, end, weekdays, exceptions = c["calendar"]
        key = day.replace("-", "")
        active = bool(start and end and weekdays and start <= key <= end
                      and weekdays[date.fromisoformat(day).weekday()] == "1")
        applicable = [flag for d, flag in exceptions if d == key]
        require(sid and len(applicable) <= 1 and all(flag in ("1", "2") for flag in applicable))
        if applicable:
            active = applicable[0] == "1"
        require(active and a[1] < b[1] and a[3] == "0" and b[4] == "0")
    require(seconds(a[2]) < seconds(b[2]))
    return STOPS[(feed, a[0])], STOPS[(feed, b[0])]

def validate_multimodal_composition(row):
    """Explicit documentary chains; round up display minutes."""
    if str(row.get("composition_id", "")).startswith("base04e-international-"):
        from rec06_base04e_international import validate_multimodal
        return validate_multimodal(row)
    if str(row.get("composition_id", "")).startswith("base04e-village-"):
        from rec06_base04e_villages import validate_multimodal
        return validate_multimodal(row)
    if str(row.get("composition_id", "")).startswith("base04e-chatenois-"):
        from rec06_base04e_chatenois import validate_multimodal
        return validate_multimodal(row)
    if str(row.get("composition_id", "")).startswith("data63-multimodal-"):
        from rec06_data63_multimodal import validate_multimodal
        return validate_multimodal(row)
    if str(row.get("composition_id", "")).startswith("data59-multimodal-"):
        from rec06_data59_multimodal import validate_multimodal
        return validate_multimodal(row)
    if str(row.get("composition_id", "")).startswith("data58-multimodal-"):
        from rec06_data58_multimodal import validate_multimodal
        return validate_multimodal(row)
    if str(row.get("composition_id", "")).startswith("data55-final-multimodal-"):
        from rec06_data55_final import validate_multimodal
        return validate_multimodal(row)
    try:
        key = row["base_id"], row["destination_id"]
        ids = CHAINS[key]
        require(row["composition_id"] == f"data52-multimodal-{key[0]}-{key[1]}-{DAY}"
                and row["direction_scope"] == "destination_to_base"
                and row["kind"] == KIND and row["duration_kind"] == DURATION
                and row["mode"] == "multimodal" and row["service_date"] == DAY
                and row["checked_at"] == CHECKED and row["valid_for_2027"] is False
                and row["return_verified"] is False and row["average_min"] is None
                and row["price_range_eur"] is None and row["price_scope"] is None
                and not any(k in row for k in ("source_crosscheck", "legacy_reconciliation",
                                               "connection_review", "capture_origin", "weekday_sample")))
        legs = []
        for cid in ids:
            c = CAPTURES[cid]
            a, b = validate_capture(c, DAY)
            mode = "bus" if c["feed"] == "l500" or c["route_type"] == "3" else "rail"
            legs.append(dict(capture_id=cid, mode=mode, service=c["service"],
                             origin_station=a[0], destination_station=b[0],
                             origin_binding=a[1], destination_binding=b[1],
                             departure=c["origin"][2], arrival=c["destination"][2],
                             source_url=c["source_url"]))
        require(legs[0]["mode"] == "bus" and all(l["mode"] == "rail" for l in legs[1:]))
        links = []
        for a, b in zip(legs, legs[1:]):
            binding, minimum, basis = CONNECTIONS[(a["capture_id"], b["capture_id"])]
            wait = seconds(b["departure"]) - seconds(a["arrival"])
            require(a["destination_binding"] == b["origin_binding"] == binding
                    and wait >= minimum >= 1200)
            if basis == "same_stop_editorial_wait":
                require(CAPTURES[a["capture_id"]]["destination"][0] ==
                        CAPTURES[b["capture_id"]]["origin"][0])
            links.append(dict(station_id=binding, wait_seconds=wait,
                              editorial_minimum_seconds=minimum, basis=basis,
                              published_minimum_seconds=None, operation_verified=False))
        first, last = legs[0], legs[-1]
        elapsed = seconds(last["arrival"]) - seconds(first["departure"])
        minutes = (elapsed + 59) // 60
        require(first["origin_binding"] == key[0] and last["destination_binding"] == key[1]
                and row["origin_station"] == first["origin_station"]
                and row["destination_station"] == last["destination_station"]
                and row["source_url"] == first["source_url"]
                and type(row["duration_min"]) is int and row["duration_min"] == minutes
                and type(row["duration_seconds"]) is int and row["duration_seconds"] == elapsed
                and row["service_sample"] == {"date": DAY, "departure_local": first["departure"],
                    "arrival_local": last["arrival"], "duration_min": minutes, "transfers": len(legs)-1}
                and type(row["service_sample"]["duration_min"]) is int
                and type(row["service_sample"]["transfers"]) is int)
        return dict(legs=legs, connections=links, duration_seconds=elapsed,
                    operation_verified=False, independent_crosscheck=False)
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError("Invalid DATA52 reviewed multimodal composition") from exc
